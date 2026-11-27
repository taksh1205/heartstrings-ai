"""Bounded, local visual scene indexing. Cuts are candidates, not semantic events."""
from pathlib import Path


def index_scenes(path: Path):
    import cv2
    import math
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not math.isfinite(fps) or not 1 <= fps <= 120:
            raise ValueError('Unsupported video or frame rate')
        step = max(1, round(fps / 2))
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        max_frames = min(int(fps * 120), int(frame_count) if math.isfinite(frame_count) and frame_count > 0 else int(fps * 120))
        scenes = []
        previous = None
        for i in range(0, max_frames, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if not ok:
                break
            thumbnail = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
            hsv = cv2.cvtColor(thumbnail, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [24, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist, alpha=1, norm_type=cv2.NORM_L1)
            # Combine colour-distribution change and spatial appearance change.
            if previous is None:
                score = 1.0
            else:
                histogram_change = cv2.compareHist(previous[0], hist, cv2.HISTCMP_BHATTACHARYYA)
                pixel_change = float(cv2.absdiff(previous[1], thumbnail).mean()) / 255
                score = 0.6 * histogram_change + 0.4 * pixel_change
            if previous is None or score >= 0.45:
                scenes.append({'timestamp_seconds': round(i / fps, 3), 'change_score': round(score, 4)})
            previous = (hist, thumbnail)
        if previous is None:
            raise ValueError('No decodable video frames')
        return {'mode': 'visual scene-change candidates', 'sample_rate_hz': round(fps / step, 3),
                'max_scan_seconds': 120, 'scenes': scenes,
                'notice': 'Visual changes only; timestamps are approximate and no identities, events or speech are inferred.'}
    finally:
        cap.release()
