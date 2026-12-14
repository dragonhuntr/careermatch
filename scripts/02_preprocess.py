"""Step 2: Preprocess resumes and LinkedIn job postings (Slide 5 pipeline).

1. Join LinkedIn postings with company, skill, and industry tables.
2. Remove duplicate job descriptions (~16K reposts).
3. Handle missing values (record 70.9% missing salary and drop salary from matching).
4. Clean text (strip HTML, PII, symbols, stopwords; lemmatize with NLTK).
5. Standardize categories (experience level, work mode, work type, location).
6. Extract canonical skills from descriptions and resumes.
7. Prepare labeled resumes and split 70% train / 15% val / 15% test (stratified).
"""

from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.text_utils import clean_text, extract_skills, strip_pii

DATA_DIR = ROOT / "data"
ARTIFACTS_DIR = ROOT / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)


def _process_job_chunk(args: tuple[list[str], list[str]]) -> tuple[list[str], list[str]]:
    combined_texts, raw_texts = args
    cleaned = [clean_text(t) for t in combined_texts]
    skills = ["|".join(extract_skills(t)) for t in raw_texts]
    return cleaned, skills


def preprocess_resumes(resume_dir: Path) -> dict:
    print("[1/2] Preprocessing Resume Dataset...")
    raw_path = resume_dir / "Resume" / "Resume.csv"
    df = pd.read_csv(raw_path)
    raw_count = len(df)

    df = df.dropna(subset=["Resume_str", "Category"]).copy()
    df["raw_word_count"] = df["Resume_str"].astype(str).str.split().str.len()
    df["clean_text"] = df["Resume_str"].astype(str).map(clean_text)
    df["clean_word_count"] = df["clean_text"].str.split().str.len()
    df["skills"] = df["Resume_str"].astype(str).map(lambda t: "|".join(extract_skills(t)))
    df["skill_count"] = df["skills"].map(lambda s: 0 if not s else len(s.split("|")))

    # Drop empty or near-empty rows
    df = df[df["clean_word_count"] >= 10].drop_duplicates(subset=["clean_text"]).reset_index(drop=True)

    # Stratified 70% train / 15% val / 15% test split BEFORE any tuning
    train_df, temp_df = train_test_split(
        df, test_size=0.30, random_state=42, stratify=df["Category"]
    )
    val_df, test_df = train_test_split(
        temp_df, test_size=0.50, random_state=42, stratify=temp_df["Category"]
    )

    keep_cols = ["ID", "Category", "clean_text", "skills", "skill_count", "raw_word_count", "clean_word_count"]
    df[keep_cols].to_csv(DATA_DIR / "resumes_clean.csv", index=False)
    train_df[keep_cols].to_csv(DATA_DIR / "resumes_train.csv", index=False)
    val_df[keep_cols].to_csv(DATA_DIR / "resumes_val.csv", index=False)
    test_df[keep_cols].to_csv(DATA_DIR / "resumes_test.csv", index=False)

    # Save 6 diverse sample resumes (PII-stripped) for the live web demo
    demo_categories = [
        "INFORMATION-TECHNOLOGY",
        "FINANCE",
        "HEALTHCARE",
        "ENGINEERING",
        "HR",
        "DIGITAL-MEDIA",
    ]
    demo_samples = []
    for cat in demo_categories:
        sub = test_df[test_df["Category"] == cat].sort_values("skill_count", ascending=False)
        if not sub.empty:
            row = sub.iloc[0]
            raw_text = strip_pii(str(row["Resume_str"]))
            # Keep a readable slice (~2,200 chars) for one-click demo buttons
            demo_samples.append(
                {
                    "id": str(row["ID"]),
                    "category": cat,
                    "label": cat.replace("-", " ").title(),
                    "text": raw_text[:2500].strip(),
                }
            )
    (ARTIFACTS_DIR / "demo_resumes.json").write_text(json.dumps(demo_samples, indent=2))

    # Grab one raw vs cleaned example for presentation slides
    ex = df.iloc[0]
    stats = {
        "raw_count": int(raw_count),
        "clean_count": int(len(df)),
        "dropped_count": int(raw_count - len(df)),
        "num_categories": int(df["Category"].nunique()),
        "category_counts": {k: int(v) for k, v in df["Category"].value_counts().items()},
        "split_counts": {
            "train": int(len(train_df)),
            "val": int(len(val_df)),
            "test": int(len(test_df)),
        },
        "median_raw_words": int(df["raw_word_count"].median()),
        "median_clean_words": int(df["clean_word_count"].median()),
        "median_skills_per_resume": float(df["skill_count"].median()),
        "example_before_after": {
            "category": str(ex["Category"]),
            "raw_snippet": str(ex["Resume_str"])[:260].strip(),
            "clean_snippet": str(ex["clean_text"])[:260].strip(),
            "extracted_skills": ex["skills"].split("|") if ex["skills"] else [],
        },
    }
    print(
        f"      Resumes: {raw_count} raw -> {len(df)} clean "
        f"(train={len(train_df)}, val={len(val_df)}, test={len(test_df)})"
    )
    return stats


