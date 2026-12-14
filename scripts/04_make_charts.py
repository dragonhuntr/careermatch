"""Step 4: Generate 6 presentation-ready charts matching CareerMatch's blue deck palette.

Outputs saved to charts/ (300 DPI PNGs, ready to drop straight into slides):
  1. 01_eda_resume_categories.png
  2. 02_eda_jobs_cleaning_and_skills.png
  3. 03_model_comparison.png
  4. 04_confusion_matrix.png
  5. 05_per_class_f1.png
  6. 06_ranking_and_interpretability.png
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"
CHARTS_DIR = ROOT / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# CareerMatch presentation palette (matches proposal slides)
NAVY = "#163580"
ROYAL = "#3B5BDB"
BLUE_MID = "#6985DE"
BLUE_LIGHT = "#A5B9F2"
ICE_BG = "#F5F8FF"
SLATE = "#334155"
MUTED = "#64748B"
GREEN = "#059669"
AMBER = "#D97706"
CORAL = "#E11D48"


def _pretty_cat(cat: str) -> str:
    if cat == "HR":
        return "HR"
    if cat == "BPO":
        return "BPO"
    if cat == "INFORMATION-TECHNOLOGY":
        return "IT"
    return cat.replace("-", " ").title()


def _pretty_cat_full(cat: str) -> str:
    if cat == "HR":
        return "HR"
    if cat == "BPO":
        return "BPO"
    return cat.replace("-", " ").title()


def _style_ax(ax: plt.Axes) -> None:
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors=SLATE, labelsize=9.5)


def make_chart_1_resume_categories(data_stats: dict) -> None:
    counts = data_stats["resumes"]["category_counts"]
    items = sorted(counts.items(), key=lambda kv: kv[1])
    labels = [_pretty_cat_full(k) for k, _ in items]
    values = [v for _, v in items]

    fig, ax = plt.subplots(figsize=(10, 7.2), facecolor=ICE_BG)
    _style_ax(ax)

    colors = [CORAL if v < 50 else (BLUE_MID if v < 105 else NAVY) for v in values]
    bars = ax.barh(labels, values, color=colors, height=0.72, edgecolor="none")

    mean_v = float(np.mean(values))
    ax.axvline(mean_v, color=AMBER, linestyle="--", linewidth=1.6, label=f"Mean ({mean_v:.0f} resumes)")

    for bar, v in zip(bars, values):
        ax.text(v + 1.5, bar.get_y() + bar.get_height() / 2, str(v), va="center", fontsize=8.5, color=SLATE, fontweight="bold")

    ax.set_xlim(0, max(values) + 16)
    ax.set_xlabel("Number of Resumes", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_title(
        f"Resume Dataset Class Distribution ({data_stats['resumes']['clean_count']:,} Clean Resumes, 24 Categories)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        pad=14,
    )
    ax.text(
        0.99,
        0.03,
        "Red bars (<50 samples) explain why Macro-F1\nis reported alongside Accuracy.",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=9,
        color=CORAL,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF1F2", edgecolor="#FECDD3"),
    )
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.14), frameon=True, facecolor="white")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_eda_resume_categories.png", dpi=300)
    plt.close(fig)


def make_chart_2_jobs_eda(data_stats: dict) -> None:
    js = data_stats["jobs"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.6), facecolor=ICE_BG)

    # Panel A: Data cleaning funnel
    _style_ax(ax1)
    stages = ["Raw Kaggle\nPostings", "After Dropping\n~16K Reposts", "Final Indexed\nUnique Jobs"]
    counts = [
        js["raw_count"],
        js["raw_count"] - js["duplicates_removed"],
        js["clean_count"],
    ]
    bars1 = ax1.bar(stages, [c / 1000 for c in counts], color=[BLUE_LIGHT, BLUE_MID, NAVY], width=0.52)
    for bar, c in zip(bars1, counts):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2.5,
            f"{c:,}",
            ha="center",
            fontsize=10.5,
            fontweight="bold",
            color=NAVY,
        )
    ax1.set_ylim(0, max(counts) / 1000 * 1.18)
    ax1.set_ylabel("Job Postings (Thousands)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.set_title("LinkedIn Postings Cleaning Pipeline", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax1.text(
        0.5,
        0.06,
        f"Salary missing in {js['missing_salary_pct']:.1f}% of postings -> excluded from matching",
        transform=ax1.transAxes,
        ha="center",
        fontsize=9,
        color=SLATE,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#EEF2FF", edgecolor=BLUE_LIGHT),
    )

    # Panel B: Top 15 extracted skills
    _style_ax(ax2)
    top_skills = list(js["top_20_skills"].items())[:15][::-1]
    s_labels = [k for k, _ in top_skills]
    s_vals = [v / 1000 for _, v in top_skills]
    bars2 = ax2.barh(s_labels, s_vals, color=ROYAL, height=0.7)
    for bar, (_, raw_v) in zip(bars2, top_skills):
        ax2.text(
            bar.get_width() + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{raw_v:,}",
            va="center",
            fontsize=8.5,
            color=SLATE,
            fontweight="bold",
        )
    ax2.set_xlim(0, max(s_vals) * 1.2)
    ax2.set_xlabel("Postings Mentioning Skill (Thousands)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.set_title("Top 15 Extracted Skills Across LinkedIn Jobs", fontsize=12, fontweight="bold", color=NAVY, pad=10)

    plt.tight_layout(pad=2.0)
    plt.savefig(CHARTS_DIR / "02_eda_jobs_cleaning_and_skills.png", dpi=300)
    plt.close(fig)


def make_chart_3_model_comparison(eval_report: dict) -> None:
    models = eval_report["classification"]["models"]
    order = ["Naive Bayes", "Cosine k-NN", "Logistic Regression", "Linear SVM"]
    order = [m for m in order if m in models]

    cv_f1 = [models[m]["cv_macro_f1_mean"] * 100 for m in order]
    test_acc = [models[m]["test_accuracy"] * 100 for m in order]
    test_f1 = [models[m]["test_macro_f1"] * 100 for m in order]

    x = np.arange(len(order))
    w = 0.25

    fig, ax = plt.subplots(figsize=(10.5, 5.6), facecolor=ICE_BG)
    _style_ax(ax)

    b1 = ax.bar(x - w, cv_f1, width=w, label="5-Fold CV Macro-F1", color=BLUE_LIGHT)
    b2 = ax.bar(x, test_acc, width=w, label="Held-Out Test Accuracy", color=BLUE_MID)
    b3 = ax.bar(x + w, test_f1, width=w, label="Held-Out Test Macro-F1", color=NAVY)

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.0,
                f"{h:.1f}%",
                ha="center",
                va="bottom",
                fontsize=8.8,
                fontweight="bold",
                color=SLATE,
            )

    best_name = eval_report["classification"]["best_model_name"]
    ax.set_xticks(x)
    ax.set_xticklabels(
        [f"{m}\n(Selected)" if m == best_name else (f"{m}\n(Baseline)" if m == "Naive Bayes" else m) for m in order],
        fontsize=10,
        fontweight="bold",
    )
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score (%)", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_title("Classifier Benchmark: 5-Fold CV vs. Held-Out Test Set (24 Categories)", fontsize=13, fontweight="bold", color=NAVY, pad=14)
    ax.grid(axis="y", linestyle=":", alpha=0.5, color="#94A3B8")
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=True, facecolor="white")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_model_comparison.png", dpi=300)
    plt.close(fig)


def make_chart_4_confusion_matrix(eval_report: dict) -> None:
    clf = eval_report["classification"]
    classes = [_pretty_cat_full(c) for c in clf["classes"]]
    cm = np.array(clf["confusion_matrix"], dtype=float)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm, row_sums, out=np.zeros_like(cm), where=row_sums != 0)

    fig, ax = plt.subplots(figsize=(11.5, 9.8), facecolor=ICE_BG)
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0.0, vmax=1.0)
    cbar = fig.colorbar(im, ax=ax, fraction=0.042, pad=0.03)
    cbar.set_label("Row-Normalized Recall", fontsize=10, fontweight="bold", color=NAVY)

    ax.set_xticks(np.arange(len(classes)))
    ax.set_yticks(np.arange(len(classes)))
    ax.set_xticklabels(classes, rotation=50, ha="right", fontsize=8.2, color=SLATE)
    ax.set_yticklabels(classes, fontsize=8.2, color=SLATE)

    for i in range(len(classes)):
        for j in range(len(classes)):
            val = cm_norm[i, j]
            if val >= 0.15 or (i == j and val > 0):
                color = "white" if val > 0.55 else SLATE
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=6.5, color=color)

    ax.set_xlabel("Predicted Category", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_ylabel("True Category", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_title(
        f"Normalized Confusion Matrix — {clf['best_model_name']} (Held-Out Test Set)",
        fontsize=13,
        fontweight="bold",
        color=NAVY,
        pad=14,
    )
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_confusion_matrix.png", dpi=300)
    plt.close(fig)


def make_chart_5_per_class_f1(eval_report: dict) -> None:
    clf = eval_report["classification"]
    f1s = clf["per_class_f1"]
    sup = clf["per_class_support"]
    items = sorted(f1s.items(), key=lambda kv: kv[1])

    labels = [f"{_pretty_cat_full(k)} (n={sup[k]})" for k, _ in items]
    vals = [v * 100 for _, v in items]
    colors = [CORAL if v < 50 else (AMBER if v < 70 else GREEN) for v in vals]

    fig, ax = plt.subplots(figsize=(10.2, 7.4), facecolor=ICE_BG)
    _style_ax(ax)

    bars = ax.barh(labels, vals, color=colors, height=0.72)
    macro = clf["models"][clf["best_model_name"]]["test_macro_f1"] * 100
    ax.axvline(macro, color=NAVY, linestyle="--", linewidth=1.6, label=f"Macro-F1 ({macro:.1f}%)")

    for bar, v in zip(bars, vals):
        ax.text(v + 1.2, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8.5, fontweight="bold", color=SLATE)

    ax.set_xlim(0, 112)
    ax.set_xlabel("Test F1 Score (%)", fontsize=11, fontweight="bold", color=NAVY)
    ax.set_title(
        f"Per-Category Test F1 Score — {clf['best_model_name']} (Strengths vs. Failure Modes)",
        fontsize=12.5,
        fontweight="bold",
        color=NAVY,
        pad=14,
    )
    ax.legend(loc="lower right", frameon=True, facecolor="white")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_per_class_f1.png", dpi=300)
    plt.close(fig)


def make_chart_6_ranking_and_interpretability(eval_report: dict) -> None:
    rk = eval_report["ranking"]
    top_words = eval_report["classification"]["top_words_by_class"]

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 5.6), facecolor=ICE_BG, gridspec_kw={"width_ratios": [1.0, 1.45]}
    )

    # Panel A: Pure Cosine k-NN vs Hybrid Ranker
    _style_ax(ax1)
    metrics = ["Precision@5", "MRR@5"]
    pure_vals = [rk["pure_cosine_precision_at_5"] * 100, rk["pure_cosine_mrr_at_5"] * 100]
    hyb_vals = [rk["hybrid_precision_at_5"] * 100, rk["hybrid_mrr_at_5"] * 100]

    x = np.arange(len(metrics))
    w = 0.32
    b1 = ax1.bar(x - w / 2, pure_vals, width=w, label="Pure Cosine k-NN", color=BLUE_LIGHT)
    b2 = ax1.bar(x + w / 2, hyb_vals, width=w, label="Hybrid (Cosine + Skills + Clf)", color=NAVY)

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.8,
                f"{h:.1f}%",
                ha="center",
                fontsize=10,
                fontweight="bold",
                color=SLATE,
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=10.5, fontweight="bold")
    ax1.set_ylim(0, 88)
    ax1.set_ylabel("Relevance Score (%)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.set_title(
        f"Job Ranking Quality\n({rk['eval_resume_count']} Test Resumes vs. {rk['indexed_jobs']:,} Jobs)",
        fontsize=11.5,
        fontweight="bold",
        color=NAVY,
        pad=10,
    )
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=9)

    # Panel B: Interpretable TF-IDF word weights (Logistic Regression)
    ax2.set_facecolor("white")
    ax2.axis("off")
    ax2.set_title(
        "Model Interpretability\nTop Learned TF-IDF Terms (Logistic Regression)",
        fontsize=11.5,
        fontweight="bold",
        color=NAVY,
        pad=10,
    )

    showcase_cats = [
        "INFORMATION-TECHNOLOGY",
        "FINANCE",
        "HEALTHCARE",
        "ENGINEERING",
        "HR",
        "ACCOUNTANT",
        "TEACHER",
        "CHEF",
    ]
    y_pos = 0.90
    for cat in showcase_cats:
        if cat not in top_words:
            continue
        pretty = _pretty_cat(cat)
        words = ", ".join(top_words[cat][:5])
        ax2.text(0.01, y_pos, pretty, fontsize=9.8, fontweight="bold", color=NAVY, transform=ax2.transAxes, va="top")
        ax2.text(
            0.22,
            y_pos,
            words,
            fontsize=9.2,
            color=SLATE,
            transform=ax2.transAxes,
            va="top",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#F1F5FF", edgecolor="#DCE6FF"),
        )
        y_pos -= 0.115

    plt.tight_layout(w_pad=3.0)
    plt.savefig(CHARTS_DIR / "06_ranking_and_interpretability.png", dpi=300)
    plt.close(fig)


def main() -> None:
    data_stats = json.loads((ARTIFACTS_DIR / "data_stats.json").read_text())
    eval_report = json.loads((ARTIFACTS_DIR / "eval_report.json").read_text())

    make_chart_1_resume_categories(data_stats)
    make_chart_2_jobs_eda(data_stats)
    make_chart_3_model_comparison(eval_report)
    make_chart_4_confusion_matrix(eval_report)
    make_chart_5_per_class_f1(eval_report)
    make_chart_6_ranking_and_interpretability(eval_report)
    print(f"Generated 6 presentation charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
