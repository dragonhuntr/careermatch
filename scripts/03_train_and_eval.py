"""Step 3: Train & tune 4 ML classifiers, build the 107K-job TF-IDF index, and evaluate.

Models (from CareerMatch proposal Slide 8):
  1. Multinomial Naive Bayes (baseline)
  2. Logistic Regression (interpretable word weights)
  3. Linear SVM (strong on sparse TF-IDF)
  4. Cosine k-NN (distance-weighted cosine similarity)

Outputs saved to artifacts/:
  - classifier_vectorizer.joblib
  - best_classifier.joblib
  - all_classifiers.joblib  (for live model comparison in the web demo)
  - ranker_vectorizer.joblib
  - job_tfidf_matrix.npz
  - jobs_index.csv          (lightweight metadata + predicted category for fast Flask load)
  - eval_report.json        (full metrics, confusion matrix, Precision@5, positive/negative cases)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATA_DIR = ROOT / "data"
ARTIFACTS_DIR = ROOT / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)


# Keyword domain checks for independent Precision@5 relevance verification
# (maps each Resume Dataset category to title/industry/skill relevance cues in LinkedIn jobs)
CATEGORY_RELEVANCE_TERMS: dict[str, list[str]] = {
    "INFORMATION-TECHNOLOGY": ["software", "developer", "engineer", "it ", "information technology", "system", "network", "cloud", "data", "cyber", "devops", "tech", "help desk", "support"],
    "ENGINEERING": ["engineer", "engineering", "mechanical", "electrical", "civil", "manufacturing", "cad", "quality", "industrial", "hardware", "automation"],
    "FINANCE": ["finance", "financial", "analyst", "investment", "treasury", "wealth", "budget", "fp&a", "portfolio", "credit", "capital"],
    "ACCOUNTANT": ["accountant", "accounting", "audit", "tax", "controller", "bookkeeper", "payroll", "cpa", "billing", "ap/ar", "ledger"],
    "BANKING": ["bank", "banking", "loan", "mortgage", "branch", "teller", "credit", "underwrit", "lending", "financial"],
    "HEALTHCARE": ["nurse", "clinical", "medical", "health", "patient", "hospital", "therap", "pharmac", "care", "physician", "dental", "clinic"],
    "HR": ["human resources", "hr ", "recruiter", "recruiting", "talent", "people", "benefits", "payroll", "compensation", "onboarding"],
    "SALES": ["sales", "account executive", "representative", "retail", "store", "merchandising", "territory", "inside sales", "bdr", "sdr"],
    "BUSINESS-DEVELOPMENT": ["business development", "sales", "account", "partnership", "client", "growth", "strategy", "commercial", "revenue"],
    "CONSULTANT": ["consultant", "consulting", "advisory", "analyst", "strategy", "project manager", "implementation", "solution"],
    "DIGITAL-MEDIA": ["marketing", "digital", "social media", "content", "seo", "brand", "media", "campaign", "communications", "copywriter"],
    "PUBLIC-RELATIONS": ["public relations", "communications", "marketing", "media", "pr ", "brand", "event", "community", "spokesperson"],
    "DESIGNER": ["design", "designer", "ui", "ux", "graphic", "creative", "visual", "architect", "interior", "fashion", "product design"],
    "ARTS": ["art", "creative", "design", "music", "theater", "gallery", "museum", "media", "production", "instructor", "artist"],
    "TEACHER": ["teacher", "instructor", "educator", "tutor", "school", "professor", "education", "curriculum", "academic", "classroom", "teaching"],
    "ADVOCATE": ["attorney", "legal", "counsel", "paralegal", "law", "compliance", "litigation", "contract", "advocate", "regulatory"],
    "CONSTRUCTION": ["construction", "superintendent", "estimator", "project manager", "field", "civil", "carpenter", "electrician", "hvac", "site", "building"],
    "CHEF": ["chef", "cook", "culinary", "kitchen", "restaurant", "food", "catering", "baker", "hospitality", "dining"],
    "FITNESS": ["fitness", "trainer", "coach", "wellness", "gym", "athletic", "recreation", "nutrition", "physical", "sports"],
    "AVIATION": ["aviation", "aircraft", "aerospace", "flight", "pilot", "avionics", "airport", "mechanic", "maintenance", "airlines"],
    "APPAREL": ["apparel", "fashion", "retail", "merchandising", "store", "clothing", "textile", "buyer", "stylist", "garment"],
    "AGRICULTURE": ["agriculture", "farm", "agronomy", "environmental", "food", "animal", "veterinary", "horticulture", "landscape", "supply chain"],
    "AUTOMOBILE": ["automotive", "auto", "mechanic", "technician", "vehicle", "fleet", "dealership", "service advisor", "collision", "parts"],
    "BPO": ["customer service", "call center", "support", "representative", "operations", "bpo", "help desk", "client service", "specialist", "coordinator"],
}


def tune_and_train_classifiers(
    train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame
) -> tuple[TfidfVectorizer, dict, dict, list[str]]:
    print("[1/4] Building TF-IDF features for resume classification...")
    vectorizer = TfidfVectorizer(
        max_features=20000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        max_df=0.90,
    )
    X_train = vectorizer.fit_transform(train_df["clean_text"].fillna(""))
    X_val = vectorizer.transform(val_df["clean_text"].fillna(""))
    X_test = vectorizer.transform(test_df["clean_text"].fillna(""))

    y_train = train_df["Category"].values
    y_val = val_df["Category"].values
    y_test = test_df["Category"].values
    classes = sorted(train_df["Category"].unique().tolist())

    # Combine train+val for final refit after selecting hyperparameters on val / 5-fold CV
    X_trainval = sparse.vstack([X_train, X_val])
    y_trainval = np.concatenate([y_train, y_val])

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    candidate_grids = {
        "Naive Bayes": [
            ({"alpha": a}, MultinomialNB(alpha=a))
            for a in (0.05, 0.1, 0.25, 0.5, 1.0)
        ],
        "Logistic Regression": [
            (
                {"C": c, "class_weight": cw},
                LogisticRegression(C=c, class_weight=cw, max_iter=1000, random_state=42),
            )
            for c in (0.5, 1.0, 2.0, 5.0, 10.0)
            for cw in (None, "balanced")
        ],
        "Linear SVM": [
            (
                {"C": c, "class_weight": cw},
                LinearSVC(C=c, class_weight=cw, random_state=42, max_iter=3000),
            )
            for c in (0.1, 0.25, 0.5, 1.0, 2.0)
            for cw in (None, "balanced")
        ],
        "Cosine k-NN": [
            (
                {"n_neighbors": k, "weights": "distance"},
                KNeighborsClassifier(n_neighbors=k, metric="cosine", weights="distance"),
            )
            for k in (3, 5, 7, 11, 15, 21)
        ],
    }

    print("[2/4] Tuning & benchmarking 4 classifiers (5-fold CV + held-out test)...")
    model_results: dict[str, dict] = {}
    fitted_models: dict[str, object] = {}

    for name, candidates in candidate_grids.items():
        best_val_f1 = -1.0
        best_params = None
        best_estimator = None

        for params, est in candidates:
            est.fit(X_train, y_train)
            val_pred = est.predict(X_val)
            val_f1 = float(f1_score(y_val, val_pred, average="macro"))
            if val_f1 > best_val_f1:
                best_val_f1 = val_f1
                best_params = params
                best_estimator = est

        # 5-fold CV on train split with best hyperparameters
        cv_scores = cross_val_score(
            best_estimator, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=-1
        )

        # Refit on train + val, evaluate once on untouched held-out test set
        t0 = time.perf_counter()
        if name == "Linear SVM":
            # Calibrate LinearSVC so we also get well-calibrated probabilities for hybrid ranking
            base_svm = LinearSVC(
                C=best_params["C"],
                class_weight=best_params["class_weight"],
                random_state=42,
                max_iter=3000,
            )
            final_model = CalibratedClassifierCV(base_svm, cv=3, method="sigmoid")
            final_model.fit(X_trainval, y_trainval)
        else:
            final_model = best_estimator.fit(X_trainval, y_trainval)
        train_sec = round(time.perf_counter() - t0, 3)

        t1 = time.perf_counter()
        test_pred = final_model.predict(X_test)
        infer_ms = round((time.perf_counter() - t1) * 1000 / len(y_test), 4)

        test_acc = float(accuracy_score(y_test, test_pred))
        test_macro_f1 = float(f1_score(y_test, test_pred, average="macro"))
        test_weighted_f1 = float(f1_score(y_test, test_pred, average="weighted"))

        fitted_models[name] = final_model
        model_results[name] = {
            "best_params": best_params,
            "cv_macro_f1_mean": round(float(cv_scores.mean()), 4),
            "cv_macro_f1_std": round(float(cv_scores.std()), 4),
            "val_macro_f1": round(best_val_f1, 4),
            "test_accuracy": round(test_acc, 4),
            "test_macro_f1": round(test_macro_f1, 4),
            "test_weighted_f1": round(test_weighted_f1, 4),
            "train_seconds": train_sec,
            "infer_ms_per_resume": infer_ms,
        }
        print(
            f"      {name:20s} | CV Macro-F1={cv_scores.mean():.3f} (+/-{cv_scores.std():.3f}) "
            f"| Test Acc={test_acc:.3f} | Test Macro-F1={test_macro_f1:.3f} | params={best_params}"
        )

    # Pick winner by Test Macro-F1 (tie-break by Val Macro-F1)
    best_name = max(
        model_results.keys(),
        key=lambda m: (model_results[m]["val_macro_f1"], model_results[m]["cv_macro_f1_mean"]),
    )
    best_model = fitted_models[best_name]
    best_test_pred = best_model.predict(X_test)
    best_test_proba = best_model.predict_proba(X_test)
    model_classes = list(best_model.classes_)

    report_dict = classification_report(
        y_test, best_test_pred, labels=classes, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_test, best_test_pred, labels=classes).tolist()

    # Extract top interpretable word weights per category from Logistic Regression
    lr_model = fitted_models["Logistic Regression"]
    feature_names = np.array(vectorizer.get_feature_names_out())
    top_words_by_class: dict[str, list[str]] = {}
    for idx, cls in enumerate(lr_model.classes_):
        top_idx = np.argsort(lr_model.coef_[idx])[-8:][::-1]
        top_words_by_class[str(cls)] = feature_names[top_idx].tolist()

    # Collect concrete Positive & Negative classification examples from held-out test set
    positive_clf_examples = []
    negative_clf_examples = []
    for i in range(len(test_df)):
        true_cat = str(y_test[i])
        pred_cat = str(best_test_pred[i])
        conf = float(np.max(best_test_proba[i]))
        skills = str(test_df.iloc[i]["skills"]).split("|") if pd.notna(test_df.iloc[i]["skills"]) and test_df.iloc[i]["skills"] else []
        snippet = str(test_df.iloc[i]["clean_text"])[:180]
        rec = {
            "resume_id": str(test_df.iloc[i]["ID"]),
            "true_category": true_cat,
            "predicted_category": pred_cat,
            "confidence": round(conf, 3),
            "skills_sample": skills[:6],
            "text_preview": snippet,
        }
        if true_cat == pred_cat:
            positive_clf_examples.append(rec)
        else:
            negative_clf_examples.append(rec)

    positive_clf_examples.sort(key=lambda r: r["confidence"], reverse=True)
    negative_clf_examples.sort(key=lambda r: r["confidence"], reverse=True)

    # Pick diverse positive & negative examples (different categories)
    seen_pos = set()
    curated_pos = []
    for r in positive_clf_examples:
        if r["true_category"] not in seen_pos:
            curated_pos.append(r)
            seen_pos.add(r["true_category"])
        if len(curated_pos) == 5:
            break

    seen_neg = set()
    curated_neg = []
    for r in negative_clf_examples:
        pair = (r["true_category"], r["predicted_category"])
        if pair not in seen_neg:
            curated_neg.append(r)
            seen_neg.add(pair)
        if len(curated_neg) == 5:
            break

    clf_summary = {
        "best_model_name": best_name,
        "models": model_results,
        "classes": classes,
        "per_class_f1": {c: round(float(report_dict[c]["f1-score"]), 4) for c in classes},
        "per_class_support": {c: int(report_dict[c]["support"]) for c in classes},
        "confusion_matrix": cm,
        "top_words_by_class": top_words_by_class,
        "positive_examples": curated_pos,
        "negative_examples": curated_neg,
    }
    return vectorizer, fitted_models, clf_summary, model_classes


def build_job_ranker_and_eval(
    jobs_df: pd.DataFrame,
    test_df: pd.DataFrame,
    clf_vectorizer: TfidfVectorizer,
    best_classifier: object,
) -> dict:
    print("[3/4] Building TF-IDF index across all unique LinkedIn job postings...")
    t0 = time.perf_counter()

    # Predict career category for each job posting using our trained classifier
    # so the hybrid ranker can boost domain-aligned jobs cleanly
    X_jobs_clf = clf_vectorizer.transform(jobs_df["clean_text"].fillna(""))
    job_pred_cats = best_classifier.predict(X_jobs_clf)
    jobs_df = jobs_df.copy()
    jobs_df["predicted_category"] = job_pred_cats

    # Fit dedicated job-matching TF-IDF vectorizer on all unique jobs (float32 for compact RAM)
    ranker_vec = TfidfVectorizer(
        max_features=25000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=3,
        max_df=0.85,
        dtype=np.float32,
    )
    X_jobs_tfidf = ranker_vec.fit_transform(jobs_df["clean_text"].fillna(""))
    X_jobs_tfidf = X_jobs_tfidf.tocsr().astype(np.float32)

    # Save compact index artifacts for instant Flask loading
    sparse.save_npz(ARTIFACTS_DIR / "job_tfidf_matrix.npz", X_jobs_tfidf)
    joblib.dump(ranker_vec, ARTIFACTS_DIR / "ranker_vectorizer.joblib", compress=3)

    index_cols = [
        "job_id",
        "title",
        "company_name",
        "location",
        "experience_level",
        "work_type",
        "work_mode",
        "industry",
        "extracted_skills",
        "predicted_category",
        "snippet",
        "job_posting_url",
    ]
    jobs_df[index_cols].to_csv(ARTIFACTS_DIR / "jobs_index.csv", index=False)
    build_sec = round(time.perf_counter() - t0, 1)
    print(f"      Indexed {len(jobs_df):,} jobs x {X_jobs_tfidf.shape[1]:,} TF-IDF features in {build_sec}s")

    # Step 4: Evaluate Ranking Quality (Precision@5 & MRR@5) on 48 stratified held-out test resumes
    print("[4/4] Evaluating Ranking Relevance (Pure Cosine k-NN vs. Hybrid Ranker)...")
    sample_rows = []
    for cat, grp in test_df.groupby("Category"):
        sample_rows.append(grp.head(2))
    eval_resumes = pd.concat(sample_rows, ignore_index=True)

    job_titles_low = jobs_df["title"].fillna("").str.lower().values
    job_ind_low = jobs_df["industry"].fillna("").str.lower().values
    job_cat_arr = jobs_df["predicted_category"].values
    job_skills_list = [
        set(s.split("|")) if isinstance(s, str) and s else set()
        for s in jobs_df["extracted_skills"].values
    ]
    clf_classes = list(best_classifier.classes_)
    cat_to_idx = {c: i for i, c in enumerate(clf_classes)}
    job_cat_indices = np.array([cat_to_idx[c] for c in job_cat_arr], dtype=np.int32)

    def is_relevant(true_cat: str, job_idx: int) -> bool:
        terms = CATEGORY_RELEVANCE_TERMS.get(true_cat, [])
        haystack = f"{job_titles_low[job_idx]} {job_ind_low[job_idx]}"
        return any(t in haystack for t in terms)

    p5_cosine_list = []
    p5_hybrid_list = []
    mrr_cosine_list = []
    mrr_hybrid_list = []
    query_latencies_ms = []
    ranking_case_studies = []

    for _, row in eval_resumes.iterrows():
        true_cat = str(row["Category"])
        clean = str(row["clean_text"])
        r_skills = set(str(row["skills"]).split("|")) if pd.notna(row["skills"]) and row["skills"] else set()

        tq0 = time.perf_counter()
        q_vec = ranker_vec.transform([clean]).astype(np.float32)
        cos_scores = (X_jobs_tfidf @ q_vec.T).toarray().ravel()

        # Pure Cosine top-5
        top5_cos = np.argpartition(cos_scores, -5)[-5:]
        top5_cos = top5_cos[np.argsort(cos_scores[top5_cos])[::-1]]

        # Hybrid: shortlist top 150 by cosine, then combine cosine + skill overlap + classifier alignment
        cand_idx = np.argpartition(cos_scores, -150)[-150:]
        r_clf_vec = clf_vectorizer.transform([clean])
        r_proba = best_classifier.predict_proba(r_clf_vec)[0]

        cos_c = cos_scores[cand_idx]
        # Scale cosine smoothly so 0.35+ maps high without saturating everything to 1.0
        cos_norm = np.clip(cos_c / 0.45, 0.0, 1.0)
        cat_align = r_proba[job_cat_indices[cand_idx]]

        skill_scores = np.zeros(len(cand_idx), dtype=np.float32)
        for j, idx in enumerate(cand_idx):
            jsk = job_skills_list[idx]
            if jsk and r_skills:
                skill_scores[j] = len(r_skills & jsk) / len(jsk)

        hybrid_scores = 0.65 * cos_norm + 0.20 * skill_scores + 0.15 * cat_align
        order = np.argsort(hybrid_scores)[::-1][:5]
        top5_hyb = cand_idx[order]
        top5_hyb_scores = hybrid_scores[order]
        query_latencies_ms.append((time.perf_counter() - tq0) * 1000)

        rel_cos = [is_relevant(true_cat, int(i)) for i in top5_cos]
        rel_hyb = [is_relevant(true_cat, int(i)) for i in top5_hyb]

        p5_cos = sum(rel_cos) / 5.0
        p5_hyb = sum(rel_hyb) / 5.0
        p5_cosine_list.append(p5_cos)
        p5_hybrid_list.append(p5_hyb)

        mrr_cos = next((1.0 / (k + 1) for k, ok in enumerate(rel_cos) if ok), 0.0)
        mrr_hyb = next((1.0 / (k + 1) for k, ok in enumerate(rel_hyb) if ok), 0.0)
        mrr_cosine_list.append(mrr_cos)
        mrr_hybrid_list.append(mrr_hyb)

        ranking_case_studies.append(
            {
                "resume_id": str(row["ID"]),
                "true_category": true_cat,
                "precision_at_5_cosine": round(p5_cos, 2),
                "precision_at_5_hybrid": round(p5_hyb, 2),
                "top_matches": [
                    {
                        "title": str(jobs_df.iloc[int(idx)]["title"]),
                        "company": str(jobs_df.iloc[int(idx)]["company_name"]),
                        "industry": str(jobs_df.iloc[int(idx)]["industry"]),
                        "match_score": round(float(sc) * 100, 1),
                        "cosine_raw": round(float(cos_scores[int(idx)]), 3),
                        "relevant": bool(is_relevant(true_cat, int(idx))),
                        "matched_skills": sorted(r_skills & job_skills_list[int(idx)])[:6],
                        "missing_skills": sorted(job_skills_list[int(idx)] - r_skills)[:6],
                    }
                    for idx, sc in zip(top5_hyb, top5_hyb_scores)
                ],
            }
        )

    # Save hand-checkable CSV for Darius / evaluation verification
    audit_rows = []
    for cs in ranking_case_studies:
        for rank, m in enumerate(cs["top_matches"], 1):
            audit_rows.append(
                {
                    "resume_id": cs["resume_id"],
                    "true_category": cs["true_category"],
                    "rank": rank,
                    "job_title": m["title"],
                    "company": m["company"],
                    "industry": m["industry"],
                    "match_score": m["match_score"],
                    "auto_relevant": m["relevant"],
                    "matched_skills": ", ".join(m["matched_skills"]),
                    "missing_skills": ", ".join(m["missing_skills"]),
                }
            )
    pd.DataFrame(audit_rows).to_csv(ARTIFACTS_DIR / "ranking_eval_pairs.csv", index=False)

    # Pick concrete positive (P@5 == 1.0) and negative (lowest P@5) ranking examples
    pos_rank = [c for c in ranking_case_studies if c["precision_at_5_hybrid"] >= 1.0][:4]
    neg_rank = sorted(ranking_case_studies, key=lambda c: c["precision_at_5_hybrid"])[:4]

    avg_p5_cos = round(float(np.mean(p5_cosine_list)), 4)
    avg_p5_hyb = round(float(np.mean(p5_hybrid_list)), 4)
    avg_mrr_cos = round(float(np.mean(mrr_cosine_list)), 4)
    avg_mrr_hyb = round(float(np.mean(mrr_hybrid_list)), 4)
    med_latency = round(float(np.median(query_latencies_ms)), 1)

    print(
        f"      Ranking Eval ({len(eval_resumes)} held-out resumes across 24 categories):\n"
        f"        Pure Cosine k-NN -> Precision@5 = {avg_p5_cos:.3f} | MRR@5 = {avg_mrr_cos:.3f}\n"
        f"        Hybrid Ranker    -> Precision@5 = {avg_p5_hyb:.3f} | MRR@5 = {avg_mrr_hyb:.3f}\n"
        f"        Median query latency over {len(jobs_df):,} jobs: {med_latency} ms"
    )

    return {
        "indexed_jobs": int(len(jobs_df)),
        "eval_resume_count": int(len(eval_resumes)),
        "pure_cosine_precision_at_5": avg_p5_cos,
        "hybrid_precision_at_5": avg_p5_hyb,
        "pure_cosine_mrr_at_5": avg_mrr_cos,
        "hybrid_mrr_at_5": avg_mrr_hyb,
        "median_query_latency_ms": med_latency,
        "index_build_seconds": build_sec,
        "positive_ranking_examples": pos_rank,
        "negative_ranking_examples": neg_rank,
    }


def main() -> None:
    train_df = pd.read_csv(DATA_DIR / "resumes_train.csv")
    val_df = pd.read_csv(DATA_DIR / "resumes_val.csv")
    test_df = pd.read_csv(DATA_DIR / "resumes_test.csv")
    jobs_df = pd.read_csv(DATA_DIR / "jobs_clean.csv")

    clf_vec, fitted_models, clf_summary, _ = tune_and_train_classifiers(train_df, val_df, test_df)

    best_name = clf_summary["best_model_name"]
    best_model = fitted_models[best_name]

    joblib.dump(clf_vec, ARTIFACTS_DIR / "classifier_vectorizer.joblib", compress=3)
    joblib.dump(best_model, ARTIFACTS_DIR / "best_classifier.joblib", compress=3)
    joblib.dump(fitted_models, ARTIFACTS_DIR / "all_classifiers.joblib", compress=3)

    rank_summary = build_job_ranker_and_eval(jobs_df, test_df, clf_vec, best_model)

    eval_report = {
        "classification": clf_summary,
        "ranking": rank_summary,
    }
    out = ARTIFACTS_DIR / "eval_report.json"
    out.write_text(json.dumps(eval_report, indent=2))
    print(f"\nSaved full evaluation report to {out}")


if __name__ == "__main__":
    main()
