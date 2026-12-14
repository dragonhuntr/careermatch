# CareerMatch project report

Course: CMPSC 445, Applied Machine Learning in Data Science  
Institution: Penn State Behrend  
Instructor: Dr. Meng Su  
Semester: Fall 2026  
Author: Wai Soon Tee  
Project repository: `https://github.com/dragonhuntr/careermatch`

## 1. Introduction

### Objective and purpose

Job seekers send out dozens of applications without knowing which open roles fit their skills. Automated applicant tracking systems scan resumes for exact keywords, so qualified candidates get screened out when their wording differs from a job posting. Reading long job descriptions one by one takes hours.

CareerMatch is a local web application that accepts a resume in PDF or plain text, predicts the candidate's career category, and ranks 107,636 deduplicated LinkedIn job postings. Each ranked role displays a three-part score breakdown alongside matched skills and missing skills so applicants can see why a role matched and what skills they lack before applying.

### Existing solutions and workarounds

Job boards such as LinkedIn, Indeed, and Glassdoor rely on keyword search bars and manual title queries. Resume scanners such as Jobscan compare one resume against one pasted job description at a time. General chat assistants can critique a resume, yet they do not index a 100,000-job table or return reproducible similarity scores.

### Machine learning problem framing

CareerMatch pairs two machine learning tasks inside one pipeline:

1. Supervised multiclass text classification. A classifier predicts which of 24 career categories fits the cleaned resume text and outputs calibrated class probabilities.
2. Content-based retrieval and ranking. Sparse TF-IDF rows represent the resume and 107,636 job postings. The ranker computes exact cosine similarity, combines it with skill overlap and classifier category fit, and returns the top K roles.

Offline Python scripts handle preprocessing, training, and indexing. A Flask server loads the saved artifacts once at startup and serves online requests.

### Performance measures

Two groups of metrics evaluate the system.

- Classification metrics. Accuracy measures the fraction of test resumes predicted in the right category. Macro-F1 takes the unweighted mean of F1 across all 24 categories. Resume counts range from 22 to 120 per category, so Macro-F1 prevents large categories from hiding weak scores on small ones. Weighted-F1 is also reported.
- Ranking metrics. Precision@5 measures the fraction of the top 5 ranked postings that belong to the resume's true career domain. Mean Reciprocal Rank at 5 (MRR@5) measures how high the first relevant posting appears in the top 5. Median query latency in milliseconds tracks interactive speed.

### Assumptions and verification

Five assumptions guided the design, and each was checked against the downloaded data:

1. LinkedIn postings contain duplicate reposts that would clutter top-5 results. Verified: 16,015 of 123,849 raw postings had identical descriptions and were removed.
2. Salary columns are too sparse to use for matching. Verified: 70.87% of postings lack a normalized salary value.
3. Resumes and job postings share enough domain vocabulary for TF-IDF cosine similarity and dictionary skill extraction. Partially verified: canonical skill extraction matched at least one skill on 99.4% of resumes and 94.7% of job postings, and the hybrid ranker reached 62.3% MRR@5 across all 24 categories. Niche domains such as Agriculture and Apparel still suffered from vocabulary mismatch.
4. The 24 resume categories are mutually exclusive. Disproved in part: the confusion matrix showed overlap between Finance and Accountant, and between Apparel and Designer.
5. One laptop can score 107,636 sparse TF-IDF job rows fast enough for interactive web use. Verified: SciPy CSR matrix multiplication finishes in 84 to 205 milliseconds on CPU.

## 2. Explore the data

### Data acquisition and storage size

`scripts/01_download_data.py` downloads two public Kaggle datasets through `kagglehub`. No web scraping was performed.

