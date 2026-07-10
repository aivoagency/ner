"""
Persian speech-to-text from audio files (faster-whisper, language=fa).
Supports independent model download with pause/resume + progress tracking.
"""

from __future__ import annotations

import shutil
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Optional

_model = None
_model_lock = threading.Lock()
_progress_lock = threading.Lock()
_download_lock = threading.Lock()
_download_thread: Optional[threading.Thread] = None
_download_stop = threading.Event()
_resume_after_pause = False
_resume_model_size: Optional[str] = None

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
        else:
            # keep previous percent if any
            pass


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
    """Sum completed blob bytes (ignore .incomplete)."""
    root = _cache_dir(model_size)
    blobs = root / 'blobs'
    if not blobs.is_dir():
        return 0
    total = 0
    for p in blobs.iterdir():
        if not p.is_file():
            continue
        if p.name.endswith('.incomplete'):
            # count partial progress too
            total += p.stat().st_size
            continue
        total += p.stat().st_size
    return total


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
        # tiny model.bin is ~75MB; reject empty/tiny stubs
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
    # When called from the worker's finally/auto-resume, treat self as finished
    if t is threading.current_thread():
        return False
    return True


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

    alive = _thread_alive()
    stopping = alive and _download_stop.is_set()
    downloading = alive and not _download_stop.is_set()

    if downloading:
        phase = 'downloading'
    elif stopping:
        # Worker still winding down after pause — not ready to resume yet
        phase = 'pausing'
        if _resume_after_pause:
            message = (
                prog.get('message')
                or 'در حال آماده‌سازی ادامه دانلود…'
            )
        else:
            message = 'در حال توقف دانلود…'
    elif phase in ('downloading', 'pausing') and _download_stop.is_set():
        phase = 'paused'
        if not message or message in (
            'در حال توقف دانلود…',
            'در حال آماده‌سازی ادامه دانلود…',
        ):
            message = 'دانلود متوقف شد — می‌توانید ادامه دهید'
    elif phase == 'paused' and (
        not message
        or message in ('در حال توقف دانلود…', 'در حال آماده‌سازی ادامه دانلود…')
    ):
        message = 'دانلود متوقف شد — می‌توانید ادامه دهید'

    can_resume = (
        (not ready)
        and (not downloading)
        and (not stopping)
        and (phase == 'paused' or cached > 0)
    )

    return {
        'name': model_size,
        'repo_id': _repo_id(model_size),
        'ready': ready,
        'size_bytes': int(size_bytes or 0),
        'expected_bytes': expected,
        'cached_bytes': int(cached or 0),
        'phase': phase,
        'downloaded': int(prog.get('downloaded') or cached or 0),
        'total': int(prog.get('total') or expected or 0),
        'percent': float(prog.get('percent') or 0),
        'message': message,
        'can_download': not ready and not downloading and not stopping,
        'can_pause': downloading,
        'can_resume': can_resume,
    }


def _make_bytes_progress_tqdm():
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
            self._sync()

        def _check_pause(self):
            if _download_stop.is_set():
                raise DownloadPaused('دانلود متوقف شد')

        def _sync(self):
            if not getattr(self, '_is_bytes', False):
                return
            phase = 'paused' if _download_stop.is_set() else 'downloading'
            _set_progress(
                phase=phase,
                downloaded=int(self.n or 0),
                total=int(self.total or 0),
                message=getattr(self, '_progress_desc', None)
                or 'در حال دانلود مدل Whisper…',
            )

        def update(self, n=1):
            self._check_pause()
            if self.disable:
                try:
                    amount = 1 if n is None else int(n)
                except (TypeError, ValueError):
                    amount = 0
                self.n = int(self.n or 0) + amount
                self._sync()
                self._check_pause()
                return True
            out = super().update(n)
            self._sync()
            self._check_pause()
            return out

        def refresh(self, nolock=False, lock_args=None):
            out = super().refresh(nolock=nolock, lock_args=lock_args)
            self._sync()
            return out

        def set_description(self, desc=None, refresh=True):
            if desc is not None:
                self._progress_desc = desc
            out = super().set_description(desc=desc, refresh=False)
            if refresh:
                self._sync()
            return out

        def close(self):
            if getattr(self, '_is_bytes', False) and not _download_stop.is_set():
                done = self.total and self.n >= self.total
                _set_progress(
                    phase='downloading',
                    downloaded=int(self.n or 0),
                    total=int(self.total or 0),
                    message='دانلود مدل کامل شد' if done else (
                        getattr(self, '_progress_desc', None) or 'دانلود مدل'
                    ),
                )
            return super().close()

    return BytesProgressTqdm


