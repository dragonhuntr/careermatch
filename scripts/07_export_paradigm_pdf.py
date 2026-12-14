"""Step 7: Export the Paradigm web presentation as a static, upload-ready 16:9 PDF.

Removes all interactive elements (buttons, tabs, sliders, textareas, bottom controls,
and speaker script sidebar) while preserving the exact Paradigm Serif + SemiMono styling,
charts, code snippets, and live-demo results.
"""

from __future__ import annotations

import base64
import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
CHARTS = ROOT / "charts"
FONTS = ROOT / "static" / "fonts" / "paradigm"
OUT_PDF = ROOT / "CareerMatch_Final_Presentation.pdf"
TMP_HTML = ROOT / "data" / "_paradigm_static_slides.html"


def _b64_data_uri(path: Path, mime: str) -> str:
    raw = path.read_bytes()
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def _img(name: str) -> str:
    return _b64_data_uri(CHARTS / name, "image/png")


def build_html() -> str:
    eval_report = json.loads((ARTIFACTS / "eval_report.json").read_text())
    data_stats = json.loads((ARTIFACTS / "data_stats.json").read_text())

    best_name = eval_report["classification"]["best_model_name"]
    best_m = eval_report["classification"]["models"][best_name]
    models = eval_report["classification"]["models"]
    top_words = eval_report["classification"]["top_words_by_class"]
    rk = eval_report["ranking"]

    serif_reg = _b64_data_uri(FONTS / "ParadigmSerif-BetaRegular.woff2", "font/woff2")
    serif_ital = _b64_data_uri(FONTS / "ParadigmSerif-BetaRegularItalic.woff2", "font/woff2")
    semimono = _b64_data_uri(FONTS / "ParadigmSemiMonoBeta-Regular.woff2", "font/woff2")

    model_rows = []
    for name, m in models.items():
        hi = ' style="background:#f6f6f6;font-weight:600;"' if name == best_name else ""
        badge = ' <span class="pill-green">Selected</span>' if name == best_name else ""
        model_rows.append(
            f"<tr{hi}>"
            f"<td>{html.escape(name)}{badge}</td>"
            f"<td class='num'>{m['cv_macro_f1_mean']*100:.1f}% (std {m['cv_macro_f1_std']*100:.1f}%)</td>"
            f"<td class='num'>{m['test_accuracy']*100:.1f}%</td>"
            f"<td class='num'>{m['test_macro_f1']*100:.1f}%</td>"
            f"<td class='num'>{m['test_weighted_f1']*100:.1f}%</td>"
            f"</tr>"
        )

    kw_cats = [
        ("INFORMATION-TECHNOLOGY", "IT"),
        ("FINANCE", "Finance"),
        ("HEALTHCARE", "Healthcare"),
        ("ENGINEERING", "Engineering"),
        ("HR", "HR"),
        ("ACCOUNTANT", "Accountant"),
        ("TEACHER", "Teacher"),
        ("CHEF", "Chef"),
    ]
    kw_rows = []
    for key, label in kw_cats:
        terms = ", ".join(top_words.get(key, [])[:6])
        kw_rows.append(
            f"<tr><td style='width:120px;font-weight:600;'>{html.escape(label)}</td>"
            f"<td>{html.escape(terms)}</td></tr>"
        )

    slides = [
        # 1. Cover
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h1 class="cover-title">CareerMatch</h1>
            <p class="cover-sub">Resume classification, job ranking across {data_stats['jobs']['clean_count']:,} LinkedIn postings, and skill gap analysis.</p>
            <div class="grid-4" style="margin-bottom:34px;">
              <div class="stat"><div class="label">LinkedIn jobs indexed</div><div class="big-num">{data_stats['jobs']['clean_count']:,}</div></div>
              <div class="stat"><div class="label">Linear SVM test accuracy</div><div class="big-num">{best_m['test_accuracy']*100:.1f}%</div></div>
              <div class="stat"><div class="label">Hybrid ranker MRR@5</div><div class="big-num">{rk['hybrid_mrr_at_5']*100:.1f}%</div></div>
              <div class="stat"><div class="label">Live query latency</div><div class="big-num">&lt; 200 ms</div></div>
            </div>
            <div style="font-size:17px;">Wai Soon Tee</div>
          </div>
          <div class="slide-num">1 / 16</div>
        </section>
        """,
        # 2. Outline
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Outline</h2>
            <div class="panel" style="padding:0;">
              <table class="table">
                <tbody>
                  <tr><td class="idx">01</td><td class="outline-name">Problem statement</td></tr>
                  <tr><td class="idx">02</td><td class="outline-name">Data sources and exploration</td></tr>
                  <tr><td class="idx">03</td><td class="outline-name">Technical approach and results</td></tr>
                  <tr><td class="idx">04</td><td class="outline-name">Live demonstration</td></tr>
                  <tr><td class="idx">05</td><td class="outline-name">Assessment and improvements</td></tr>
                </tbody>
              </table>
            </div>
          </div>
          <div class="slide-num">2 / 16</div>
        </section>
        """,
        # 3. Problem statement (Overview)
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Problem statement</h2>
            <div class="grid-2">
              <div class="panel">
                <h3>The problem</h3>
                <ul class="clean-list">
                  <li>Job seekers send dozens of applications without knowing which roles fit their skills.</li>
                  <li>Recruiters and automated filters scan for exact keywords, screening out strong candidates when wording differs.</li>
                  <li>Reading long job descriptions one at a time takes hours and is easy to get wrong.</li>
                </ul>
              </div>
              <div class="panel">
                <h3>Our solution</h3>
                <ul class="clean-list">
                  <li>Compare a resume against 107,636 job postings using machine learning.</li>
                  <li>Extract key skills and experience, score how well each posting matches, and rank the best fits.</li>
                  <li>Show missing skills so applicants know what to improve and make first screening fairer and more transparent.</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-num">3 / 16</div>
        </section>
        """,
        # 4. Problem statement (Concrete Example)
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Problem statement: keyword ATS vs. CareerMatch</h2>
            <div class="grid-2">
              <div class="panel">
                <h3>Keyword ATS failure</h3>
                <p class="hint">Job posting asks for "Azure, C#, .NET Core, SQL Server"</p>
                <div class="code-chip" style="margin-bottom:14px;">"Developed ASP.NET and C# web apps with SQL stored procedures."</div>
                <span class="pill-red">Strict keyword filter flags missing "Azure" and rejects</span>
                <ul class="clean-list" style="margin-top:16px;">
                  <li>Applicants have to guess exact titles and phrases.</li>
                  <li>One missing keyword screens out a qualified candidate before a human reads the resume.</li>
                </ul>
              </div>
              <div class="panel">
                <h3>Same resume scored by CareerMatch</h3>
                <div class="sub-label">Matched skills on resume</div>
                <div class="pill-row">
                  <span class="pill-green">.NET</span>
                  <span class="pill-green">C#</span>
                  <span class="pill-green">SQL</span>
                </div>
                <div class="sub-label">Skill gap to learn for this role</div>
                <div class="pill-row">
                  <span class="pill-red">Azure</span>
                </div>
                <span class="pill-green">77% match, ranked #1 of 107,636 jobs</span>
                <ul class="clean-list" style="margin-top:16px;">
                  <li>24-class Linear SVM predicts Information Technology.</li>
                  <li>Hybrid ranker combines wording, skills, and field fit.</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-num">4 / 16</div>
        </section>
        """,
        # 5. Data sources and preprocessing
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Data sources and preprocessing</h2>
            <div class="panel" style="padding:0;margin-bottom:16px;">
              <table class="table">
                <thead>
                  <tr><th>Dataset</th><th>License</th><th>Raw size</th><th>After cleaning</th><th>Role</th></tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>LinkedIn Job Postings</strong></td>
                    <td>CC BY-SA 4.0 (coursework only)</td>
                    <td>123,849 rows, 531 MB</td>
                    <td class="num">107,636 unique jobs</td>
                    <td>Ranking pool (16,015 reposts &amp; 70.9% missing salary dropped)</td>
                  </tr>
                  <tr>
                    <td><strong>Resume Dataset</strong></td>
                    <td>CC0 Public Domain</td>
                    <td>2,484 rows, 113 MB</td>
                    <td class="num">2,481 resumes (24 classes)</td>
                    <td>Stratified 70 / 15 / 15 train, val, test splits</td>
                  </tr>
                  <tr>
                    <td><strong>User PDF Upload</strong></td>
                    <td>User owned</td>
                    <td>1 file per request</td>
                    <td class="num">In RAM only</td>
                    <td>Parsed with pypdf, never written to disk</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="grid-2">
              <div class="panel">
                <h3>Raw vs. cleaned example</h3>
                <div class="code-chip" style="margin-bottom:8px;">Raw: "DATABASE PROGRAMMER (.NET) dev@example.com (555) 234-9876. Built C#, ASP.NET, HTML5, JavaScript, and SQL Server web apps at https://portfolio.dev."</div>
                <div class="code-chip" style="margin-bottom:10px;">Clean: "database programmer net built c# asp.net html5 javascript sql server web apps"</div>
                <div class="pill-row" style="margin-bottom:0;">
                  <span class="pill-green">.NET</span><span class="pill-green">C#</span><span class="pill-green">HTML/CSS</span><span class="pill-green">JavaScript</span><span class="pill-green">SQL</span>
                </div>
              </div>
              <div class="panel">
                <h3>In-memory PII sanitization</h3>
                <div class="code-file">src/text_utils.py</div>
                <pre class="code-block">def strip_pii(text: str) -&gt; str:
    text = _EMAIL_RE.sub(" ", text)
    text = _PHONE_RE.sub(" ", text)
    return _URL_RE.sub(" ", text)

def extract_text_from_pdf(file_bytes: bytes) -&gt; str:
    reader = PdfReader(io.BytesIO(file_bytes))
    return "\\n".join(p.extract_text() or "" for p in reader.pages)</pre>
              </div>
            </div>
          </div>
          <div class="slide-num">5 / 16</div>
        </section>
        """,
        # 6. EDA 1
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Exploratory data analysis: resume class balance</h2>
            <div class="chart-frame"><img src="{_img('01_eda_resume_categories.png')}" /></div>
            <p class="caption">2,481 clean resumes across 24 categories. Automobile (36) and BPO (22) form a small tail, so Macro-F1 is reported alongside Accuracy.</p>
          </div>
          <div class="slide-num">6 / 16</div>
        </section>
        """,
        # 7. EDA 2
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Exploratory data analysis: LinkedIn postings and skills</h2>
            <div class="chart-frame"><img src="{_img('02_eda_jobs_cleaning_and_skills.png')}" /></div>
            <p class="caption">123,849 raw postings drop to 107,636 unique jobs after removing 16,015 reposts. Canonical skill extraction covers 99.4% of resumes and 94.7% of jobs.</p>
          </div>
          <div class="slide-num">7 / 16</div>
        </section>
        """,
        # 8. Technical approach
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Technical approach</h2>
            <div class="grid-2">
              <div class="panel">
                <h3>Research justification</h3>
                <ul class="clean-list">
                  <li>Sublinear TF-IDF with unigrams and bigrams captures phrases and dampens repeated keywords (Salton and Buckley, 1988; Manning et al., 2008).</li>
                  <li>Linear SVM with Platt calibration separates 20,000 sparse text features without overfitting (Joachims, 1998).</li>
                  <li>Balanced class weights compensate for the 22 to 120 class imbalance.</li>
                  <li>Stack: Python, scikit-learn, SciPy CSR, NLTK, Flask, pypdf.</li>
                </ul>
              </div>
              <div class="panel">
                <h3>Hybrid scoring: 65% Cosine + 20% Skills + 15% SVM</h3>
                <div class="code-file">src/matcher.py</div>
                <pre class="code-block">q_vec = self.ranker_vectorizer.transform([cleaned]).astype(np.float32)
cos_scores = (self.job_tfidf @ q_vec.T).toarray().ravel()

# Shortlist top 200 across 107,636 postings in O(N)
cand_idx = np.argpartition(cos_scores, -200)[-200:]
cos_norm = np.clip(cos_scores[cand_idx] / 0.45, 0.0, 1.0)
cat_align = best_proba[self.job_cat_indices[cand_idx]]

final_scores = 0.65 * cos_norm + 0.20 * skill_scores + 0.15 * cat_align</pre>
              </div>
            </div>
          </div>
          <div class="slide-num">8 / 16</div>
        </section>
        """,
        # 9. Difficulties encountered
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Difficulties encountered</h2>
            <div class="grid-3" style="margin-bottom:16px;">
              <div class="panel">
                <div class="big-num">154x</div>
                <h3>Regex backtracking at 107K scale</h3>
                <ul class="clean-list" style="font-size:14.5px;">
                  <li>104-skill regex took 23.1s per 1,000 jobs (41 min projected).</li>
                  <li>O(N) 1-, 2-, 3-gram hash tables + 8 cores cut it to 0.15s (55.1s total).</li>
                </ul>
              </div>
              <div class="panel">
                <div class="big-num">+16.4 pts</div>
                <h3>24-class imbalance</h3>
                <ul class="clean-list" style="font-size:14.5px;">
                  <li>BPO (22) and Automobile (36) failed under Naive Bayes.</li>
                  <li>Balanced Linear SVM lifted test Macro-F1 from 54.5% to 70.9%.</li>
                </ul>
              </div>
              <div class="panel">
                <div class="big-num">10x faster</div>
                <h3>Flask cold-start latency</h3>
                <ul class="clean-list" style="font-size:14.5px;">
                  <li>Lazy NLTK WordNet load spiked the first query to 1,990 ms.</li>
                  <li>Startup warmup + float32 CSR kept queries under 200 ms.</li>
                </ul>
              </div>
            </div>
            <div class="panel" style="padding:14px 18px;">
              <div class="code-file">src/text_utils.py (O(N) canonical skill extractor)</div>
              <pre class="code-block">def extract_skills(text: str) -&gt; list[str]:
    tokens = [t.rstrip(".,;:") for t in _SKILL_TOKEN_RE.findall(text.lower())]
    found: set[str] = set()
    for i, tok in enumerate(tokens):
        if tok in _UNIGRAM_SKILLS: found.add(_UNIGRAM_SKILLS[tok])
        if i + 1 &lt; len(tokens) and (tok, tokens[i + 1]) in _BIGRAM_SKILLS:
            found.add(_BIGRAM_SKILLS[(tok, tokens[i + 1])])
        if i + 2 &lt; len(tokens) and (tok, tokens[i + 1], tokens[i + 2]) in _TRIGRAM_SKILLS:
            found.add(_TRIGRAM_SKILLS[(tok, tokens[i + 1], tokens[i + 2])])
    return sorted(found)</pre>
            </div>
          </div>
          <div class="slide-num">9 / 16</div>
        </section>
        """,
        # 10. Classification benchmark
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Classification benchmark</h2>
            <div class="grid-2" style="grid-template-columns:1.15fr 1fr;align-items:start;">
              <div class="chart-frame"><img src="{_img('03_model_comparison.png')}" /></div>
              <div>
                <div class="panel" style="padding:0;margin-bottom:14px;">
                  <table class="table">
                    <thead>
                      <tr><th>Model</th><th>5-Fold CV</th><th>Acc</th><th>Macro-F1</th><th>W-F1</th></tr>
                    </thead>
                    <tbody>{''.join(model_rows)}</tbody>
                  </table>
                </div>
                <div class="stat">
                  <div class="label">Held-out test error estimate (n = 373)</div>
                  <div style="font-family:var(--font-family-semi-mono);font-size:13px;line-height:1.5;">
                    Linear SVM 95% confidence interval: 69.3% to 78.2% accuracy (generalization error 26.3% plus or minus 4.5%). Tuned on validation split; test set evaluated once.
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div class="slide-num">10 / 16</div>
        </section>
        """,
        # 11. Ranking and interpretability
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Ranking and interpretability</h2>
            <div class="grid-2" style="grid-template-columns:1.05fr 1fr;align-items:start;">
              <div class="chart-frame"><img src="{_img('06a_ranking_bar.png')}" /></div>
              <div class="panel" style="padding:0;">
                <table class="table">
                  <thead><tr><th>Category</th><th>Top learned Logistic Regression TF-IDF terms</th></tr></thead>
                  <tbody>{''.join(kw_rows)}</tbody>
                </table>
              </div>
            </div>
          </div>
          <div class="slide-num">11 / 16</div>
        </section>
        """,
        # 12. Live demonstration (static native Paradigm snapshot)
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Live demonstration</h2>
            <div class="grid-3" style="margin-bottom:14pt;">
              <div class="stat">
                <div class="label">Best matching field (Linear SVM)</div>
                <div class="demo-kpi">Information Technology</div>
                <div class="demo-sub">47.6% calibrated confidence (24 classes)</div>
              </div>
              <div class="stat">
                <div class="label">Skills extracted from resume</div>
                <div class="demo-kpi">10 canonical skills</div>
                <div class="demo-sub">.NET, C#, C++, SQL, Java, JavaScript, Git, Agile</div>
              </div>
              <div class="stat">
                <div class="label">Top missing skill and latency</div>
                <div class="demo-kpi">Azure</div>
                <div class="demo-sub">107,636 LinkedIn jobs ranked in 163.6 ms</div>
              </div>
            </div>
            <div class="grid-2" style="grid-template-columns:1.18fr 1fr;align-items:stretch;">
              <div class="panel" style="padding:12pt 14pt;">
                <h3 style="margin-bottom:8pt;">Top 5 ranked LinkedIn matches (held-out .NET resume)</h3>
                <div class="demo-list">
                  <div class="demo-row demo-row-active">
                    <span class="demo-rank">#1</span>
                    <div class="demo-meta">
                      <div class="demo-job">Dotnet Developer</div>
                      <div class="demo-co">TEKGENCE INC · Jersey City, NJ · Full-time</div>
                    </div>
                    <span class="pill-green">77% match</span>
                  </div>
                  <div class="demo-row">
                    <span class="demo-rank">#2</span>
                    <div class="demo-meta">
                      <div class="demo-job">.Net Full Stack Engineers</div>
                      <div class="demo-co">Concept Software &amp; Services INC · Dallas, TX · Contract</div>
                    </div>
                    <span class="pill-neutral">75% match</span>
                  </div>
                  <div class="demo-row">
                    <span class="demo-rank">#3</span>
                    <div class="demo-meta">
                      <div class="demo-job">Software Engineer</div>
                      <div class="demo-co">CNA Search · Atlanta Metropolitan Area · Full-time</div>
                    </div>
                    <span class="pill-neutral">73% match</span>
                  </div>
                  <div class="demo-row">
                    <span class="demo-rank">#4</span>
                    <div class="demo-meta">
                      <div class="demo-job">Sr. .Net Developer</div>
                      <div class="demo-co">Mphasis · New Jersey, United States · Full-time</div>
                    </div>
                    <span class="pill-neutral">72% match</span>
                  </div>
                  <div class="demo-row">
                    <span class="demo-rank">#5</span>
                    <div class="demo-meta">
                      <div class="demo-job">.Net Developer</div>
                      <div class="demo-co">Tech Mahindra · Redmond, WA · Missing: Azure</div>
                    </div>
                    <span class="pill-neutral">72% match</span>
                  </div>
                </div>
              </div>
              <div class="panel" style="padding:12pt 14pt;">
                <h3 style="margin-bottom:4pt;">#1 Dotnet Developer</h3>
                <div class="hint" style="margin-bottom:10pt;">TEKGENCE INC · Jersey City, NJ · 77.4% hybrid score</div>
                <div class="bar-group">
                  <div class="bar-head"><span>Resume wording (65% weight)</span><span>77%</span></div>
                  <div class="bar-track"><div class="bar-fill" style="width:77%;"></div></div>
                </div>
                <div class="bar-group">
                  <div class="bar-head"><span>Matching skills (20% weight)</span><span>100%</span></div>
                  <div class="bar-track"><div class="bar-fill" style="width:100%;"></div></div>
                </div>
                <div class="bar-group">
                  <div class="bar-head"><span>Career field fit (15% weight)</span><span>48%</span></div>
                  <div class="bar-track"><div class="bar-fill" style="width:48%;"></div></div>
                </div>
                <div class="sub-label" style="margin-top:12pt;">Matched skills on resume</div>
                <div class="pill-row">
                  <span class="pill-green">.NET</span>
                  <span class="pill-green">C#</span>
                  <span class="pill-green">SQL</span>
                </div>
                <div class="sub-label">Skill gap across top 5 roles</div>
                <div class="pill-row" style="margin-bottom:0;">
                  <span class="pill-red">Azure (flagged on #5 Tech Mahindra)</span>
                </div>
              </div>
            </div>
          </div>
          <div class="slide-num">12 / 16</div>
        </section>
        """,
        # 13. Assessment: strengths
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Assessment: strengths and positive examples</h2>
            <div class="grid-2" style="grid-template-columns:1.3fr 1fr;align-items:start;">
              <div class="chart-frame"><img src="{_img('05_per_class_f1.png')}" /></div>
              <div class="panel">
                <h3>Where CareerMatch works well</h3>
                <ul class="clean-list" style="font-size:16px;">
                  <li>HR reached 91.4% F1 with 100% test recall.</li>
                  <li>Construction and Aviation both reached 88.9% F1.</li>
                  <li>Information Technology reached 85.7% F1 with 100% recall.</li>
                  <li>Accountant ranking improved Precision@5 from 0.60 (cosine) to 1.00 (hybrid).</li>
                  <li>The held-out .NET resume matched 10 of 10 relevant roles and flagged Azure as missing.</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-num">13 / 16</div>
        </section>
        """,
        # 14. Assessment: failure modes
        f"""
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Assessment: failure modes and negative examples</h2>
            <div class="grid-2" style="grid-template-columns:1.2fr 1fr;align-items:start;">
              <div class="chart-frame"><img src="{_img('04_confusion_matrix.png')}" /></div>
              <div class="panel">
                <h3>Negative examples</h3>
                <ul class="clean-list" style="font-size:16px;">
                  <li>BPO (22 total) and Automobile (36 total) dropped to 50% F1 due to low sample counts.</li>
                  <li>22% of Finance resumes were predicted as Accountant, and Apparel overlapped with Designer.</li>
                  <li>A hospital dietary resume labeled Healthcare was predicted as Chef because it focused on food preparation.</li>
                  <li>Agriculture and Advocate scored 0.00 Precision@5 on sample test resumes due to LinkedIn domain skew and mixed Advocate labels.</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-num">14 / 16</div>
        </section>
        """,
        # 15. Potential improvements
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Potential improvements</h2>
            <div class="grid-2">
              <div class="panel">
                <h3>Dense semantic embeddings and FAISS</h3>
                <p class="body-p">Replace TF-IDF retrieval with Sentence-BERT (all-MiniLM-L6-v2) so synonyms and paraphrased work history match.</p>
              </div>
              <div class="panel">
                <h3>Multi-label career categories</h3>
                <p class="body-p">Allow resumes to hold overlapping domains such as Finance and Accountant instead of a single label.</p>
              </div>
              <div class="panel">
                <h3>NER skill extraction and class balancing</h3>
                <p class="body-p">Replace the fixed 104-skill list with a lightweight NER model and collect more resumes for BPO and Automobile.</p>
              </div>
              <div class="panel">
                <h3>Live job feed and seniority parsing</h3>
                <p class="body-p">Replace the 2023 to 2024 Kaggle snapshot with a licensed live feed and parse years of experience separately.</p>
              </div>
            </div>
          </div>
          <div class="slide-num">15 / 16</div>
        </section>
        """,
        # 16. Conclusion and references
        """
        <section class="slide">
          <div class="slide-inner">
            <h2 class="slide-title">Conclusion and references</h2>
            <div class="grid-2">
              <div class="panel">
                <h3>Headline results</h3>
                <ul class="clean-list">
                  <li>Linear SVM reached 73.7% accuracy and 70.9% Macro-F1, beating Naive Bayes by 16.4 percentage points.</li>
                  <li>The hybrid ranker lifted MRR@5 from 48.9% to 62.3% across 107,636 jobs.</li>
                  <li>The live PDF demo runs in under 200 ms and stores zero uploads.</li>
                </ul>
              </div>
              <div class="panel">
                <h3>References</h3>
                <ul class="clean-list" style="font-size:15px;">
                  <li>Joachims (1998). Text categorization with SVMs. ECML-98, pp. 137-142.</li>
                  <li>Salton &amp; Buckley (1988). Term-weighting in retrieval. IPM, 24(5).</li>
                  <li>Manning, Raghavan, &amp; Schuetze (2008). Intro to Information Retrieval.</li>
                  <li>Pedregosa et al. (2011). Scikit-learn: ML in Python. JMLR, 12.</li>
                  <li>Kaggle: arshkon/linkedin-job-postings; snehaanbhawal/resume-dataset.</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-num">16 / 16</div>
        </section>
        """,
    ]

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: "Paradigm Serif";
    src: url("{serif_reg}") format("woff2");
    font-style: normal;
    font-weight: 400;
  }}
  @font-face {{
    font-family: "Paradigm Serif";
    src: url("{serif_ital}") format("woff2");
    font-style: italic;
    font-weight: 400;
  }}
  @font-face {{
    font-family: "Paradigm SemiMono";
    src: url("{semimono}") format("woff2");
    font-style: normal;
    font-weight: 400;
  }}
  @page {{
    size: 13.333in 7.5in;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  :root {{
    --font-family-serif: "Paradigm Serif", Georgia, serif;
    --font-family-semi-mono: "Paradigm SemiMono", Menlo, monospace;
    --color-text-default: #000000;
    --color-text-muted: #666666;
    --color-border-default: #dddddd;
    --color-surface-default: #ffffff;
    --color-surface-subtle: #f6f6f6;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: var(--font-family-serif);
    color: var(--color-text-default);
    background: #ffffff;
    -webkit-font-smoothing: antialiased;
  }}
  .slide {{
    position: relative;
    width: 13.333in;
    height: 7.5in;
    padding: 0.48in 0.65in 0.55in;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    background: #ffffff;
  }}
  .slide:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
  .slide-inner {{
    width: 100%;
    margin: auto 0;
  }}
  .slide-num {{
    position: absolute;
    right: 0.65in;
    bottom: 0.25in;
    font-family: var(--font-family-semi-mono);
    font-size: 10.5pt;
    color: #777777;
  }}
  .cover-title {{
    font-family: var(--font-family-serif);
    font-size: 62pt;
    font-weight: 400;
    letter-spacing: -0.03em;
    line-height: 1.02;
    margin: 0 0 14pt;
  }}
  .cover-sub {{
    font-size: 19pt;
    line-height: 1.38;
    color: var(--color-text-muted);
    margin: 0 0 30pt;
    max-width: 8.6in;
  }}
  .slide-title {{
    font-family: var(--font-family-serif);
    font-size: 29pt;
    font-weight: 400;
    letter-spacing: -0.02em;
    line-height: 1.12;
    margin: 0 0 18pt;
    padding-bottom: 10pt;
    border-bottom: 1px solid var(--color-border-default);
  }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18pt; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14pt; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12pt; }}
  .panel, .stat {{
    border: 1px solid var(--color-border-default);
    background: #ffffff;
    padding: 16pt 18pt;
  }}
  .stat {{
    background: var(--color-surface-subtle);
    padding: 14pt 16pt;
  }}
  .stat .label {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.5pt;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--color-text-muted);
    margin-bottom: 6pt;
  }}
  .big-num {{
    font-family: var(--font-family-semi-mono);
    font-size: 26pt;
    letter-spacing: -0.03em;
    line-height: 1.1;
    margin-bottom: 6pt;
  }}
  .panel h3 {{
    font-family: var(--font-family-serif);
    font-size: 16.5pt;
    font-weight: 400;
    margin: 0 0 8pt;
  }}
  .hint {{
    font-family: var(--font-family-semi-mono);
    font-size: 9.5pt;
    color: var(--color-text-muted);
    margin: 0 0 10pt;
  }}
  .body-p {{
    font-size: 13.5pt;
    color: #333333;
    line-height: 1.48;
    margin: 0;
  }}
  .clean-list {{
    list-style: none;
    padding: 0;
    margin: 6pt 0 0;
    display: flex;
    flex-direction: column;
    gap: 9pt;
    font-size: 13.5pt;
    line-height: 1.42;
  }}
  .clean-list li {{
    padding-left: 14pt;
    position: relative;
  }}
  .clean-list li::before {{
    content: "";
    width: 5pt;
    height: 5pt;
    background: #00ff00;
    border: 0.8pt solid #000000;
    position: absolute;
    left: 0;
    top: 6pt;
  }}
  .table {{
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-family-semi-mono);
    font-size: 9.5pt;
  }}
  .table th, .table td {{
    text-align: left;
    padding: 8pt 11pt;
    border-bottom: 1px solid var(--color-border-default);
  }}
  .table th {{
    font-size: 8.5pt;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--color-text-muted);
  }}
  .table td.num {{ font-variant-numeric: tabular-nums; }}
  .table td.idx {{ width: 58pt; color: var(--color-text-muted); padding: 14pt 16pt; }}
  .table td.outline-name {{ font-family: var(--font-family-serif); font-size: 19pt; padding: 14pt 16pt; }}
  .sub-label {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.5pt;
    color: var(--color-text-muted);
    margin: 8pt 0 5pt;
  }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 5pt; margin-bottom: 10pt; }}
  .pill-green, .pill-red {{
    font-family: var(--font-family-semi-mono);
    font-size: 9pt;
    padding: 2.5pt 7pt;
    display: inline-block;
  }}
  .pill-green {{
    background: #00ff00;
    color: #000000;
    border: 0.8pt solid #000000;
  }}
  .pill-red {{
    background: #fdecec;
    color: #b91c1c;
    border: 0.8pt solid #e04545;
  }}
  .code-chip {{
    font-family: var(--font-family-semi-mono);
    font-size: 9.2pt;
    background: var(--color-surface-subtle);
    border: 1px solid var(--color-border-default);
    padding: 8pt 10pt;
    line-height: 1.48;
  }}
  .code-file {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.5pt;
    color: var(--color-text-muted);
    margin-bottom: 5pt;
  }}
  .code-block {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.8pt;
    line-height: 1.45;
    background: #0d0d0d;
    color: #f0f0f0;
    padding: 9pt 11pt;
    margin: 0;
    white-space: pre-wrap;
  }}
  .chart-frame {{
    border: 1px solid var(--color-border-default);
    background: #ffffff;
    padding: 10pt;
    display: flex;
    justify-content: center;
    align-items: center;
  }}
  .chart-frame img {{
    max-width: 100%;
    max-height: 4.85in;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
  }}
  .caption {{
    font-family: var(--font-family-semi-mono);
    font-size: 9.5pt;
    color: var(--color-text-muted);
    text-align: center;
    margin: 10pt 0 0;
  }}
  .demo-kpi {{
    font-family: var(--font-family-serif);
    font-size: 18pt;
    line-height: 1.15;
    margin-bottom: 4pt;
  }}
  .demo-sub {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.5pt;
    color: var(--color-text-muted);
    line-height: 1.35;
  }}
  .demo-list {{
    display: flex;
    flex-direction: column;
    gap: 6pt;
  }}
  .demo-row {{
    display: flex;
    align-items: center;
    gap: 10pt;
    padding: 7pt 9pt;
    border: 1px solid var(--color-border-default);
    background: #ffffff;
  }}
  .demo-row-active {{
    background: var(--color-surface-subtle);
    border-color: #000000;
  }}
  .demo-rank {{
    font-family: var(--font-family-semi-mono);
    font-size: 9.5pt;
    color: var(--color-text-muted);
    width: 22pt;
    flex-shrink: 0;
  }}
  .demo-meta {{
    flex: 1;
    min-width: 0;
  }}
  .demo-job {{
    font-family: var(--font-family-serif);
    font-size: 12.5pt;
    line-height: 1.2;
  }}
  .demo-co {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.2pt;
    color: var(--color-text-muted);
    margin-top: 2pt;
  }}
  .pill-neutral {{
    font-family: var(--font-family-semi-mono);
    font-size: 8.8pt;
    padding: 2.5pt 7pt;
    background: var(--color-surface-subtle);
    border: 0.8pt solid var(--color-border-default);
    color: #000000;
    flex-shrink: 0;
  }}
  .bar-group {{
    margin-bottom: 9pt;
  }}
  .bar-head {{
    display: flex;
    justify-content: space-between;
    font-family: var(--font-family-semi-mono);
    font-size: 8.8pt;
    margin-bottom: 4pt;
  }}
  .bar-track {{
    width: 100%;
    height: 7pt;
    background: #ececec;
    border: 0.6pt solid #cccccc;
  }}
  .bar-fill {{
    height: 100%;
    background: #000000;
  }}
</style>
</head>
<body>
{''.join(slides)}
</body>
</html>
"""


def main() -> None:
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)
    TMP_HTML.write_text(build_html(), encoding="utf-8")

    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUT_PDF}",
            TMP_HTML.as_uri(),
        ],
        check=True,
    )
    print(f"Exported 16-page static Paradigm PDF to {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