| Storage item | Source or location | Size on disk | Contents |
|---|---|---:|---|
| Resume Dataset (raw) | Kaggle `snehaanbhawal/resume-dataset` | 112.8 MB | 1 CSV file and source PDF resumes across 24 categories |
| LinkedIn Job Postings (raw) | Kaggle `arshkon/linkedin-job-postings` | 530.7 MB | 11 relational CSV files with 123,849 postings |
| Processed datasets | `data/` directory | 390.3 MB | Cleaned resume splits and cleaned jobs CSV |
| Saved models and job index | `artifacts/` directory | 272.9 MB | TF-IDF matrix (`179 MB`), job index (`59 MB`), saved models (`35 MB`) |

Raw files take 643.5 MB on disk. Processed files in `data/` and saved artifacts in `artifacts/` take 663.2 MB combined and are excluded from Git via `.gitignore`.

### Legal obligations and privacy

1. LinkedIn Job Postings uses a CC BY-SA 4.0 license on Kaggle. Because the original text came from LinkedIn pages, I restrict use to non-commercial coursework, credit the Kaggle publisher, and do not redistribute raw CSVs.
2. Resume Dataset uses a CC0 Public Domain license.
3. Live PDF uploads in the Flask app are read into a `BytesIO` buffer in memory, parsed with `pypdf`, stripped of contact details, scored, and discarded. No uploaded file is written to disk.

### Format conversion and anonymization

`scripts/02_preprocess.py` loads `Resume.csv` and joins `postings.csv` with `companies/companies.csv`, `jobs/job_skills.csv`, `mappings/skills.csv`, `jobs/job_industries.csv`, and `mappings/industries.csv` into pandas DataFrames. Before any text enters a model or index, `strip_pii()` removes emails, phone numbers, and URLs.

```python
# src/text_utils.py
def strip_pii(text: str) -> str:
    if not text:
        return ""
    text = _EMAIL_RE.sub(" ", text)
    text = _PHONE_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    return text

def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()
```

### Attribute study

#### Resume Dataset (`Resume.csv`, 2,484 rows)

| Attribute | Type | Missing | Unique values | Noisiness and notes |
|---|---|---:|---:|---|
| `ID` | Integer identifier | 0.00% | 2,484 | Unique row key; excluded from model inputs |
| `Resume_str` | Unbounded free text | 0.00% | 2,482 | Line breaks, symbols, contact info, and 2 exact duplicates |
| `Resume_html` | Unbounded HTML text | 0.00% | 2,482 | Redundant HTML copy of `Resume_str`; dropped |
| `Category` | Categorical (24 classes) | 0.00% | 24 | Supervised target; counts range from 22 (`BPO`) to 120 (`INFORMATION-TECHNOLOGY`) |

#### LinkedIn Job Postings (`postings.csv`, 123,849 rows, selected columns)

| Attribute | Type | Missing | Unique values | Noisiness and notes |
|---|---|---:|---:|---|
| `job_id` | Integer identifier | 0.00% | 123,849 | Join key for skills and industries |
| `company_id` | Float identifier | 1.39% | 24,474 | Join key to `companies.csv`; missing on unnamed recruiters |
| `company_name` | Categorical text | 1.39% | 24,428 | Backfilled from `companies.csv` or set to `"Unknown Company"` |
| `title` | Short free text | 0.00% | 72,521 | Mixed casing and occasional location tags |
| `description` | Unbounded free text | 0.01% | 107,827 | 16,015 duplicate reposts, HTML entities, and boilerplate |
| `location` | Categorical text | 0.00% | 8,526 | City/state strings and `"United States"` |
| `formatted_work_type` | Categorical (7 classes) | 0.00% | 7 | `Full-time`, `Contract`, `Part-time`, and related labels |
| `formatted_experience_level` | Categorical (6 classes) | 23.75% | 6 | Missing on nearly a quarter of rows; filled with `"Not Specified"` |
| `remote_allowed` | Binary float (1.0 or NaN) | 87.69% | 1 | Mapped to `"Remote"` when `1.0` and `"On-site / Hybrid"` otherwise |
| `normalized_salary` | Continuous float | 70.87% | 7,297 | Dropped from matching because over 70% is missing |
| `job_posting_url` | URL string | 0.00% | 123,849 | Kept only as an outbound link in the web interface |

