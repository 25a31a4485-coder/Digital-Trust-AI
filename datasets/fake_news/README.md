# Fake News Datasets

## Official Sources
1. **LIAR Dataset** (William Yang Wang, UCSB): https://www.cs.ucsb.edu/~william/data/liar_dataset.zip
   - License: Public research dataset (12.8K human-labeled short statements from PolitiFact).
2. **HinFakeNews / Indic Misinformation Resources**:
   - AI4Bharat IndicNLP & Hugging Face multilingual fact-checking datasets.
3. **Multilingual Verification Seed**:
   - Cross-lingual evaluation splits for English (`en`), Telugu (`te`), Hindi (`hi`), Tamil (`ta`), Kannada (`kn`), and Malayalam (`ml`).

Run `python training/preprocess/prepare_datasets.py` to download and preprocess available public datasets into `datasets/fake_news/processed/`.
