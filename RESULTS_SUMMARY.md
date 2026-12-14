# CareerMatch — Final Results & Slide Cheat Sheet (CMPSC 445)

Everything below is pulled directly from our real pipeline runs (`artifacts/data_stats.json`, `artifacts/eval_report.json`) and maps 1-to-1 to the five grading rubric components.

---

## 1. Problem Statement
- Job seekers spend hours reading long job descriptions and often get filtered out by rigid keyword-only ATS filters when their wording differs from the posting.
- **CareerMatch** is an end-to-end ML web app that takes any uploaded PDF or pasted resume (processed strictly in memory, never stored), predicts the candidate's career domain, ranks **107,636 deduplicated LinkedIn job postings** in ~100–200 ms, and visually explains **why** each job matched via score breakdowns and **matched vs. missing skills**.

---

## 2. Data Sources & Preprocessing

| Dataset | Source & License | Raw Size | After Cleaning | Role |
|---|---|---|---|---|
| **LinkedIn Job Postings** | Kaggle (`arshkon/linkedin-job-postings`, CC BY-SA 4.0) | 123,849 postings across 11 CSVs | **107,636 unique postings** | Live job pool we rank against |
| **Resume Dataset** | Kaggle (`snehaanbhawal/resume-dataset`, CC0 Public Domain) | 2,484 resumes (24 categories) | **2,481 clean resumes** | Stratified 70/15/15 split (`1,736` train / `372` val / `373` test) |
| **User Resume** | Live Flask upload (PDF or text) | 1 per request | Parsed in memory (`pypdf`), PII stripped | Real-time demo input |

### Key Cleaning Findings (Real Numbers)
- **Table joins**: Merged `postings.csv` with `companies.csv` (`company_id`), `job_skills.csv` + `mappings/skills.csv`, and `job_industries.csv` + `mappings/industries.csv` (`job_id`).
- **Deduplication**: Dropped **16,015 duplicate reposts** (identical descriptions) + 198 null/ultra-short (<20 word) rows.
- **Missing values**: **70.87%** of job postings lack `normalized_salary` -> excluded salary from matching rather than imputing noisy numbers.
- **Text sanitization**: Stripped HTML, emails, phone numbers, and URLs; lowercased; removed NLTK stopwords; lemmatized with `WordNetLemmatizer`.
- **Class imbalance**: Largest categories have `118–120` resumes (`Information Technology`, `Business Development`, `Accountant`, `Engineering`), while `Automobile` (`36`) and `BPO` (`22`) are much smaller -> justifies reporting **Macro-F1** alongside Accuracy.

**Slides to drop in:**
- `charts/01_eda_resume_categories.png`
- `charts/02_eda_jobs_cleaning_and_skills.png`

---

## 3. Technicality, Difficulties & External Research Justification

### Feature Representation & Model Justification (External Research)
1. **Sublinear TF-IDF with unigrams + bigrams (`ngram_range=(1, 2)`, `sublinear_tf=True`)**:
   - *Why*: Captures multi-word domain phrases (`"machine learning"`, `"financial analysis"`, `"human resource"`) while log-scaling term frequency (`1 + log(tf)`) so repeating a keyword 20 times does not unfairly dominate the vector (*Manning, Raghavan & Schütze, Introduction to Information Retrieval, 2008*; *Salton & Buckley, 1988*).
2. **Linear SVM (`LinearSVC` + Platt sigmoid calibration) with `class_weight="balanced"`**:
   - *Why*: Text TF-IDF vectors are high-dimensional (~20,000 features) and sparse; maximum-margin linear hyperplanes naturally prevent overfitting in sparse text spaces (*Joachims, 1998 — "Text Categorization with Support Vector Machines"*). Balancing class weights directly addresses the 22-vs-120 class imbalance.
3. **Hybrid Ranking Formula**:
   - `Match Score = 0.65 × Cosine Similarity + 0.20 × Skill Overlap + 0.15 × Classifier Category Fit`
   - *Why*: Pure bag-of-words cosine similarity gets fooled by shared boilerplate ("team player", "managed budgets"). Combining L2-normalized TF-IDF cosine retrieval over all 107,636 postings with structured skill overlap and classifier domain fit significantly improves top-5 relevance (**+7.5 pts Precision@5, +13.4 pts MRR@5**).