### Target attribute

The supervised target is `Category` from `Resume.csv`. It has 24 discrete career labels, including `INFORMATION-TECHNOLOGY`, `FINANCE`, `HEALTHCARE`, `ENGINEERING`, `ACCOUNTANT`, `HR`, `SALES`, `TEACHER`, `CHEF`, and `BPO`.

### Data visualizations

Twenty of the 24 resume categories have between 96 and 120 rows after cleaning. `Agriculture` (63), `Automobile` (36), and `BPO` (22) form a much smaller tail.

![Resume dataset class distribution](charts/01_eda_resume_categories.png)

After removing 16,015 duplicate reposts and 198 null or ultra-short rows, 107,636 unique LinkedIn postings remain. Communication, Employee Relations, Leadership, Customer Service, and Microsoft Office appear most often across those postings.

![LinkedIn postings cleaning funnel and top extracted skills](charts/02_eda_jobs_cleaning_and_skills.png)

## 3. Prepare the data

Preprocessing runs in `scripts/02_preprocess.py` and `src/text_utils.py`. Offline training and live Flask inference call the same cleaning functions.

### Data cleaning and outlier removal

1. Resumes: I dropped rows with missing text or labels and removed 3 duplicate or near-empty rows under 10 cleaned words, leaving 2,481 resumes. Median word count dropped from 745 raw words to 494 cleaned words.
2. Job postings: I dropped 7 rows missing a title or description, removed 16,015 duplicate descriptions, and removed 191 postings under 20 cleaned words, leaving 107,636 unique jobs.

### Handling missing values

- `normalized_salary` (70.87% missing) was dropped.
- `company_name` (1.39% missing) was backfilled from `companies.csv` by `company_id`, with remaining blanks set to `"Unknown Company"`.
- `formatted_experience_level` (23.75% missing) was filled with `"Not Specified"`.
- `remote_allowed` (87.69% missing) was mapped to `"On-site / Hybrid"`, with `1.0` mapped to `"Remote"`.
- Missing `industry` and `linkedin_skills` joins were filled with `"General"` and empty strings.

### Feature selection

I excluded `ID`, `Resume_html`, `normalized_salary`, `views`, `applies`, `sponsored`, `fips`, and `zip_code` from modeling because they are identifiers, duplicates, mostly missing, or unrelated to candidate-role fit.

### Feature transformations and aggregation

1. Text normalization. `clean_text()` decodes HTML entities, removes HTML tags and PII, lowercases text, preserves technical tokens such as `c++`, `c#`, and `.net`, removes NLTK English stopwords, and lemmatizes words with `WordNetLemmatizer` behind an `lru_cache`.
2. Table aggregation. `job_skills.csv` and `job_industries.csv` are grouped by `job_id` into pipe-delimited skills and comma-delimited industries, then merged onto `postings.csv`.
3. Title weighting. Each job's cleaned text concatenates the title twice, the mapped LinkedIn skills, and the description. Repeating the title raises the weight of role words like `accountant`, `nurse`, and `dotnet`.
4. Canonical skill extraction. A 104-skill dictionary spans software, data, finance, sales, HR, engineering, healthcare, design, legal, and education. `extract_skills()` scans tokens once against unigram, bigram, and trigram dictionaries in linear time:

```python
# src/text_utils.py
def extract_skills(text: str) -> list[str]:
    if not isinstance(text, str) or not text.strip():
        return []
    tokens = [t.rstrip(".,;:") for t in _SKILL_TOKEN_RE.findall(text.lower())]
    n = len(tokens)
    found: set[str] = set()
    for i, tok in enumerate(tokens):
        skill = _UNIGRAM_SKILLS.get(tok)
        if skill:
            found.add(skill)
        if i + 1 < n:
            skill2 = _BIGRAM_SKILLS.get((tok, tokens[i + 1]))
            if skill2:
                found.add(skill2)
        if i + 2 < n:
            skill3 = _TRIGRAM_SKILLS.get((tok, tokens[i + 1], tokens[i + 2]))
            if skill3:
                found.add(skill3)
    return sorted(found)
```

