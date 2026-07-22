"""
Persian speech-to-text from audio files (faster-whisper, language=fa).
Supports independent model download with pause/resume + progress tracking.

Download runs in a child process so pause can kill it immediately (HF Hub
network I/O cannot be cancelled from a thread alone).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

_models: Dict[str, Any] = {}
_model_lock = threading.Lock()
_progress_lock = threading.Lock()
_download_lock = threading.Lock()
_download_thread: Optional[threading.Thread] = None
_download_proc: Optional[subprocess.Popen] = None
_download_stop = threading.Event()
_download_generation = 0
_DOWNLOAD_STALL_SECONDS = 90

# Default: Whisper large-v3 — full model, best multilingual/Persian accuracy (~3 GB).
# Not the 1.5 GB large-v3-turbo shortcut.
DEFAULT_MODEL_SIZE = os.environ.get('WHISPER_MODEL_SIZE', 'large-v3')

MODEL_DISPLAY_NAMES = {
    'large-v3': 'large-v3',
    'large': 'large-v3',
    'large-v3-turbo': 'large-v3-turbo',
    'turbo': 'large-v3-turbo',
    'distil-large-v3': 'distil-large-v3',
    'distil-large-v3.5': 'distil-large-v3.5',
}

# Persian prompt nudges Whisper toward correct script and punctuation.
PERSIAN_INITIAL_PROMPT = 'این یک متن فارسی است.'

TRANSCRIBE_MODES = {
    'fast': {
        'label': 'سریع',
        'beam_size': 1,
        'best_of': 1,
        'patience': 1.0,
        'temperature': [0.0],
        'initial_prompt': None,
        'normalize_audio': False,
        'vad_parameters': {
            'min_silence_duration_ms': 300,
            'speech_pad_ms': 200,
        },
    },
    'accurate': {
        'label': 'دقیق',
        'beam_size': 5,
        'best_of': 5,
        'patience': 1.0,
        'temperature': [0.0, 0.2, 0.4, 0.6],
        'initial_prompt': PERSIAN_INITIAL_PROMPT,
        'normalize_audio': True,
        'vad_parameters': {
            'min_silence_duration_ms': 500,
            'speech_pad_ms': 400,
        },
    },
}
DEFAULT_TRANSCRIBE_MODE = 'accurate'

# Approximate full download sizes (CTranslate2 / faster-whisper)
MODEL_EXPECTED_BYTES = {
    'tiny': 75 * 1024 * 1024,
    'base': 145 * 1024 * 1024,
    'small': 465 * 1024 * 1024,
    'medium': 1536 * 1024 * 1024,
    'large-v3': 3094 * 1024 * 1024,
    'large': 3094 * 1024 * 1024,
    'distil-large-v3': 1600 * 1024 * 1024,
    'distil-large-v3.5': 1600 * 1024 * 1024,
    'large-v3-turbo': 1620 * 1024 * 1024,
    'turbo': 1620 * 1024 * 1024,
}

_progress: Dict[str, Any] = {
    'phase': 'idle',  # idle | downloading | pausing | paused | ready | loading | transcribing | done | error
    'downloaded': 0,
    'total': 0,
    'percent': 0.0,
    'message': '',
}


class DownloadPaused(Exception):
    """Raised from tqdm when the user pauses the model download."""


def get_download_progress() -> Dict[str, Any]:
    with _progress_lock:
        return dict(_progress)


def _set_progress(**kwargs) -> None:
    with _progress_lock:
        _progress.update(kwargs)
        downloaded = int(_progress.get('downloaded') or 0)
        total = int(_progress.get('total') or 0)
        if total > 0:
            _progress['percent'] = round(min(100.0, downloaded * 100.0 / total), 1)
        elif _progress.get('phase') in ('done', 'ready'):
            _progress['percent'] = 100.0


def _reset_progress(phase: str = 'idle', message: str = '') -> None:
    _set_progress(
        phase=phase,
        downloaded=0,
        total=0,
        percent=0.0,
        message=message,
    )


def _download_pid_file() -> Path:
    return Path(tempfile.gettempdir()) / 'ner_whisper_dl.pid'


def _write_download_pid(pid: int) -> None:
    try:
        _download_pid_file().write_text(str(int(pid)), encoding='utf-8')
    except OSError:
        pass


def _clear_download_pid() -> None:
    try:
        _download_pid_file().unlink(missing_ok=True)
    except OSError:
        pass


def _kill_pid(pid: int) -> None:
    if pid <= 0:
        return
    try:
        if os.name == 'nt':
            subprocess.run(
                ['taskkill', '/PID', str(pid), '/F', '/T'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            os.kill(pid, 15)
    except OSError:
        pass


def _kill_orphan_download_procs() -> None:
    """Kill stale Whisper download workers that lost their supervisor."""
    pid_file = _download_pid_file()
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text(encoding='utf-8').strip())
        except (OSError, ValueError):
            pid = 0
        current = os.getpid()
        if pid and pid != current:
            _kill_pid(pid)
        _clear_download_pid()

    if os.name != 'nt':
        return
    try:
        out = subprocess.check_output(
            [
                'wmic', 'process', 'where',
                "CommandLine like '%_subprocess_download%'",
                'get', 'ProcessId',
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
    except (OSError, subprocess.CalledProcessError):
        return
    for line in out.splitlines():
        line = line.strip()
        if line.isdigit():
            pid = int(line)
            if pid != os.getpid():
                _kill_pid(pid)


def _terminate_proc(proc: Optional[subprocess.Popen]) -> None:
    if proc is None:
        return
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
    except OSError:
        pass


def _normalize_transcribe_mode(mode: Optional[str]) -> str:
    key = (mode or DEFAULT_TRANSCRIBE_MODE).strip().lower()
    if key in TRANSCRIBE_MODES:
        return key
    if key in ('speed', 'quick', 'fastest'):
        return 'fast'
    if key in ('quality', 'precise', 'precision', 'accurate'):
        return 'accurate'
    return DEFAULT_TRANSCRIBE_MODE


def _transcribe_settings(mode: Optional[str] = None) -> Dict[str, Any]:
    return dict(TRANSCRIBE_MODES[_normalize_transcribe_mode(mode)])


def _repo_id(model_size: str) -> str:
    from faster_whisper.utils import _MODELS

    if '/' in model_size:
        return model_size
    repo = _MODELS.get(model_size)
    if not repo:
        raise ValueError(f'مدل نامعتبر: {model_size}')
    return repo


def _cache_dir(model_size: str) -> Path:
    repo = _repo_id(model_size)
    name = 'models--' + repo.replace('/', '--')
    return Path.home() / '.cache' / 'huggingface' / 'hub' / name


def _cache_downloaded_bytes(model_size: str) -> int:
    """Sum on-disk bytes for this model cache (no double-counting symlinks or duplicate incompletes)."""
    root = _cache_dir(model_size)
    if not root.is_dir():
        return 0

    complete_total = 0
    incomplete_best: Dict[str, int] = {}
    seen: set[str] = set()

    for p in root.rglob('*'):
        if not p.is_file():
            continue
        name = p.name
        try:
            size = p.stat().st_size
        except OSError:
            continue

        if name.endswith('.incomplete'):
            # HF may leave multiple partial files for the same blob — count largest only.
            base = name.rsplit('.', 2)[0] if name.count('.') >= 2 else name
            incomplete_best[base] = max(incomplete_best.get(base, 0), size)
            continue

        try:
            real = str(p.resolve())
        except OSError:
            real = str(p)
        if real in seen:
            continue
        seen.add(real)
        complete_total += size

    return complete_total + sum(incomplete_best.values())


def _cleanup_stale_incomplete_files(model_size: str) -> int:
    """Remove smaller duplicate .incomplete blobs; return bytes freed."""
    root = _cache_dir(model_size)
    if not root.is_dir():
        return 0

    groups: Dict[str, list] = {}
    for p in root.rglob('*.incomplete'):
        if not p.is_file():
            continue
        base = p.name.rsplit('.', 2)[0] if p.name.count('.') >= 2 else p.name
        groups.setdefault(base, []).append(p)

    freed = 0
    for paths in groups.values():
        if len(paths) < 2:
            continue
        paths.sort(key=lambda x: x.stat().st_size, reverse=True)
        for stale in paths[1:]:
            try:
                freed += stale.stat().st_size
                stale.unlink()
            except OSError:
                pass
    return freed


def _progress_percent(downloaded: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round(min(100.0, int(downloaded or 0) * 100.0 / total), 1)


def _sanitize_download_message(message: str, model_size: str, phase: str) -> str:
    msg = (message or '').strip()
    if not msg:
        return msg
    lower = msg.lower()
    if (
        'incomplete total' in lower
        or lower.startswith('downloading')
        or lower.startswith('fetching')
        or 'huggingface' in lower
    ):
        if phase == 'paused':
            return 'دانلود متوقف شد — می‌توانید ادامه دهید'
        if phase == 'error':
            return msg
        return f'در حال دانلود مدل Whisper ({model_size})…'
    return msg


def _disk_free_bytes(path: Path) -> int:
    try:
        path.mkdir(parents=True, exist_ok=True)
        return int(shutil.disk_usage(str(path)).free)
    except OSError:
        try:
            return int(shutil.disk_usage(str(path.parent)).free)
        except OSError:
            return 0


def _disk_space_error(model_size: str) -> Optional[str]:
    """Return a Persian error if free disk is too low for the remaining download."""
    expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
    if expected <= 0:
        return None

    cached = _cache_downloaded_bytes(model_size)
    free = _disk_free_bytes(_cache_dir(model_size))
    min_free = 300 * 1024 * 1024  # headroom for HF finalize / temp files

    if free < min_free:
        free_gb = free / (1024 ** 3)
        if cached >= expected * 0.85 and not is_model_ready(model_size):
            return (
                f'دانلود تقریباً کامل است ({cached / (1024 ** 3):.1f} GB از '
                f'{expected / (1024 ** 3):.1f} GB) ولی فقط {free_gb:.1f} GB فضای آزاد دارید. '
                f'حداقل ~{min_free / (1024 ** 3):.1f} GB آزاد کنید تا فایل مدل نهایی شود.'
            )
        return (
            f'فضای دیسک کافی نیست — فقط {free_gb:.1f} GB آزاد است. '
            f'حداقل ~{min_free / (1024 ** 3):.1f} GB آزاد کنید و دوباره «ادامه» یا «دانلود» را بزنید.'
        )

    remaining = max(0, expected - cached)
    need_with_margin = remaining + min_free
    if free >= need_with_margin:
        return None

    free_gb = free / (1024 ** 3)
    need_gb = need_with_margin / (1024 ** 3)
    return (
        f'برای ادامه دانلود حدود {need_gb:.1f} GB لازم است '
        f'ولی فقط {free_gb:.1f} GB آزاد است. '
        f'فضا آزاد کنید و دوباره «ادامه» یا «دانلود» را بزنید.'
    )


def _snapshot_path(model_size: str) -> Optional[Path]:
    try:
        from faster_whisper.utils import download_model

        path = download_model(model_size, local_files_only=True)
        return Path(path)
    except Exception:
        return None


def is_model_ready(model_size: str = DEFAULT_MODEL_SIZE) -> bool:
    """True only when model.bin exists and is a complete file."""
    snap = _snapshot_path(model_size)
    if snap is None:
        return False
    model_bin = snap / 'model.bin'
    if not model_bin.exists():
        return False
    try:
        real = model_bin.resolve()
        if '.incomplete' in real.name:
            return False
        if real.stat().st_size < 1_000_000:
            return False
        return True
    except OSError:
        return False


def _thread_alive() -> bool:
    """True if a *other* download worker is running (not the current thread)."""
    t = _download_thread
    if t is None or not t.is_alive():
        return False
    if t is threading.current_thread():
        return False
    return True


def _proc_alive() -> bool:
    p = _download_proc
    return p is not None and p.poll() is None


def get_model_status(model_size: str = DEFAULT_MODEL_SIZE) -> Dict[str, Any]:
    ready = is_model_ready(model_size)
    expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
    cached = _cache_downloaded_bytes(model_size)
    size_bytes = cached if (ready or cached > 0) else expected
    if ready and cached > 0:
        size_bytes = cached

    prog = get_download_progress()
    phase = prog.get('phase') or 'idle'
    message = prog.get('message') or ''
    if (
        not ready
        and cached > 0
        and phase == 'idle'
        and not (_thread_alive() or _proc_alive())
    ):
        phase = 'paused'
        message = 'دانلود ناقص است — برای ادامه دکمه «ادامه» را بزنید'
    if ready and phase not in ('downloading', 'paused', 'pausing', 'loading', 'transcribing'):
        phase = 'ready'

    alive = _thread_alive() or _proc_alive()
    stopping = alive and _download_stop.is_set()
    downloading = alive and not _download_stop.is_set()

    if phase == 'error' and not downloading and not stopping:
        pass  # keep error message
    elif downloading:
        phase = 'downloading'
        if not message or 'آماده‌سازی' in message or 'توقف' in message:
            message = f'در حال دانلود مدل Whisper ({model_size})…'
    elif stopping:
        phase = 'pausing'
        message = 'در حال توقف دانلود…'
    elif phase in ('downloading', 'pausing') and _download_stop.is_set():
        phase = 'paused'
        message = 'دانلود متوقف شد — می‌توانید ادامه دهید'
    elif phase == 'paused' and (
        not message
        or 'توقف' in message
        or 'آماده‌سازی' in message
    ):
        message = 'دانلود متوقف شد — می‌توانید ادامه دهید'

    downloaded = int(prog.get('downloaded') or 0)
    if cached > downloaded:
        downloaded = cached
    if downloading or phase in ('paused', 'pausing', 'downloading'):
        downloaded = max(downloaded, cached)

    total = int(prog.get('total') or expected or 0)
    if expected > 0:
        total = expected
    # Never show >100% — incomplete duplicates used to inflate cached size.
    downloaded = min(downloaded, total) if total > 0 else downloaded
    percent = _progress_percent(downloaded, total)
    message = _sanitize_download_message(message, model_size, phase)

    # Resume is allowed while pausing too — start_model_download kills the worker and restarts.
    can_resume = (
        (not ready)
        and (not downloading)
        and (
            phase in ('paused', 'pausing', 'error')
            or cached > 0
        )
    )

    return {
        'name': model_size,
        'display_name': MODEL_DISPLAY_NAMES.get(model_size, model_size),
        'repo_id': _repo_id(model_size),
        'ready': ready,
        'size_bytes': int(size_bytes or 0),
        'expected_bytes': expected,
        'cached_bytes': int(cached or 0),
        'phase': phase,
        'downloaded': int(downloaded or 0),
        'total': total,
        'percent': percent,
        'message': message,
        'can_download': not ready and not downloading and not stopping,
        'can_pause': downloading,
        'can_resume': can_resume or (
            not ready and not downloading and not stopping and phase == 'error'
        ),
        'disk_free_bytes': _disk_free_bytes(_cache_dir(model_size)),
    }


def _make_bytes_progress_tqdm(progress_path: Path, model_size: str, expected: int):
    from tqdm.auto import tqdm as std_tqdm

    class BytesProgressTqdm(std_tqdm):
        def __init__(self, *args, **kwargs):
            kwargs = dict(kwargs)
            self._is_bytes = (kwargs.get('unit') == 'B') or bool(
                kwargs.get('unit_scale')
            )
            self._progress_desc = kwargs.get('desc') or 'در حال دانلود مدل Whisper…'
            kwargs['disable'] = True
            super().__init__(*args, **kwargs)
            self._write_progress()

        def _write_progress(self):
            cached = _cache_downloaded_bytes(model_size)
            n = int(float(getattr(self, 'n', 0) or 0))
            downloaded = max(cached, n)
            total = expected or int(getattr(self, 'total', 0) or 0) or cached
            if expected > 0:
                total = expected
            payload = {
                'phase': 'downloading',
                'downloaded': downloaded,
                'total': total,
                'percent': _progress_percent(downloaded, total),
                'message': f'در حال دانلود مدل Whisper ({model_size})…',
            }
            try:
                progress_path.write_text(
                    json.dumps(payload, ensure_ascii=False),
                    encoding='utf-8',
                )
            except OSError:
                pass

        def update(self, n=1):
            try:
                amount = 0.0 if n is None else float(n)
            except (TypeError, ValueError):
                amount = 0.0
            self.n = float(getattr(self, 'n', 0) or 0) + amount
            self._write_progress()
            return True

        def refresh(self, nolock=False, lock_args=None):
            self._write_progress()
            return True

        def set_description(self, desc=None, refresh=True):
            if desc is not None:
                self._progress_desc = desc
            if refresh:
                self._write_progress()
            return None

        def close(self):
            self._write_progress()
            return None

    return BytesProgressTqdm


def _subprocess_download(model_size: str, progress_path: str) -> int:
    """Child-process entry: download model and write progress JSON."""
    import faster_whisper.utils as fw_utils

    # XET downloads can hang indefinitely on some networks; plain HTTP is more reliable.
    os.environ['HF_HUB_DISABLE_XET'] = '1'
    _write_download_pid(os.getpid())

    path = Path(progress_path)
    expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
    cached = _cache_downloaded_bytes(model_size)
    try:
        path.write_text(
            json.dumps({
                'phase': 'downloading',
                'downloaded': cached,
                'total': expected or cached,
                'message': f'در حال دانلود مدل Whisper ({model_size})…',
            }, ensure_ascii=False),
            encoding='utf-8',
        )
    except OSError:
        pass

    original_tqdm = fw_utils.disabled_tqdm
    fw_utils.disabled_tqdm = _make_bytes_progress_tqdm(path, model_size, expected)
    try:
        fw_utils.download_model(model_size, local_files_only=False)
        if is_model_ready(model_size):
            size = _cache_downloaded_bytes(model_size)
            path.write_text(
                json.dumps({
                    'phase': 'ready',
                    'downloaded': size,
                    'total': size or expected,
                    'percent': 100.0,
                    'message': f'مدل {model_size} آماده است',
                }, ensure_ascii=False),
                encoding='utf-8',
            )
            return 0
        path.write_text(
            json.dumps({
                'phase': 'error',
                'downloaded': _cache_downloaded_bytes(model_size),
                'total': expected,
                'message': 'دانلود ناقص بود؛ دوباره تلاش کنید',
            }, ensure_ascii=False),
            encoding='utf-8',
        )
        return 2
    except Exception as exc:
        msg = str(exc)
        if 'No space' in msg or 'ENOSPC' in msg or 'errno 28' in msg.lower():
            msg = (
                'فضای دیسک پر شد. مقداری فضا آزاد کنید و دوباره ادامه دهید.'
            )
        try:
            path.write_text(
                json.dumps({
                    'phase': 'error',
                    'downloaded': _cache_downloaded_bytes(model_size),
                    'total': expected,
                    'message': f'خطا در دانلود: {msg}',
                }, ensure_ascii=False),
                encoding='utf-8',
            )
        except OSError:
            pass
        return 1
    finally:
        fw_utils.disabled_tqdm = original_tqdm
        _clear_download_pid()


def _kill_download_proc() -> None:
    global _download_proc
    _terminate_proc(_download_proc)
    _download_proc = None
    _kill_orphan_download_procs()


def _read_progress_file(path: Path) -> Optional[Dict[str, Any]]:
    try:
        raw = path.read_text(encoding='utf-8').strip()
        if not raw:
            return None
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError, TypeError):
        return None


def _mark_paused(model_size: str, expected: int) -> None:
    cached = _cache_downloaded_bytes(model_size)
    _set_progress(
        phase='paused',
        downloaded=cached,
        total=expected or cached,
        message='دانلود متوقف شد — می‌توانید ادامه دهید',
    )


def _run_download(model_size: str, generation: int) -> None:
    """Supervisor thread: spawn download subprocess and mirror its progress."""
    global _download_proc, _download_generation

    expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
    _cleanup_stale_incomplete_files(model_size)
    disk_err = _disk_space_error(model_size)
    if disk_err:
        cached = _cache_downloaded_bytes(model_size)
        _set_progress(
            phase='error',
            downloaded=min(cached, expected) if expected else cached,
            total=expected,
            message=disk_err,
        )
        return

    cached = _cache_downloaded_bytes(model_size)
    _set_progress(
        phase='downloading',
        downloaded=cached,
        total=expected or cached,
        message=f'در حال دانلود مدل Whisper ({model_size})…',
    )

    progress_file = Path(tempfile.gettempdir()) / f'ner_whisper_dl_{os.getpid()}_{generation}.json'
    try:
        if progress_file.exists():
            progress_file.unlink()
    except OSError:
        pass

    paused = False
    proc: Optional[subprocess.Popen] = None
    last_bytes = cached
    last_change = time.time()
    try:
        _kill_orphan_download_procs()

        cmd = [
            sys.executable,
            '-c',
            (
                'import sys; from audio_transcribe import _subprocess_download; '
                'sys.exit(_subprocess_download(sys.argv[1], sys.argv[2]))'
            ),
            model_size,
            str(progress_file),
        ]
        child_env = os.environ.copy()
        child_env['HF_HUB_DISABLE_XET'] = '1'
        proc = subprocess.Popen(
            cmd,
            cwd=str(Path(__file__).resolve().parent),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env=child_env,
        )
        _download_proc = proc
        _write_download_pid(proc.pid)

        while True:
            if generation != _download_generation:
                # Kill only this worker — not a newer download started meanwhile.
                _terminate_proc(proc)
                if _download_proc is proc:
                    _download_proc = None
                _clear_download_pid()
                return

            if _download_stop.is_set():
                paused = True
                _set_progress(
                    phase='pausing',
                    downloaded=_cache_downloaded_bytes(model_size),
                    total=expected or cached,
                    message='در حال توقف دانلود…',
                )
                _terminate_proc(proc)
                if _download_proc is proc:
                    _download_proc = None
                _clear_download_pid()
                _mark_paused(model_size, expected)
                return

            code = proc.poll()
            data = _read_progress_file(progress_file)
            cached_now = _cache_downloaded_bytes(model_size)
            if cached_now > last_bytes:
                last_bytes = cached_now
                last_change = time.time()
            elif (
                code is None
                and not is_model_ready(model_size)
                and (time.time() - last_change) >= _DOWNLOAD_STALL_SECONDS
            ):
                _terminate_proc(proc)
                if _download_proc is proc:
                    _download_proc = None
                _clear_download_pid()
                _set_progress(
                    phase='error',
                    downloaded=cached_now,
                    total=expected,
                    message=(
                        'دانلود متوقف شد (بدون پیشرفت). '
                        'دکمه «ادامه» را بزنید تا از همان نقطه ادامه یابد.'
                    ),
                )
                return
            if data:
                downloaded = max(int(data.get('downloaded') or 0), cached_now)
                total = expected or int(data.get('total') or downloaded)
                msg = _sanitize_download_message(
                    data.get('message') or f'در حال دانلود مدل Whisper ({model_size})…',
                    model_size,
                    data.get('phase') or 'downloading',
                )
                phase = data.get('phase') or 'downloading'
                if phase in ('ready', 'error'):
                    _set_progress(
                        phase=phase,
                        downloaded=downloaded,
                        total=total,
                        message=msg,
                    )
                else:
                    _set_progress(
                        phase='downloading',
                        downloaded=downloaded,
                        total=total,
                        message=msg,
                    )
            else:
                _set_progress(
                    phase='downloading',
                    downloaded=cached_now,
                    total=expected or cached_now,
                    message=f'در حال دانلود مدل Whisper ({model_size})…',
                )

            if code is not None:
                # Drain stderr for disk / network errors
                err_text = ''
                try:
                    if proc.stderr:
                        err_text = (proc.stderr.read() or b'').decode('utf-8', errors='replace')
                except OSError:
                    pass

                data = _read_progress_file(progress_file) or {}
                if code == 0 or is_model_ready(model_size):
                    size = _cache_downloaded_bytes(model_size)
                    _set_progress(
                        phase='ready',
                        downloaded=size,
                        total=size or expected,
                        percent=100.0,
                        message=data.get('message') or f'مدل {model_size} آماده است',
                    )
                elif _download_stop.is_set():
                    paused = True
                    _mark_paused(model_size, expected)
                else:
                    msg = data.get('message') or ''
                    if not msg and err_text:
                        # Prefer last warning/error line
                        lines = [ln.strip() for ln in err_text.splitlines() if ln.strip()]
                        msg = lines[-1] if lines else ''
                    if not msg:
                        msg = 'دانلود ناموفق بود؛ دوباره تلاش کنید'
                    if 'Not enough free disk space' in err_text or 'No space' in err_text:
                        msg = _disk_space_error(model_size) or (
                            'فضای دیسک کافی نیست. فضا آزاد کنید و دوباره تلاش کنید.'
                        )
                    _set_progress(
                        phase='error',
                        downloaded=_cache_downloaded_bytes(model_size),
                        total=expected,
                        message=msg,
                    )
                return

            time.sleep(0.35)
    except Exception as exc:
        if _download_stop.is_set() or paused:
            _mark_paused(model_size, expected)
        else:
            _set_progress(phase='error', message=f'خطا در دانلود: {exc}')
    finally:
        if proc is not None and proc.poll() is None:
            _terminate_proc(proc)
        if generation == _download_generation and (_download_proc is proc or proc is None):
            _download_proc = None
        _clear_download_pid()
        try:
            if progress_file.exists():
                progress_file.unlink()
        except OSError:
            pass


def start_model_download(model_size: str = DEFAULT_MODEL_SIZE) -> Dict[str, Any]:
    """Start (or resume) model download in a background supervisor + child process."""
    global _download_thread, _download_generation

    if is_model_ready(model_size):
        size = _cache_downloaded_bytes(model_size)
        _set_progress(
            phase='ready',
            downloaded=size,
            total=size,
            percent=100.0,
            message=f'مدل {model_size} از قبل دانلود شده',
        )
        return get_model_status(model_size)

    disk_err = _disk_space_error(model_size)
    if disk_err:
        expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
        cached = _cache_downloaded_bytes(model_size)
        _set_progress(
            phase='error',
            downloaded=min(cached, expected) if expected else cached,
            total=expected,
            message=disk_err,
        )
        return get_model_status(model_size)

    with _download_lock:
        _kill_orphan_download_procs()
        _cleanup_stale_incomplete_files(model_size)

        # Active download already running (not pausing)
        if (_thread_alive() or _proc_alive()) and not _download_stop.is_set():
            return get_model_status(model_size)

        # Pause in progress or stale worker — kill and restart immediately
        if _thread_alive() or _proc_alive():
            _download_stop.set()
            _kill_download_proc()
            # Bump generation so old supervisor exits without fighting us
            _download_generation += 1

        _download_stop.clear()
        _download_generation += 1
        generation = _download_generation
        expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
        cached = _cache_downloaded_bytes(model_size)
        _set_progress(
            phase='downloading',
            downloaded=cached,
            total=expected or cached,
            message=f'شروع دانلود مدل Whisper ({model_size})…',
        )

        def target():
            _run_download(model_size, generation)

        _download_thread = threading.Thread(
            target=target,
            name=f'whisper-dl-{model_size}',
            daemon=True,
        )
        _download_thread.start()

    return get_model_status(model_size)


def pause_model_download() -> Dict[str, Any]:
    """Request pause; kills the download child process so resume is not blocked."""
    if not _thread_alive() and not _proc_alive():
        cached = _cache_downloaded_bytes(DEFAULT_MODEL_SIZE)
        expected = int(MODEL_EXPECTED_BYTES.get(DEFAULT_MODEL_SIZE) or 0)
        _download_stop.set()
        _set_progress(
            phase='paused',
            downloaded=cached,
            total=expected or cached,
            message='دانلود متوقف شد — می‌توانید ادامه دهید',
        )
        return get_model_status(DEFAULT_MODEL_SIZE)

    _download_stop.set()
    _kill_download_proc()
    cached = _cache_downloaded_bytes(DEFAULT_MODEL_SIZE)
    expected = int(MODEL_EXPECTED_BYTES.get(DEFAULT_MODEL_SIZE) or 0)
    _set_progress(
        phase='pausing',
        downloaded=cached,
        total=expected or cached,
        message='در حال توقف دانلود…',
    )
    # Give supervisor a moment; if still alive, force paused state for UI
    t = _download_thread
    if t is not None and t.is_alive():
        t.join(timeout=2.5)
    if not is_model_ready(DEFAULT_MODEL_SIZE):
        prog = get_download_progress()
        if prog.get('phase') in ('pausing', 'downloading'):
            _mark_paused(DEFAULT_MODEL_SIZE, expected)
    return get_model_status(DEFAULT_MODEL_SIZE)


def resume_model_download(model_size: str = DEFAULT_MODEL_SIZE) -> Dict[str, Any]:
    """Resume after pause (always starts a fresh child; HF cache resumes incomplete files)."""
    return start_model_download(model_size)


def _get_model(model_size: str = DEFAULT_MODEL_SIZE):
    global _models
    with _model_lock:
        cached = _models.get(model_size)
        if cached is not None:
            return cached
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                'کتابخانه faster-whisper نصب نیست. اجرا کنید: pip3 install faster-whisper'
            ) from exc

        if not is_model_ready(model_size):
            raise RuntimeError(
                f'مدل Whisper ({model_size}) هنوز دانلود نشده. ابتدا از صفحه صوت به متن آن را دانلود کنید.'
            )

        _set_progress(phase='loading', message='در حال بارگذاری مدل…')
        # int8 on CPU is a practical balance; accuracy comes mainly from beam search + clean audio.
        loaded = WhisperModel(
            model_size,
            device='cpu',
            compute_type='int8',
            cpu_threads=min(8, os.cpu_count() or 4),
            local_files_only=True,
        )
        _models[model_size] = loaded
        _set_progress(phase='ready', message=f'مدل {model_size} بارگذاری شد')
        return loaded


def _to_wav(data: bytes, suffix: str, *, normalize_audio: bool = True) -> Path:
    """Convert uploaded audio bytes to a temporary WAV path via pydub/ffmpeg if needed."""
    tmp = Path(tempfile.mkdtemp(prefix='ner_audio_'))
    src = tmp / f'input{suffix}'
    src.write_bytes(data)

    if suffix.lower() in ('.wav',):
        return src

    try:
        from pydub import AudioSegment
    except ImportError as exc:
        raise RuntimeError(
            'کتابخانه pydub نصب نیست. اجرا کنید: pip3 install pydub'
        ) from exc

    if not shutil.which('ffmpeg') and suffix.lower() not in ('.wav', '.wave'):
        raise RuntimeError(
            'برای تبدیل فرمت‌های صوتی، ffmpeg لازم است. نصب: brew install ffmpeg'
        )

    fmt = suffix.lstrip('.').lower()
    if fmt == 'wave':
        fmt = 'wav'

    audio = AudioSegment.from_file(str(src), format=fmt)
    # Whisper expects 16 kHz mono PCM — clean input improves word accuracy a lot.
    audio = audio.set_channels(1).set_frame_rate(16000)
    if normalize_audio:
        try:
            audio = audio.normalize()
        except Exception:
            pass
    wav_path = tmp / 'converted.wav'
    audio.export(str(wav_path), format='wav', parameters=['-ac', '1', '-ar', '16000'])
    return wav_path


def transcribe_audio(
    data: bytes,
    filename: str = 'audio.wav',
    model_size: str = DEFAULT_MODEL_SIZE,
    quality_mode: str = DEFAULT_TRANSCRIBE_MODE,
) -> Dict:
    """
    Transcribe audio to Persian text (UTF-8).
    quality_mode: 'fast' | 'accurate'
    Returns { text, language, duration, segments, quality_mode }
    """
    suffix = Path(filename).suffix.lower() or '.wav'
    allowed = {
        '.wav', '.wave', '.mp3', '.m4a', '.ogg', '.flac', '.webm', '.mp4', '.aac', '.wma',
    }
    if suffix not in allowed:
        raise ValueError(
            'فرمت صوتی مجاز: wav, mp3, m4a, ogg, flac, webm'
        )

    if len(data) > 40 * 1024 * 1024:
        raise ValueError('حجم فایل بیش از ۴۰ مگابایت است')

    if not is_model_ready(model_size):
        raise RuntimeError(
            f'مدل Whisper ({model_size}) دانلود نشده است. ابتدا مدل را دانلود کنید.'
        )

    mode = _normalize_transcribe_mode(quality_mode)
    settings = _transcribe_settings(mode)

    _set_progress(phase='loading', message='آماده‌سازی…')
    wav_path: Optional[Path] = None
    tmp_dir: Optional[Path] = None
    try:
        wav_path = _to_wav(
            data,
            suffix,
            normalize_audio=bool(settings.get('normalize_audio')),
        )
        tmp_dir = wav_path.parent

        model = _get_model(model_size)
        _set_progress(
            phase='transcribing',
            message=(
                'در حال تبدیل صوت به متن (حالت دقیق)…'
                if mode == 'accurate'
                else 'در حال تبدیل صوت به متن (حالت سریع)…'
            ),
        )

        transcribe_kwargs: Dict[str, Any] = {
            'language': 'fa',
            'task': 'transcribe',
            'vad_filter': True,
            'vad_parameters': settings.get('vad_parameters') or {},
            'beam_size': int(settings.get('beam_size') or 5),
            'best_of': int(settings.get('best_of') or 5),
            'patience': float(settings.get('patience') or 1.0),
            'temperature': settings.get('temperature') or [0.0],
            'condition_on_previous_text': True,
            'compression_ratio_threshold': 2.4,
            'log_prob_threshold': -1.0,
            'no_speech_threshold': 0.6,
        }
        if settings.get('initial_prompt'):
            transcribe_kwargs['initial_prompt'] = settings['initial_prompt']

        segments_iter, info = model.transcribe(str(wav_path), **transcribe_kwargs)

        parts = []
        segs = []
        for seg in segments_iter:
            t = (seg.text or '').strip()
            if not t:
                continue
            parts.append(t)
            segs.append({
                'start': round(float(seg.start), 2),
                'end': round(float(seg.end), 2),
                'text': t,
            })

        text = '\n'.join(parts).strip()
        text = text.replace('\r\n', '\n').replace('\r', '\n')

        _set_progress(phase='done', message='تمام')
        return {
            'text': text,
            'language': getattr(info, 'language', 'fa') or 'fa',
            'duration': round(float(getattr(info, 'duration', 0) or 0), 2),
            'segments': segs,
            'quality_mode': mode,
        }
    except Exception:
        _set_progress(phase='error', message='خطا در تبدیل')
        raise
    finally:
        if tmp_dir and tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
