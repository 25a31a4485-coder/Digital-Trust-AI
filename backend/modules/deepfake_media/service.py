"""Module 9: Deepfake Image and Video Detection — OpenCV face detection, forensics, frame sampling, and classifier."""

import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Optional

import cv2
import joblib
import numpy as np

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.risk_engine.engine import assess_unified_risk

logger = logging.getLogger("digital_trust.media")

_MEDIA_MODEL_CACHE: Optional[Dict[str, Any]] = None
_FACE_CASCADE: Optional[Any] = None


def _get_face_cascade() -> Optional[Any]:
    global _FACE_CASCADE
    if _FACE_CASCADE is None:
        cascade_cls = getattr(cv2, "CascadeClassifier", None)
        haarcascades_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
        if cascade_cls is not None and haarcascades_dir:
            cascade_path = haarcascades_dir + "haarcascade_frontalface_default.xml"
            clf = cascade_cls(cascade_path)
            if not clf.empty():
                _FACE_CASCADE = clf
    return _FACE_CASCADE


def load_media_model() -> Optional[Dict[str, Any]]:
    global _MEDIA_MODEL_CACHE
    if _MEDIA_MODEL_CACHE is not None:
        return _MEDIA_MODEL_CACHE
    path = get_settings().models_path / "deepfake_media_model.joblib"
    if path.exists():
        _MEDIA_MODEL_CACHE = joblib.load(path)
        return _MEDIA_MODEL_CACHE
    return None


def _extract_frame_forensics(frame_bgr: np.ndarray) -> Dict[str, Any]:
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    cascade = _get_face_cascade()
    faces = (
        cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(40, 40))
        if cascade is not None
        else ()
    )
    face_count = int(len(faces)) if faces is not None else 0

    # High-frequency / sharpness variance (Laplacian)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # 2D FFT high-frequency energy ratio (GAN/diffusion upsampling artifacts indicator)
    resized = cv2.resize(gray, (256, 256)).astype(np.float32)
    f_shift = np.fft.fftshift(np.fft.fft2(resized))
    mag = np.log1p(np.abs(f_shift))
    h, w = mag.shape
    center_mask = np.zeros_like(mag, dtype=bool)
    center_mask[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4] = True
    high_freq_ratio = float(np.mean(mag[~center_mask]) / max(1e-6, np.mean(mag[center_mask])))

    # Color channel correlation (B-G, G-R)
    b, g, r = cv2.split(cv2.resize(frame_bgr, (256, 256)).astype(np.float32))
    corr_bg = float(np.corrcoef(b.flatten(), g.flatten())[0, 1]) if np.std(b) > 0 and np.std(g) > 0 else 0.0
    corr_gr = float(np.corrcoef(g.flatten(), r.flatten())[0, 1]) if np.std(g) > 0 and np.std(r) > 0 else 0.0

    # Face boundary vs interior sharpness ratio if face found
    face_boundary_ratio = 1.0
    if face_count > 0:
        x, y, fw, fh = faces[0]
        roi = gray[max(0, y) : y + fh, max(0, x) : x + fw]
        if roi.size > 0:
            face_lap = float(cv2.Laplacian(roi, cv2.CV_64F).var())
            face_boundary_ratio = float(face_lap / max(1.0, lap_var))

    return {
        "faces_detected": face_count,
        "laplacian_variance": round(lap_var, 4),
        "fft_high_freq_ratio": round(high_freq_ratio, 4),
        "channel_corr_bg": round(corr_bg, 4),
        "channel_corr_gr": round(corr_gr, 4),
        "face_sharpness_ratio": round(face_boundary_ratio, 4),
    }


def analyze_image_file(image_path: Path, output_language: str = "en") -> Dict[str, Any]:
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Unable to decode image file. It may be corrupted or in an unsupported format.")

    height, width = img.shape[:2]
    metrics = _extract_frame_forensics(img)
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
            + ("No FaceForensics++/DFDC trained weights loaded; verdict set to Inconclusive." if model_bundle is None else f"Scored by {model_version}.")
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
        "risk_assessment": risk,
        "explanations": [explanation],
    }


def analyze_video_file(video_path: Path, output_language: str = "en") -> Dict[str, Any]:
    settings = get_settings()
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("Unable to open video file. It may be corrupted or in an unsupported codec.")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    max_samples = min(settings.VIDEO_MAX_SAMPLE_FRAMES, max(1, total_frames or settings.VIDEO_MAX_SAMPLE_FRAMES))

    frame_metrics: List[Dict[str, Any]] = []
    prev_hist: Optional[np.ndarray] = None
    hist_diffs: List[float] = []
    start_time = time.monotonic()

    try:
        step = max(1, total_frames // max_samples) if total_frames > 0 else 10
        idx = 0
        while len(frame_metrics) < max_samples:
            if time.monotonic() - start_time > settings.VIDEO_PROCESSING_TIMEOUT_SEC:
                break
            if total_frames > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            m = _extract_frame_forensics(frame)
            frame_metrics.append(m)

            hsv = cv2.cvtColor(cv2.resize(frame, (128, 128)), cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                diff = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
                hist_diffs.append(diff)
            prev_hist = hist
            idx += step
    finally:
        cap.release()

    if not frame_metrics:
        raise ValueError("Video contains no readable frames.")

    avg_faces = int(round(float(np.mean([m["faces_detected"] for m in frame_metrics]))))
    avg_fft = float(np.mean([m["fft_high_freq_ratio"] for m in frame_metrics]))
    avg_lap = float(np.mean([m["laplacian_variance"] for m in frame_metrics]))
    avg_face_ratio = float(np.mean([m["face_sharpness_ratio"] for m in frame_metrics]))
    temporal_consistency = round(max(0.0, 1.0 - float(np.std(hist_diffs) * 2.5 if hist_diffs else 0.0)), 4)

    model_bundle = load_media_model()
    manipulation_prob: Optional[float] = None
    model_version = "media-untrained-0.0"

    if model_bundle is not None:
        avg_bg = float(np.mean([m["channel_corr_bg"] for m in frame_metrics]))
        avg_gr = float(np.mean([m["channel_corr_gr"] for m in frame_metrics]))
        vec = np.array([[avg_lap, avg_fft, avg_bg, avg_gr, avg_face_ratio, float(avg_faces)]])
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
            + ("No FaceForensics++/DFDC trained weights loaded; verdict set to Inconclusive." if model_bundle is None else f"Scored by {model_version}.")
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
        "risk_assessment": risk,
        "explanations": [explanation],
    }
