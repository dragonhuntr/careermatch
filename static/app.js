// CareerMatch frontend controller: handles PDF uploads, pasted resumes,
// Hybrid vs. Baseline ranking toggles, and live visual score breakdowns.

const pdfInput = document.getElementById("resume-pdf");
const pasteBox = document.getElementById("paste-box");
const pasteForm = document.getElementById("paste-form");
const resumeText = document.getElementById("resume-text");
const submitBtn = document.getElementById("submit-btn");
const errorBanner = document.getElementById("error-banner");
const matchesList = document.getElementById("matches-list");
const detailPanel = document.getElementById("detail-panel");
const toastEl = document.getElementById("toast");

// Client-side UI state
let selectedPdfFile = null;
let currentRankMode = "hybrid";
let lastData = null;
let selectedJobId = null;
let toastTimer = null;

/** Show a temporary status notification in the bottom corner. */
function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 2400);
}

/** Escape untrusted text from job descriptions/resumes before injecting into HTML. */
function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Sidebar navigation (Demo / Results)
document.querySelectorAll("[data-nav]").forEach((el) => {
  el.addEventListener("click", (e) => {
    e.preventDefault();
    const view = el.dataset.nav;
    document.querySelectorAll(".view-section").forEach((s) => s.classList.remove("active"));
    document.getElementById(`view-${view}`).classList.add("active");
    document.querySelectorAll(".sidebar .nav-item[data-nav]").forEach((b) => {
      b.classList.toggle("active", b.dataset.nav === view);
    });
  });
});

// Toggle paste box
document.getElementById("toggle-paste-btn").addEventListener("click", () => {
  pasteBox.classList.toggle("hidden");
});
document.getElementById("close-paste-btn").addEventListener("click", () => {
  pasteBox.classList.add("hidden");
});

// Hybrid ML vs Baseline Cosine toggle
document.querySelectorAll("#mode-tabs .tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll("#mode-tabs .tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    currentRankMode = tab.dataset.rankMode;
    runMatch();
  });
});

// One-click sample resume buttons
document.querySelectorAll(".sample-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const sample = window.DEMO_RESUMES[Number(btn.dataset.sampleIdx)];
    if (!sample) return;
    selectedPdfFile = null;
    pdfInput.value = "";
    resumeText.value = sample.text;
    document.querySelectorAll(".sample-btn").forEach((b) => b.classList.remove("btn-indigo"));
    btn.classList.add("btn-indigo");
    runMatch();
  });
});

// Direct PDF upload (parsed in RAM, never saved)
pdfInput.addEventListener("change", () => {
  if (pdfInput.files.length > 0) {
    selectedPdfFile = pdfInput.files[0];
    resumeText.value = "";
    document.querySelectorAll(".sample-btn").forEach((b) => b.classList.remove("btn-indigo"));
    showToast(`Uploaded ${selectedPdfFile.name} (processed in memory only)`);
    runMatch();
  }
});

pasteForm.addEventListener("submit", (e) => {
  e.preventDefault();
  selectedPdfFile = null;
  pasteBox.classList.add("hidden");
  document.querySelectorAll(".sample-btn").forEach((b) => b.classList.remove("btn-indigo"));
  runMatch();
});

/** Submit the active PDF file or resume text to /api/match and render updated results. */
async function runMatch() {
  errorBanner.classList.add("hidden");
  submitBtn.disabled = true;

  try {
    const fd = new FormData();
    if (selectedPdfFile) {
      fd.append("resume_pdf", selectedPdfFile);
    } else {
      fd.append("resume_text", resumeText.value);
    }
    fd.append("rank_mode", currentRankMode);
    fd.append("top_k", "5");

    const res = await fetch("/api/match", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) {
      errorBanner.textContent = data.error || "Could not match resume.";
      errorBanner.classList.remove("hidden");
      return;
    }

    lastData = data;
    selectedJobId = data.matches[0]?.job_id ?? null;
    renderSummary(data);
    renderMatches(data);
  } catch (err) {
    errorBanner.textContent = "Could not reach CareerMatch server.";
    errorBanner.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
  }
}

