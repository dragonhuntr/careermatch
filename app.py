"""CareerMatch Flask Web App — local live ML demo and presentation server.

Run with:
    .venv/bin/python app.py
Then open http://127.0.0.1:5050 (live demo) or http://127.0.0.1:5050/present (slide deck).
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory

from src.matcher import CareerMatcher
from src.text_utils import clean_text, extract_skills, extract_text_from_pdf, strip_pii

ROOT = Path(__file__).resolve().parent
CHARTS_DIR = ROOT / "charts"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB PDF upload limit
app.config["TEMPLATES_AUTO_RELOAD"] = True

matcher: CareerMatcher | None = None


def get_matcher() -> CareerMatcher:
    """Lazily initialize and cache the CareerMatcher inference engine once per process."""
    global matcher
    if matcher is None:
        matcher = CareerMatcher()
    return matcher


@app.route("/")
def index():
    """Render the main two-view demo application (live job matching + benchmark results)."""
    m = get_matcher()
    return render_template(
        "index.html",
        demo_resumes=m.demo_resumes,
        eval_report=m.eval_report,
        data_stats=m.data_stats,
    )


@app.route("/api/match", methods=["POST"])
def api_match():
    """Score an uploaded PDF or pasted resume against 107,636 indexed LinkedIn postings.

    Accepts multipart/form-data (resume_pdf or resume_text) or JSON payloads.
    Uploaded PDF bytes are parsed strictly in memory and never persisted to disk.
    """
    m = get_matcher()
    raw_text = ""

    # Parse either multipart PDF upload or form/JSON text input
    if request.content_type and "multipart/form-data" in request.content_type:
        uploaded = request.files.get("resume_pdf")
        if uploaded and uploaded.filename:
            if not uploaded.filename.lower().endswith(".pdf"):
                return jsonify({"error": "Please upload a PDF file or paste resume text."}), 400
            raw_text = extract_text_from_pdf(uploaded.read())
        else:
            raw_text = request.form.get("resume_text", "")
        work_mode = request.form.get("work_mode", "All")
        experience_level = request.form.get("experience_level", "All")
        rank_mode = request.form.get("rank_mode", "hybrid")
        top_k = int(request.form.get("top_k", 10))
    else:
        payload = request.get_json(silent=True) or {}
        raw_text = payload.get("resume_text", "")
        work_mode = payload.get("work_mode", "All")
        experience_level = payload.get("experience_level", "All")
        rank_mode = payload.get("rank_mode", "hybrid")
        top_k = int(payload.get("top_k", 10))

    # Reject empty or trivially short inputs before running TF-IDF + SVM inference
    if not raw_text or len(raw_text.strip()) < 25:
        return jsonify({"error": "Please upload a readable PDF or paste at least a short resume."}), 400

    # Clamp returned matches to a safe range for UI rendering
    top_k = max(3, min(20, top_k))
    result = m.match_resume(
        raw_text,
        top_k=top_k,
        work_mode=work_mode,
        experience_level=experience_level,
        rank_mode=rank_mode,
    )
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/present")
def present():
    """Render the interactive web presentation deck with embedded live demo controls."""
    m = get_matcher()
    return render_template(
        "present.html",
        demo_resumes=m.demo_resumes,
        eval_report=m.eval_report,
        data_stats=m.data_stats,
    )


@app.route("/api/clean_preview", methods=["POST"])
def api_clean_preview():
    """Return PII-stripped text, lemmatized tokens, and extracted skills for live inspection."""
    payload = request.get_json(silent=True) or {}
    raw = str(payload.get("text", ""))
    no_pii = strip_pii(raw)
    cleaned = clean_text(raw)
    skills = extract_skills(raw)
    return jsonify(
        {
            "no_pii": no_pii,
            "cleaned": cleaned,
            "skills": skills,
            "raw_words": len(raw.split()),
            "clean_words": len(cleaned.split()),
        }
    )


@app.route("/api/metrics")
def api_metrics():
    """Expose saved classification/ranking benchmarks and dataset statistics as JSON."""
    m = get_matcher()
    return jsonify({"eval_report": m.eval_report, "data_stats": m.data_stats})


@app.route("/charts/<path:filename>")
def serve_chart(filename: str):
    """Serve generated 300-DPI evaluation charts from the charts/ directory."""
    return send_from_directory(CHARTS_DIR, filename)


if __name__ == "__main__":
    print("Loading CareerMatch ML models & LinkedIn job index...")
    cm = get_matcher()
    print(
        f"Ready! Indexed {len(cm.jobs_df):,} unique LinkedIn jobs "
        f"(Best classifier: {cm.best_model_name})."
    )
    app.run(host="127.0.0.1", port=5050, debug=False)
