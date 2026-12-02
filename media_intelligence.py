"""Local media extraction. Optional dependencies are loaded only on demand."""
from functools import lru_cache
from itertools import islice
from pathlib import Path


def decode_audio(path, rate=16000, max_seconds=3600):
    """16 kHz mono waveform of an audio file or of a video's audio track, decoded by FFmpeg.

    Decoding with the FFmpeg CLI avoids PyAV version drift (PyAV 15+ broke faster-whisper's
    own decoder) and accepts any container FFmpeg can read. Falls back to the file path.
    """
    import shutil
    import subprocess
    if not shutil.which('ffmpeg'):
        return str(path)
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-t', str(max_seconds), '-vn',
                          '-ac', '1', '-ar', str(rate), '-f', 's16le', '-'],
                         check=True, capture_output=True, timeout=600).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


@lru_cache(maxsize=1)
def whisper(model):
    """A local directory or a Faster-Whisper model ID already in the local cache."""
    from faster_whisper import WhisperModel
    return WhisperModel(model, device='cpu', compute_type='int8', local_files_only=True)


def unavailable(mime):
    """Why this media type cannot be processed here, or None. Checked before a job is queued."""
    import importlib.util
    import os
    import shutil
    if mime.startswith(('audio/', 'video/')):
        if not os.getenv('HEARTSTRINGS_WHISPER_MODEL') or not importlib.util.find_spec('faster_whisper'):
            return 'Speech transcription is not configured (HEARTSTRINGS_WHISPER_MODEL).'
    elif mime == 'application/pdf':
        if not importlib.util.find_spec('pypdf'):
            return 'PDF reading is not installed (requirements-test-media.txt).'
    elif mime.startswith('image/'):
        if not importlib.util.find_spec('pytesseract') or not shutil.which('tesseract'):
            return 'Text recognition (Tesseract OCR) is not installed.'
    return None


def _clock(seconds):
    seconds = int(seconds)
    return f'{seconds // 60}:{seconds % 60:02d}'


def transcribe(path, progress=None):
    """Faster-Whisper segments [{'start', 'end', 'text'}] with progress through the recording."""
    import os
    model = whisper(os.environ['HEARTSTRINGS_WHISPER_MODEL'])
    language = os.getenv('HEARTSTRINGS_WHISPER_LANGUAGE', 'en') or None
    segments, info = model.transcribe(decode_audio(path), vad_filter=True, beam_size=5, language=language)
    duration = getattr(info, 'duration', 0) or 0
    out = []
    for seg in islice(segments, 1000):
        if seg.text.strip():
            out.append({'start': round(seg.start, 2), 'end': round(seg.end, 2), 'text': seg.text.strip()[:20000]})
        if progress and duration:
            progress(min(seg.end / duration, 0.99), f'Transcribed {_clock(seg.end)} of {_clock(duration)}')
    return out


def process(path: Path, mime: str, progress=None):
    """Candidate text segments with locators. ``progress(fraction, message)`` is optional."""
    if mime == 'application/pdf':
        from pypdf import PdfReader
        reader = PdfReader(path)
        results = []
        pages = reader.pages[:100]
        # Text-first, then OCR embedded scan images on pages without text.
        # Bound expensive OCR operations across the entire document.
        remaining = 12
        for i, page in enumerate(pages):
            if progress:
                progress(i / max(1, len(pages)), f'Reading page {i + 1} of {len(pages)}')
            text = (page.extract_text() or '').strip()
            if text:
                results.append({'locator': f'page {i+1}', 'text': text[:20000]})
                continue
            if remaining <= 0:
                continue
            for image_index, image in enumerate(islice(page.images, min(remaining, 3)), 1):
                remaining -= 1
                from io import BytesIO
                from PIL import Image
                import pytesseract
                with Image.open(BytesIO(image.data)) as im:
                    if im.width * im.height > 25000000:
                        continue
                    text = pytesseract.image_to_string(im, timeout=30).strip()
                if text:
                    results.append({'locator': f'page {i+1} embedded image OCR {image_index}', 'text': text[:20000]})
        return results
    if mime.startswith('image/'):
        from PIL import Image
        import pytesseract
        with Image.open(path) as im:
            if im.width * im.height > 25000000:
                raise ValueError('Image too large')
            text = pytesseract.image_to_string(im, timeout=30).strip()
        return [{'locator': 'image OCR', 'text': text[:20000]}] if text else []
    if mime.startswith(('audio/', 'video/')):
        return [{'locator': f"{s['start']:.2f}–{s['end']:.2f}s", 'text': s['text']} for s in transcribe(path, progress)]
    raise ValueError('Unsupported media')
