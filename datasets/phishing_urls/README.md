# Phishing & Scam URL Datasets

## Official Sources
1. **OpenPhish Community Feed**: https://openphish.com/feed.txt (active verified phishing URLs).
2. **URLhaus (abuse.ch)**: https://urlhaus.abuse.ch/downloads/text_online/
3. **PhishTank**: https://phishtank.org/developer_info.php (requires optional `PHISHTANK_APP_KEY`).
4. **Legitimate URL Baseline**: Tranco top-domain list (https://tranco-list.eu/) & verified government/academic portals (`.gov.in`, `.ac.in`, official tech career sites).

Run `python training/preprocess/prepare_datasets.py` and `python training/train/train_url_model.py` to fetch feeds, extract 15 lexical/structural URL features, and train Random Forest & XGBoost classifiers.
