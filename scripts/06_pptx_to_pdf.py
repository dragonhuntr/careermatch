"""Step 6: Render CareerMatch_Final_Presentation.pptx to an exact 16:9 vector PDF via headless Chrome."""

from __future__ import annotations

import base64
import html
import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN

ROOT = Path(__file__).resolve().parent.parent
IN_PPTX = ROOT / "CareerMatch_Final_Presentation.pptx"
OUT_PDF = ROOT / "CareerMatch_Final_Presentation.pdf"
TMP_HTML = ROOT / "data" / "_slides_render.html"

EMU_PER_INCH = 914400.0


def _in(emu: int | None) -> float:
    return (emu or 0) / EMU_PER_INCH


def _rgb_css(color_obj, default: str = "transparent") -> str:
    try:
        rgb = color_obj.rgb
        if rgb is not None:
            return f"#{rgb}"
    except Exception:
        pass
    return default


def _fill_css(fill) -> str:
    try:
        if fill.type is not None:
            return _rgb_css(fill.fore_color, "transparent")
    except Exception:
        pass
    return "transparent"


def _align_css(align) -> str:
    if align == PP_ALIGN.CENTER:
        return "center"
    if align == PP_ALIGN.RIGHT:
        return "right"
    return "left"


def _render_paragraphs(tf) -> str:
    parts: list[str] = []
    for p in tf.paragraphs:
        txt = html.escape(p.text)
        size_pt = p.font.size.pt if p.font.size else 13
        weight = "700" if p.font.bold else "400"
        color = _rgb_css(p.font.color, "#0F172A")
        align = _align_css(p.alignment)
        mb = p.space_after.pt if p.space_after else 3
        mt = p.space_before.pt if p.space_before else 0
        content = txt if txt else "&nbsp;"
        parts.append(
            f'<div style="font-size:{size_pt}pt;font-weight:{weight};color:{color};'
            f'text-align:{align};margin-top:{mt}pt;margin-bottom:{mb}pt;line-height:1.32;">'
            f"{content}</div>"
        )
    return "".join(parts)


def pptx_to_html(pptx_path: Path) -> str:
    prs = Presentation(str(pptx_path))
    w_in = _in(prs.slide_width)
    h_in = _in(prs.slide_height)

    slides_html: list[str] = []
    for slide in prs.slides:
        bg = _fill_css(slide.background.fill)
        if bg == "transparent":
            bg = "#FFFFFF"

        elements: list[str] = []
        for sh in slide.shapes:
            left = _in(sh.left)
            top = _in(sh.top)
            width = _in(sh.width)
            height = _in(sh.height)
            base_pos = f"position:absolute;left:{left:.4f}in;top:{top:.4f}in;width:{width:.4f}in;height:{height:.4f}in;"

            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                blob = sh.image.blob
                ext = sh.image.ext or "png"
                mime = "image/jpeg" if ext.lower() in {"jpg", "jpeg"} else f"image/{ext.lower()}"
                b64 = base64.b64encode(blob).decode("ascii")
                elements.append(
                    f'<img src="data:{mime};base64,{b64}" style="{base_pos}object-fit:contain;" />'
                )
            elif sh.shape_type == MSO_SHAPE_TYPE.TABLE:
                tbl = sh.table
                rows_html = []
                for r in tbl.rows:
                    cells_html = []
                    for c in r.cells:
                        cbg = _fill_css(c.fill)
                        inner = _render_paragraphs(c.text_frame)
                        cells_html.append(
                            f'<td style="background:{cbg};padding:6pt 10pt;border:0.75pt solid #E2E8F0;vertical-align:middle;">{inner}</td>'
                        )
                    rows_html.append("<tr>" + "".join(cells_html) + "</tr>")
                elements.append(
                    f'<table style="{base_pos}border-collapse:collapse;table-layout:auto;">{"".join(rows_html)}</table>'
                )
            else:
                sbg = _fill_css(sh.fill)
                border_css = "border:none;"
                try:
                    if sh.line and sh.line.fill.type is not None:
                        bc = _rgb_css(sh.line.color, "")
                        if bc:
                            border_css = f"border:1pt solid {bc};"
                except Exception:
                    pass
                radius = "0px"
                try:
                    if sh.auto_shape_type is not None and "ROUNDED" in str(sh.auto_shape_type):
                        adj = sh.adjustments[0] if len(sh.adjustments) else 0.04
                        radius = "999px" if adj >= 0.4 else "10px"
                except Exception:
                    pass

                pad_css = ""
                inner = ""
                if sh.has_text_frame:
                    tf = sh.text_frame
                    pl = _in(tf.margin_left)
                    pr = _in(tf.margin_right)
                    pt = _in(tf.margin_top)
                    pb = _in(tf.margin_bottom)
                    pad_css = f"padding:{pt:.3f}in {pr:.3f}in {pb:.3f}in {pl:.3f}in;"
                    inner = _render_paragraphs(tf)

                elements.append(
                    f'<div style="{base_pos}background:{sbg};{border_css}border-radius:{radius};'
                    f'box-sizing:border-box;overflow:hidden;{pad_css}">{inner}</div>'
                )

        slides_html.append(
            f'<section class="slide" style="background:{bg};">{"".join(elements)}</section>'
        )

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  @page {{
    size: {w_in:.3f}in {h_in:.3f}in;
    margin: 0;
  }}
  * {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  }}
  .slide {{
    position: relative;
    width: {w_in:.3f}in;
    height: {h_in:.3f}in;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
  }}
  .slide:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
</style>
</head>
<body>
{"".join(slides_html)}
</body>
</html>
"""


def main() -> None:
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)
    TMP_HTML.write_text(pptx_to_html(IN_PPTX), encoding="utf-8")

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
    print(f"Exported 14-page presentation PDF to {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
