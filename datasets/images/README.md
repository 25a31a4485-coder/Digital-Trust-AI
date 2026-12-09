# Deepfake Image & Video Datasets

## Official Sources
1. **FaceForensics++ (FF++)**: https://github.com/ondyari/FaceForensics
   - Requires submitting the official Google Form license agreement to obtain the download script.
2. **Deepfake Detection Challenge (DFDC)**: https://ai.meta.com/datasets/dfdc/
   - Requires accepting the DFDC dataset terms on Kaggle / Meta (~470 GB full dataset, or DFDC preview subset).

## Acquisition & Training Procedure
1. Request access via the official FaceForensics++ or DFDC portal.
2. Place `real/` and `manipulated/` images or videos under `datasets/images/raw/` and `datasets/videos/raw/`.
3. Run `python training/train/train_media.py --images-dir datasets/images/raw`.
4. Until FF++/DFDC weights are trained and saved to `backend/models/artifacts/deepfake_media_model.joblib`, the backend extracts real OpenCV face, Laplacian, FFT frequency, and temporal consistency metrics and returns `Inconclusive`.
