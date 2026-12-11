"""Dataset availability, licensing, storage requirements, and local verification registry."""

from pathlib import Path
import shutil
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def check_available_disk_gb(path: Path = PROJECT_ROOT) -> float:
    usage = shutil.disk_usage(str(path))
    return round(usage.free / (1024 ** 3), 2)


def _count_files(directory: Path, exts: tuple[str, ...]) -> int:
    if not directory.exists():
        return 0
    return sum(1 for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def inspect_all_datasets() -> Dict[str, Any]:
    """Return honest on-disk availability, licensing, and storage requirements for each detection domain."""
    liar_dir = PROJECT_ROOT / "datasets" / "fake_news" / "raw" / "liar"
    urls_csv = PROJECT_ROOT / "datasets" / "phishing_urls" / "processed" / "urls_dataset.csv"
    student_csv = PROJECT_ROOT / "datasets" / "student_scams" / "curated_seed_examples.csv"
    audio_raw = PROJECT_ROOT / "datasets" / "audio" / "raw"
    images_raw = PROJECT_ROOT / "datasets" / "images" / "raw"
    videos_raw = PROJECT_ROOT / "datasets" / "videos" / "raw"

    audio_count = _count_files(audio_raw, (".wav", ".flac", ".mp3"))
    image_count = _count_files(images_raw, (".jpg", ".jpeg", ".png", ".webp"))
    video_count = _count_files(videos_raw, (".mp4", ".avi", ".mov", ".mkv"))

    return {
        "free_disk_gb": check_available_disk_gb(),
        "datasets": {
            "fake_news": {
                "name": "UCSB LIAR + Multilingual Verified Benchmark",
                "available_locally": (liar_dir / "train.tsv").exists() and (liar_dir / "test.tsv").exists(),
                "license": "Public academic benchmark (UCSB LIAR)",
                "estimated_size_mb": 5,
                "reference_candidates": ["LIAR", "ISOT Fake News"],
                "path": "datasets/fake_news/raw/liar",
            },
            "scam_links": {
                "name": "OpenPhish + URLhaus + Tranco Top Domains + Official Portals",
                "available_locally": urls_csv.exists(),
                "license": "OpenPhish / URLhaus public feeds & Tranco public domain list",
                "estimated_size_mb": 2,
                "path": "datasets/phishing_urls/processed/urls_dataset.csv",
            },
            "studentshield": {
                "name": "StudentShield Curated Seed Corpus (6,000-sample collection target documented)",
                "available_locally": student_csv.exists(),
                "license": "Project-curated educational seed corpus",
                "estimated_size_mb": 1,
                "path": "datasets/student_scams/curated_seed_examples.csv",
            },
            "deepfake_audio": {
                "name": "ASVspoof 2019 / 2021 (Logical & Physical Access)",
                "available_locally": audio_count >= 20,
                "local_sample_count": audio_count,
                "license": "ODC-BY / ASVspoof research terms (manual download ~8-30 GB)",
                "estimated_size_gb": "8-30 GB",
                "reference_candidates": ["ASVspoof 2019", "ASVspoof 2021", "FakeAVCeleb"],
                "path": "datasets/audio/raw",
                "acquisition_instructions": "Download ASVspoof 2019 LA into datasets/audio/raw/ASVspoof2019_LA with bonafide/ and spoof/ subdirectories (see datasets/audio/README.md).",
            },
            "deepfake_image": {
                "name": "FaceForensics++ / Celeb-DF / DFDC",
                "available_locally": image_count >= 20,
                "local_sample_count": image_count,
                "license": "Gated research terms / Kaggle DFDC agreement (10-470 GB)",
                "estimated_size_gb": "10-470 GB",
                "reference_candidates": ["FaceForensics++", "Celeb-DF", "DFDC"],
                "path": "datasets/images/raw",
                "acquisition_instructions": "Approve FF++/Celeb-DF/DFDC terms and extract real/ and manipulated/ images under datasets/images/raw/ (see datasets/images/README.md).",
            },
            "deepfake_video": {
                "name": "FaceForensics++ / Celeb-DF / DFDC / FakeAVCeleb Videos",
                "available_locally": video_count >= 20,
                "local_sample_count": video_count,
                "license": "Gated research terms (10-470 GB)",
                "estimated_size_gb": "10-470 GB",
                "reference_candidates": ["FaceForensics++", "Celeb-DF", "DFDC", "FakeAVCeleb"],
                "path": "datasets/videos/raw",
                "acquisition_instructions": "Extract real/ and manipulated/ videos under datasets/videos/raw/ (see datasets/videos/README.md).",
            },
        },
    }