5. Sublinear TF-IDF and L2 normalization. `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` converts cleaned text into sparse L2-normalized rows. The classifier uses 20,000 features (`min_df=2`, `max_df=0.90`). The job ranker uses 25,000 features (`min_df=3`, `max_df=0.85`, `dtype=np.float32`). Because every row has unit L2 norm, sparse matrix multiplication produces exact cosine similarity.

### Train, validation, and test split

`scripts/02_preprocess.py` splits the 2,481 resumes into 70% train (1,736 rows), 15% validation (372 rows), and 15% test (373 rows) with `train_test_split(..., stratify=df["Category"], random_state=42)`. The split happens before any hyperparameter tuning, and the test set is evaluated once.

## 4. Machine learning model

### Models explored and justification

Four supervised classifiers from CMPSC 445 were trained on the same TF-IDF matrix, and a hybrid ranker was built on top of the best classifier.

1. Multinomial Naive Bayes (baseline). Fast generative text classifier assuming token independence.
2. Cosine k-NN (`KNeighborsClassifier`, `metric="cosine"`, `weights="distance"`). Non-parametric neighbor lookup mirroring document cosine retrieval.
3. Logistic Regression (`class_weight="balanced"`). L2-regularized linear classifier whose per-class weights show which n-grams drive each label.
4. Linear SVM (`LinearSVC`, `class_weight="balanced"`, wrapped in 3-fold sigmoid `CalibratedClassifierCV`). Joachims (1998) showed that maximum-margin linear SVMs generalize well on high-dimensional sparse text features. Sigmoid calibration converts decision margins into probabilities for ranking.

```python
# scripts/03_train_and_eval.py
vectorizer = TfidfVectorizer(
    max_features=20000,
    ngram_range=(1, 2),
    sublinear_tf=True,
    min_df=2,
    max_df=0.90,
)
base_svm = LinearSVC(C=2.0, class_weight="balanced", random_state=42, max_iter=3000)
final_model = CalibratedClassifierCV(base_svm, cv=3, method="sigmoid")
final_model.fit(X_trainval, y_trainval)
```

5. Hybrid ML Ranker. At query time, `src/matcher.py` computes cosine similarity across all 107,636 jobs, partitions the top 200 candidates in O(N) time with `np.argpartition`, and scores each candidate with a weighted sum of normalized cosine similarity (65%), canonical skill overlap (20%), and Linear SVM category fit (15%). Sublinear TF-IDF cosine retrieval follows Salton and Buckley (1988) and Manning, Raghavan, and Schuetze (2008). Adding skill overlap and SVM fit keeps generic management postings from outranking domain-specific roles.

```python
# src/matcher.py
q_vec = self.ranker_vectorizer.transform([cleaned]).astype(np.float32)
cos_scores = (self.job_tfidf @ q_vec.T).toarray().ravel()

shortlist_n = min(200, len(valid_indices))
local_top = np.argpartition(valid_cos, -shortlist_n)[-shortlist_n:]
cand_idx = valid_indices[local_top]

cos_norm = np.clip(cos_scores[cand_idx] / 0.45, 0.0, 1.0)
cat_align = best_proba[self.job_cat_indices[cand_idx]]
final_scores = 0.65 * cos_norm + 0.20 * skill_scores + 0.15 * cat_align
```

### Tools used

The project runs locally on Python 3.12 with `uv`, `pandas`, `numpy`, `scipy.sparse`, `scikit-learn`, `nltk`, `matplotlib`, `Flask`, `pypdf`, and `joblib`. Local libraries were chosen over cloud tools like IBM Watson because they run offline with no API fees, direct control over hyperparameters, and query times under 200 milliseconds.

### Difficulties encountered and solutions

