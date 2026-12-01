"""Local media extraction. Optional dependencies are loaded only on demand."""
from functools import lru_cache
from itertools import islice
from pathlib import Path


@lru_cache(maxsize=1)
def whisper(model):
    """A local directory or a Faster-Whisper model ID already in the local cache."""
    from faster_whisper import WhisperModel
    return WhisperModel(model, device='cpu', compute_type='int8', local_files_only=True)


def process(path: Path, mime: str):
    if mime == 'application/pdf':
        from pypdf import PdfReader
        reader = PdfReader(path)
        results = []
        # Text-first, then OCR embedded scan images on pages without text.
        # Bound expensive OCR operations across the entire document.
        remaining = 12
        for i, page in enumerate(reader.pages[:100]):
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
        import os
        model = whisper(os.environ['HEARTSTRINGS_WHISPER_MODEL'])
        # Faster-Whisper decodes the audio track of video containers through FFmpeg (PyAV).
        segments, _ = model.transcribe(str(path), vad_filter=True, beam_size=5, language='en' if os.getenv(
            'HEARTSTRINGS_WHISPER_LANGUAGE', 'en') == 'en' else None)
        return [{'locator': f'{seg.start:.2f}–{seg.end:.2f}s', 'text': seg.text.strip()[:20000]} for seg in islice(segments, 1000) if seg.text.strip()]
    raise ValueError('Unsupported media')
