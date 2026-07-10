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

_model = None
_model_lock = threading.Lock()
_progress_lock = threading.Lock()
_download_lock = threading.Lock()
_download_thread: Optional[threading.Thread] = None
_download_proc: Optional[subprocess.Popen] = None
_download_stop = threading.Event()
_download_generation = 0

# Default: large-v3-turbo — near large-v3 quality, faster / smaller download
DEFAULT_MODEL_SIZE = 'large-v3-turbo'

# Approximate full download sizes (CTranslate2 / faster-whisper)
MODEL_EXPECTED_BYTES = {
    'tiny': 75 * 1024 * 1024,
    'base': 145 * 1024 * 1024,
    'small': 465 * 1024 * 1024,
    'medium': 1536 * 1024 * 1024,
    'large-v3': 3 * 1024 * 1024 * 1024,
    'large': 3 * 1024 * 1024 * 1024,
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
    """Sum completed blob bytes (include .incomplete partials)."""
    root = _cache_dir(model_size)
    blobs = root / 'blobs'
    if not blobs.is_dir():
        return 0
    total = 0
    for p in blobs.iterdir():
        if not p.is_file():
            continue
        try:
            total += p.stat().st_size
        except OSError:
            continue
    return total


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
    need = max(0, expected - cached)
    # leave ~200MB headroom for OS / incomplete temp files
    need_with_margin = need + 200 * 1024 * 1024
    free = _disk_free_bytes(_cache_dir(model_size))
    if free >= need_with_margin:
        return None
    free_gb = free / (1024 ** 3)
    need_gb = need_with_margin / (1024 ** 3)
    return (
        f'فضای دیسک کافی نیست. حدود {need_gb:.1f} GB لازم است '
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
        'repo_id': _repo_id(model_size),
        'ready': ready,
        'size_bytes': int(size_bytes or 0),
        'expected_bytes': expected,
        'cached_bytes': int(cached or 0),
        'phase': phase,
        'downloaded': int(downloaded or 0),
        'total': int(prog.get('total') or expected or 0),
        'percent': float(prog.get('percent') or 0),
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
            n = int(getattr(self, 'n', 0) or 0)
            downloaded = max(cached, n)
            total = expected or int(getattr(self, 'total', 0) or 0) or cached
            payload = {
                'phase': 'downloading',
                'downloaded': downloaded,
                'total': total,
                'message': getattr(self, '_progress_desc', None)
                or f'در حال دانلود مدل Whisper ({model_size})…',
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
                amount = 1 if n is None else int(n)
            except (TypeError, ValueError):
                amount = 0
            self.n = int(self.n or 0) + amount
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


def _kill_download_proc() -> None:
    global _download_proc
    p = _download_proc
    if p is None:
        return
    try:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
    except OSError:
        pass
    _download_proc = None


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
    disk_err = _disk_space_error(model_size)
    if disk_err:
        _set_progress(
            phase='error',
            downloaded=_cache_downloaded_bytes(model_size),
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
    try:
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
        proc = subprocess.Popen(
            cmd,
            cwd=str(Path(__file__).resolve().parent),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        _download_proc = proc

        while True:
            if generation != _download_generation:
                # Superseded by a newer start/resume — stop this supervisor
                _kill_download_proc()
                return

            if _download_stop.is_set():
                paused = True
                _set_progress(
                    phase='pausing',
                    downloaded=_cache_downloaded_bytes(model_size),
                    total=expected or cached,
                    message='در حال توقف دانلود…',
                )
                _kill_download_proc()
                _mark_paused(model_size, expected)
                return

            code = proc.poll()
            data = _read_progress_file(progress_file)
            cached_now = _cache_downloaded_bytes(model_size)
            if data:
                downloaded = max(int(data.get('downloaded') or 0), cached_now)
                total = int(data.get('total') or expected or downloaded)
                msg = data.get('message') or f'در حال دانلود مدل Whisper ({model_size})…'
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
        if generation == _download_generation:
            _download_proc = None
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
        _set_progress(
            phase='error',
            downloaded=_cache_downloaded_bytes(model_size),
            total=expected,
            message=disk_err,
        )
        return get_model_status(model_size)

    with _download_lock:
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
    global _model
    with _model_lock:
        if _model is not None:
            return _model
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
        _model = WhisperModel(
            model_size,
            device='cpu',
            compute_type='int8',
            local_files_only=True,
        )
        _set_progress(phase='ready', message=f'مدل {model_size} بارگذاری شد')
        return _model


def _to_wav(data: bytes, suffix: str) -> Path:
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
    wav_path = tmp / 'converted.wav'
    audio.export(str(wav_path), format='wav')
    return wav_path


def transcribe_audio(
    data: bytes,
    filename: str = 'audio.wav',
    model_size: str = DEFAULT_MODEL_SIZE,
) -> Dict:
    """
    Transcribe audio to Persian text (UTF-8).
    Returns { text, language, duration, segments }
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

    _set_progress(phase='loading', message='آماده‌سازی…')
    wav_path: Optional[Path] = None
    tmp_dir: Optional[Path] = None
    try:
        wav_path = _to_wav(data, suffix)
        tmp_dir = wav_path.parent

        model = _get_model(model_size)
        _set_progress(phase='transcribing', message='در حال تبدیل صوت به متن…')

        segments_iter, info = model.transcribe(
            str(wav_path),
            language='fa',
            vad_filter=True,
            beam_size=1,
        )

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
        }
    except Exception:
        _set_progress(phase='error', message='خطا در تبدیل')
        raise
    finally:
        if tmp_dir and tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
