"""Step 1: Download Kaggle datasets and NLTK corpora.

Datasets from CareerMatch proposal:
  1. arshkon/linkedin-job-postings  (124K+ postings, CC BY-SA 4.0)
  2. snehaanbhawal/resume-dataset   (2,400+ resumes across 24 categories, CC0)
"""

from __future__ import annotations

import json
from pathlib import Path

import kagglehub
import nltk

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    print("[1/3] Downloading NLTK resources (stopwords, wordnet, omw-1.4)...")
    for pkg in ("stopwords", "wordnet", "omw-1.4"):
        nltk.download(pkg, quiet=True)

    print("[2/3] Downloading Kaggle Resume Dataset (snehaanbhawal/resume-dataset)...")
    resume_path = Path(kagglehub.dataset_download("snehaanbhawal/resume-dataset"))
    print(f"      -> {resume_path}")

    print("[3/3] Downloading Kaggle LinkedIn Job Postings (arshkon/linkedin-job-postings)...")
    jobs_path = Path(kagglehub.dataset_download("arshkon/linkedin-job-postings"))
    print(f"      -> {jobs_path}")

    meta = {
        "resume_dataset_dir": str(resume_path),
        "linkedin_jobs_dir": str(jobs_path),
    }
    out = DATA_DIR / "paths.json"
    out.write_text(json.dumps(meta, indent=2))
    print(f"\nSaved dataset paths to {out}")


if __name__ == "__main__":
    main()
