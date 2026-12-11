"""Module 2: Deepfake Audio Detection — Librosa acoustic features, waveform, MFCCs, and classifier."""

import logging
from pathlib import Path
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import joblib
import librosa
import numpy as np
import soundfile as sf

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.risk_engine.engine import assess_unified_risk
from ml.inference.loader import resolve_model_path

logger = logging.getLogger("digital_trust.audio")

_AUDIO_LOCK = threading.Lock()
_AUDIO_MODEL_CACHE: Optional[Dict[str, Any]] = None
_AUDIO_MODEL_CHECKED = False


def load_audio_model(force_reload: bool = False) -> Optional[Dict[str, Any]]:
    global _AUDIO_MODEL_CACHE, _AUDIO_MODEL_CHECKED
    if not force_reload and _AUDIO_MODEL_CHECKED:
        return _AUDIO_MODEL_CACHE
    with _AUDIO_LOCK:
        if not force_reload and _AUDIO_MODEL_CHECKED:
            return _AUDIO_MODEL_CACHE
        path = resolve_model_path("deepfake_audio_model.joblib")
        _AUDIO_MODEL_CACHE = joblib.load(path) if path else None
        _AUDIO_MODEL_CHECKED = True
    return _AUDIO_MODEL_CACHE


def _fast_load_audio_16k(audio_path: Path, max_duration_sec: float = 60.0) -> tuple[np.ndarray, int]:
    """Read bounded audio duration quickly via SoundFile for lossless/OGG, falling back to librosa."""
    ext = audio_path.suffix.lower()
    if ext in {".wav", ".flac", ".ogg"}:
        try:
            with sf.SoundFile(str(audio_path)) as f:
                orig_sr = int(f.samplerate)
                max_frames = int(min(len(f), orig_sr * max_duration_sec))
                data = f.read(frames=max_frames, dtype="float32", always_2d=True)
            y = np.mean(data, axis=1, dtype=np.float32)
            if orig_sr != 16000 and len(y) > 0:
                y = librosa.resample(y, orig_sr=orig_sr, target_sr=16000).astype(np.float32)
            return y, 16000
        except Exception:
            pass
    y, sr = librosa.load(str(audio_path), sr=16000, mono=True, duration=max_duration_sec, dtype=np.float32)
    return np.asarray(y, dtype=np.float32), int(sr)