1. Regex backtracking at 107K scale. The first skill extractor combined over 100 regex patterns with lookbehinds into one alternation regex. On a 1,000-posting timing test, `extract_skills()` took 23.09 seconds (about 41 minutes across 107,827 postings). Replacing regex scanning with O(N) 1-, 2-, and 3-gram hash lookups and 8-core `ProcessPoolExecutor` chunking cut extraction time to 0.15 seconds per 1,000 postings (154x faster), completing all 107,636 postings in 55.1 seconds.
2. Class imbalance. `BPO` had 22 resumes and `Automobile` had 36, so unweighted classifiers favored larger categories. Tuning `class_weight="balanced"` on validation Macro-F1 lifted test Macro-F1 from 54.5% (Naive Bayes) to 70.9% (Linear SVM).
3. Cold-start latency in Flask. Lazy NLTK WordNet loading pushed the first web request to 1,990 milliseconds. Calling `clean_text("software engineer python sql")` once inside `CareerMatcher.__init__` kept live queries between 84 and 205 milliseconds.

## 5. Project implementation

### Training and hyperparameter tuning

`scripts/03_train_and_eval.py` runs five steps:

1. Fit `TfidfVectorizer` on `resumes_train.csv` and transform the train, validation, and test splits.
2. Tune each classifier on `resumes_train.csv` and select the best hyperparameters by `resumes_val.csv` Macro-F1:
   - Naive Bayes tested `alpha` in `{0.05, 0.1, 0.25, 0.5, 1.0}`.
   - Logistic Regression tested `C` in `{0.5, 1.0, 2.0, 5.0, 10.0}` and `class_weight` in `{None, "balanced"}`.
   - Linear SVM tested `C` in `{0.1, 0.25, 0.5, 1.0, 2.0}` and `class_weight` in `{None, "balanced"}`.
   - Cosine k-NN tested `n_neighbors` in `{3, 5, 7, 11, 15, 21}` with distance weighting.
3. Run 5-fold stratified cross-validation on the training split to measure variance across folds.
4. Refit each winning configuration on train plus validation (2,108 resumes), calibrate Linear SVM with 3-fold sigmoid calibration, and evaluate once on the untouched 373-resume test set.
5. Predict career categories for all 107,636 LinkedIn jobs with Linear SVM, build the `107,636 x 25,000` float32 TF-IDF matrix in 101.2 seconds, and benchmark pure cosine k-NN against the hybrid ranker on 48 stratified held-out resumes (2 per category).

### Held-out test results

#### Classification results (373 unseen test resumes, 24 categories)

| Model | Selected hyperparameters | 5-Fold CV Macro-F1 | Test accuracy | Test Macro-F1 | Test Weighted-F1 |
|---|---|---:|---:|---:|---:|
| Naive Bayes (baseline) | `alpha=0.1` | 49.7% (std 1.2%) | 61.9% | 54.5% | 58.9% |
| Cosine k-NN | `n_neighbors=15, distance` | 52.4% (std 0.9%) | 56.8% | 53.2% | 54.4% |
| Logistic Regression | `C=10.0, balanced` | 60.9% (std 0.9%) | 73.5% | 70.4% | 72.2% |
| Linear SVM (selected) | `C=2.0, balanced` | 63.8% (std 1.1%) | 73.7% | 70.9% | 72.8% |

Linear SVM scored highest on every classification metric, beating the Naive Bayes baseline by 16.4 percentage points in Macro-F1 and 11.8 percentage points in accuracy. Logistic Regression trailed Linear SVM by 0.5 percentage points and exposed interpretable word weights.

![Classifier benchmark comparing 5-fold CV and held-out test scores](charts/03_model_comparison.png)

#### Job ranking results (48 stratified held-out test resumes vs. 107,636 jobs)

| Ranker | Precision@5 | MRR@5 | Median query latency |
|---|---:|---:|---:|
| Pure Cosine k-NN baseline | 40.4% | 48.9% | Not timed separately |
| Hybrid ML Ranker (Cosine + Skills + SVM Fit) | 47.9% | 62.3% | 126.7 ms |