def preprocess_jobs(jobs_dir: Path) -> dict:
    print("[2/2] Preprocessing LinkedIn Job Postings...")
    t0 = time.time()

    usecols = [
        "job_id",
        "company_id",
        "company_name",
        "title",
        "description",
        "location",
        "formatted_work_type",
        "formatted_experience_level",
        "remote_allowed",
        "normalized_salary",
        "job_posting_url",
    ]
    postings = pd.read_csv(jobs_dir / "postings.csv", usecols=usecols)
    raw_count = len(postings)
    missing_salary_pct = round(float(postings["normalized_salary"].isna().mean() * 100), 2)
    missing_exp_pct = round(float(postings["formatted_experience_level"].isna().mean() * 100), 2)

    # Step 1: Join skills, industries, and companies tables
    job_skills = pd.read_csv(jobs_dir / "jobs" / "job_skills.csv")
    skill_map = pd.read_csv(jobs_dir / "mappings" / "skills.csv")
    js_merged = job_skills.merge(skill_map, on="skill_abr", how="left")
    linkedin_skills_by_job = (
        js_merged.dropna(subset=["skill_name"])
        .groupby("job_id")["skill_name"]
        .apply(lambda s: "|".join(sorted(set(s))))
    )

    job_ind = pd.read_csv(jobs_dir / "jobs" / "job_industries.csv")
    ind_map = pd.read_csv(jobs_dir / "mappings" / "industries.csv")
    ji_merged = job_ind.merge(ind_map, on="industry_id", how="left")
    industries_by_job = (
        ji_merged.dropna(subset=["industry_name"])
        .groupby("job_id")["industry_name"]
        .apply(lambda s: ", ".join(sorted(set(s))[:3]))
    )

    companies = pd.read_csv(
        jobs_dir / "companies" / "companies.csv", usecols=["company_id", "name", "company_size"]
    ).drop_duplicates(subset=["company_id"])

    df = postings.merge(companies, on="company_id", how="left")
    df["company_name"] = df["company_name"].fillna(df["name"]).fillna("Unknown Company")
    df["linkedin_skills"] = df["job_id"].map(linkedin_skills_by_job).fillna("")
    df["industry"] = df["job_id"].map(industries_by_job).fillna("General")

    # Step 2: Drop missing descriptions/titles and duplicate descriptions (~16K reposts)
    df = df.dropna(subset=["title", "description"]).copy()
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["description"], keep="first").reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)

    # Step 3 & 5: Handle missing values & standardize categories (drop salary due to 70.9% missing)
    df["experience_level"] = df["formatted_experience_level"].fillna("Not Specified").str.strip()
    df["work_type"] = df["formatted_work_type"].fillna("Full-time").str.strip()
    df["work_mode"] = df["remote_allowed"].map(lambda v: "Remote" if v == 1.0 else "On-site / Hybrid")
    df["location"] = df["location"].fillna("United States").astype(str).str.strip()
    df["job_posting_url"] = df["job_posting_url"].fillna("").astype(str)

    # Step 4 & 6: Clean text (title + description + mapped LinkedIn skills) and extract specific skills
    n_workers = min(8, os.cpu_count() or 4)
    print(f"      Cleaning & extracting skills for {len(df):,} unique postings across {n_workers} cores...")
    combined_raw = (
        df["title"].astype(str)
        + " "
        + df["title"].astype(str)  # boost title signal slightly in text
        + " "
        + df["linkedin_skills"].str.replace("|", " ", regex=False)
        + " "
        + df["description"].astype(str)
    ).tolist()
    skill_raw = (df["title"].astype(str) + " " + df["description"].astype(str)).tolist()

    chunk_size = max(1, (len(combined_raw) + n_workers - 1) // n_workers)
    chunks = [
        (combined_raw[i : i + chunk_size], skill_raw[i : i + chunk_size])
        for i in range(0, len(combined_raw), chunk_size)
    ]
    cleaned_all: list[str] = []
    skills_all: list[str] = []
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for c_part, s_part in ex.map(_process_job_chunk, chunks):
            cleaned_all.extend(c_part)
            skills_all.extend(s_part)

    df["clean_text"] = cleaned_all
    df["clean_word_count"] = df["clean_text"].str.split().str.len()
    df["extracted_skills"] = skills_all
    df["skill_count"] = df["extracted_skills"].map(lambda s: 0 if not s else len(s.split("|")))

    # Short human-readable snippet for the web UI
    df["snippet"] = (
        df["description"]
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.slice(0, 280)
        .str.strip()
    )

    # Filter out ultra-short noisy postings (< 20 cleaned words)
    before_short_filter = len(df)
    df = df[df["clean_word_count"] >= 20].reset_index(drop=True)
    short_removed = before_short_filter - len(df)

    out_cols = [
        "job_id",
        "title",
        "company_name",
        "location",
        "experience_level",
        "work_type",
        "work_mode",
        "industry",
        "linkedin_skills",
        "extracted_skills",
        "skill_count",
        "clean_word_count",
        "snippet",
        "job_posting_url",
        "clean_text",
    ]
    df[out_cols].to_csv(DATA_DIR / "jobs_clean.csv", index=False)

    # Compute top extracted skills across all postings for EDA chart
    all_skills_series = (
        df["extracted_skills"]
        .loc[df["extracted_skills"] != ""]
        .str.split("|")
        .explode()
        .value_counts()
    )

    elapsed = round(time.time() - t0, 1)
    stats = {
        "raw_count": int(raw_count),
        "duplicates_removed": int(duplicates_removed),
        "short_or_null_removed": int((raw_count - before_dedup) + short_removed),
        "clean_count": int(len(df)),
        "missing_salary_pct": missing_salary_pct,
        "missing_experience_pct": missing_exp_pct,
        "experience_counts": {k: int(v) for k, v in df["experience_level"].value_counts().items()},
        "work_mode_counts": {k: int(v) for k, v in df["work_mode"].value_counts().items()},
        "work_type_counts": {k: int(v) for k, v in df["work_type"].value_counts().head(6).items()},
        "top_20_skills": {k: int(v) for k, v in all_skills_series.head(20).items()},
        "median_clean_words": int(df["clean_word_count"].median()),
        "pct_jobs_with_extracted_skills": round(float((df["skill_count"] > 0).mean() * 100), 1),
        "processing_seconds": elapsed,
    }
    print(
        f"      Jobs: {raw_count:,} raw -> {len(df):,} clean "
        f"({duplicates_removed:,} duplicates removed, {missing_salary_pct}% missing salary) in {elapsed}s"
    )
    return stats


def main() -> None:
    paths = json.loads((DATA_DIR / "paths.json").read_text())
    resume_stats = preprocess_resumes(Path(paths["resume_dataset_dir"]))
    job_stats = preprocess_jobs(Path(paths["linkedin_jobs_dir"]))

    summary = {"resumes": resume_stats, "jobs": job_stats}
    out = ARTIFACTS_DIR / "data_stats.json"
    out.write_text(json.dumps(summary, indent=2))
    print(f"\nSaved dataset summary stats to {out}")


if __name__ == "__main__":
    main()
