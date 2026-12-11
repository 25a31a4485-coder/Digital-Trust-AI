"""Module 9: Deepfake Image and Video Detection — OpenCV face detection, forensics, frame sampling, and classifier."""

import logging
from pathlib import Path
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import cv2
import joblib
import numpy as np

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.risk_engine.engine import assess_unified_risk
from ml.inference.loader import resolve_model_path

logger = logging.getLogger("digital_trust.media")

_MEDIA_LOCK = threading.Lock()
_MEDIA_MODEL_CACHE: Optional[Dict[str, Any]] = None
_MEDIA_MODEL_CHECKED = False
_VIDEO_MODEL_CACHE: Optional[Dict[str, Any]] = None
_VIDEO_MODEL_CHECKED = False
_FACE_CASCADE: Optional[Any] = None
_FACE_CASCADE_CHECKED = False


def _get_face_cascade() -> Optional[Any]:
    global _FACE_CASCADE, _FACE_CASCADE_CHECKED
    if _FACE_CASCADE_CHECKED:
        return _FACE_CASCADE
    with _MEDIA_LOCK:
        if _FACE_CASCADE_CHECKED:
            return _FACE_CASCADE
        cascade_cls = getattr(cv2, "CascadeClassifier", None)
        haarcascades_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
        if cascade_cls is not None and haarcascades_dir:
            cascade_path = haarcascades_dir + "haarcascade_frontalface_default.xml"
            clf = cascade_cls(cascade_path)
            if not clf.empty():
                _FACE_CASCADE = clf
        _FACE_CASCADE_CHECKED = True
    return _FACE_CASCADE


def load_media_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _MEDIA_MODEL_CACHE, _MEDIA_MODEL_CHECKED
    if not force_reload and _MEDIA_MODEL_CHECKED:
        return _MEDIA_MODEL_CACHE
    with _MEDIA_LOCK:
        if not force_reload and _MEDIA_MODEL_CHECKED:
            return _MEDIA_MODEL_CACHE
        path = resolve_model_path("deepfake_media_model.joblib")
        _MEDIA_MODEL_CACHE = joblib.load(path) if path else None
        _MEDIA_MODEL_CHECKED = True
    return _MEDIA_MODEL_CACHE


def load_video_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _VIDEO_MODEL_CACHE, _VIDEO_MODEL_CHECKED
    if not force_reload and _VIDEO_MODEL_CHECKED:
        return _VIDEO_MODEL_CACHE
    with _MEDIA_LOCK:
        if not force_reload and _VIDEO_MODEL_CHECKED:
            return _VIDEO_MODEL_CACHE
        path = resolve_model_path("deepfake_video_model.joblib")
        _VIDEO_MODEL_CACHE = joblib.load(path) if path else None
        _VIDEO_MODEL_CHECKED = True
    return _VIDEO_MODEL_CACHE


def _resize_max_dim(img: np.ndarray, max_dim: int) -> np.ndarray:
    h, w = img.shape[:2]
    largest = max(h, w)
    if largest <= max_dim:
        return img
    scale = max_dim / float(largest)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _extract_frame_forensics(frame_bgr: np.ndarray) -> Dict[str, Any]:
    # Bound working frame resolution to <=1024px so high-megapixel photos/4K frames don't stall CPU/RAM
    work_bgr = _resize_max_dim(frame_bgr, 1024)
    gray = cv2.cvtColor(work_bgr, cv2.COLOR_BGR2GRAY)

    # Run Haar cascade on <=640px grayscale image and scale coordinates back
    wh, ww = gray.shape[:2]
    haar_scale = min(1.0, 640.0 / float(max(wh, ww)))
    haar_gray = (
        gray
        if haar_scale >= 0.99
        else cv2.resize(gray, (max(1, int(ww * haar_scale)), max(1, int(wh * haar_scale))), interpolation=cv2.INTER_AREA)
    )
    cascade = _get_face_cascade()
    faces = (
        cascade.detectMultiScale(haar_gray, scaleFactor=1.2, minNeighbors=5, minSize=(28, 28))
        if cascade is not None
        else ()
    )
    face_count = int(len(faces)) if faces is not None else 0

    # High-frequency / sharpness variance using float32 (2x less memory than CV_64F)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_32F).var())

    # Single 256x256 resize shared between 2D FFT and color channel correlations
    small_bgr = cv2.resize(work_bgr, (256, 256), interpolation=cv2.INTER_AREA)
    small_gray = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    f_shift = np.fft.fftshift(np.fft.fft2(small_gray))
    mag = np.log1p(np.abs(f_shift))
    h, w = mag.shape
    center_mask = np.zeros_like(mag, dtype=bool)
    center_mask[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4] = True
    high_freq_ratio = float(np.mean(mag[~center_mask]) / max(1e-6, np.mean(mag[center_mask])))

    b, g, r = cv2.split(small_bgr.astype(np.float32))
    corr_bg = float(np.corrcoef(b.ravel(), g.ravel())[0, 1]) if np.std(b) > 0 and np.std(g) > 0 else 0.0
    corr_gr = float(np.corrcoef(g.ravel(), r.ravel())[0, 1]) if np.std(g) > 0 and np.std(r) > 0 else 0.0

    face_boundary_ratio = 1.0
    if face_count > 0:
        fx, fy, fw, fh = faces[0]
        inv = 1.0 / haar_scale
        x0, y0 = max(0, int(fx * inv)), max(0, int(fy * inv))
        x1, y1 = min(ww, int((fx + fw) * inv)), min(wh, int((fy + fh) * inv))
        roi = gray[y0:y1, x0:x1]
        if roi.size > 0:
            face_lap = float(cv2.Laplacian(roi, cv2.CV_32F).var())
            face_boundary_ratio = float(face_lap / max(1.0, lap_var))

    return {
        "faces_detected": face_count,
        "laplacian_variance": round(lap_var, 4),
        "fft_high_freq_ratio": round(high_freq_ratio, 4),
        "channel_corr_bg": round(corr_bg, 4),
        "channel_corr_gr": round(corr_gr, 4),
        "face_sharpness_ratio": round(face_boundary_ratio, 4),
    }