### Real Engineering Difficulties Encountered & Solved
1. **Regex catastrophic backtracking at 107K scale**: Scanning 107,827 job descriptions with ~105 separate/alternation regex patterns took **23.1 seconds per 1,000 postings** (~41 minutes total). Replacing regex alternation with an **O(N) 1-/2-/3-gram hash table lookup** + 8-core `ProcessPoolExecutor` cut extraction time by **154×** (`0.15s / 1,000 rows`), preprocessing all 107K postings in **55.1 seconds**.
2. **Class imbalance across 24 categories**: Default unweighted classifiers under-predicted `BPO` and `Automobile`. Adding `class_weight="balanced"` and selecting hyperparameters on validation **Macro-F1** lifted Logistic Regression & Linear SVM by **+16 pts Macro-F1** over the Naive Bayes baseline.
3. **Cold-start latency in Flask**: NLTK WordNet lazy-loading made the very first live request take ~2.0s. Warming up the lemmatizer once at server startup keeps live queries across 107,636 jobs at **~85–210 ms**.

---

## 4. Quantitative Evaluation & Visualization

### Classification Benchmark (Held-Out Test Set: 373 Unseen Resumes, 24 Categories)

| Model | 5-Fold CV Macro-F1 | Held-Out Test Accuracy | Held-Out Test Macro-F1 | Held-Out Weighted-F1 | Best Params |
|---|---:|---:|---:|---:|---|
| **Naive Bayes (Baseline)** | 49.7% ± 1.2% | 61.9% | 54.5% | 58.9% | `alpha=0.1` |
| **Cosine k-NN** | 52.4% ± 0.9% | 56.8% | 53.2% | 54.4% | `k=15, weights='distance'` |
| **Logistic Regression** | 60.9% ± 0.9% | 73.5% | 70.4% | 72.2% | `C=10.0, balanced` |
| **Linear SVM (Selected)** | **63.8% ± 1.1%** | **73.7%** | **70.9%** | **72.8%** | `C=2.0, balanced` |

### Job Ranking Benchmark (48 Held-Out Test Resumes across All 24 Categories vs. 107,636 LinkedIn Jobs)

| Ranker | Precision@5 | MRR@5 | Median Query Time |
|---|---:|---:|---:|
| **Pure Cosine k-NN Baseline** | 40.4% | 48.9% | — |
| **Hybrid ML Ranker (Cosine + Skills + SVM Fit)** | **47.9%** (+7.5 pts) | **62.3%** (+13.4 pts) | **126.7 ms** |

**Slides to drop in:**
- `charts/03_model_comparison.png`
- `charts/04_confusion_matrix.png`
- `charts/05_per_class_f1.png`
- `charts/06_ranking_and_interpretability.png`

---

## 5. Honest Assessment: Positive Examples, Negative Examples & Improvements

### Positive Results (What Worked Really Well)
- **Distinct technical/professional vocabularies achieve 82%–91% F1**: `HR` (**91.4%**), `Construction` (**88.9%**), `Aviation` (**88.9%**), `Information Technology` (**85.7%**), `Designer` (**83.9%**), `Banking` (**82.3%**), `Engineering` (**81.1%**).
- **Hybrid Ranking clearly beats Pure Cosine**: On held-out `Accountant` test resumes, Pure Cosine achieved `0.60` Precision@5, while Hybrid jumped to **`1.00` Precision@5** (`Senior Staff Accountant`, `Staff Accountant`, `Staff Accountant - Part Time`). On a held-out `.NET / C#` IT resume, **all Top 10** matches were `.NET` / `C#` / `Software Engineer` postings (`77%`–`68%`), with `Azure` surfaced cleanly as the top missing skill.
- **Interpretable learned weights**: Logistic Regression's top TF-IDF weights align with human intuition (`Healthcare`: *healthcare, medical, patient, care, clinical*; `Chef`: *chef, kitchen, food, culinary, menu*).

