"""Runtime inference engine for the CareerMatch Flask web app.

Loads saved TF-IDF vectorizers, trained ML classifiers, and the sparse LinkedIn job index
once at startup, then matches any uploaded resume in ~20-50 ms entirely in memory.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse

from src.text_utils import clean_text, extract_skills

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"


class CareerMatcher:
    """In-memory ML inference engine for resume classification and hybrid job ranking."""

    def __init__(self, artifacts_dir: Path = ARTIFACTS_DIR) -> None:
        """Load trained TF-IDF vectorizers, classifiers, sparse job matrix, and metadata."""
        self.artifacts_dir = artifacts_dir
        required = (
            "classifier_vectorizer.joblib",
            "all_classifiers.joblib",
            "ranker_vectorizer.joblib",
            "job_tfidf_matrix.npz",
            "jobs_index.csv",
        )
        missing = [f for f in required if not (artifacts_dir / f).exists()]
        if missing:
            raise FileNotFoundError(
                f"Missing trained model artifacts in {artifacts_dir}: {', '.join(missing)}.\n"
                "Run the pipeline first:\n"
                "  python scripts/01_download_data.py\n"
                "  python scripts/02_preprocess.py\n"
                "  python scripts/03_train_and_eval.py\n"
                "  python scripts/04_make_charts.py"
            )

        # Load supervised classification artifacts (20k TF-IDF features + 4 trained models)
        self.clf_vectorizer = joblib.load(artifacts_dir / "classifier_vectorizer.joblib")
        self.all_classifiers: dict[str, object] = joblib.load(
            artifacts_dir / "all_classifiers.joblib"
        )
        self.eval_report = json.loads((artifacts_dir / "eval_report.json").read_text())
        self.data_stats = json.loads((artifacts_dir / "data_stats.json").read_text())
        self.demo_resumes = json.loads((artifacts_dir / "demo_resumes.json").read_text())

        self.best_model_name: str = self.eval_report["classification"]["best_model_name"]
        self.best_classifier = self.all_classifiers[self.best_model_name]

        # Load retrieval artifacts (107,636 x 25,000 float32 L2-normalized CSR matrix)
        self.ranker_vectorizer = joblib.load(artifacts_dir / "ranker_vectorizer.joblib")
        self.job_tfidf = sparse.load_npz(artifacts_dir / "job_tfidf_matrix.npz").tocsr()
        self.jobs_df = pd.read_csv(artifacts_dir / "jobs_index.csv")

        # Precompute integer class indices and skill sets for O(1) lookup during ranking
        self.clf_classes: list[str] = list(self.best_classifier.classes_)
        cat_to_idx = {c: i for i, c in enumerate(self.clf_classes)}
        self.job_cat_indices = np.array(
            [cat_to_idx.get(c, 0) for c in self.jobs_df["predicted_category"].fillna("")],
            dtype=np.int32,
        )
        self.job_skills: list[set[str]] = [
            set(s.split("|")) if isinstance(s, str) and s else set()
            for s in self.jobs_df["extracted_skills"].fillna("")
        ]
        # Warm up NLTK WordNet once at startup so the first live query stays under 200 ms
        clean_text("software engineer python sql")

    def match_resume(
        self,
        raw_text: str,
        *,
        top_k: int = 10,
        work_mode: str = "All",
        experience_level: str = "All",
        rank_mode: str = "hybrid",
    ) -> dict:
        """Classify a resume, rank indexed jobs, and return matched/missing skill explanations."""
        t0 = time.perf_counter()
        # Strip PII, remove stopwords, and lemmatize with the exact offline cleaning function
        cleaned = clean_text(raw_text)
        if not cleaned:
            return {"error": "Could not extract enough readable text from the resume."}

        # Extract canonical multi-domain skills using O(N) 1-/2-/3-gram lookup
        resume_skills = extract_skills(raw_text)
        resume_skill_set = set(resume_skills)

        # 1. Category prediction across ALL 4 trained models (great for live demo comparison!)
        x_clf = self.clf_vectorizer.transform([cleaned])
        model_predictions = {}
        for name, model in self.all_classifiers.items():
            proba = model.predict_proba(x_clf)[0]
            top_i = int(np.argmax(proba))
            model_predictions[name] = {
                "category": str(model.classes_[top_i]),
                "confidence": round(float(proba[top_i]) * 100, 1),
            }

        best_proba = self.best_classifier.predict_proba(x_clf)[0]
        top_cat_idx = np.argsort(best_proba)[::-1][:4]
        top_categories = [
            {
                "category": str(self.clf_classes[i]),
                "label": str(self.clf_classes[i]).replace("-", " ").title(),
                "probability": round(float(best_proba[i]) * 100, 1),
            }
            for i in top_cat_idx
        ]

        # 2. Cosine similarity across all indexed LinkedIn postings
        q_vec = self.ranker_vectorizer.transform([cleaned]).astype(np.float32)
        cos_scores = (self.job_tfidf @ q_vec.T).toarray().ravel()

        # Optional user filters (work mode / experience level)
        mask = np.ones(len(self.jobs_df), dtype=bool)
        if work_mode and work_mode != "All":
            mask &= (self.jobs_df["work_mode"].values == work_mode)
        if experience_level and experience_level != "All":
            mask &= (self.jobs_df["experience_level"].values == experience_level)

        valid_indices = np.flatnonzero(mask)
        if len(valid_indices) == 0:
            return {"error": "No job postings match the selected filters."}

        # Shortlist top 200 jobs by cosine similarity in O(N) time before re-ranking
        valid_cos = cos_scores[valid_indices]
        shortlist_n = min(200, len(valid_indices))
        local_top = np.argpartition(valid_cos, -shortlist_n)[-shortlist_n:]
        cand_idx = valid_indices[local_top]

        # Normalize raw TF-IDF cosine similarity (0.45 is a strong upper bound for resume-vs-job text)
        cos_c = cos_scores[cand_idx]
        cos_norm = np.clip(cos_c / 0.45, 0.0, 1.0)
        # Look up calibrated Linear SVM probability for each candidate job's predicted career field
        cat_align = best_proba[self.job_cat_indices[cand_idx]]

        # Compute fraction of each job's canonical skills present on the candidate's resume
        skill_scores = np.zeros(len(cand_idx), dtype=np.float32)
        for j, idx in enumerate(cand_idx):
            jsk = self.job_skills[idx]
            if jsk and resume_skill_set:
                skill_scores[j] = len(resume_skill_set & jsk) / len(jsk)

        # Combine components into final score (or return pure cosine baseline when toggled)
        if rank_mode == "cosine":
            final_scores = cos_norm
        else:
            final_scores = 0.65 * cos_norm + 0.20 * skill_scores + 0.15 * cat_align

        order = np.argsort(final_scores)[::-1][:top_k]
        top_indices = cand_idx[order]

        # Track top missing skills across the top-K matches for actionable career advice
        missing_counter: dict[str, int] = {}
        matches = []
        for pos, idx in enumerate(top_indices):
            row = self.jobs_df.iloc[int(idx)]
            jsk = self.job_skills[int(idx)]
            matched = sorted(resume_skill_set & jsk)
            missing = sorted(jsk - resume_skill_set)
            for ms in missing:
                missing_counter[ms] = missing_counter.get(ms, 0) + 1

            loc = order[pos]
            matches.append(
                {
                    "rank": pos + 1,
                    "job_id": str(row["job_id"]),
                    "title": str(row["title"]),
                    "company": str(row["company_name"]),
                    "location": str(row["location"]),
                    "experience_level": str(row["experience_level"]),
                    "work_type": str(row["work_type"]),
                    "work_mode": str(row["work_mode"]),
                    "industry": str(row["industry"]),
                    "predicted_category": str(row["predicted_category"]).replace("-", " ").title(),
                    "snippet": str(row["snippet"]) if pd.notna(row["snippet"]) else "",
                    "url": str(row["job_posting_url"]) if pd.notna(row["job_posting_url"]) else "",
                    "match_score": round(float(final_scores[loc]) * 100, 1),
                    "breakdown": {
                        "text_similarity": round(float(cos_norm[loc]) * 100, 1),
                        "skill_overlap": round(float(skill_scores[loc]) * 100, 1),
                        "category_fit": round(float(cat_align[loc]) * 100, 1),
                        "raw_cosine": round(float(cos_c[loc]), 3),
                    },
                    "matched_skills": matched,
                    "missing_skills": missing,
                }
            )

        top_missing_skills = [
            {"skill": k, "count": v}
            for k, v in sorted(missing_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
        ]

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "latency_ms": latency_ms,
            "jobs_searched": int(len(valid_indices)),
            "total_jobs_indexed": int(len(self.jobs_df)),
            "rank_mode": rank_mode,
            "best_model_name": self.best_model_name,
            "extracted_skills": resume_skills,
            "word_count": len(cleaned.split()),
            "top_categories": top_categories,
            "model_predictions": model_predictions,
            "top_missing_skills": top_missing_skills,
            "matches": matches,
        }