def analyze_image_file(
    image_path: Path,
    output_language: str = "en",
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if progress_cb:
        progress_cb("Decoding image", 20)
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Unable to decode image file. It may be corrupted or in an unsupported format.")
    t_decode = time.perf_counter()

    height, width = img.shape[:2]
    if progress_cb:
        progress_cb("Extracting spatial and frequency forensics", 55)
    metrics = _extract_frame_forensics(img)
    t_forensics = time.perf_counter()

    if progress_cb:
        progress_cb("Running manipulation classifier", 85)
    model_bundle = load_media_model()

    manipulation_prob: Optional[float] = None
    model_version = "media-untrained-0.0"

    if model_bundle is not None:
        vec = np.array([[
            metrics["laplacian_variance"],
            metrics["fft_high_freq_ratio"],
            metrics["channel_corr_bg"],
            metrics["channel_corr_gr"],
            metrics["face_sharpness_ratio"],
            float(metrics["faces_detected"]),
        ]])
        clf = model_bundle["model"]
        model_version = model_bundle.get("version", "media-forensic-1.0")
        manipulation_prob = float(clf.predict_proba(vec)[0][1])
        if manipulation_prob >= 0.62:
            label = "Potentially manipulated"
        elif manipulation_prob <= 0.38:
            label = "No manipulation detected by this model"
        else:
            label = "Inconclusive"
    else:
        label = "Inconclusive"

    explanation = explain_signal_metrics(
        method="ForensicSignals",
        metrics=[
            {"name": "faces_detected", "impact": min(1.0, metrics["faces_detected"] * 0.3), "direction": "neutral", "description": f"Faces detected via OpenCV Haar cascade: {metrics['faces_detected']}."},
            {"name": "fft_high_freq_ratio", "impact": min(1.0, metrics["fft_high_freq_ratio"]), "direction": "neutral", "description": f"Frequency-domain high/low ratio: {metrics['fft_high_freq_ratio']}."},
            {"name": "laplacian_variance", "impact": min(1.0, metrics["laplacian_variance"] / 1000.0), "direction": "neutral", "description": f"Spatial edge/noise Laplacian variance: {metrics['laplacian_variance']}."},
            {"name": "face_sharpness_ratio", "impact": min(1.0, metrics["face_sharpness_ratio"]), "direction": "neutral", "description": f"Face vs background sharpness ratio: {metrics['face_sharpness_ratio']}."},
        ],
        summary=f"Extracted spatial, frequency, and face-region forensic metrics on {width}x{height} image. Verdict: {label}.",
        limitations=(
            "Ordinary photo compression, filters, or resizing can affect forensic metrics and must not be confused with deepfake manipulation. "
            + ("Model not trained or unavailable. Please complete model training (FaceForensics++/DFDC); verdict set to Inconclusive." if model_bundle is None else f"Scored by {model_version}.")
        ),
    )

    risk = assess_unified_risk(
        module_type="deepfake_image",
        prediction_label=label,
        calibrated_probability=manipulation_prob,
        output_language=output_language,
        key_signals=[f"Image {width}x{height}, faces={metrics['faces_detected']}", f"FFT ratio={metrics['fft_high_freq_ratio']}"],
        recommendation_keys=["rec_media_caution", "rec_verify_official"],
        module_signals={"media_type": "image", "model_trained": model_bundle is not None, **metrics},
        model_trained=model_bundle is not None,
    )

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    timings = {
        "decode_ms": round((t_decode - t0) * 1000.0, 2),
        "forensics_ms": round((t_forensics - t_decode) * 1000.0, 2),
        "total_ms": total_ms,
    }
    logger.info("Image analysis %sx%s completed in %.1fms (decode=%.1fms, forensics=%.1fms)", width, height, total_ms, timings["decode_ms"], timings["forensics_ms"])

    return {
        "media_type": "image",
        "width": int(width),
        "height": int(height),
        "frame_count_analyzed": 1,
        "faces_detected": metrics["faces_detected"],
        "classification_label": label,
        "manipulation_probability": round(manipulation_prob, 4) if manipulation_prob is not None else None,
        "temporal_consistency_score": None,
        "forensic_metrics": metrics,
        "model_version": model_version,
        "model_trained": model_bundle is not None,
        "processing_time_ms": total_ms,
        "stage_timings_ms": timings,
        "risk_assessment": risk,
        "explanations": [explanation],
    }


def analyze_video_file(
    video_path: Path,
    output_language: str = "en",
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    settings = get_settings()
    if progress_cb:
        progress_cb("Opening video stream", 15)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("Unable to open video file. It may be corrupted or in an unsupported codec.")
    t_open = time.perf_counter()

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    max_samples = min(settings.VIDEO_MAX_SAMPLE_FRAMES, max(1, total_frames or settings.VIDEO_MAX_SAMPLE_FRAMES))

    frame_metrics: List[Dict[str, Any]] = []
    prev_hist: Optional[np.ndarray] = None
    hist_diffs: List[float] = []
    start_time = time.monotonic()

    def _process_sampled_frame(frame_bgr: np.ndarray) -> None:
        nonlocal prev_hist
        m = _extract_frame_forensics(frame_bgr)
        frame_metrics.append(m)
        hsv = cv2.cvtColor(cv2.resize(frame_bgr, (128, 128), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        if prev_hist is not None:
            diff = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
            hist_diffs.append(diff)
        prev_hist = hist

    try:
        if 0 < total_frames <= 3000:
            # Single sequential pass: cap.grab() skips frames without BGR decoding overhead
            targets = sorted({int(x) for x in np.linspace(0, total_frames - 1, max_samples)})
            t_idx = 0
            cur = 0
            while t_idx < len(targets):
                if time.monotonic() - start_time > settings.VIDEO_PROCESSING_TIMEOUT_SEC:
                    break
                if not cap.grab():
                    break
                if cur == targets[t_idx]:
                    ok, frame = cap.retrieve()
                    if ok and frame is not None:
                        _process_sampled_frame(frame)
                        if progress_cb:
                            pct = 20 + int((len(frame_metrics) / max(1, len(targets))) * 60)
                            progress_cb(f"Analyzing frame {len(frame_metrics)}/{len(targets)}", pct)
                    t_idx += 1
                cur += 1
        elif total_frames > 3000:
            # Bounded random access only for very long videos, with strict timeout check
            targets = [int(x) for x in np.linspace(0, total_frames - 1, max_samples)]
            for i, frame_idx in enumerate(targets):
                if time.monotonic() - start_time > settings.VIDEO_PROCESSING_TIMEOUT_SEC:
                    break
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                _process_sampled_frame(frame)
                if progress_cb:
                    pct = 20 + int(((i + 1) / max(1, len(targets))) * 60)
                    progress_cb(f"Analyzing frame {len(frame_metrics)}/{len(targets)}", pct)
        else:
            # Unknown frame count (stream/WebM): grab sequentially and retrieve every 10th frame
            cur = 0
            while len(frame_metrics) < max_samples:
                if time.monotonic() - start_time > settings.VIDEO_PROCESSING_TIMEOUT_SEC:
                    break
                if not cap.grab():
                    break
                if cur % 10 == 0:
                    ok, frame = cap.retrieve()
                    if ok and frame is not None:
                        _process_sampled_frame(frame)
                        if progress_cb:
                            pct = 20 + int((len(frame_metrics) / max(1, max_samples)) * 60)
                            progress_cb(f"Analyzing frame {len(frame_metrics)}/{max_samples}", pct)
                cur += 1
    finally:
        cap.release()
    t_sample = time.perf_counter()

    if not frame_metrics:
        raise ValueError("Video contains no readable frames.")

    if progress_cb:
        progress_cb("Aggregating temporal signals and running classifier", 88)

    avg_faces = int(round(float(np.mean([m["faces_detected"] for m in frame_metrics]))))
    avg_fft = float(np.mean([m["fft_high_freq_ratio"] for m in frame_metrics]))
    avg_lap = float(np.mean([m["laplacian_variance"] for m in frame_metrics]))
    avg_face_ratio = float(np.mean([m["face_sharpness_ratio"] for m in frame_metrics]))
    temporal_consistency = round(max(0.0, 1.0 - float(np.std(hist_diffs) * 2.5 if hist_diffs else 0.0)), 4)

    video_bundle = load_video_model()
    media_bundle = load_media_model() if video_bundle is None else None
    model_bundle = video_bundle or media_bundle
    manipulation_prob: Optional[float] = None
    model_version = "media-untrained-0.0"

    if video_bundle is not None:
        vec = np.array([[avg_lap, avg_fft, float(avg_faces), temporal_consistency]])
        clf = video_bundle["model"]
        model_version = video_bundle.get("version", "media-video-rf-1.0")
        manipulation_prob = float(clf.predict_proba(vec)[0][1])
    elif media_bundle is not None:
        avg_bg = float(np.mean([m["channel_corr_bg"] for m in frame_metrics]))
        avg_gr = float(np.mean([m["channel_corr_gr"] for m in frame_metrics]))
        vec = np.array([[avg_lap, avg_fft, avg_bg, avg_gr, avg_face_ratio, float(avg_faces)]])
        clf = media_bundle["model"]
        model_version = media_bundle.get("version", "media-forensic-1.0")
        manipulation_prob = float(clf.predict_proba(vec)[0][1])

    if manipulation_prob is not None:
        if manipulation_prob >= 0.62:
            label = "Potentially manipulated"
        elif manipulation_prob <= 0.38:
            label = "No manipulation detected by this model"
        else:
            label = "Inconclusive"
    else:
        label = "Inconclusive"

    summary_metrics = {
        "frames_sampled": len(frame_metrics),
        "total_frames_reported": total_frames,
        "avg_faces_detected": avg_faces,
        "avg_fft_high_freq_ratio": round(avg_fft, 4),
        "avg_laplacian_variance": round(avg_lap, 4),
        "temporal_consistency_score": temporal_consistency,
    }

    explanation = explain_signal_metrics(
        method="ForensicSignals",
        metrics=[
            {"name": "frames_sampled", "impact": min(1.0, len(frame_metrics) / 24.0), "direction": "neutral", "description": f"Sampled {len(frame_metrics)} frames within resource & timeout limits."},
            {"name": "temporal_consistency_score", "impact": temporal_consistency, "direction": "decreases_risk" if temporal_consistency > 0.75 else "increases_risk", "description": f"Frame-to-frame histogram stability = {temporal_consistency}."},
            {"name": "avg_fft_high_freq_ratio", "impact": min(1.0, avg_fft), "direction": "neutral", "description": f"Mean FFT high-frequency ratio across sampled frames = {avg_fft:.4f}."},
        ],
        summary=f"Analyzed {len(frame_metrics)} sampled video frames ({width}x{height}). Verdict: {label}.",
        limitations=(
            "Normal video editing, cuts, and re-encoding alter temporal/frequency metrics and must not be mistaken for deepfake manipulation. "
            + ("Model not trained or unavailable. Please complete model training (FaceForensics++/DFDC); verdict set to Inconclusive." if model_bundle is None else f"Scored by {model_version}.")
        ),
    )

    risk = assess_unified_risk(
        module_type="deepfake_video",
        prediction_label=label,
        calibrated_probability=manipulation_prob,
        output_language=output_language,
        key_signals=[
            f"Sampled {len(frame_metrics)} frames ({width}x{height})",
            f"Temporal consistency={temporal_consistency}",
        ],
        recommendation_keys=["rec_media_caution", "rec_verify_official"],
        module_signals={"media_type": "video", "model_trained": model_bundle is not None, **summary_metrics},
        model_trained=model_bundle is not None,
    )

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    timings = {
        "open_ms": round((t_open - t0) * 1000.0, 2),
        "sampling_ms": round((t_sample - t_open) * 1000.0, 2),
        "total_ms": total_ms,
    }
    logger.info("Video analysis %sx%s (%d frames) completed in %.1fms (open=%.1fms, sampling=%.1fms)", width, height, len(frame_metrics), total_ms, timings["open_ms"], timings["sampling_ms"])

    return {
        "media_type": "video",
        "width": width,
        "height": height,
        "frame_count_analyzed": len(frame_metrics),
        "faces_detected": avg_faces,
        "classification_label": label,
        "manipulation_probability": round(manipulation_prob, 4) if manipulation_prob is not None else None,
        "temporal_consistency_score": temporal_consistency,
        "forensic_metrics": summary_metrics,
        "model_version": model_version,
        "model_trained": model_bundle is not None,
        "processing_time_ms": total_ms,
        "stage_timings_ms": timings,
        "risk_assessment": risk,
        "explanations": [explanation],
    }
