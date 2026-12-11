"""Model import, training pipeline (with small valid isolated datasets), reload, and evaluation tests."""

import json
from pathlib import Path
import sys
import wave

import cv2
import joblib
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_all_training_imports_and_pipelines():
    import backend.pipeline as bp
    import ml.training.pipeline as mp
    import training.train.train_audio as t_audio
    import training.train.train_fake_news as t_news
    import training.train.train_media as t_media
    import training.train.train_studentshield as t_student
    import training.train.train_url_model as t_url

    assert callable(bp.run_training_pipeline)
    assert callable(mp.run_training_pipeline)
    assert callable(t_audio.train_audio_model)
    assert callable(t_news.train_and_evaluate)
    assert callable(t_media.train_media_model)
    assert callable(t_media.train_video_model)
    assert callable(t_student.train_and_evaluate)
    assert callable(t_url.train_and_evaluate)


def test_evaluation_report_and_artifacts():
    report_path = PROJECT_ROOT / "training" / "evaluation_report.json"
    assert report_path.exists(), "Run python -m backend.pipeline before running model tests."
    data = json.loads(report_path.read_text(encoding="utf-8"))
    assert data["available"] is True
    for key in ["fake_news", "scam_links", "studentshield"]:
        mod = data["models"][key]
        assert mod["metrics"]["accuracy"] >= 0.5
        artifact = PROJECT_ROOT / mod["artifact_path"]
        assert artifact.exists(), f"Missing artifact: {artifact}"


def test_isolated_audio_image_video_training_save_and_reload(tmp_path):
    from training.train.train_audio import train_audio_model
    from training.train.train_media import train_media_model, train_video_model

    # 1. Small valid audio dataset in tmp_path (10 bonafide + 10 spoof)
    audio_ds = tmp_path / "audio_ds"
    for cls, freq in [("bonafide", 220.0), ("spoof", 880.0)]:
        d = audio_ds / cls
        d.mkdir(parents=True)
        for i in range(10):
            p = d / f"clip_{i}.wav"
            with wave.open(str(p), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                t = np.linspace(0, 0.4, 6400, dtype=np.float32)
                sig = (np.sin(2 * np.pi * (freq + i * 5.0) * t) * 10000).astype(np.int16)
                wf.writeframes(sig.tobytes())

    out_dir = tmp_path / "artifacts"
    audio_rep = train_audio_model(audio_ds, output_dir=out_dir)
    assert audio_rep["status"] == "trained_and_evaluated"
    assert "accuracy" in audio_rep["metrics"] and "eer" in audio_rep["metrics"]
    reloaded_audio = joblib.load(out_dir / "deepfake_audio_model.joblib")
    assert "model" in reloaded_audio

    # 2. Small valid image dataset in tmp_path (10 real + 10 manipulated)
    img_ds = tmp_path / "img_ds"
    for cls, val in [("real", 60), ("manipulated", 200)]:
        d = img_ds / cls
        d.mkdir(parents=True)
        for i in range(10):
            arr = np.full((96, 96, 3), val, dtype=np.uint8)
            cv2.circle(arr, (48, 48), 10 + i, (255 - val, val, 128), -1)
            cv2.imwrite(str(d / f"img_{i}.png"), arr)

    img_rep = train_media_model(img_ds, output_dir=out_dir)
    assert img_rep["status"] == "trained_and_evaluated"
    assert "precision" in img_rep["metrics"] and "recall" in img_rep["metrics"]
    reloaded_img = joblib.load(out_dir / "deepfake_media_model.joblib")
    assert "model" in reloaded_img

    # 3. Small valid video dataset in tmp_path (10 real + 10 manipulated)
    vid_ds = tmp_path / "vid_ds"
    for cls, val in [("real", 50), ("manipulated", 210)]:
        d = vid_ds / cls
        d.mkdir(parents=True)
        for i in range(10):
            p = d / f"vid_{i}.mp4"
            vw = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 10, (96, 96))
            for f in range(6):
                frame = np.full((96, 96, 3), val, dtype=np.uint8)
                cv2.rectangle(frame, (10 + f, 10), (40 + i, 50), (120, 255 - val, val), -1)
                vw.write(frame)
            vw.release()

    vid_rep = train_video_model(vid_ds, output_dir=out_dir)
    assert vid_rep["status"] == "trained_and_evaluated"
    assert "f1_score" in vid_rep["metrics"]
    reloaded_vid = joblib.load(out_dir / "deepfake_video_model.joblib")
    assert "model" in reloaded_vid
