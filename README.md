# Digital Trust AI

**Verify Before You Trust.**  
*One Platform. Smarter Detection. Safer Digital Life.*

Digital Trust AI is an integrated, multilingual AI-powered cybersecurity, deepfake detection, fact-checking, and student scam protection platform supporting **English, Telugu, Hindi, Tamil, Kannada, and Malayalam**.

---

## Core Architecture

- **Frontend**: React 18, Vite, React Router, Recharts, Lucide Icons, Web Speech API voice input, 6-language JSON i18n (`frontend/`).
- **Backend**: FastAPI, Pydantic v2, JWT + MySQL session revocation, SlowAPI rate limiting, SSRF-protected URL inspection (`backend/`).
- **Database**: MySQL 8.0 (`digital_trust_db` with 18 normalized InnoDB `utf8mb4` tables in `database/schema.sql`).
- **AI / ML & XAI**: Scikit-learn, XGBoost, PyTorch, Librosa, OpenCV, Pyzbar, SHAP, LIME, Sentence-Transformers / TF-IDF RAG (`training/`, `backend/modules/`).

---

## Quick Start & Exact Run Commands

### 1. MySQL 8.0 Configuration
Ensure `MySQL80` is running on `127.0.0.1:3306`, then apply the schema and create an application user:

```sql
CREATE DATABASE IF NOT EXISTS digital_trust_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'digital_trust_user'@'127.0.0.1' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON digital_trust_db.* TO 'digital_trust_user'@'127.0.0.1';
FLUSH PRIVILEGES;
```

Apply the schema:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u digital_trust_user -p digital_trust_db < database\schema.sql
```

Copy `.env.example` to `.env` and set `MYSQL_PASSWORD` and `SECRET_KEY`.

### 2. Python Virtual Environment & Dependencies
```powershell
# Python 3.12 virtual environment (already created at .venv)
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Dataset Acquisition, Model Training & Evaluation
```powershell
.\.venv\Scripts\python.exe training\evaluate\evaluate_all.py
```
Outputs trained model artifacts into `backend/models/artifacts/` and genuine held-out metrics into `training/evaluation_report.json`.

- **Deepfake Audio (ASVspoof 2019/2021)**: See `datasets/audio/README.md` and run `training/train/train_audio.py --dataset-dir <path>`.
- **Deepfake Image & Video (FaceForensics++ / DFDC)**: See `datasets/images/README.md` and run `training/train/train_media.py --images-dir <path>`.

### 4. Start the Backend Server
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### 5. Start the Frontend Server
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 6. Run Tests
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```
