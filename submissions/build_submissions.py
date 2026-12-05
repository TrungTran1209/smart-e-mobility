"""Build synchronized DOCX and PDF deliverables from submissions/*.md + diagrams + screenshots.

Usage:
    python submissions/build_submissions.py
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

SUB_DIR = Path(__file__).resolve().parent
CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

INLINE_RE = re.compile(
    r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\))"
)
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")
OL_RE = re.compile(r"^(\d+)\.\s+(.*)$")


def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Chrome or Edge executable not found for PDF rendering.")


def parse_markdown_blocks(md_text: str) -> list[dict[str, Any]]:
    lines = md_text.splitlines()
    blocks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)

    while i < n:
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        # Image on its own line
        m_img = IMAGE_RE.match(stripped)
        if m_img:
            blocks.append({"type": "image", "alt": m_img.group(1), "src": m_img.group(2)})
            i += 1
            continue

        # Heading
        m_h = HEADING_RE.match(stripped)
        if m_h:
            blocks.append({"type": "heading", "level": len(m_h.group(1)), "text": m_h.group(2).strip()})
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            blocks.append({"type": "quote", "text": " ".join(q_lines)})
            continue

        # Pipe table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                while len(row) < len(header):
                    row.append("")
                rows.append(row[: len(header)])
                i += 1
            blocks.append({"type": "table", "header": header, "rows": rows})
            continue

        # Unordered or ordered list (may contain indented image lines!)
        if stripped.startswith("- ") or OL_RE.match(stripped):
            is_ordered = bool(OL_RE.match(stripped))
            items: list[dict[str, Any]] = []
            while i < n:
                cur = lines[i].strip()
                if not cur:
                    i += 1
                    break
                if cur.startswith("- ") and not is_ordered:
                    items.append({"text": cur[2:].strip(), "images": []})
                    i += 1
                elif OL_RE.match(cur) and is_ordered:
                    items.append({"text": OL_RE.match(cur).group(2).strip(), "images": []})  # type: ignore[union-attr]
                    i += 1
                elif IMAGE_RE.match(cur) and items:
                    mi = IMAGE_RE.match(cur)
                    assert mi is not None
                    items[-1]["images"].append({"alt": mi.group(1), "src": mi.group(2)})
                    i += 1
                else:
                    break
            blocks.append({"type": "ol" if is_ordered else "ul", "items": items})
            continue

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or HEADING_RE.match(nxt)
                or IMAGE_RE.match(nxt)
                or nxt.startswith(">")
                or nxt.startswith("|")
                or nxt.startswith("- ")
                or OL_RE.match(nxt)
            ):
                break
            p_lines.append(nxt)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(p_lines)})

    return blocks


def render_inline_html(text: str) -> str:
    parts = INLINE_RE.split(text)
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
        elif part.startswith("**") and part.endswith("**"):
            out.append(f"<strong>{html.escape(part[2:-2])}</strong>")
        elif part.startswith("*") and part.endswith("*"):
            out.append(f"<em>{html.escape(part[1:-1])}</em>")
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            idx = part.index("](")
            label = part[1:idx]
            href = part[idx + 2 : -1]
            if href.startswith("http"):
                out.append(f'<a href="{html.escape(href)}">{html.escape(label)}</a>')
            else:
                out.append(f"<span class='ref'>{html.escape(label)}</span>")
        else:
            out.append(html.escape(part))
    return "".join(out)


def blocks_to_html(blocks: list[dict[str, Any]], base_dir: Path) -> str:
    chunks: list[str] = []
    for b in blocks:
        t = b["type"]
        if t == "heading":
            lvl = min(max(b["level"], 1), 4)
            chunks.append(f"<h{lvl}>{render_inline_html(b['text'])}</h{lvl}>")
        elif t == "paragraph":
            chunks.append(f"<p>{render_inline_html(b['text'])}</p>")
        elif t == "quote":
            chunks.append(f"<blockquote>{render_inline_html(b['text'])}</blockquote>")
        elif t == "image":
            img_path = (base_dir / b["src"]).resolve()
            if img_path.exists():
                uri = img_path.as_uri()
                alt = html.escape(b["alt"] or img_path.stem)
                chunks.append(
                    f'<figure><img src="{uri}" alt="{alt}" /><figcaption>{alt}</figcaption></figure>'
                )
        elif t == "table":
            ths = "".join(f"<th>{render_inline_html(c)}</th>" for c in b["header"])
            trs = []
            for row in b["rows"]:
                tds = "".join(f"<td>{render_inline_html(c)}</td>" for c in row)
                trs.append(f"<tr>{tds}</tr>")
            chunks.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>")
        elif t in ("ul", "ol"):
            lis = []
            for item in b["items"]:
                imgs_html = ""
                for im in item["images"]:
                    img_path = (base_dir / im["src"]).resolve()
                    if img_path.exists():
                        uri = img_path.as_uri()
                        alt = html.escape(im["alt"] or img_path.stem)
                        imgs_html += (
                            f'<figure><img src="{uri}" alt="{alt}" /><figcaption>{alt}</figcaption></figure>'
                        )
                lis.append(f"<li>{render_inline_html(item['text'])}{imgs_html}</li>")
            chunks.append(f"<{t}>{''.join(lis)}</{t}>")
    return "\n".join(chunks)


HTML_TEMPLATE = """<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<title>{title}</title>
<style>
  @page {{ size: A4; margin: 16mm 15mm 18mm 15mm; }}
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 10.2pt;
    line-height: 1.5;
    color: #0f172a;
    margin: 0;
  }}
  .banner {{
    border-bottom: 2.5px solid #1d4ed8;
    padding-bottom: 8px;
    margin-bottom: 14px;
    display: flex;
    justify-content: space-between;
    font-size: 8.5pt;
    color: #475569;
  }}
  .banner strong {{ color: #1d4ed8; }}
  h1 {{ font-size: 18pt; color: #0f172a; margin: 14px 0 8px; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 4px; page-break-after: avoid; }}
  h2 {{ font-size: 13.5pt; color: #1e40af; margin: 14px 0 6px; page-break-after: avoid; }}
  h3 {{ font-size: 11.2pt; color: #1e293b; margin: 10px 0 4px; page-break-after: avoid; }}
  h4 {{ font-size: 10.2pt; color: #334155; margin: 8px 0 4px; page-break-after: avoid; }}
  p {{ margin: 5px 0 8px; text-align: justify; }}
  blockquote {{
    margin: 8px 0;
    padding: 8px 12px;
    border-left: 3.5px solid #2563eb;
    background: #eff6ff;
    color: #1e3a8a;
    border-radius: 0 6px 6px 0;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 9pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }}
  .ref {{ color: #1d4ed8; font-weight: 500; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px;
    font-size: 9pt;
    page-break-inside: auto;
  }}
  thead {{ display: table-header-group; }}
  tr {{ page-break-inside: avoid; }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 5px 7px;
    text-align: left;
    vertical-align: top;
  }}
  th {{ background: #eff6ff; color: #1e3a8a; font-weight: 600; }}
  ul, ol {{ margin: 4px 0 8px; padding-left: 20px; }}
  li {{ margin: 3px 0; }}
  figure {{
    margin: 10px 0 14px;
    text-align: center;
    page-break-inside: avoid;
  }}
  figure img {{
    max-width: 100%;
    max-height: 220mm;
    width: auto;
    height: auto;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
  }}
  figcaption {{
    margin-top: 4px;
    font-size: 8.5pt;
    color: #475569;
    font-style: italic;
  }}
  .section-break {{ page-break-before: always; }}
</style>
</head>
<body>
  <div class="banner">
    <span><strong>VELOHUB</strong> · SMART E-MOBILITY HUB (ĐHQG-HCM)</span>
    <span>CO3001 · HK261 · {subtitle}</span>
  </div>
  {body}
</body>
</html>
"""


def add_inline_runs(paragraph: Any, text: str) -> None:
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            r = paragraph.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        elif part.startswith("**") and part.endswith("**"):
            r = paragraph.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("*") and part.endswith("*"):
            r = paragraph.add_run(part[1:-1])
            r.italic = True
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            label = part[1 : part.index("](")]
            r = paragraph.add_run(label)
            r.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        else:
            paragraph.add_run(part)


def set_cell_shading(cell: Any, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    tc_pr.append(shd)


def append_blocks_to_docx(doc: Document, blocks: list[dict[str, Any]], base_dir: Path) -> None:
    for b in blocks:
        t = b["type"]
        if t == "heading":
            lvl = min(max(b["level"], 1), 4)
            h = doc.add_heading(level=lvl)
            add_inline_runs(h, b["text"])
        elif t == "paragraph":
            p = doc.add_paragraph()
            add_inline_runs(p, b["text"])
        elif t == "quote":
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            r = p.add_run(b["text"])
            r.italic = True
            r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        elif t == "image":
            img_path = (base_dir / b["src"]).resolve()
            if img_path.exists():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(str(img_path), width=Inches(6.2))
                cap = doc.add_paragraph(b["alt"] or img_path.stem)
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if cap.runs:
                    cap.runs[0].italic = True
                    cap.runs[0].font.size = Pt(8.5)
                    cap.runs[0].font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        elif t == "table":
            table = doc.add_table(rows=1 + len(b["rows"]), cols=len(b["header"]))
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            for c_idx, h_text in enumerate(b["header"]):
                cell = table.rows[0].cells[c_idx]
                set_cell_shading(cell, "EFF6FF")
                p = cell.paragraphs[0]
                r = p.add_run(h_text)
                r.bold = True
                r.font.size = Pt(9)
            for r_idx, row in enumerate(b["rows"], start=1):
                for c_idx, val in enumerate(row):
                    p = table.rows[r_idx].cells[c_idx].paragraphs[0]
                    add_inline_runs(p, val)
                    for run in p.runs:
                        run.font.size = Pt(8.8)
            doc.add_paragraph()
        elif t in ("ul", "ol"):
            style_name = "List Number" if t == "ol" else "List Bullet"
            for item in b["items"]:
                p = doc.add_paragraph(style=style_name)
                add_inline_runs(p, item["text"])
                for im in item["images"]:
                    img_path = (base_dir / im["src"]).resolve()
                    if img_path.exists():
                        ip = doc.add_paragraph()
                        ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        ip.add_run().add_picture(str(img_path), width=Inches(6.0))
                        cap = doc.add_paragraph(im["alt"] or img_path.stem)
                        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        if cap.runs:
                            cap.runs[0].italic = True
                            cap.runs[0].font.size = Pt(8.5)


def build_bundle(
    browser: Path,
    out_stem: str,
    title: str,
    subtitle: str,
    md_files: list[str],
) -> None:
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    html_sections: list[str] = []
    for idx, fname in enumerate(md_files):
        md_path = SUB_DIR / fname
        blocks = parse_markdown_blocks(md_path.read_text(encoding="utf-8"))
        if idx > 0:
            doc.add_page_break()
            html_sections.append('<div class="section-break"></div>')
        append_blocks_to_docx(doc, blocks, SUB_DIR)
        html_sections.append(blocks_to_html(blocks, SUB_DIR))

    docx_path = SUB_DIR / f"{out_stem}.docx"
    pdf_path = SUB_DIR / f"{out_stem}.pdf"
    doc.save(str(docx_path))

    full_html = HTML_TEMPLATE.format(
        title=html.escape(title),
        subtitle=html.escape(subtitle),
        body="\n".join(html_sections),
    )
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_html = Path(tmp.name)

    try:
        subprocess.run(
            [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                tmp_html.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        tmp_html.unlink(missing_ok=True)

    print(f"[BUILT] {docx_path.name} ({docx_path.stat().st_size // 1024} KB) & {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB)")


def main() -> None:
    browser = find_browser()
    bundles = [
        (
            "Submission1.sample",
            "Submission #1 — Đặc tả yêu cầu (VeloHub)",
            "Submission #1 · Đặc tả yêu cầu",
            ["Submission1.md", "APPENDIX_RULES.md"],
        ),
        (
            "Submission2.sample",
            "Submission #2 — UI, Sequence, Activity & State (VeloHub)",
            "Submission #2 · UI & Behavioral Diagrams",
            ["Submission2.md"],
        ),
        (
            "Submission3.sample",
            "Submission #3 — Kiến trúc, Thiết kế lớp & Kiểm thử (VeloHub)",
            "Submission #3 · Architecture, Class & Testing",
            ["Submission3.md", "METHOD_CATALOG.md", "VALIDATION.md"],
        ),
        (
            "Submission4_Final.sample",
            "Submission #final — Báo cáo tổng hợp VeloHub",
            "Submission #final · Báo cáo tổng hợp đầy đủ (#1–#3 + Demo + AI)",
            [
                "Submission4_Final.md",
                "Submission1.md",
                "Submission2.md",
                "Submission3.md",
                "APPENDIX_RULES.md",
                "METHOD_CATALOG.md",
                "VALIDATION.md",
                "REFERENCES.md",
            ],
        ),
        (
            "Bao_cao_gap_thay.sample",
            "Báo cáo tiến độ gặp giảng viên (VeloHub)",
            "Báo cáo gặp giảng viên",
            ["BAO_CAO_GAP_THAY_MAU.md"],
        ),
    ]
    for stem, title, subtitle, files in bundles:
        build_bundle(browser, stem, title, subtitle, files)


if __name__ == "__main__":
    main()
