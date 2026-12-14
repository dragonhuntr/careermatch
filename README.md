# CareerMatch: ML Resume-to-Job Matcher

CMPSC 445 Applied Machine Learning Project (Wai Soon Tee).  
Repository: https://github.com/dragonhuntr/careermatch

CareerMatch accepts a resume in PDF or plain text, predicts the candidate's career category across 24 domains with a calibrated Linear SVM, ranks 107,636 deduplicated LinkedIn job postings in under 200 ms using a hybrid TF-IDF cosine + skill-overlap + SVM-fit ranker, and explains matched vs. missing skills for every role.

## Setup and Run Instructions

### Option A: Standard Python `venv` and `pip` (works on macOS, Linux, Windows)

```bash
# 1. Clone the repository (or unzip the submission archive)
git clone https://github.com/dragonhuntr/careermatch.git
cd careermatch

# 2. Create and activate a virtual environment (Python 3.10+)
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download datasets, preprocess 107K+ postings, train models, and build charts (~2 minutes)
python scripts/01_download_data.py
python scripts/02_preprocess.py
python scripts/03_train_and_eval.py
python scripts/04_make_charts.py

# 5. Launch the Flask web application
python app.py
# Live demo: http://127.0.0.1:5050
# Interactive deck: http://127.0.0.1:5050/present
```

### Option B: `uv` (faster installs)

```bash
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python scripts/01_download_data.py
.venv/bin/python scripts/02_preprocess.py
.venv/bin/python scripts/03_train_and_eval.py
.venv/bin/python scripts/04_make_charts.py
.venv/bin/python app.py
```

Note: `scripts/01_download_data.py` downloads both public Kaggle datasets via `kagglehub` automatically without needing a manual API key. To test live PDF upload immediately in the web app, drag any of the three CC0 sample PDFs in `sample_resumes/` into the "Upload PDF resume" button.

## Sample Datasets (Full Datasets > 100 MB)

The full raw Kaggle datasets occupy 643.5 MB on disk (`530.7 MB` LinkedIn Job Postings + `112.8 MB` Resume Dataset), and the full cleaned CSVs occupy 397 MB. Per the submission guideline for datasets over 100 MB, `sample_data/` includes 100-item sample CSVs with every attribute for inspection:

- `sample_data/resumes_sample_100.csv`: 100 stratified anonymized resumes covering all 24 categories (all 7 attributes).
- `sample_data/linkedin_jobs_sample_100.csv`: 100 LinkedIn job postings across industries (all 15 attributes).
- `artifacts/ranking_eval_pairs.csv`: 240 held-out test resume-to-job evaluation pairs across all 24 categories.

Running `scripts/01_download_data.py` through `scripts/03_train_and_eval.py` reproduces the full 107,636-job index and trained models from scratch.

## Project Layout

| Component | Files |
|---|---|
| **Data download & preprocessing** | `scripts/01_download_data.py`, `scripts/02_preprocess.py`, `src/text_utils.py` |
| **ML training, tuning & indexing** | `scripts/03_train_and_eval.py`, `src/matcher.py` |
| **Evaluation charts & metrics** | `scripts/04_make_charts.py`, `charts/`, `artifacts/eval_report.json`, `artifacts/data_stats.json`, `artifacts/ranking_eval_pairs.csv` |
| **Flask web app (live demo)** | `app.py`, `templates/index.html`, `static/app.js`, `static/mercor.css`, `static/overrides.css` |
| **Interactive deck & PDF exporter** | `templates/present.html`, `static/present.js`, `static/paradigm.css`, `static/present.css`, `scripts/07_export_paradigm_pdf.py` |
| **Sample datasets & test PDFs** | `sample_data/resumes_sample_100.csv`, `sample_data/linkedin_jobs_sample_100.csv`, `sample_resumes/` |

## Privacy and Licensing

- **LinkedIn Job Postings** (`arshkon/linkedin-job-postings`, CC BY-SA 4.0): used strictly for non-commercial coursework; full raw CSVs are excluded from version control and redistribution.
- **Resume Dataset** (`snehaanbhawal/resume-dataset`, CC0 Public Domain).
- **Uploaded PDFs**: read directly into an in-memory `io.BytesIO` buffer via `pypdf` and never written to disk; emails, phone numbers, and URLs are stripped by `strip_pii()` before vectorization.
