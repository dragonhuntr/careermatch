const slides = Array.from(document.querySelectorAll(".slide"));
const progressFill = document.getElementById("progress-fill");
const slideCounter = document.getElementById("slide-counter");
const dotsWrap = document.getElementById("slide-dots");
const scriptSidebar = document.getElementById("script-sidebar");
const scriptSlideLabel = document.getElementById("script-slide-label");
const scriptPace = document.getElementById("script-pace");
const scriptBody = document.getElementById("script-body");
const timerEl = document.getElementById("deck-timer");
const toastEl = document.getElementById("toast");

const SLIDE_SCRIPTS = [
  {
    pace: "Target: ~0.5 min (01:00 / 27:00)",
    blocks: [
      { type: "p", text: "Hi everyone, my name is Wai Soon Tee, and today I am presenting CareerMatch for CMPSC 445." },
      { type: "p", text: "CareerMatch is an end-to-end machine learning web app that takes a candidate's resume, classifies their career field across 24 categories, ranks over 107,000 deduplicated LinkedIn job postings, and explains exactly which skills matched and which ones are missing." },
      { type: "p", text: "Here is the headline snapshot: 107,636 unique LinkedIn jobs indexed, 73.7% test accuracy with Linear SVM, 62.3% MRR@5 from our hybrid ranker, and live queries under 200 milliseconds." },
    ],
  },
  {
    pace: "Target: ~0.5 min (01:30 / 27:00)",
    blocks: [
      { type: "p", text: "Here is the outline of what I will cover today. First, the problem statement and how we framed resume matching as a machine learning pipeline." },
      { type: "p", text: "Second, our two Kaggle datasets, how we cleaned and anonymized them, and what we found during exploratory data analysis." },
      { type: "p", text: "Third, our technical approach, external research justifications, the three real engineering bottlenecks we solved, and our held-out classification and ranking benchmarks." },
      { type: "p", text: "Fourth, a live interactive demonstration against all 107,636 LinkedIn jobs including a live PDF upload." },
      { type: "p", text: "Finally, an honest assessment covering both our strongest wins and our failure modes, plus concrete upgrades for production." },
    ],
  },
  {
    pace: "Target: ~2.5 min (04:00 / 27:00)",
    blocks: [
      { type: "p", text: "Let's start with the problem statement. Job seekers often send out dozens of applications without knowing which roles actually fit their skills. Most resumes are never read closely because recruiters and automated filters scan for exact keywords, so a strong candidate can get screened out just because their wording does not match the posting." },
      { type: "p", text: "On the other side, applicants have to read long job descriptions one at a time to judge whether they qualify, which takes a lot of time and is easy to get wrong." },
      { type: "p", text: "Our project builds a web app that compares a resume against 107,636 job postings using machine learning. It extracts key skills and experience, scores how well each posting matches, ranks the best fits, and shows which skills are missing so users know what to improve and the first screening step is fairer and more transparent." },
      { type: "cue", text: "CLICK TAB: Keyword ATS failure, then CareerMatch ML" },
      { type: "p", text: "Here is a concrete example. A posting asks for Azure, C#, .NET Core, and SQL Server, while the candidate writes 'Developed ASP.NET and C# web apps with SQL stored procedures.' A strict keyword filter flags Azure missing and rejects them." },
      { type: "p", text: "CareerMatch frames this as two ML tasks: 24-class supervised classification plus hybrid ranking across 107,636 LinkedIn jobs. It matches .NET, C#, and SQL, ranks the Dotnet Developer role number 1 at 77%, and clearly highlights Azure as the one skill gap to learn." },
    ],
  },
  {
    pace: "Target: ~3.0 min (06:30 / 27:00)",
    blocks: [
      { type: "p", text: "Next, let's talk about where the data came from and how we handled privacy. We used two public Kaggle datasets downloaded programmatically with the kagglehub API in scripts/01_download_data.py. We did zero web scraping ourselves." },
      { type: "p", text: "First is the LinkedIn Job Postings dataset by arshkon, which is 531 megabytes across 11 relational CSV files with 123,849 raw postings. It carries a CC BY-SA 4.0 license, and since the text originally came from LinkedIn pages, we use it strictly for non-commercial coursework and never redistribute the raw CSVs." },
      { type: "p", text: "Second is the Resume Dataset by snehaanbhawal, which is 113 megabytes and CC0 public domain, containing 2,484 resumes labeled across 24 career categories. After dropping 3 duplicates and near-empty rows, we kept 2,481 clean resumes and split them 70% train, 15% validation, and 15% held-out test using stratified sampling before any tuning." },
      { type: "p", text: "Third is the live user upload in the web app. Any PDF you upload is read into an in-memory BytesIO buffer with pypdf, stripped of contact info, scored, and immediately discarded. Nothing ever touches disk." },
      { type: "cue", text: "CLICK BUTTON: Clean (on Raw input panel)" },
      { type: "p", text: "Down at the bottom, you can see our actual text cleaner running live through Flask. In the raw input box, we have an email address, a phone number, a portfolio URL, uppercase noise, and punctuation. When I click Clean, our pipeline strips all PII, lowercases and lemmatizes the tokens while preserving C# and .NET, and pulls out the canonical skills: .NET, C#, HTML/CSS, JavaScript, and SQL." },
      { type: "cue", text: "CLICK TAB: Code (on Cleaned output panel)" },
      { type: "p", text: "And if I flip to the Python code tab, this is the exact code from src/text_utils.py. strip_pii removes emails, phone numbers, and URLs with regex, and extract_text_from_pdf wraps the raw uploaded bytes in io.BytesIO so the file stays strictly in RAM." },
    ],
  },
  {
    pace: "Target: ~2.5 min (09:00 / 27:00)",
    blocks: [
      { type: "p", text: "Before training any models, we ran exploratory data analysis on both datasets. This first chart shows the class distribution across all 24 resume categories." },
      { type: "p", text: "Most categories sit nicely between 96 and 120 resumes, like Information Technology at 120, Business Development at 119, and Accountant, Engineering, and Chef at 118. The dashed orange line is the mean at 103 resumes." },
      { type: "p", text: "Look down at the red bars at the bottom: Automobile only has 36 resumes and BPO only has 22. That imbalance matters a lot. If we only reported raw Accuracy, a model could completely ignore small categories and still look good. That is why we chose Macro-F1, which weights all 24 categories equally, as our main selection metric." },
      { type: "cue", text: "CLICK TAB: LinkedIn funnel & top 15 skills" },
      { type: "p", text: "Switching to the LinkedIn postings EDA, on the left is our cleaning funnel. We started with 123,849 raw postings, joined four tables by job_id and company_id, and found 16,015 exact duplicate reposts. Dropping duplicates and 198 null or ultra-short postings left 107,636 unique jobs." },
      { type: "p", text: "We also checked missing values on every column and discovered that 70.9% of postings have no normalized salary. Rather than inventing noisy median salaries, we dropped salary from matching completely." },
      { type: "p", text: "On the right are the top 15 canonical skills extracted across all 107,636 postings. Notice it is not just software skills: you see Communication, Employee Relations, Customer Service, Excel, Patient Care, Nursing, and Accounting. Overall, our 104-skill taxonomy matches at least one skill on 99.4% of resumes and 94.7% of job postings." },
    ],
  },
  {
    pace: "Target: ~3.0 min (12:00 / 27:00)",
    blocks: [
      { type: "p", text: "Now let's get into the machine learning methods and the research behind them. Every choice in this pipeline is grounded in classic information retrieval and text classification research." },
      { type: "p", text: "For feature representation, we used sublinear TF-IDF with unigrams and bigrams, meaning single words and two-word phrases like 'machine learning' or 'financial analysis'. Following Salton and Buckley (1988) and Manning, Raghavan, and Schuetze (2008), sublinear scaling applies 1 plus log term frequency so a candidate repeating one buzzword twenty times cannot hijack the score." },
      { type: "p", text: "For supervised classification, we compared Naive Bayes, Cosine k-NN, Logistic Regression, and Linear SVM. Joachims (1998) demonstrated that Linear SVMs perform strongly on high-dimensional sparse text because document spaces with 20,000 features are mostly linearly separable and max-margin regularization avoids overfitting. We added class_weight='balanced' for the rare categories and wrapped LinearSVC in 3-fold Platt sigmoid calibration so it outputs smooth probabilities." },
      { type: "p", text: "On the right is our hybrid job ranking formula: 65% TF-IDF cosine similarity, 20% canonical skill overlap, and 15% Linear SVM category fit. Pure cosine similarity gets fooled by shared corporate boilerplate like 'managed teams and budgets', so adding skill overlap and field fit pushes true domain matches to the top." },
      { type: "cue", text: "DRAG SLIDERS slightly, then click 65 / 20 / 15 to reset" },
      { type: "p", text: "For example, if a job has 77% cosine similarity, 100% skill overlap, and 48% SVM fit, you can see how shifting weight toward skills or cosine changes the final match score, while our 65/20/15 balance gives 77.3%." },
      { type: "cue", text: "CLICK TAB: Python code (on Hybrid scoring panel)" },
      { type: "p", text: "Here is the exact runtime scoring code from src/matcher.py. We multiply our 107,636 by 25,000 float32 sparse CSR matrix by the query row, use numpy.argpartition to grab the top 200 candidates in O(N) time without sorting 107,000 floats, and compute the weighted hybrid score in one vectorized line." },
    ],
  },
  {
    pace: "Target: ~2.5 min (14:30 / 27:00)",
    blocks: [
      { type: "p", text: "We ran into three real engineering bottlenecks when scaling from small tests up to 107,636 LinkedIn postings, and each one gave us a measurable improvement." },
      { type: "p", text: "The biggest surprise was regex backtracking. Our first skill extractor combined all 104 skill regex patterns with lookbehinds into one big alternation regex. When I benchmarked it on just 1,000 postings, extract_skills took 23.1 seconds, which would have taken over 40 minutes for the full dataset." },
      { type: "p", text: "Instead of backtracking regexes, I switched to a single-pass tokenizer plus O(1) Python dictionary lookups over unigrams, bigrams, and trigrams, split across 8 CPU cores with ProcessPoolExecutor. That dropped extraction time from 23.1 seconds down to 0.15 seconds per 1,000 postings, a 154x speedup, finishing all 107,636 jobs in 55 seconds." },
      { type: "cue", text: "CLICK BUTTON: Code (below the three cards)" },
      { type: "p", text: "Here is that exact O(N) function in src/text_utils.py. It tokenizes once and checks three hash maps in a single linear loop." },
      { type: "cue", text: "CLICK BUTTON: Hide code" },
      { type: "p", text: "The second bottleneck was the 24-class imbalance. Unweighted Naive Bayes only got 54.5% test Macro-F1 because it under-predicted BPO and Automobile. Turning on class_weight='balanced' and tuning strictly on validation Macro-F1 lifted Linear SVM by 16.4 percentage points to 70.9%." },
      { type: "p", text: "The third bottleneck was cold-start latency in Flask. NLTK lazily loads WordNet on the first call, so our very first live query took almost 2 full seconds. Calling clean_text once during server startup plus storing the job matrix in float32 CSR brought live queries under 200 milliseconds." },
    ],
  },
  {
    pace: "Target: ~2.0 min (16:30 / 27:00)",
    blocks: [
      { type: "p", text: "Here are the classification results across all four models from our proposal. Remember, we tuned every model on the 372-resume validation set, verified stability with 5-fold stratified cross-validation, and touched the 373-resume held-out test set only once at the very end." },
      { type: "cue", text: "CLICK PILL: Naive Bayes" },
      { type: "p", text: "Starting with our Naive Bayes baseline at alpha equals 0.1, it gets 61.9% test accuracy and 54.5% Macro-F1. It is fast, but the independence assumption and class imbalance hurt its macro score." },
      { type: "cue", text: "CLICK PILL: Cosine k-NN" },
      { type: "p", text: "Cosine k-NN with k equals 15 and distance weighting actually scores slightly lower at 56.8% accuracy and 53.2% Macro-F1, showing that nearest neighbors struggle in 20,000-dimensional sparse text." },
      { type: "cue", text: "CLICK PILL: Logistic Regression" },
      { type: "p", text: "Moving to balanced Logistic Regression at C equals 10, performance jumps sharply to 73.5% accuracy and 70.4% Macro-F1, with a tight 0.9% CV standard deviation." },
      { type: "cue", text: "CLICK PILL: Linear SVM" },
      { type: "p", text: "And Linear SVM with C equals 2 and balanced weights wins across every metric: 73.7% test accuracy, 70.9% Macro-F1, 72.8% weighted F1, and only 1.1% standard deviation across 5 folds. With 373 test resumes, our 95% confidence interval for generalization accuracy is 69.3% to 78.2%, which means an estimated error rate of 26.3% plus or minus 4.5%." },
    ],
  },
  {
    pace: "Target: ~2.0 min (18:30 / 27:00)",
    blocks: [
      { type: "p", text: "Next, we tested whether combining our classifier and skill overlap with cosine similarity actually improves job ranking." },
      { type: "p", text: "We took a stratified sample of 48 held-out test resumes, two from every single one of the 24 categories, and ranked all 107,636 LinkedIn postings for each resume. On the left chart, Pure Cosine k-NN achieves 40.4% Precision@5 and 48.9% MRR@5. Our Hybrid ML ranker lifts Precision@5 to 47.9% and pushes MRR@5 up by 13.4 percentage points to 62.3%." },
      { type: "p", text: "On the right, we can also inspect interpretability directly from Logistic Regression's top positive TF-IDF weights across all 24 categories." },
      { type: "cue", text: "CLICK PILLS: Healthcare, IT, Chef, HR (one at a time)" },
      { type: "p", text: "For Accountant, it learns accountant, accounting, reconciliation, ledger, and financial statement. If I click Healthcare, we see healthcare, medical, patient, care, clinical, and physician. Clicking IT shows information technology, technology specialist, hardware, and network. Clicking Chef shows chef, kitchen, food, culinary, and menu. This sanity-check confirms the models are learning genuine domain concepts instead of dataset quirks." },
    ],
  },
  {
    pace: "Target: ~6.0 min (24:30 / 27:00) — TAKE YOUR TIME HERE",
    blocks: [
      { type: "p", text: "Now for the live demonstration. This is running live right now against our Flask backend and all 107,636 indexed LinkedIn jobs." },
      { type: "p", text: "Right now it is loaded with a held-out Information Technology resume from our test set for a .NET developer. Look at the three summary cards across the top: Linear SVM predicts Information Technology, our O(N) extractor finds 10 skills including .NET, Agile, C#, C++, and Excel, and across the top matches it surfaces Azure as the top missing skill to learn, searching all 107,636 jobs in under 200 milliseconds." },
      { type: "p", text: "Look at the top 5 ranked jobs on the left: Dotnet Developer, .Net Full Stack Engineers, Software Engineer, Sr. .Net Developer, and .Net Developer. Every single one is a strong match." },
      { type: "cue", text: "CLICK: #5 .Net Developer (See why) and #2 .Net Full Stack Engineers" },
      { type: "p", text: "When I click See why on any role, the right panel breaks the score down into three plain bars: Resume wording, Matching skills, and Career field fit. On #5 at Tech Mahindra, you can see .NET, C#, and SQL in green under Skills you have, and Azure highlighted in red under Skills you are missing." },
      { type: "cue", text: "CLICK SAMPLE: Finance" },
      { type: "p", text: "Let's test a completely different domain by clicking Finance. In around 120 milliseconds, it switches to Finance with 78.7% confidence, detects 12 finance skills like Accounting, Auditing, Budgeting, Excel, and GAAP, recommends Power BI as the top skill to learn, and returns Corporate Controller, Finance Manager, Financial Analyst, and Accountant roles." },
      { type: "cue", text: "CLICK SAMPLE: Healthcare, then Engineering" },
      { type: "p", text: "Same thing for Healthcare and Engineering. Because we built a 104-skill multi-domain taxonomy instead of only tech keywords, it works cleanly across non-CS professions too." },
      { type: "cue", text: "CLICK TAB: Baseline (Cosine), then back to Hybrid ML" },
      { type: "p", text: "Now watch the top right toggle. If I switch from Hybrid ML to Baseline (Cosine), the system drops skill overlap and SVM field fit and ranks purely on raw TF-IDF cosine similarity. Switching back to Hybrid ML re-ranks the pool using all three signals." },
      { type: "cue", text: "CLICK: Upload PDF resume -> pick your real PDF resume" },
      { type: "p", text: "Finally, let's upload a real PDF resume from my computer. You saw the toast confirming it was processed strictly in RAM with pypdf and never saved to disk. It strips contact info, classifies the field, ranks 107,636 LinkedIn jobs live, and shows matched and missing skills immediately." },
    ],
  },
  {
    pace: "Target: ~2.5 min (27:00 / 27:00) -> wraps with slides 11-12 around 28:30",
    blocks: [
      { type: "p", text: "Now let's do an honest assessment of both what worked and where the model struggled." },
      { type: "p", text: "Starting with strengths on this per-category F1 chart: fields with standardized vocabulary performed really well. HR hit 91.4% F1 with 100% test recall. Construction and Aviation both hit 88.9%, and Information Technology reached 85.7% F1 with 100% recall. In ranking, held-out Accountant resumes jumped from 0.60 Precision@5 under pure cosine to 1.00 under our hybrid ranker." },
      { type: "cue", text: "CLICK TAB: Failure modes and negative examples" },
      { type: "p", text: "Flipping to the 24-by-24 confusion matrix reveals our real negative examples. First, rare-class data scarcity: BPO had only 22 total resumes (3 in test) and Automobile had 36 (5 in test), so both dropped to 50% F1." },
      { type: "p", text: "Second, legitimate domain overlap: 22% of Finance test resumes were predicted as Accountant because both roles legitimately share budget, ledger, audit, and Excel terminology. Similarly, Apparel overlapped with Designer, and one hospital dietary worker labeled Healthcare was predicted as Chef because their resume talked mostly about food preparation and menus." },
      { type: "p", text: "Third, in ranking, Agriculture and Advocate scored 0.00 Precision@5 on sample test resumes. Auditing our saved ranking_eval_pairs.csv showed two causes: LinkedIn postings skew heavily toward corporate and tech jobs over agriculture, and Kaggle's Advocate category mixes attorneys with customer and insurance advocates. Plus, bag-of-words TF-IDF misses synonyms." },
    ],
  },
  {
    pace: "Target: ~1.5 min",
    blocks: [
      { type: "p", text: "Every one of those failure modes points directly to a concrete upgrade if we were taking CareerMatch to production." },
      { type: "p", text: "First, replace sparse TF-IDF retrieval with dense semantic embeddings like Sentence-BERT all-MiniLM-L6-v2 indexed in FAISS. That lets synonyms and paraphrased achievements match even when exact words differ." },
      { type: "p", text: "Second, move from single-label to multi-label classification so a candidate whose background spans Finance and Accounting is not penalized for having one label." },
      { type: "p", text: "Third, replace our fixed 104-skill dictionary with a lightweight named entity recognition model to catch newly emerging tools automatically, and collect more labeled training resumes for rare classes like BPO and Automobile." },
      { type: "p", text: "Fourth, swap the static 2023 to 2024 Kaggle snapshot for a licensed live job feed and parse years of experience separately from general keywords so entry-level applicants do not get matched to Senior Director postings." },
    ],
  },
  {
    pace: "Target: ~1.0 min (FINISH AT 27-29 MIN)",
    blocks: [
      { type: "p", text: "To wrap up, CareerMatch hit all four goals we set in our proposal. Linear SVM achieved 73.7% accuracy and 70.9% Macro-F1 across 24 categories, beating our Naive Bayes baseline by 16.4 percentage points. Our hybrid ranker lifted MRR@5 from 48.9% to 62.3% across 107,636 deduplicated LinkedIn postings, and the live web demo parses PDF resumes in memory in under 200 milliseconds without storing user data." },
      { type: "p", text: "On the right are our academic and dataset references, including Joachims (1998), Salton and Buckley (1988), Manning, Raghavan, and Schuetze (2008), Pedregosa et al. for scikit-learn, and both Kaggle datasets." },
      { type: "p", text: "Thank you for watching, and feel free to drop any questions in the M14Q&A discussion thread." },
    ],
  },
];