The hybrid ranker beat pure cosine similarity by 7.5 percentage points in Precision@5 (an 18.6% relative gain) and 13.4 percentage points in MRR@5 (a 27.4% relative gain).

![Job ranking comparison and top learned TF-IDF terms](charts/06_ranking_and_interpretability.png)

## 6. Assessment

### Error estimation

Linear SVM scored 73.73% accuracy on `n = 373` held-out test resumes, an observed error rate of 26.27%. Using the binomial normal approximation (`SE = sqrt(p * (1 - p) / n) = 2.28%`), the 95% confidence interval is 69.3% to 78.2% for accuracy and 21.8% to 30.7% for generalization error. Five-fold cross-validation Macro-F1 had a standard deviation of 1.1 percentage points.

### Strengths and positive examples

![Per-category test F1 scores for Linear SVM](charts/05_per_class_f1.png)

![Normalized 24x24 confusion matrix for Linear SVM](charts/04_confusion_matrix.png)

Categories with standardized technical or professional vocabulary scored well:

- `HR`: 91.4% test F1 (100% recall on 16 test resumes).
- `Construction`: 88.9% test F1 (94% recall on 17 test resumes).
- `Aviation`: 88.9% test F1 (89% recall on 18 test resumes).
- `Information Technology`: 85.7% test F1 (100% recall on 18 test resumes).
- `Designer`: 83.9% test F1, `Banking`: 82.3% test F1, and `Engineering`: 81.1% test F1.

In ranking, held-out `Accountant` resumes improved from 0.60 Precision@5 under pure cosine similarity to 1.00 Precision@5 under the hybrid ranker, returning `Senior Staff Accountant`, `Staff Accountant`, and `Staff Accountant - Part Time`. A held-out `.NET / C#` IT resume matched 10 of 10 relevant software roles across 107,636 postings, listed `.NET`, `C#`, and `SQL` as matched skills, and flagged `Azure` as missing.

### Failure modes and negative examples

1. Low sample size. `BPO` (22 total resumes, 3 in test) and `Automobile` (36 total resumes, 5 in test) both dropped to 50.0% test F1 because the training split had too few examples.
2. Natural category overlap. On the held-out test set, 22% of `Finance` resumes were predicted as `Accountant` due to shared terms like `budget`, `ledger`, `audit`, and `Excel`. `Apparel` overlapped with `Designer`, `Consultant` overlapped with `Accountant` (17%), and a hospital nutrition resume labeled `Healthcare` was predicted as `Chef` because its text focused on food preparation and menus. `Arts` scored lowest at 43.5% F1.
3. Cross-dataset skew and synonym mismatch. `Advocate`, `Agriculture`, and `Apparel` scored 0.00 Precision@5 on sample test resumes in `artifacts/ranking_eval_pairs.csv`. Kaggle's `Advocate` category mixes lawyers with customer and insurance advocates, LinkedIn postings contain very few agriculture roles compared to corporate and tech roles, and bag-of-words TF-IDF misses synonyms when resume phrasing differs from job requirements.

### Live application screenshots

The live web application ranks 107,636 LinkedIn postings for a held-out `.NET` developer resume (or uploaded PDF) and displays the predicted career field, extracted skills, top missing skill, top 5 ranked matches, and the three-part score breakdown bars alongside matched and missing skill pills.

![CareerMatch live demo on held-out IT resume](charts/07_simple_demo_it.png)

Switching to a held-out Finance resume predicts `Finance` at 78.7% confidence, ranks 107,636 LinkedIn postings in 121.2 milliseconds, highlights matched skills (`Accounting`, `Auditing`, `Budgeting & Forecasting`, `Excel`, `Leadership`, `Microsoft Office`), and flags `Power BI` as the top missing skill across the top matches.

![CareerMatch live demo on held-out Finance resume](charts/08_simple_demo_finance.png)

