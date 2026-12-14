"""Step 8: Export REPORT.md as a clean, publication-ready PDF with embedded charts.

Renders REPORT.md into styled HTML (embedding all referenced PNG charts/screenshots
as base64 data URIs) and prints to CareerMatch_Project_Report.pdf via headless Chrome.
"""

from __future__ import annotations

import base64
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = ROOT / "REPORT.md"
OUT_PDF = ROOT / "CareerMatch_Project_Report.pdf"
TMP_HTML = ROOT / "data" / "_report_render.html"


def _inline(text: str) -> str:
    """Convert inline markdown (`code`, **bold**, *italic*) to safe HTML."""
    # Protect inline code spans first
    code_tokens: list[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _stash_code, text)
    text = html.escape(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    for idx, snippet in enumerate(code_tokens):
        text = text.replace(f"\x00CODE{idx}\x00", snippet)
    return text


def _embed_img(rel_path: str, alt: str) -> str:
    """Embed a local PNG image as a base64 data URI inside a styled figure."""
    img_path = ROOT / rel_path
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return (
        f'<figure class="fig">'
        f'<img src="data:image/png;base64,{b64}" alt="{html.escape(alt)}" />'
        f"<figcaption>{html.escape(alt)}</figcaption>"
        f"</figure>"
    )


def md_to_html(md_text: str) -> str:
    """Convert REPORT.md markdown into semantic HTML blocks."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            out.append(
                f'<pre class="code-block" data-lang="{html.escape(lang)}">'
                f"{html.escape(chr(10).join(code_lines))}</pre>"
            )
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            cls = ' class="report-title"' if level == 1 else ""
            out.append(f"<h{level}{cls}>{_inline(m_h.group(2))}</h{level}>")
            i += 1
            continue

        # Standalone image
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            out.append(_embed_img(m_img.group(2), m_img.group(1)))
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = ["right" if c.endswith(":") and not c.startswith(":") else "left" for c in align_cells]
            i += 2
            body_rows: list[list[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1

            th_html = "".join(
                f'<th style="text-align:{aligns[k] if k < len(aligns) else "left"};">{_inline(c)}</th>'
                for k, c in enumerate(header_cells)
            )
            tr_html = []
            for row in body_rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[k] if k < len(aligns) else "left"};">{_inline(c)}</td>'
                    for k, c in enumerate(row)
                )
                tr_html.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(tr_html)}</tbody></table></div>'
            )
            continue

        # Unordered list
        if stripped.startswith("- "):
            items: list[str] = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(f"<li>{_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list (supports indented sub-bullets and preserved start numbers after code blocks)
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            start_num = int(m_ol.group(1))
            items = []
            while i < n and (re.match(r"^\d+\.\s+", lines[i].strip()) or lines[i].startswith("   - ")):
                cur = lines[i]
                if cur.startswith("   - "):
                    sub_items: list[str] = []
                    while i < n and lines[i].startswith("   - "):
                        sub_items.append(f"<li>{_inline(lines[i].strip()[2:])}</li>")
                        i += 1
                    if items:
                        items[-1] = items[-1][:-5] + f'<ul class="sub-list">{"".join(sub_items)}</ul></li>'
                else:
                    text = re.sub(r"^\d+\.\s+", "", cur.strip())
                    items.append(f"<li>{_inline(text)}</li>")
                    i += 1
            start_attr = f' start="{start_num}"' if start_num != 1 else ""
            out.append(f'<ol{start_attr}>{"".join(items)}</ol>')
            continue

        # Metadata lines at top of document (ending with two spaces)
        meta_prefixes = ("Course:", "Institution:", "Instructor:", "Semester:", "Author:", "Project repository:")
        if stripped.startswith(meta_prefixes):
            meta_lines: list[str] = []
            while i < n and lines[i].strip().startswith(meta_prefixes):
                meta_lines.append(f"<div>{_inline(lines[i].strip())}</div>")
                i += 1
            out.append(f'<div class="meta-box">{"".join(meta_lines)}</div>')
            continue

        # Paragraph
        para_lines: list[str] = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "```", "|", "- ", "!["))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


def build_document() -> str:
    body_html = md_to_html(REPORT_MD.read_text(encoding="utf-8"))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>CareerMatch Project Report</title>
<style>
  @page {{
    size: letter;
    margin: 0.72in 0.75in 0.78in;
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 8.5pt;
      color: #666666;
    }}
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10.3pt;
    line-height: 1.52;
    color: #111111;
    margin: 0;
  }}
  .report-title {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 23pt;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0 0 10pt;
    padding-bottom: 8pt;
    border-bottom: 2px solid #111111;
  }}
  .meta-box {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 9.5pt;
    color: #333333;
    background: #f6f7f9;
    border: 1px solid #dddddd;
    padding: 9pt 12pt;
    margin-bottom: 16pt;
    line-height: 1.55;
  }}
  h2 {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 14.5pt;
    font-weight: 700;
    margin: 20pt 0 8pt;
    padding-bottom: 4pt;
    border-bottom: 1px solid #d4d4d4;
    break-after: avoid;
    page-break-after: avoid;
  }}
  h3 {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 11.4pt;
    font-weight: 700;
    color: #1f2937;
    margin: 13pt 0 5pt;
    break-after: avoid;
    page-break-after: avoid;
  }}
  h4 {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 10.2pt;
    font-weight: 700;
    color: #374151;
    margin: 10pt 0 4pt;
    break-after: avoid;
    page-break-after: avoid;
  }}
  p {{
    margin: 0 0 8pt;
    text-align: left;
  }}
  ul, ol {{
    margin: 4pt 0 10pt;
    padding-left: 18pt;
  }}
  li {{
    margin-bottom: 4pt;
  }}
  .sub-list {{
    margin: 4pt 0 4pt;
  }}
  code {{
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    font-size: 8.8pt;
    background: #f3f4f6;
    border: 0.5pt solid #e5e7eb;
    padding: 0.5pt 3pt;
    border-radius: 2pt;
  }}
  .code-block {{
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    font-size: 8.3pt;
    line-height: 1.44;
    background: #111827;
    color: #f3f4f6;
    padding: 9pt 11pt;
    border-radius: 4pt;
    margin: 8pt 0 12pt;
    white-space: pre-wrap;
    word-break: break-word;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  .table-wrap {{
    margin: 8pt 0 12pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 8.5pt;
    line-height: 1.38;
  }}
  th, td {{
    border: 1px solid #d4d4d4;
    padding: 5pt 6.5pt;
    vertical-align: top;
  }}
  th {{
    background: #f3f4f6;
    font-weight: 700;
    color: #111111;
  }}
  tr:nth-child(even) td {{
    background: #fafafa;
  }}
  .fig {{
    margin: 10pt 0 14pt;
    padding: 8pt;
    border: 1px solid #e2e4e8;
    background: #ffffff;
    text-align: center;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  .fig img {{
    max-width: 100%;
    max-height: 4.2in;
    width: auto;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  .fig figcaption {{
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 8.5pt;
    color: #555555;
    margin-top: 6pt;
  }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""


def main() -> None:
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)
    TMP_HTML.write_text(build_document(), encoding="utf-8")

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
    print(f"Exported report PDF to {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