### Negative Results & Failure Modes (Be Brutally Honest!)
1. **Low-support classes struggle**: `BPO` (`n=3` test, 22 total -> **50.0% F1**) and `Automobile` (`n=5` test, 36 total -> **50.0% F1**) lack enough training examples for reliable decision boundaries.
2. **Legitimate domain overlap causes predictable confusions**:
   - `Finance` -> `Accountant` (22% of Finance test resumes predicted as Accountant due to shared *budget, ledger, Excel, audit* terms).
   - `Apparel` -> `Designer` (fashion merchandising/design vocabulary overlap).
   - `Healthcare` -> `Chef` / `Fitness` (a hospital dietary/nutrition resume legitimately shares culinary & wellness terms with `Chef`/`Fitness`).
   - `Arts` (**43.5% F1**) & `Sales` (**50.0% F1**) have broad, less standardized job descriptions.
3. **Cross-dataset domain skew & bag-of-words vocabulary mismatch in ranking**:
   - Categories like `Agriculture`, `Apparel`, and `Advocate` scored `0.0` Precision@5 on some test resumes because (a) Kaggle's `Advocate` label mixes legal advocates with *Customer/Insurance Advocates*, (b) LinkedIn postings heavily skew corporate/tech/healthcare over agriculture, and (c) TF-IDF cannot match synonyms (e.g., `"built predictive models"` vs. `"machine learning experience"`).

### Concrete Potential Improvements
1. **Dense Semantic Embeddings (e.g., Sentence-BERT / `all-MiniLM-L6-v2` + FAISS)**: Captures semantic similarity and synonyms beyond exact n-gram overlap, directly fixing resume-vs-posting phrasing gaps.
2. **Multi-Label / Top-K Category Assignment**: Instead of forcing a single hard label (`Finance` vs. `Accountant`), allow overlapping career domains during training and ranking.
3. **Data Balancing & Cleaner Skill Extraction**: Collect more resumes for rare classes (`BPO`, `Automobile`) and upgrade dictionary skill extraction to a lightweight NER model so emerging skills (e.g., `LangChain`, `Rust`, `Terraform`) are captured automatically.

---

## 6. Live Demo Runbook (~7–8 minutes)
1. Run `.venv/bin/python app.py` and open `http://127.0.0.1:5050`.
2. **Step A (Instant sample match)**: Click the **Information Technology** held-out sample button -> point out `107,636` jobs searched in ~150 ms, 4-model agreement (`Linear SVM`, `LogReg`, `Naive Bayes`, `Cosine k-NN`), `.NET / C# / SQL` matched chips, and `Azure` missing skill gap.
3. **Step B (Hybrid vs. Pure Cosine live toggle)**: Switch **Ranking Algorithm** from `Hybrid ML` to `Pure Cosine k-NN` and back -> show how the 3-part score breakdown (`65% TF-IDF + 20% Skill Overlap + 15% Category Fit`) makes every score transparent.
4. **Step C (Live PDF Upload + Filters)**: Drag-and-drop a real PDF resume (e.g., your own resume) + toggle **Remote Only** or **Internship / Entry level** -> emphasize the **In-Memory Only · Never Stored** privacy badge.
5. **Step D (Interactive Benchmarks Tab)**: Click **Model Benchmarks & Charts** in the navbar to show the live metrics table and high-res charts directly inside the app.

---

## 7. Suggested 25–30 Minute Presentation Pacing
- **Min 0–4**: Problem statement, motivation, and end-to-end overview.
- **Min 4–10**: Data sources, licensing/privacy, 8-step preprocessing pipeline, EDA charts (`01` & `02`), and the 154× skill-extraction speedup story.
- **Min 10–16**: TF-IDF + external research justification (Salton & Buckley; Joachims 1998; Manning et al.), 4-model benchmark (`03`), hybrid ranker math, and interpretability (`06`).
- **Min 16–23**: Live interactive Flask demo (sample resume, Hybrid vs. Cosine toggle, live PDF upload + Remote/Entry filter, Benchmarks tab).
- **Min 23–28**: Confusion matrix (`04`), per-class F1 (`05`), honest positive & negative examples, concrete improvements, and Q&A.
