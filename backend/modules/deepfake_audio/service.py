"""Module 2: Deepfake Audio Detection — Librosa acoustic features, waveform, MFCCs, and classifier."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import librosa
import numpy as np
import soundfile as sf

from backend.config import get_settings
from backend.modules.explainable_ai.service import explain_signal_metrics
from backend.modules.risk_engine.engine import assess_unified_risk

logger = logging.getLogger("digital_trust.audio")

_AUDIO_MODEL_CACHE: Optional[Dict[str, Any]] = None


def load_audio_model() -> Optional[Dict[str, Any]]:
    global _AUDIO_MODEL_CACHE
    if _AUDIO_MODEL_CACHE is not None:
        return _AUDIO_MODEL_CACHE
    path = get_settings().models_path / "deepfake_audio_model.joblib"
    if path.exists():
        _AUDIO_MODEL_CACHE = joblib.load(path)
        return _AUDIO_MODEL_CACHE
    return None


def extract_acoustic_features(audio_path: Path) -> Dict[str, Any]:
    """Load audio, normalize to 16kHz mono, analyze silence, MFCCs, spectral features, and waveform."""
    try:
        y, sr = librosa.load(str(audio_path), sr=16000, mono=True, duration=60.0)
    except Exception as exc:
        raise ValueError(f"Unable to decode audio file (corrupted or unsupported codec): {exc}") from exc

    if y is None or len(y) < 800:
        raise ValueError("Audio clip is empty or too short (< 0.05s) for acoustic analysis.")

    duration = float(len(y) / sr)
    peak = float(np.max(np.abs(y)))
    if peak > 0:
        y = y / peak

    # Silence ratio using non-silent intervals
    intervals = librosa.effects.split(y, top_db=28)
    non_silent_samples = sum(int(end - start) for start, end in intervals)
    silence_ratio = max(0.0, min(1.0, 1.0 - (non_silent_samples / max(1, len(y)))))

    # MFCCs (20 coefficients, mean + std = 40 features)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    spectral_flatness = librosa.feature.spectral_flatness(y=y)[0]
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
    zcr = librosa.feature.zero_crossing_rate(y=y)[0]

    # Spectrogram summary (8 frequency bands mean energy)
    stft_mag = np.abs(librosa.stft(y, n_fft=512, hop_length=256))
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
    }


def analyze_audio_file(audio_path: Path, output_language: str = "en") -> Dict[str, Any]:
    """Run acoustic feature extraction and trained deepfake audio classifier."""
    feats = extract_acoustic_features(audio_path)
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
            "Dataset-trained ASVspoof weights are not currently loaded; classification is reported as Inconclusive."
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
        "risk_assessment": risk,
        "explanations": [explanation],
    }