The Results view inside the application also embeds the model comparison, confusion matrix, per-category F1, and ranking charts directly for inspection alongside the live matcher.

### How results could be improved

1. Replace TF-IDF retrieval with dense semantic embeddings such as `all-MiniLM-L6-v2` indexed in FAISS so synonyms like `"built predictive models"` and `"machine learning experience"` match.
2. Switch from single-label to multi-label classification so resumes can carry overlapping labels such as `Finance` and `Accountant`.
3. Collect more resumes for underrepresented categories (`BPO`, `Automobile`, `Agriculture`) and replace the fixed 104-skill dictionary with a lightweight named entity recognition model so newly emerging tools are detected automatically.

### Product viability and modifications

CareerMatch works well as a fast prototype for high-volume LinkedIn fields such as software, finance, accounting, HR, engineering, and healthcare. Three changes are needed before a public launch. Replace the static 2023 to 2024 Kaggle snapshot with a licensed live job feed so postings stay current. Add semantic embeddings to fix exact-word blind spots. Parse years of experience and education separately from general keywords so junior applicants do not match senior director roles.

## 7. Present your solution

### Setup and run instructions

The project repository is hosted at `https://github.com/dragonhuntr/careermatch` and runs locally on macOS, Linux, or Windows:

```bash
# 1. Clone the repository
git clone https://github.com/dragonhuntr/careermatch.git
cd careermatch

# 2. Create virtual environment and install dependencies
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt

# 3. Download datasets, preprocess 107K+ postings, train models, and build charts
.venv/bin/python scripts/01_download_data.py
.venv/bin/python scripts/02_preprocess.py
.venv/bin/python scripts/03_train_and_eval.py
.venv/bin/python scripts/04_make_charts.py

# 4. Start the web app and interactive presentation
.venv/bin/python app.py
# Standalone demo: http://127.0.0.1:5050
# Interactive deck: http://127.0.0.1:5050/present
```

In `app.py`, uploaded PDFs are read straight into RAM and never saved:

```python
# app.py
uploaded = request.files.get("resume_pdf")
if uploaded and uploaded.filename:
    if not uploaded.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file or paste resume text."}), 400
    raw_text = extract_text_from_pdf(uploaded.read())
```

Project files:

- `scripts/01_download_data.py`: downloads both Kaggle datasets and NLTK corpora.
- `scripts/02_preprocess.py`: joins tables, removes duplicates, cleans text, extracts skills, and creates the 70/15/15 stratified splits.
- `scripts/03_train_and_eval.py`: tunes and benchmarks all four classifiers, indexes 107,636 jobs, and writes `artifacts/eval_report.json` and `artifacts/ranking_eval_pairs.csv`.
- `scripts/04_make_charts.py`: generates all six 300-DPI charts in `charts/`.
- `src/text_utils.py` and `src/matcher.py`: shared text cleaning, O(N) skill extraction, and runtime hybrid ranking.
- `app.py`, `templates/index.html`, `templates/present.html`, `static/mercor.css`, `static/app.js`, and `static/present.js`: Flask API, simplified demo UI, and interactive presentation deck.

### Dataset delivery note

The raw datasets occupy 643.5 MB across 12 CSV files and source PDFs, and the cleaned CSVs occupy 397 MB, which exceeds both a single report page and the 100 MB code-delivery threshold. Per the project delivery guideline, the code submission archive (`CareerMatch_Code_Submission.zip`) includes 100-item sample datasets with all attributes in `sample_data/`:

- `sample_data/resumes_sample_100.csv`: 100 stratified anonymized resumes spanning all 24 categories with all 7 attributes.
- `sample_data/linkedin_jobs_sample_100.csv`: 100 LinkedIn job postings with all 15 attributes.
- `sample_resumes/`: three CC0 PDF resumes (`IT`, `Finance`, `Engineering`) for testing live PDF upload.
- `artifacts/ranking_eval_pairs.csv`: 240 hand-checkable evaluation pairs across all 24 categories.