let current = 0;
let startEpoch = Date.now();
let demoLoaded = false;
let toastTimer = null;
let scriptFontSize = 15;

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 2400);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Build slide dots
slides.forEach((_, idx) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "slide-dot";
  b.title = `Slide ${idx + 1}`;
  b.addEventListener("click", () => goTo(idx));
  dotsWrap.appendChild(b);
});

function renderScript(idx) {
  const s = SLIDE_SCRIPTS[idx];
  scriptSlideLabel.textContent = `Slide ${idx + 1} of ${slides.length}`;
  scriptPace.textContent = s ? s.pace : "";
  if (!s) {
    scriptBody.innerHTML = "";
    return;
  }
  scriptBody.innerHTML = s.blocks
    .map((b) =>
      b.type === "cue"
        ? `<div class="script-cue">${escapeHtml(b.text)}</div>`
        : `<p>${escapeHtml(b.text)}</p>`
    )
    .join("");
  scriptBody.scrollTop = 0;
}

function goTo(idx) {
  current = Math.max(0, Math.min(slides.length - 1, idx));
  slides.forEach((s, i) => s.classList.toggle("active", i === current));
  dotsWrap.querySelectorAll(".slide-dot").forEach((d, i) => d.classList.toggle("active", i === current));
  slideCounter.textContent = `${current + 1} / ${slides.length}`;
  progressFill.style.width = `${((current + 1) / slides.length) * 100}%`;
  renderScript(current);
  document.getElementById("prev-btn").disabled = current === 0;
  document.getElementById("next-btn").disabled = current === slides.length - 1;

  // Auto-load live demo on Slide 10 (index 9)
  if (current === 9 && !demoLoaded) {
    demoLoaded = true;
    const firstSample = document.querySelector(".demo-sample-btn[data-idx='0']");
    if (firstSample) firstSample.click();
  }
}