_BytesProgressTqdm = None


def _progress_tqdm_class():
    global _BytesProgressTqdm
    if _BytesProgressTqdm is None:
        _BytesProgressTqdm = _make_bytes_progress_tqdm()
    return _BytesProgressTqdm


def _mark_paused(model_size: str, expected: int) -> None:
    cached = _cache_downloaded_bytes(model_size)
    _set_progress(
        phase='paused',
        downloaded=cached,
        total=expected or cached,
        message='دانلود متوقف شد — می‌توانید ادامه دهید',
    )


def _maybe_auto_resume(model_size: str) -> None:
    """If user clicked ادامه while pause was still finishing, restart download."""
    global _resume_after_pause
    with _download_lock:
        if not _resume_after_pause:
            return
        _resume_after_pause = False
        size = _resume_model_size or model_size

    # Start outside the lock held above (start_model_download takes the lock itself)
    start_model_download(size)


def _run_download(model_size: str) -> None:
    import faster_whisper.utils as fw_utils

    expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
    cached = _cache_downloaded_bytes(model_size)
    _set_progress(
        phase='downloading',
        downloaded=cached,
        total=expected or cached,
        message=f'در حال دانلود مدل Whisper ({model_size})…',
    )

    original_tqdm = fw_utils.disabled_tqdm
    fw_utils.disabled_tqdm = _progress_tqdm_class()
    paused = False
    try:
        fw_utils.download_model(model_size, local_files_only=False)
        if _download_stop.is_set():
            paused = True
            _mark_paused(model_size, expected)
            return
        if is_model_ready(model_size):
            size = _cache_downloaded_bytes(model_size)
            _set_progress(
                phase='ready',
                downloaded=size,
                total=size or expected,
                percent=100.0,
                message=f'مدل {model_size} آماده است',
            )
        else:
            _set_progress(
                phase='error',
                message='دانلود ناقص بود؛ دوباره تلاش کنید',
            )
    except DownloadPaused:
        paused = True
        _mark_paused(model_size, expected)
    except Exception as exc:
        if _download_stop.is_set():
            paused = True
            _mark_paused(model_size, expected)
        else:
            _set_progress(phase='error', message=f'خطا در دانلود: {exc}')
    finally:
        fw_utils.disabled_tqdm = original_tqdm
        if paused:
            _maybe_auto_resume(model_size)


def start_model_download(model_size: str = DEFAULT_MODEL_SIZE) -> Dict[str, Any]:
    """Start (or resume) model download in a background thread."""
    global _download_thread, _resume_after_pause, _resume_model_size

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

    with _download_lock:
        # Active download already running
        if _thread_alive() and not _download_stop.is_set():
            return get_model_status(model_size)

        # Pause still finishing — queue resume so worker restarts when done
        if _thread_alive() and _download_stop.is_set():
            _resume_after_pause = True
            _resume_model_size = model_size
            expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
            cached = _cache_downloaded_bytes(model_size)
            _set_progress(
                phase='pausing',
                downloaded=cached,
                total=expected or cached,
                message='در حال آماده‌سازی ادامه دانلود…',
            )
            return get_model_status(model_size)

        _resume_after_pause = False
        _download_stop.clear()
        expected = int(MODEL_EXPECTED_BYTES.get(model_size) or 0)
        cached = _cache_downloaded_bytes(model_size)
        _set_progress(
            phase='downloading',
            downloaded=cached,
            total=expected or cached,
            message=f'شروع دانلود مدل Whisper ({model_size})…',
        )

        def target():
            _run_download(model_size)

        _download_thread = threading.Thread(
            target=target,
            name=f'whisper-dl-{model_size}',
            daemon=True,
        )
        _download_thread.start()

    return get_model_status(model_size)


def pause_model_download() -> Dict[str, Any]:
    """Request pause; in-flight HF download aborts and can be resumed later."""
    global _resume_after_pause

    with _download_lock:
        _resume_after_pause = False

    if not _thread_alive():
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
    cached = _cache_downloaded_bytes(DEFAULT_MODEL_SIZE)
    expected = int(MODEL_EXPECTED_BYTES.get(DEFAULT_MODEL_SIZE) or 0)
    _set_progress(
        phase='pausing',
        downloaded=cached,
        total=expected or cached,
        message='در حال توقف دانلود…',
    )
    return get_model_status(DEFAULT_MODEL_SIZE)


def resume_model_download(model_size: str = DEFAULT_MODEL_SIZE) -> Dict[str, Any]:
    """Resume after pause (queues restart if pause is still finishing)."""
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