def extract_acoustic_features(audio_path: Path) -> Dict[str, Any]:
    """Load audio, normalize to 16kHz mono, compute one shared STFT, MFCCs, spectral features, and waveform."""
    t0 = time.perf_counter()
    try:
        y, sr = _fast_load_audio_16k(audio_path, max_duration_sec=60.0)
    except Exception as exc:
        raise ValueError(f"Unable to decode audio file (corrupted or unsupported codec): {exc}") from exc

    if y is None or len(y) < 800:
        raise ValueError("Audio clip is empty or too short (< 0.05s) for acoustic analysis.")
    t_decode = time.perf_counter()

    duration = float(len(y) / sr)
    peak = float(np.max(np.abs(y)))
    if peak > 0:
        y = y / peak

    # Silence ratio using non-silent intervals
    intervals = librosa.effects.split(y, top_db=28)
    non_silent_samples = sum(int(end - start) for start, end in intervals)
    silence_ratio = max(0.0, min(1.0, 1.0 - (non_silent_samples / max(1, len(y)))))

    # Single shared STFT avoids computing 5 redundant FFT passes
    n_fft = 1024
    hop_length = 512
    stft_mag = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=hop_length)).astype(np.float32)
    stft_power = stft_mag * stft_mag

    mel_spec = librosa.feature.melspectrogram(S=stft_power, sr=sr, n_fft=n_fft, hop_length=hop_length, n_mels=128)
    mfcc = librosa.feature.mfcc(S=librosa.power_to_db(mel_spec), n_mfcc=20)
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    spectral_centroid = librosa.feature.spectral_centroid(S=stft_mag, sr=sr)[0]
    spectral_flatness = librosa.feature.spectral_flatness(S=stft_mag)[0]
    spectral_rolloff = librosa.feature.spectral_rolloff(S=stft_mag, sr=sr)[0]
    zcr = librosa.feature.zero_crossing_rate(y=y, frame_length=n_fft, hop_length=hop_length)[0]

    # Spectrogram summary (8 frequency bands mean energy from the shared STFT)
    bands = np.array_split(np.mean(stft_mag, axis=1), 8)
    spec_band_energy = [round(float(np.mean(b)), 5) for b in bands]

    # Waveform downsampled to 120 points for frontend visualization
    step = max(1, len(y) // 120)
    waveform_preview = [round(float(val), 4) for val in y[::step][:120]]

    feature_vector = np.concatenate([
        mfcc_mean,
        mfcc_std,
        np.array([
            float(np.mean(spectral_centroid)),
            float(np.std(spectral_centroid)),
            float(np.mean(spectral_flatness)),
            float(np.mean(spectral_rolloff)),
            float(np.mean(zcr)),
            float(np.std(zcr)),
            float(silence_ratio),
        ]),
    ]).reshape(1, -1)
    t_features = time.perf_counter()

    return {
        "duration_seconds": round(duration, 3),
        "sample_rate": int(sr),
        "silence_ratio": round(float(silence_ratio), 4),
        "spectral_centroid_mean": round(float(np.mean(spectral_centroid)), 4),
        "spectral_flatness_mean": round(float(np.mean(spectral_flatness)), 6),
        "zcr_mean": round(float(np.mean(zcr)), 6),
        "mfcc_summary": {
            "mean": [round(float(v), 4) for v in mfcc_mean[:13]],
            "std": [round(float(v), 4) for v in mfcc_std[:13]],
            "spectrogram_bands": spec_band_energy,
        },
        "waveform_preview": waveform_preview,
        "feature_vector": feature_vector,
        "decode_ms": round((t_decode - t0) * 1000.0, 2),
        "features_ms": round((t_features - t_decode) * 1000.0, 2),
    }


def warmup_audio_pipeline() -> None:
    """Warm up Librosa/Numba JIT kernels once at server startup in the background."""
    try:
        y = np.zeros(4096, dtype=np.float32)
        stft_mag = np.abs(librosa.stft(y, n_fft=1024, hop_length=512))
        mel = librosa.feature.melspectrogram(S=stft_mag * stft_mag, sr=16000, n_fft=1024, hop_length=512)
        librosa.feature.mfcc(S=librosa.power_to_db(mel), n_mfcc=20)
        librosa.feature.spectral_centroid(S=stft_mag, sr=16000)
        load_audio_model()
    except Exception:
        pass


def analyze_audio_file(
    audio_path: Path,
    output_language: str = "en",
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> Dict[str, Any]:
    """Run acoustic feature extraction and trained deepfake audio classifier."""
    t0 = time.perf_counter()
    if progress_cb:
        progress_cb("Decoding audio and extracting MFCC/spectral features", 35)
    feats = extract_acoustic_features(audio_path)
    if progress_cb:
        progress_cb("Running deepfake audio classifier", 80)
    t_inf0 = time.perf_counter()
    model_bundle = load_audio_model()

    synthetic_prob: Optional[float] = None
    model_version = "audio-untrained-0.0"

    if model_bundle is not None:
        clf = model_bundle["model"]
        model_version = model_bundle.get("version", "audio-mfcc-mlp-1.0")
        proba = clf.predict_proba(feats["feature_vector"])[0]
        synthetic_prob = float(proba[1])
        if synthetic_prob >= 0.62:
            label = "Potentially synthetic or manipulated"
        elif synthetic_prob <= 0.38:
            label = "Likely bona fide"
        else:
            label = "Inconclusive"
    else:
        label = "Inconclusive"

    acoustic_metrics: List[Dict[str, Any]] = [
        {
            "name": "silence_ratio",
            "impact": feats["silence_ratio"],
            "direction": "increases_risk" if feats["silence_ratio"] < 0.04 or feats["silence_ratio"] > 0.65 else "neutral",
            "description": f"Silence ratio = {feats['silence_ratio']:.3f} (unusually flat or absent pauses can occur in TTS).",
        },
        {
            "name": "spectral_centroid_mean",
            "impact": round(min(1.0, feats["spectral_centroid_mean"] / 4000.0), 4),
            "direction": "neutral",
            "description": f"Mean spectral centroid = {feats['spectral_centroid_mean']:.1f} Hz.",
        },
        {
            "name": "spectral_flatness_mean",
            "impact": round(min(1.0, feats["spectral_flatness_mean"] * 10.0), 4),
            "direction": "neutral",
            "description": f"Mean spectral flatness = {feats['spectral_flatness_mean']:.5f} (vocoder noise-floor indicator).",
        },
        {
            "name": "zcr_mean",
            "impact": round(min(1.0, feats["zcr_mean"] * 5.0), 4),
            "direction": "neutral",
            "description": f"Mean zero-crossing rate = {feats['zcr_mean']:.5f}.",
        },
    ]

    limitations = (
        "Acoustic deepfake detection is probabilistic and sensitive to background noise, compression (MP3/WhatsApp), "
        "and unseen voice synthesizers. "
        + (
            "Model not trained or unavailable. Please complete model training (ASVspoof 2019/2021); classification is reported as Inconclusive."
            if model_bundle is None
            else f"Evaluated with {model_version}; verify sensitive voice requests via a callback to a known official number."
        )
    )

    explanation = explain_signal_metrics(
        method="AcousticFeatures",
        metrics=acoustic_metrics,
        summary=(
            f"Analyzed {feats['duration_seconds']}s of 16kHz normalized audio across 20 MFCCs and spectral bands. "
            f"Verdict: {label}."
        ),
        limitations=limitations,
    )

    risk = assess_unified_risk(
        module_type="deepfake_audio",
        prediction_label=label,
        calibrated_probability=synthetic_prob,
        output_language=output_language,
        key_signals=[
            f"Duration: {feats['duration_seconds']}s at {feats['sample_rate']}Hz",
            f"Silence ratio: {feats['silence_ratio']}",
            f"Spectral centroid: {feats['spectral_centroid_mean']} Hz",
        ],
        recommendation_keys=["rec_audio_caution", "rec_no_otp", "rec_report_cyber"],
        module_signals={
            "classification_label": label,
            "synthetic_probability": synthetic_prob,
            "model_trained": model_bundle is not None,
        },
        model_trained=model_bundle is not None,
    )

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    inference_ms = round((time.perf_counter() - t_inf0) * 1000.0, 2)
    timings = {
        "decode_ms": feats["decode_ms"],
        "features_ms": feats["features_ms"],
        "inference_ms": inference_ms,
        "total_ms": total_ms,
    }
    logger.info("Audio analysis %.2fs completed in %.1fms (decode=%.1fms, features=%.1fms)", feats["duration_seconds"], total_ms, timings["decode_ms"], timings["features_ms"])

    return {
        "duration_seconds": feats["duration_seconds"],
        "sample_rate": feats["sample_rate"],
        "silence_ratio": feats["silence_ratio"],
        "spectral_centroid_mean": feats["spectral_centroid_mean"],
        "spectral_flatness_mean": feats["spectral_flatness_mean"],
        "zcr_mean": feats["zcr_mean"],
        "mfcc_summary": feats["mfcc_summary"],
        "waveform_preview": feats["waveform_preview"],
        "classification_label": label,
        "synthetic_probability": round(synthetic_prob, 4) if synthetic_prob is not None else None,
        "model_version": model_version,
        "model_trained": model_bundle is not None,
        "processing_time_ms": total_ms,
        "stage_timings_ms": timings,
        "risk_assessment": risk,
        "explanations": [explanation],
    }