document.getElementById("prev-btn")?.addEventListener("click", () => goTo(current - 1));
document.getElementById("next-btn")?.addEventListener("click", () => goTo(current + 1));
document.getElementById("start-deck-btn")?.addEventListener("click", () => goTo(1));
document.querySelectorAll("[data-jump]").forEach((btn) => {
  btn.addEventListener("click", () => goTo(Number(btn.dataset.jump)));
});

document.getElementById("notes-btn")?.addEventListener("click", () => scriptSidebar.classList.toggle("hidden"));
document.getElementById("close-notes-btn")?.addEventListener("click", () => scriptSidebar.classList.add("hidden"));
document.getElementById("font-inc")?.addEventListener("click", () => {
  scriptFontSize = Math.min(22, scriptFontSize + 1);
  scriptBody.style.fontSize = `${scriptFontSize}px`;
});
document.getElementById("font-dec")?.addEventListener("click", () => {
  scriptFontSize = Math.max(12, scriptFontSize - 1);
  scriptBody.style.fontSize = `${scriptFontSize}px`;
});
const themeBtn = document.getElementById("theme-btn");
themeBtn?.addEventListener("click", () => {
  const root = document.documentElement;
  const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
  root.setAttribute("data-theme", next);
  themeBtn.textContent = next === "dark" ? "Light" : "Dark";
});
document.getElementById("fs-btn")?.addEventListener("click", () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen?.();
  } else {
    document.exitFullscreen?.();
  }
});