/** Update the three top KPI summary cards (predicted field, skills found, top gap & latency). */
function renderSummary(data) {
  const topCat = data.top_categories[0];
  document.getElementById("kpi-field").textContent = topCat ? topCat.label : "None";
  document.getElementById("kpi-field-sub").textContent = topCat
    ? `${topCat.probability}% confidence (Linear SVM)`
    : "";

  document.getElementById("kpi-skills").textContent = `${data.extracted_skills.length} skills`;
  document.getElementById("kpi-skills-sub").textContent =
    data.extracted_skills.slice(0, 5).join(", ") || "Using full resume text";

  const topGap = data.top_missing_skills[0];
  document.getElementById("kpi-gap").textContent = topGap ? topGap.skill : "None";
  document.getElementById("kpi-speed").textContent =
    `Searched ${data.jobs_searched.toLocaleString()} jobs in ${data.latency_ms} ms`;
}

/** Render the ranked Top-K LinkedIn job cards and attach click/keyboard selection handlers. */
function renderMatches(data) {
  matchesList.innerHTML = data.matches
    .map((job) => {
      const isSelected = job.job_id === selectedJobId;
      return `
      <div class="listing-card ${isSelected ? "selected" : ""}" role="button" tabindex="0" data-job-id="${escapeHtml(job.job_id)}">
        <div>
          <h3>#${job.rank} ${escapeHtml(job.title)}</h3>
          <div class="listing-meta">
            <span class="rate">${escapeHtml(job.company)}</span>
            <span>${escapeHtml(job.location)}</span>
            <span class="referral-chip">${Math.round(job.match_score)}% match</span>
          </div>
        </div>
        <div class="listing-actions">
          ${
            isSelected
              ? `<span class="status-pill applied">Viewing</span>`
              : `<span class="btn btn-primary btn-sm">See why</span>`
          }
        </div>
      </div>`;
    })
    .join("");

  matchesList.querySelectorAll(".listing-card").forEach((card) => {
    const activate = () => {
      selectedJobId = card.dataset.jobId;
      renderMatches(data);
    };
    card.addEventListener("click", activate);
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        activate();
      }
    });
  });

  const active = data.matches.find((m) => m.job_id === selectedJobId) || data.matches[0];
  if (active) renderDetail(active, data);
}

/** Render the right-hand explanation card with 3-part score bars and matched/missing skill pills. */
function renderDetail(job, data) {
  const matched = job.matched_skills.length
    ? job.matched_skills.map((s) => `<span class="status-pill applied">${escapeHtml(s)}</span>`).join("")
    : `<span class="skill">Matched on text wording</span>`;

  const missing = job.missing_skills.length
    ? job.missing_skills.map((s) => `<span class="status-pill danger">${escapeHtml(s)}</span>`).join("")
    : `<span class="status-pill applied">No missing skills</span>`;

  detailPanel.innerHTML = `
    <div class="detail-head">
      <h2>${escapeHtml(job.title)}</h2>
      <span class="status-pill progress">#${job.rank}</span>
    </div>
    <p class="detail-rate">${Math.round(job.match_score)}% match</p>
    <p class="detail-commitment">${escapeHtml(job.company)} · ${escapeHtml(job.location)} · ${escapeHtml(job.work_mode)}</p>

    <div class="section-label" style="margin-top:0;">Why this job matched</div>
    <div class="breakdown-list" style="margin-top:8px;">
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

    <div class="section-label">Skills you have</div>
    <div class="skill-row">${matched}</div>

    <div class="section-label">Skills you are missing</div>
    <div class="skill-row">${missing}</div>

    ${
      job.url
        ? `<div class="detail-actions"><a class="btn btn-primary" href="${escapeHtml(job.url)}" target="_blank" rel="noopener">Open job posting</a></div>`
        : ""
    }
  `;
}

// Load first sample resume on open so the projector screen is immediately populated
window.addEventListener("DOMContentLoaded", () => {
  const firstBtn = document.querySelector(".sample-btn[data-sample-idx='0']");
  if (firstBtn) firstBtn.click();
});
