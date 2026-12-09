# Deepfake Audio Datasets

## Official Sources
1. **ASVspoof 2019** (Logical Access & Physical Access): https://datashare.ed.ac.uk/handle/10283/3336
   - License: Open Data Commons Attribution License (ODC-BY).
2. **ASVspoof 2021**: https://www.asvspoof.org/index2021.html
   - Requires free competition/research dataset download (~8-30 GB depending on track).

## Acquisition & Training Procedure
1. Download ASVspoof 2019 LA (`LA.zip`) from Edinburgh DataShare.
2. Extract into `datasets/audio/raw/ASVspoof2019_LA/`.
3. Run `python training/train/train_audio.py --dataset-dir datasets/audio/raw/ASVspoof2019_LA`.
4. Evaluation computes Accuracy, Precision, Recall, F1, ROC-AUC, and **Equal Error Rate (EER)**.
5. Until ASVspoof weights are trained and placed in `backend/models/artifacts/deepfake_audio_model.joblib`, the API transparently returns `Inconclusive` along with real extracted MFCC, spectral, and silence features.