// Keyboard navigation (ignore when typing in input/textarea)
document.addEventListener("keydown", (e) => {
  const tag = (e.target?.tagName || "").toLowerCase();
  if (tag === "input" || tag === "textarea" || tag === "select") return;
  if (e.key === "ArrowRight" || e.key === " ") {
    e.preventDefault();
    goTo(current + 1);
  } else if (e.key === "ArrowLeft") {
    e.preventDefault();
    goTo(current - 1);
  } else if (e.key.toLowerCase() === "n") {
    scriptSidebar.classList.toggle("hidden");
  } else if (e.key.toLowerCase() === "f") {
    document.getElementById("fs-btn").click();
  }
});

// Presentation elapsed timer (turns green at 25:00 to 30:00 window)
setInterval(() => {
  const sec = Math.floor((Date.now() - startEpoch) / 1000);
  const mm = String(Math.floor(sec / 60)).padStart(2, "0");
  const ss = String(sec % 60).padStart(2, "0");
  timerEl.textContent = `${mm}:${ss}`;
  timerEl.classList.toggle("in-window", sec >= 25 * 60 && sec <= 30 * 60);
}, 1000);
timerEl.addEventListener("click", () => {
  startEpoch = Date.now();
  showToast("Presentation timer reset to 00:00");
});

// SLIDE 3: Problem tabs (Overview / Keyword ATS / CareerMatch ML)
document.querySelectorAll("#prob-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#prob-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    document.getElementById("prob-overview")?.classList.toggle("hidden", t.dataset.prob !== "overview");
    document.getElementById("prob-ats")?.classList.toggle("hidden", t.dataset.prob !== "ats");
    document.getElementById("prob-cm")?.classList.toggle("hidden", t.dataset.prob !== "cm");
  });
});

// SLIDE 3: Live text cleaner via /api/clean_preview
async function runCleanPreview() {
  const text = document.getElementById("clean-input").value;
  const res = await fetch("/api/clean_preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  document.getElementById("clean-output").textContent =
    data.cleaned || "(no tokens extracted)";
  document.getElementById("clean-skills").innerHTML = data.skills.length
    ? data.skills.map((s) => `<span class="status-pill applied">${escapeHtml(s)}</span>`).join("")
    : `<span class="skill">No skills matched</span>`;
}
document.getElementById("run-clean-btn").addEventListener("click", runCleanPreview);

// Slide 3, 5, 6 code snippet toggles
document.querySelectorAll("#s3-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#s3-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    document.getElementById("s3-out").classList.toggle("hidden", t.dataset.s3 !== "out");
    document.getElementById("s3-code").classList.toggle("hidden", t.dataset.s3 !== "code");
  });
});

document.querySelectorAll("#s5-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#s5-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    document.getElementById("s5-sim").classList.toggle("hidden", t.dataset.s5 !== "sim");
    document.getElementById("s5-code").classList.toggle("hidden", t.dataset.s5 !== "code");
  });
});

const s6Btn = document.getElementById("s6-code-btn");
const s6Code = document.getElementById("s6-code");
s6Btn?.addEventListener("click", () => {
  const hidden = s6Code.classList.toggle("hidden");
  s6Btn.textContent = hidden ? "Code" : "Hide code";
});

// SLIDE 4: EDA switcher
document.querySelectorAll("#eda-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#eda-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    document.getElementById("eda-img").src = t.dataset.img;
    document.getElementById("eda-cap").textContent = t.dataset.cap;
  });
});

// SLIDE 5: Hybrid weight simulator
const wCos = document.getElementById("w-cos");
const wSkl = document.getElementById("w-skl");
const wCat = document.getElementById("w-cat");

function updateSim() {
  const a = Number(wCos.value);
  const b = Number(wSkl.value);
  const c = Number(wCat.value);
  const sum = a + b + c || 1;
  document.getElementById("w-cos-lbl").textContent = `${Math.round((a / sum) * 100)}%`;
  document.getElementById("w-skl-lbl").textContent = `${Math.round((b / sum) * 100)}%`;
  document.getElementById("w-cat-lbl").textContent = `${Math.round((c / sum) * 100)}%`;
  const score = (a * 77.3 + b * 100.0 + c * 47.6) / sum;
  document.getElementById("sim-score").textContent = `${score.toFixed(1)}%`;
}
[wCos, wSkl, wCat].forEach((el) => el.addEventListener("input", updateSim));
document.getElementById("reset-weights-btn").addEventListener("click", () => {
  wCos.value = 65;
  wSkl.value = 20;
  wCat.value = 15;
  updateSim();
});

// SLIDE 7: Model detail inspector
function renderModelDetail(name) {
  const m = window.EVAL_REPORT.classification.models[name];
  if (!m) return;
  document.getElementById("model-detail-box").innerHTML = `
    <div class="grid-2" style="gap:10px;margin-bottom:12px;">
      <div class="stat" style="padding:10px 12px;">
        <div class="label">Test accuracy</div>
        <div class="value" style="font-size:20px;">${(m.test_accuracy * 100).toFixed(1)}%</div>
      </div>
      <div class="stat" style="padding:10px 12px;">
        <div class="label">Test Macro-F1</div>
        <div class="value" style="font-size:20px;">${(m.test_macro_f1 * 100).toFixed(1)}%</div>
      </div>
    </div>
    <div class="code-chip">
      5-fold CV Macro-F1: ${(m.cv_macro_f1_mean * 100).toFixed(1)}% (std ${(m.cv_macro_f1_std * 100).toFixed(1)}%)<br/>
      Weighted-F1: ${(m.test_weighted_f1 * 100).toFixed(1)}%<br/>
      Tuned params: ${escapeHtml(JSON.stringify(m.best_params))}
    </div>`;
}
document.querySelectorAll("#model-pills button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#model-pills button").forEach((b) => {
      b.classList.remove("btn-indigo");
      b.classList.add("btn-outline");
    });
    btn.classList.remove("btn-outline");
    btn.classList.add("btn-indigo");
    renderModelDetail(btn.dataset.model);
  });
});

// SLIDE 8: Learned TF-IDF keyword explorer
const topWords = window.EVAL_REPORT.classification.top_words_by_class || {};
const kwPills = document.getElementById("kw-pills");
Object.keys(topWords).forEach((cat, idx) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = `btn btn-sm ${idx === 0 ? "btn-indigo" : "btn-outline"}`;
  b.textContent = cat === "INFORMATION-TECHNOLOGY" ? "IT" : (cat === "HR" || cat === "BPO" ? cat : cat.replace(/-/g, " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()));
  b.addEventListener("click", () => {
    kwPills.querySelectorAll("button").forEach((x) => {
      x.classList.remove("btn-indigo");
      x.classList.add("btn-outline");
    });
    b.classList.remove("btn-outline");
    b.classList.add("btn-indigo");
    showKeywords(cat, b.textContent);
  });
  kwPills.appendChild(b);
  if (idx === 0) showKeywords(cat, b.textContent);
});

function showKeywords(cat, label) {
  document.getElementById("kw-cat-name").textContent = label;
  const words = topWords[cat] || [];
  document.getElementById("kw-terms").innerHTML = words
    .map((w) => `<span class="skill">${escapeHtml(w)}</span>`)
    .join("");
}

// SLIDE 9: Live Embedded CareerMatch Demo
let demoMode = "hybrid";
let demoPdf = null;
let demoText = "";
let demoData = null;
let demoSelectedId = null;

document.querySelectorAll("#demo-mode-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#demo-mode-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    demoMode = t.dataset.mode;
    runSlideDemo();
  });
});

document.querySelectorAll(".demo-sample-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const s = window.DEMO_RESUMES[Number(btn.dataset.idx)];
    if (!s) return;
    demoPdf = null;
    demoText = s.text;
    document.querySelectorAll(".demo-sample-btn").forEach((b) => {
      b.classList.remove("btn-indigo");
      b.classList.add("btn-outline");
    });
    btn.classList.remove("btn-outline");
    btn.classList.add("btn-indigo");
    runSlideDemo();
  });
});

document.getElementById("demo-pdf").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  demoPdf = file;
  demoText = "";
  document.querySelectorAll(".demo-sample-btn").forEach((b) => {
    b.classList.remove("btn-indigo");
    b.classList.add("btn-outline");
  });
  showToast(`Uploaded ${file.name} (processed in RAM only)`);
  runSlideDemo();
});