Running `scripts/01_download_data.py` downloads the complete 643.5 MB Kaggle datasets automatically with no manual API key so the full 107,636-job pipeline can be reproduced end to end.

### Launch, monitor, and maintain the system

1. Launch `app.py` behind Gunicorn with `--preload` so the 179 MB sparse TF-IDF matrix loads once into shared memory instead of duplicating per worker.
2. Monitor anonymous request latency (p50 and p95), HTTP error rates, empty-PDF extraction counts, predicted category distributions, and click-through rate on ranked job links.
3. Maintain the index with a scheduled batch job that ingests new postings, drops expired listings, and swaps `job_tfidf_matrix.npz` atomically. Review unmatched technical terms quarterly to expand `SKILL_PHRASES` in `src/text_utils.py`, and retrain the Linear SVM when new labeled resumes arrive.

## 8. Conclusion

### Objective check

CareerMatch achieved all four proposal goals. Linear SVM reached 73.7% accuracy and 70.9% Macro-F1 across 24 categories on held-out test resumes, beating the Naive Bayes baseline by 16.4 percentage points in Macro-F1. The hybrid ranker searches 107,636 unique LinkedIn postings in under 200 milliseconds and lifts MRR@5 from 48.9% (pure cosine k-NN) to 62.3%. Every ranked job exposes its cosine, skill-overlap, and category-fit scores alongside matched and missing skills, and live PDF uploads stay strictly in memory.

### Credits

- Wai Soon Tee designed and implemented the end-to-end system: dataset download (`01_download_data.py`), multi-core preprocessing and O(N) skill extraction (`02_preprocess.py`, `src/text_utils.py`), classifier tuning and hybrid job indexing (`03_train_and_eval.py`, `src/matcher.py`), evaluation charts (`04_make_charts.py`), the Flask web app and interactive presentation (`app.py`, templates, and scripts), live demo, and final report.
- Adarsh Singh, Ava Fojt, and Darius Sheppard participated in initial CMPSC 445 proposal planning.

### Incorporation of proposal presentation feedback

Four engineering changes were made between the proposal and the final implementation:

1. Expanded skill extraction beyond software engineering. Proposal examples focused on Python and SQL. Because the Resume Dataset spans 24 fields, I expanded `SKILL_PHRASES` to 104 canonical skills across healthcare, finance, accounting, HR, legal, engineering, design, and trades, matching skills on 99.4% of resumes.
2. Validated hybrid ranking against pure cosine matching. I combined TF-IDF cosine similarity with skill overlap and calibrated Linear SVM probabilities, measured a 13.4-point gain in MRR@5, and added a live toggle in the web app to compare both modes directly.
3. Addressed class imbalance explicitly. I tuned `class_weight="balanced"` on validation Macro-F1 and generated per-class F1 plots to show both top-performing classes and rare-class errors.
4. Enforced in-memory PDF privacy. Uploaded PDFs parse through `pypdf` on `io.BytesIO` streams and pass through `strip_pii()` before TF-IDF feature extraction.

### Acknowledgment

Thanks to Dr. Meng Su, instructor for CMPSC 445, for guidance on experimental design and evaluation, the Kaggle dataset publishers (`arshkon` and `snehaanbhawal`), and the maintainers of scikit-learn, NLTK, pandas, SciPy, and Flask.

### References

1. Joachims, T. (1998). Text categorization with Support Vector Machines: Learning with many relevant features. *Proceedings of the 10th European Conference on Machine Learning (ECML-98)*, pp. 137-142.
2. Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management*, 24(5), pp. 513-523.
3. Manning, C. D., Raghavan, P., & Schuetze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press.
4. Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, pp. 2825-2830.
5. Kon, A. (`arshkon`). (2024). LinkedIn Job Postings (2023-2024). Kaggle dataset. https://www.kaggle.com/datasets/arshkon/linkedin-job-postings
6. Bhawal, S. (`snehaanbhawal`). (2021). Resume Dataset. Kaggle dataset. https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset
