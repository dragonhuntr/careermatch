"""Step 5: Build a clean, low-text 14-slide CareerMatch presentation (16:9).

Follows strict unslop rules: short scannable lines, big numbers, charts doing the talking,
straight quotes, sentence case headings, and zero dashes or filler prose.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "charts"
OUT_PPTX = ROOT / "CareerMatch_Final_Presentation.pptx"

BG_WHITE = RGBColor(255, 255, 255)
BG_ICE = RGBColor(246, 248, 255)
NAVY = RGBColor(22, 53, 128)
INDIGO = RGBColor(79, 70, 229)
INDIGO_SOFT = RGBColor(238, 242, 255)
SLATE = RGBColor(15, 23, 42)
MUTED = RGBColor(100, 116, 139)
BORDER = RGBColor(226, 232, 240)
GREEN = RGBColor(4, 120, 87)
GREEN_BG = RGBColor(236, 253, 245)
RED = RGBColor(185, 28, 28)
RED_BG = RGBColor(254, 242, 242)
WHITE = RGBColor(255, 255, 255)

FONT = "Helvetica Neue"


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_blank_slide(prs: Presentation, bg_color: RGBColor = BG_WHITE):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg_color
    return slide


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def add_header(slide, _kicker: str, title: str, slide_num: int) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INDIGO
    bar.line.fill.background()

    tb_t = slide.shapes.add_textbox(Inches(0.7), Inches(0.42), Inches(12.0), Inches(0.62))
    pt = tb_t.text_frame.paragraphs[0]
    pt.text = title
    pt.font.name = FONT
    pt.font.size = Pt(28)
    pt.font.bold = True
    pt.font.color.rgb = SLATE

    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.16), Inches(11.93), Inches(0.015))
    rule.fill.solid()
    rule.fill.fore_color.rgb = BORDER
    rule.line.fill.background()

    tb_f = slide.shapes.add_textbox(Inches(0.7), Inches(7.05), Inches(8.0), Inches(0.3))
    pf = tb_f.text_frame.paragraphs[0]
    pf.text = "CareerMatch, CMPSC 445"
    pf.font.name = FONT
    pf.font.size = Pt(10.5)
    pf.font.color.rgb = MUTED

    tb_n = slide.shapes.add_textbox(Inches(11.7), Inches(7.05), Inches(0.93), Inches(0.3))
    pn = tb_n.text_frame.paragraphs[0]
    pn.text = f"{slide_num} / 15"
    pn.alignment = PP_ALIGN.RIGHT
    pn.font.name = FONT
    pn.font.size = Pt(10.5)
    pn.font.color.rgb = MUTED


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    *,
    fill_color: RGBColor = WHITE,
    border_color: RGBColor = BORDER,
    title: str | None = None,
    title_color: RGBColor = NAVY,
    bullets: list[str] | None = None,
    title_size: int = 18,
    body_size: int = 16,
    big_stat: str | None = None,
):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1.0)

    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.28)
    tf.margin_right = Inches(0.28)
    tf.margin_top = Inches(0.24)
    tf.margin_bottom = Inches(0.20)
    tf.vertical_anchor = MSO_ANCHOR.TOP

    first = True
    if big_stat:
        p = tf.paragraphs[0]
        p.text = big_stat
        p.alignment = PP_ALIGN.LEFT
        p.font.name = FONT
        p.font.size = Pt(32)
        p.font.bold = True
        p.font.color.rgb = INDIGO
        p.space_after = Pt(6)
        first = False

    if title:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = title
        p.alignment = PP_ALIGN.LEFT
        p.font.name = FONT
        p.font.size = Pt(title_size)
        p.font.bold = True
        p.font.color.rgb = title_color
        p.space_after = Pt(10)

    if bullets:
        for b in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.text = b
            p.alignment = PP_ALIGN.LEFT
            p.font.name = FONT
            p.font.size = Pt(body_size)
            p.font.color.rgb = SLATE
            p.space_after = Pt(9)
    return card


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_styled_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    highlight_row: int | None = None,
    font_size: int = 14,
):
    table_shape = slide.shapes.add_table(
        len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height)
    )
    table = table_shape.table

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for i, row in enumerate(rows, start=1):
        bg = (
            INDIGO_SOFT
            if (highlight_row is not None and i - 1 == highlight_row)
            else (BG_ICE if i % 2 == 0 else WHITE)
        )
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT
            p.font.size = Pt(font_size)
            p.font.bold = (j == 0) or (highlight_row is not None and i - 1 == highlight_row)
            p.font.color.rgb = NAVY if (highlight_row is not None and i - 1 == highlight_row) else SLATE
    return table


def build() -> None:
    prs = new_deck()

    # SLIDE 1: TITLE
    s1 = add_blank_slide(prs, BG_ICE)
    stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.26), Inches(7.5))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = INDIGO
    stripe.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.65), Inches(11.3), Inches(2.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = "CareerMatch"
    p1.font.name = FONT
    p1.font.size = Pt(64)
    p1.font.bold = True
    p1.font.color.rgb = NAVY

    p2 = tf.add_paragraph()
    p2.text = "Resume classification, job ranking, and skill gap analysis"
    p2.font.name = FONT
    p2.font.size = Pt(24)
    p2.font.color.rgb = SLATE
    p2.space_before = Pt(10)

    kpis = [
        ("107,636", "LinkedIn jobs indexed"),
        ("73.7%", "Linear SVM test accuracy"),
        ("62.3%", "Hybrid MRR@5"),
        ("< 200 ms", "Query latency"),
    ]
    for idx, (big, sub) in enumerate(kpis):
        card = add_card(s1, 1.0 + idx * 2.95, 4.55, 2.70, 1.35, fill_color=WHITE, border_color=BORDER)
        p_big = card.text_frame.paragraphs[0]
        p_big.text = big
        p_big.alignment = PP_ALIGN.CENTER
        p_big.font.name = FONT
        p_big.font.size = Pt(28)
        p_big.font.bold = True
        p_big.font.color.rgb = INDIGO
        p_sub = card.text_frame.add_paragraph()
        p_sub.text = sub
        p_sub.alignment = PP_ALIGN.CENTER
        p_sub.font.name = FONT
        p_sub.font.size = Pt(13)
        p_sub.font.color.rgb = MUTED
        p_sub.space_before = Pt(6)

    tb_a = s1.shapes.add_textbox(Inches(1.0), Inches(6.35), Inches(10.0), Inches(0.4))
    pa = tb_a.text_frame.paragraphs[0]
    pa.text = "Wai Soon Tee"
    pa.font.name = FONT
    pa.font.size = Pt(15)
    pa.font.bold = True
    pa.font.color.rgb = NAVY

    set_notes(
        s1,
        "Target time: 0.5 minutes. Introduce CareerMatch as a CMPSC 445 machine learning web app.",
    )

    # SLIDE 2: OUTLINE
    s_out = add_blank_slide(prs)
    add_header(s_out, "", "Outline", 2)
    add_styled_table(
        s_out, 0.7, 1.65, 11.93, 4.75,
        headers=["Section", "Topic"],
        rows=[
            ["01", "Problem statement"],
            ["02", "Data sources and exploration"],
            ["03", "Technical approach and results"],
            ["04", "Live demonstration"],
            ["05", "Assessment and improvements"],
        ],
        font_size=18,
    )
    set_notes(
        s_out,
        "Target time: 0.5 minutes. Preview the five sections of the presentation from problem statement through live demo and honest assessment.",
    )

    # SLIDE 3: PROBLEM STATEMENT
    s2 = add_blank_slide(prs)
    add_header(s2, "", "Problem statement", 3)

    add_card(
        s2, 0.7, 1.55, 5.75, 2.75, fill_color=RED_BG, border_color=RGBColor(254, 202, 202),
        title="The problem", title_color=RED,
        bullets=[
            "Job seekers send dozens of applications without knowing which roles fit.",
            "Automated filters scan for keywords and screen out strong candidates.",
            "Reading long job descriptions one by one takes hours and is error-prone.",
        ],
        body_size=16,
    )
    add_card(
        s2, 6.88, 1.55, 5.75, 2.75, fill_color=GREEN_BG, border_color=RGBColor(167, 243, 208),
        title="Our solution", title_color=GREEN,
        bullets=[
            "Compare a resume to 107,636 LinkedIn postings using machine learning.",
            "Extract key skills, score each posting, and rank the best fits.",
            "Show missing skills so first screening is fairer and more transparent.",
        ],
        body_size=16,
    )

    stages = [
        ("1. Clean", "Strip PII and lemmatize text"),
        ("2. Classify", "Predict 1 of 24 career fields"),
        ("3. Rank", "Score 107,636 postings in RAM"),
        ("4. Explain", "Show score parts and skill gaps"),
    ]
    for idx, (st_t, st_b) in enumerate(stages):
        add_card(
            s2, 0.7 + idx * 3.04, 4.55, 2.82, 1.95, fill_color=BG_ICE, border_color=BORDER,
            title=st_t, title_color=NAVY, bullets=[st_b], title_size=18, body_size=15,
        )

    set_notes(
        s2,
        "Target time: 2.5 minutes. Explain why current job boards and single-posting scanners fail applicants. "
        "Frame the project as two ML tasks: 24-class supervised text classification and content-based job ranking.",
    )

    # SLIDE 3: DATA SOURCES
    s3 = add_blank_slide(prs)
    add_header(s3, "", "Data sources", 4)

    add_styled_table(
        s3, 0.7, 1.65, 11.93, 2.75,
        headers=["Dataset", "License", "Raw size", "Clean size", "Use"],
        rows=[
            ["LinkedIn Job Postings", "CC BY-SA 4.0", "123,849 rows (531 MB)", "107,636 jobs", "Ranking pool"],
            ["Resume Dataset", "CC0", "2,484 rows (113 MB)", "2,481 resumes", "Train, val, test"],
            ["Live PDF Upload", "User owned", "1 file per query", "RAM only", "Live demo input"],
        ],
        font_size=15,
    )

    add_card(
        s3, 0.7, 4.85, 5.75, 1.85, fill_color=BG_ICE, border_color=BORDER,
        title="Collection", title_color=NAVY,
        bullets=["Downloaded with kagglehub API.", "Zero web scraping by our team."],
        body_size=16,
    )
    add_card(
        s3, 6.88, 4.85, 5.75, 1.85, fill_color=BG_ICE, border_color=BORDER,
        title="Privacy", title_color=NAVY,
        bullets=["Coursework only; no raw file redistribution.", "Uploads stay in RAM and never hit disk."],
        body_size=16,
    )

    set_notes(
        s3,
        "Target time: 2 minutes. Both Kaggle datasets total 643.5 MB on disk and download cleanly in scripts/01_download_data.py. "
        "Note the LinkedIn non-commercial coursework caveat and explain that pypdf reads uploaded resumes from a BytesIO buffer.",
    )

    # SLIDE 4: DATA EXAMPLE & CLEANING
    s4 = add_blank_slide(prs)
    add_header(s4, "", "Data example and cleaning", 5)

    add_card(
        s4, 0.7, 1.58, 5.75, 2.35, fill_color=WHITE, border_color=BORDER,
        title="Raw input", title_color=MUTED,
        bullets=[
            '"DATABASE PROGRAMMER (.NET) dev@mail.com (555) 234-9876. Built C#, ASP.NET, HTML, SQL apps..."',
        ],
        body_size=15,
    )
    add_card(
        s4, 6.88, 1.58, 5.75, 2.35, fill_color=INDIGO_SOFT, border_color=INDIGO,
        title="Cleaned output", title_color=INDIGO,
        bullets=[
            'Tokens: "database programmer .net built c# asp.net html sql app"',
            "Skills: .NET, C#, HTML/CSS, JavaScript, SQL",
        ],
        body_size=15,
    )

    clean_stats = [
        ("16,015", "Duplicate job reposts dropped"),
        ("70.9%", "Postings missing salary, dropped"),
        ("104", "Canonical skills across 24 fields"),
        ("70/15/15", "Stratified train, val, test split"),
    ]
    for idx, (num, desc) in enumerate(clean_stats):
        add_card(
            s4, 0.7 + idx * 3.04, 4.35, 2.82, 2.2, fill_color=BG_ICE, border_color=BORDER,
            big_stat=num, bullets=[desc], body_size=14,
        )

    set_notes(
        s4,
        "Target time: 2 minutes. Walk through the before and after resume snippet: emails, phone numbers, HTML, and stopwords "
        "disappear while technical tokens like C# and .NET stay intact. Call out the four bottom metrics: 16,015 reposts dropped, "
        "70.9% missing salary excluded, 104 multi-domain skills extracted, and stratified 70/15/15 splits created before tuning.",
    )

    # SLIDE 5: EDA CHARTS
    s5 = add_blank_slide(prs)
    add_header(s5, "", "Exploratory data analysis", 6)

    add_picture_fit(s5, CHARTS / "01_eda_resume_categories.png", 0.55, 1.42, 6.05, 5.45)
    add_picture_fit(s5, CHARTS / "02_eda_jobs_cleaning_and_skills.png", 6.72, 1.42, 6.05, 5.45)

    set_notes(
        s5,
        "Target time: 2 minutes. Left chart: 2,481 clean resumes span 24 classes, ranging from 120 in IT down to 22 in BPO "
        "and 36 in Automobile. Right chart: 123,849 raw postings drop to 107,636 unique jobs, and skill extraction covers 99.4% "
        "of resumes and 94.7% of jobs.",
    )

    # SLIDE 6: TECHNICAL APPROACH
    s6 = add_blank_slide(prs)
    add_header(s6, "", "Technical approach", 7)

    add_card(
        s6, 0.7, 1.6, 5.75, 4.95, fill_color=WHITE, border_color=BORDER,
        title="Research justification", title_color=NAVY,
        bullets=[
            "Sublinear TF-IDF (1, 2)-grams: captures phrases and limits repetition (Salton & Buckley 1988; Manning et al. 2008).",
            "Linear SVM: strong margin generalization on 20,000 sparse text features (Joachims 1998).",
            "Balanced class weights: prevents rare classes from being ignored.",
            "Tools: Python, scikit-learn, SciPy, NLTK, Flask, pypdf.",
        ],
        body_size=16,
    )

    add_card(
        s6, 6.88, 1.6, 5.75, 4.95, fill_color=INDIGO_SOFT, border_color=INDIGO,
        title="Hybrid ranking score", title_color=INDIGO,
        big_stat="65 / 20 / 15",
        bullets=[
            "65% TF-IDF cosine similarity across 107,636 jobs.",
            "20% canonical skill overlap.",
            "15% calibrated Linear SVM category fit.",
            "Shortlists top 200 jobs via sparse CSR dot product in < 200 ms.",
        ],
        body_size=16,
    )

    set_notes(
        s6,
        "Target time: 2.5 minutes. Tie each technique to published research: Salton & Buckley (1988) and Manning et al. (2008) "
        "for sublinear TF-IDF cosine retrieval, and Joachims (1998) for Linear SVMs on sparse text. Explain the 65/20/15 hybrid formula "
        "and why combining skill overlap and SVM fit beats pure word overlap.",
    )

    # SLIDE 7: DIFFICULTIES SOLVED
    s7 = add_blank_slide(prs)
    add_header(s7, "", "Difficulties encountered", 8)

    diffs = [
        ("154x", "Regex backtracking", "104-skill regex took 23.1s per 1K jobs. O(N) n-gram hashing + 8 cores cut it to 0.15s (55s total)."),
        ("+16.4 pts", "Class imbalance", "Rare classes failed under Naive Bayes. Balanced Linear SVM lifted test Macro-F1 to 70.9%."),
        ("10x faster", "Cold-start latency", "Lazy NLTK WordNet load spiked query 1 to 2.0s. Startup warmup brought queries under 200 ms."),
    ]
    for idx, (stat, title, body) in enumerate(diffs):
        add_card(
            s7, 0.7 + idx * 4.08, 1.75, 3.78, 4.65, fill_color=WHITE, border_color=BORDER,
            big_stat=stat, title=title, title_color=NAVY, bullets=[body], title_size=20, body_size=16,
        )

    set_notes(
        s7,
        "Target time: 2 minutes. Walk through the three real engineering obstacles we measured and fixed: "
        "regex backtracking at 107K scale (41 minutes down to 55 seconds), 22-vs-120 class imbalance, and NLTK cold-start latency.",
    )

    # SLIDE 8: CLASSIFIER RESULTS
    s8 = add_blank_slide(prs)
    add_header(s8, "", "Classification benchmark", 9)

    add_picture_fit(s8, CHARTS / "03_model_comparison.png", 0.55, 1.45, 7.35, 5.35)

    add_styled_table(
        s8, 8.1, 1.7, 4.55, 2.75,
        headers=["Model", "Acc", "Macro-F1"],
        rows=[
            ["Naive Bayes", "61.9%", "54.5%"],
            ["Cosine k-NN", "56.8%", "53.2%"],
            ["LogReg", "73.5%", "70.4%"],
            ["Linear SVM", "73.7%", "70.9%"],
        ],
        highlight_row=3,
        font_size=14,
    )

    add_card(
        s8, 8.1, 4.75, 4.55, 1.9, fill_color=BG_ICE, border_color=BORDER,
        bullets=[
            "373 untouched test resumes.",
            "5-fold CV std is 1.1%.",
            "95% CI: 69.3% to 78.2% acc.",
        ],
        body_size=15,
    )

    set_notes(
        s8,
        "Target time: 2 minutes. Compare all four models on the untouched 373-resume test set. "
        "Linear SVM leads at 73.7% accuracy and 70.9% Macro-F1, beating Naive Bayes by 16.4 percentage points in Macro-F1. "
        "Mention the 95% confidence interval (69.3% to 78.2%, generalization error 26.3% plus or minus 4.5%).",
    )

    # SLIDE 9: RANKING & INTERPRETABILITY
    s9 = add_blank_slide(prs)
    add_header(s9, "", "Ranking and interpretability", 10)

    add_picture_fit(s9, CHARTS / "06_ranking_and_interpretability.png", 0.55, 1.45, 12.23, 5.35)

    set_notes(
        s9,
        "Target time: 2 minutes. Tested on 48 held-out test resumes (2 per category) against all 107,636 LinkedIn jobs. "
        "Precision@5 rises from 40.4% to 47.9% and MRR@5 jumps from 48.9% to 62.3%. "
        "On the right, Logistic Regression learns sensible domain terms for every category.",
    )

    # SLIDE 10: LIVE DEMO
    s10 = add_blank_slide(prs)
    add_header(s10, "", "Live demonstration", 11)

    add_picture_fit(s10, CHARTS / "07_simple_demo_it.png", 0.55, 1.45, 8.65, 5.4)

    add_card(
        s10, 9.4, 1.65, 3.25, 4.9, fill_color=BG_ICE, border_color=INDIGO,
        title="Demo steps", title_color=INDIGO,
        bullets=[
            "1. IT sample + See why",
            "2. Finance sample",
            "3. Hybrid vs Cosine",
            "4. Live PDF upload",
            "5. Results tab",
        ],
        title_size=19,
        body_size=17,
    )

    set_notes(
        s10,
        "Target time: 6 to 7 minutes live in Chrome at http://127.0.0.1:5050. "
        "1. Start on IT sample: point out 107,636 jobs searched, Information Technology prediction, Azure gap, and click See why. "
        "2. Click Finance sample: show Finance (78.7%), 12 skills, Power BI gap, and Corporate Controller matches. "
        "3. Toggle Hybrid ML vs Baseline (Cosine) in the top right. "
        "4. Upload a real PDF resume live and point out the in-memory privacy toast. "
        "5. Open Results in the sidebar to show benchmarks and charts.",
    )

    # SLIDE 11: ASSESSMENT POSITIVE
    s11 = add_blank_slide(prs)
    add_header(s11, "", "Assessment: strengths", 12)

    add_picture_fit(s11, CHARTS / "05_per_class_f1.png", 0.55, 1.42, 7.55, 5.45)

    add_card(
        s11, 8.3, 1.6, 4.35, 2.35, fill_color=GREEN_BG, border_color=RGBColor(167, 243, 208),
        title="Top test F1", title_color=GREEN,
        bullets=[
            "HR: 91.4%",
            "Construction and Aviation: 88.9%",
            "Information Technology: 85.7%",
        ],
        body_size=16,
    )
    add_card(
        s11, 8.3, 4.25, 4.35, 2.45, fill_color=WHITE, border_color=BORDER,
        title="Positive ranking wins", title_color=NAVY,
        bullets=[
            "Accountant P@5: 0.60 to 1.00.",
            "IT (.NET): 10 of 10 relevant roles.",
            "Aviation P@5: 1.00.",
        ],
        body_size=16,
    )

    set_notes(
        s11,
        "Target time: 2 minutes. Highlight positive results: standardized fields hit 81% to 91% test F1, with 100% recall on HR and IT. "
        "Accountant resumes improved from 0.60 Precision@5 under pure cosine to 1.00 under Hybrid ML.",
    )

    # SLIDE 12: ASSESSMENT NEGATIVE
    s12 = add_blank_slide(prs)
    add_header(s12, "", "Assessment: failure modes", 13)

    add_picture_fit(s12, CHARTS / "04_confusion_matrix.png", 0.55, 1.42, 6.65, 5.45)

    add_card(
        s12, 7.45, 1.6, 5.2, 5.05, fill_color=RED_BG, border_color=RGBColor(254, 202, 202),
        title="Negative examples", title_color=RED,
        bullets=[
            "Rare classes: BPO (22) and Automobile (36) hit 50% F1.",
            "Domain overlap: 22% of Finance predicted as Accountant.",
            "False transfer: Healthcare nutrition resume predicted as Chef.",
            "Ranking skew: Agriculture and Advocate scored 0.00 P@5 on test samples.",
        ],
        body_size=16,
    )

    set_notes(
        s12,
        "Target time: 2 minutes. Be direct about negative cases from our confusion matrix and ranking_eval_pairs.csv: "
        "rare classes lack data, Finance and Accountant genuinely share vocabulary, hospital nutrition shares food words with Chef, "
        "and Kaggle's Advocate category mixes customer advocates with lawyers while LinkedIn has few Agriculture jobs.",
    )

    # SLIDE 13: IMPROVEMENTS
    s13 = add_blank_slide(prs)
    add_header(s13, "", "Potential improvements", 14)

    upgrades = [
        ("1. Semantic embeddings", "Use Sentence-BERT + FAISS to match synonyms beyond exact TF-IDF words."),
        ("2. Multi-label classes", "Allow overlapping roles such as Finance and Accountant together."),
        ("3. NER skill extraction", "Replace the fixed 104-skill list with NER to catch new tools automatically."),
        ("4. Live jobs and seniority", "Connect a licensed live job feed and parse years of experience separately."),
    ]
    for idx, (ut, ub) in enumerate(upgrades):
        col = idx % 2
        row = idx // 2
        add_card(
            s13, 0.7 + col * 6.12, 1.65 + row * 2.60, 5.80, 2.25,
            fill_color=BG_ICE if idx % 2 == 0 else WHITE, border_color=BORDER,
            title=ut, title_color=NAVY, bullets=[ub], title_size=20, body_size=16,
        )

    set_notes(
        s13,
        "Target time: 1.5 minutes. Map each failure mode directly to its fix: Sentence-BERT embeddings for vocabulary mismatch, "
        "multi-label classification for overlapping domains, NER for new skills, and a live job feed plus seniority filtering.",
    )

    # SLIDE 14: CONCLUSION & REFERENCES
    s14 = add_blank_slide(prs, BG_ICE)
    add_header(s14, "", "Conclusion and references", 15)

    add_card(
        s14, 0.7, 1.6, 5.4, 5.0, fill_color=WHITE, border_color=INDIGO,
        title="Summary", title_color=INDIGO,
        bullets=[
            "Linear SVM: 73.7% accuracy, 70.9% Macro-F1.",
            "Hybrid ranker: 62.3% MRR@5 on 107,636 jobs.",
            "Live demo: under 200 ms, zero stored uploads.",
            "Thank you. Questions on M14Q&A.",
        ],
        body_size=17,
    )

    add_card(
        s14, 6.4, 1.6, 6.23, 5.0, fill_color=WHITE, border_color=BORDER,
        title="References", title_color=NAVY,
        bullets=[
            "Joachims (1998). Text categorization with SVMs. ECML-98.",
            "Salton & Buckley (1988). Term-weighting in retrieval. IPM.",
            "Manning, Raghavan, Schuetze (2008). Intro to Information Retrieval.",
            "Pedregosa et al. (2011). Scikit-learn. JMLR.",
            "Kaggle: arshkon/linkedin-job-postings; snehaanbhawal/resume-dataset.",
        ],
        body_size=14,
    )

    set_notes(
        s14,
        "Target time: 1 minute. Recap the headline metrics and thank the class. Invite questions on the M14Q&A thread.",
    )

    prs.save(str(OUT_PPTX))
    print(f"Saved clean 14-slide presentation to {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()