async function runSlideDemo() {
  const fd = new FormData();
  if (demoPdf) {
    fd.append("resume_pdf", demoPdf);
  } else {
    fd.append("resume_text", demoText);
  }
  fd.append("rank_mode", demoMode);
  fd.append("top_k", "5");

  const res = await fetch("/api/match", { method: "POST", body: fd });
  const data = await res.json();
  if (!res.ok) return;

  demoData = data;
  demoSelectedId = data.matches[0]?.job_id ?? null;

  const topCat = data.top_categories[0];
  document.getElementById("d-field").textContent = topCat ? topCat.label : "None";
  document.getElementById("d-field-sub").textContent = topCat ? `${topCat.probability}% confidence` : "";
  document.getElementById("d-skills").textContent = `${data.extracted_skills.length} skills`;
  document.getElementById("d-skills-sub").textContent = data.extracted_skills.slice(0, 4).join(", ");
  const gap = data.top_missing_skills[0];
  document.getElementById("d-gap").textContent = gap ? gap.skill : "None";
  document.getElementById("d-speed").textContent = `${data.jobs_searched.toLocaleString()} jobs in ${data.latency_ms} ms`;

  renderDemoMatches();
}

function renderDemoMatches() {
  if (!demoData) return;
  const list = document.getElementById("d-matches");
  list.innerHTML = demoData.matches
    .map((job) => {
      const sel = job.job_id === demoSelectedId;
      return `
      <div class="listing-card ${sel ? "selected" : ""}" style="padding:11px 14px;" role="button" tabindex="0" data-jid="${escapeHtml(job.job_id)}">
        <div>
          <h3 style="font-size:14.5px;margin:0 0 4px;">#${job.rank} ${escapeHtml(job.title)}</h3>
          <div class="listing-meta" style="font-size:12px;">
            <span class="rate">${escapeHtml(job.company)}</span>
            <span>${escapeHtml(job.location)}</span>
            <span class="referral-chip">${Math.round(job.match_score)}% match</span>
          </div>
        </div>
        <div class="listing-actions">
          ${sel ? `<span class="status-pill applied">Viewing</span>` : `<span class="btn btn-primary btn-sm">See why</span>`}
        </div>
      </div>`;
    })
    .join("");

  list.querySelectorAll(".listing-card").forEach((c) => {
    c.addEventListener("click", () => {
      demoSelectedId = c.dataset.jid;
      renderDemoMatches();
    });
  });

  const job = demoData.matches.find((m) => m.job_id === demoSelectedId) || demoData.matches[0];
  if (!job) return;
  const matched = job.matched_skills.length
    ? job.matched_skills.map((s) => `<span class="status-pill applied">${escapeHtml(s)}</span>`).join("")
    : `<span class="skill">Matched on wording</span>`;
  const missing = job.missing_skills.length
    ? job.missing_skills.map((s) => `<span class="status-pill danger">${escapeHtml(s)}</span>`).join("")
    : `<span class="status-pill applied">No missing skills</span>`;

  document.getElementById("d-detail").innerHTML = `
    <div class="detail-head" style="margin-bottom:6px;">
      <h2 style="font-size:17px;">${escapeHtml(job.title)}</h2>
      <span class="status-pill progress">#${job.rank}</span>
    </div>
    <p class="detail-rate" style="font-size:15px;margin-bottom:4px;">${Math.round(job.match_score)}% match</p>
    <p class="detail-commitment" style="margin-bottom:10px;font-size:12px;">${escapeHtml(job.company)} · ${escapeHtml(job.location)}</p>

    <div class="breakdown-list">
      <div class="breakdown-row">
        <span class="bd-label">Resume wording</span>
        <div class="progress"><i style="width:${job.breakdown.text_similarity}%"></i></div>
        <span class="bd-num">${Math.round(job.breakdown.text_similarity)}%</span>
      </div>
      <div class="breakdown-row">
        <span class="bd-label">Matching skills</span>
        <div class="progress"><i style="width:${job.breakdown.skill_overlap}%"></i></div>
        <span class="bd-num">${Math.round(job.breakdown.skill_overlap)}%</span>
      </div>
      <div class="breakdown-row">
        <span class="bd-label">Career field fit</span>
        <div class="progress"><i style="width:${job.breakdown.category_fit}%"></i></div>
        <span class="bd-num">${Math.round(job.breakdown.category_fit)}%</span>
      </div>
    </div>

    <div class="section-label" style="margin:10px 0 6px;">Skills you have</div>
    <div class="skill-row" style="margin-bottom:10px;">${matched}</div>

    <div class="section-label" style="margin:10px 0 6px;">Skills you are missing</div>
    <div class="skill-row" style="margin-bottom:0;">${missing}</div>
  `;
}

// SLIDE 10: Assessment positive vs negative tabs
document.querySelectorAll("#assess-tabs .tab").forEach((t) => {
  t.addEventListener("click", () => {
    document.querySelectorAll("#assess-tabs .tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    document.getElementById("assess-pos").classList.toggle("hidden", t.dataset.assess !== "pos");
    document.getElementById("assess-neg").classList.toggle("hidden", t.dataset.assess !== "neg");
  });
});

// Initialize
goTo(0);
runCleanPreview();
updateSim();
renderModelDetail(window.EVAL_REPORT.classification.best_model_name);
