"""Nine-layout 16:9 deck as PDF, drawn by reportlab instead of LibreOffice.

`scripts/deck.py` builds the .pptx with python-pptx; this module draws the same
nine layouts as vectors with reportlab so the repository can produce
`deck/*.pdf` on a machine that has no LibreOffice at all. Both files read the
same `theme.THEMES` palette, the same `deck` content constants (agenda rows,
bullets, Q&A items, brand strings) and the same slide geometry (`W`, `H`, `M`).
`scripts/selfcheck.py` compares the text of both exports slide by slide, so the
two renderers cannot drift apart unnoticed.
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import deck  # noqa: E402  (content constants + geometry, shared with the pptx)
from theme import (BRAND_CN, EVENT_DATE, EVENT_EN, EVENT_VENUE, THEMES,  # noqa: E402
                   family, register_fonts)

PT = 72.0                      # points per inch
W_PT = round(deck.W * PT)      # 960 pt = 13.333 in
H_PT = round(deck.H * PT)      # 540 pt = 7.5 in

# copy that only the deck uses; kept next to the drawing code and verified
# against the pptx text by selfcheck.py
COVER_EYEBROW = "2026 会员大会  ·  " + EVENT_EN
COVER_SUB = "从场地运营方到产业资源连接平台"
COVER_EN = "MEMBER SPACE"
COVER_YEAR = "2026"
COVER_TAG = "ANNUAL MEMBER SUMMIT"
SECTION_NO = "01"
SECTION_TITLE = "平台升级"
SECTION_TAG = "2026 / STAGE IV"
TEXT_EYEBROW = "平台能力  /  CAPABILITIES"
TEXT_TITLE = "会员数据中台与 CRM"
TEXT_QUOTE = "把场地\n变成连接"
TEXT_QUOTE_SUB = "会员空间平台\n价值主张"
IMAGE_EYEBROW = "现场  /  ON SITE"
IMAGE_TITLE = "会员空间的日常"
IMAGE_BODY = "工作日的下午，会员企业在共享客厅交换资源；\n每场活动结束后，参与记录自动回到会员档案。"
IMAGE_PULL = "空间是入口，连接才是产品。"
IMAGE_CAPTION = "会员空间平台 · 现场影像"
DATA_EYEBROW = "2026 年度数据  /  BY THE NUMBERS"
DATA_TITLE = "会员规模稳步增长"
DATA_SUB = "会员企业数量（家）· 按季度"
DATA_VALUES = [62, 74, 88, 100]
DATA_LABELS = ["Q1", "Q2", "Q3", "Q4"]
DATA_STATS = [("48 场", "年度活动"), ("82%", "资源对接成功率"), ("4.8 / 5", "会员满意度")]
GUEST_EYEBROW = "主旨演讲  /  KEYNOTE"
GUEST_NAME = "林清和"
GUEST_ROLE = "示例机构 · 首席策略官"
GUEST_BIO = ("长期关注产业园区与会员制组织的增长路径，\n"
             "主持过多家会员平台的数字化升级项目。\n"
             "本次分享聚焦「从场地到平台」的三步路径。")
GUEST_TIME = "10:20  ·  主会场"
GUEST_CAPTION = "会员空间平台 · 嘉宾影像"
QA_TITLE = "问答"
QA_EN = "Q & A"
QA_HINT = "现场提问  ·  每人 2 分钟"
QA_FOOT = "扫码提交问题，主持人现场抽取"
END_TITLE = "谢谢"
END_EN = "THANK YOU"
END_LINE = "会员空间平台  ·  2026 会员大会"


# deck.py paints through theme slots: SAND is ACCENT_2, INK is TEXT_2. The
# theme writer maps accent2 -> secondary and dk2 -> primary, so the PDF uses
# those resolved values; hairlines are the literal RGB gray used by deck.py.
HAIRLINE_HEX = "#D8CDBA"


def _palette(theme_name):
    p = THEMES[theme_name]
    return {
        "primary": p["primary"], "secondary": p["secondary"], "accent": p["accent"],
        "ink": p["primary"], "sand": p["secondary"], "line": HAIRLINE_HEX,
        "muted": p["muted"], "white": "#FFFFFF",
    }


def _runs(c, x_in, y_in, s, size, color, bold=False, align="left", lead=1.25):
    """Draw text with its top-left corner at (x_in, y_in) inches, pptx style."""
    c.setFont(family(bold), size)
    c.setFillColor(color)
    step = size * lead
    for i, seg in enumerate(str(s).split("\n")):
        baseline = H_PT - (y_in * PT) - (size * 0.78) - i * step
        if align == "right":
            c.drawRightString(x_in * PT, baseline, seg)
        elif align == "center":
            c.drawCentredString(x_in * PT, baseline, seg)
        else:
            c.drawString(x_in * PT, baseline, seg)


def _rect(c, x_in, y_in, w_in, h_in, color, radius=None):
    c.setFillColor(color)
    c.setStrokeColor(color)
    x, y = x_in * PT, H_PT - (y_in + h_in) * PT
    if radius:
        c.roundRect(x, y, w_in * PT, h_in * PT, radius * PT, stroke=0, fill=1)
    else:
        c.rect(x, y, w_in * PT, h_in * PT, stroke=0, fill=1)


def _oval(c, x_in, y_in, w_in, h_in, color):
    c.setFillColor(color)
    c.ellipse(x_in * PT, H_PT - (y_in + h_in) * PT, (x_in + w_in) * PT,
              H_PT - y_in * PT, stroke=0, fill=1)


def _line(c, x1, y1, x2, y2, color, width=1.0):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x1 * PT, H_PT - y1 * PT, x2 * PT, H_PT - y2 * PT)


def _brand(c, pal, dark=False):
    _rect(c, deck.M, 0.52, 0.165, 0.165, pal["secondary"] if dark else pal["accent"])
    _runs(c, deck.M + 0.26, 0.47, BRAND_CN, 11, pal["white"] if dark else pal["ink"])


def _footer(c, pal, page, label, dark=False):
    color = pal["white"] if dark else pal["muted"]
    _runs(c, deck.M, 7.0, BRAND_CN + "  /  " + label, 8.5, color)
    _runs(c, 10.6, 7.0, "%02d" % page, 8.5, color, align="right")


# ------------------------------------------------------------------ layouts
def cover(c, pal):
    _rect(c, 0, 0, deck.W, deck.H, pal["sand"])
    _rect(c, 9.72, 0, deck.W - 9.72, deck.H, pal["primary"])
    _rect(c, 9.72, 0, 0.07, deck.H, pal["accent"])
    _brand(c, pal)
    _runs(c, deck.M, 1.95, COVER_EYEBROW, 12, pal["accent"], bold=True)
    _runs(c, deck.M, 2.4, BRAND_CN, 58, pal["ink"], bold=True)
    _runs(c, deck.M, 3.95, COVER_SUB, 21, pal["ink"])
    _line(c, deck.M, 4.78, deck.M + 2.2, 4.78, pal["accent"], 2.2)
    _runs(c, deck.M, 5.02, EVENT_DATE + "  ·  " + EVENT_VENUE, 12, pal["muted"])
    _runs(c, 9.98, 0.55, COVER_EN, 10, pal["white"])
    _runs(c, 9.98, 5.55, COVER_YEAR, 62, pal["white"], bold=True)
    _line(c, 9.98, 5.42, 12.55, 5.42, pal["accent"], 1.6)
    _runs(c, 9.98, 6.6, COVER_TAG, 9, pal["secondary"])


def agenda(c, pal):
    _brand(c, pal)
    _runs(c, deck.M, 1.02, "大会议程", 40, pal["ink"], bold=True)
    _runs(c, 11.0, 1.15, "AGENDA", 11, pal["accent"], bold=True, align="right")
    _line(c, deck.M, 1.9, 12.52, 1.9, pal["accent"], 1.4)
    _rect(c, 12.16, 1.83, 0.36, 0.14, pal["secondary"])   # secondary tab
    y = 2.28
    for i, (when, what, who) in enumerate(deck.AGENDA_ROWS):
        _runs(c, deck.M, y + 0.05, when, 11, pal["ink"], bold=True)
        _runs(c, 1.95, y, what, 17, pal["ink"])
        _runs(c, 9.55, y + 0.07, who, 11.5, pal["muted"], align="right")
        if i < len(deck.AGENDA_ROWS) - 1:
            _line(c, deck.M, y + 0.62, 12.52, y + 0.62, pal["line"], 0.75)
        y += 0.72
    _footer(c, pal, 2, "大会议程")


def section(c, pal):
    _rect(c, 0, 0, deck.W, deck.H, pal["primary"])
    _brand(c, pal, dark=True)
    _runs(c, deck.M, 1.5, SECTION_NO, 108, pal["accent"], bold=True)
    _line(c, deck.M + 0.02, 3.5, deck.M + 2.4, 3.5, pal["secondary"], 1.4)
    _runs(c, deck.M, 3.72, SECTION_TITLE, 54, pal["white"], bold=True)
    _runs(c, deck.M, 4.85, COVER_SUB, 20, pal["secondary"])
    _rect(c, 10.2, 4.3, 0.28, 0.28, pal["accent"])
    _runs(c, 10.2, 4.75, SECTION_TAG, 9, pal["secondary"])
    _footer(c, pal, 3, "章节页", dark=True)


def text_page(c, pal):
    _brand(c, pal)
    _rect(c, deck.M, 1.15, 0.055, 5.1, pal["accent"])
    _runs(c, deck.M + 0.28, 1.12, TEXT_EYEBROW, 10, pal["accent"], bold=True)
    _runs(c, deck.M + 0.28, 1.5, TEXT_TITLE, 36, pal["ink"], bold=True)
    y = 2.95
    for title, desc in deck.BULLETS:
        _rect(c, deck.M + 0.3, y + 0.07, 0.12, 0.12, pal["accent"])
        _runs(c, deck.M + 0.58, y, title, 17, pal["ink"], bold=True)
        _runs(c, deck.M + 0.58, y + 0.38, desc, 12.5, pal["muted"])
        y += 1.12
    _rect(c, 9.55, 1.15, 2.98, 5.1, pal["secondary"])
    _runs(c, 9.9, 2.4, TEXT_QUOTE, 24, pal["ink"], bold=True, lead=1.28)
    _line(c, 9.9, 4.55, 10.9, 4.55, pal["accent"], 1.6)
    _runs(c, 9.9, 4.75, TEXT_QUOTE_SUB, 9, pal["muted"], lead=1.35)
    _footer(c, pal, 4, "正文页")


def image_page(c, pal):
    _brand(c, pal)
    _runs(c, deck.M, 1.12, IMAGE_EYEBROW, 10, pal["accent"], bold=True)
    _runs(c, deck.M, 1.5, IMAGE_TITLE, 36, pal["ink"], bold=True)
    _runs(c, deck.M, 2.95, IMAGE_BODY, 13.5, pal["muted"], lead=1.45)
    _line(c, deck.M, 4.42, deck.M + 1.6, 4.42, pal["accent"], 1.8)
    _runs(c, deck.M, 4.6, IMAGE_PULL, 15, pal["ink"], bold=True)
    _rect(c, 7.6, 1.15, 4.92, 5.05, pal["secondary"])
    _oval(c, 9.15, 1.85, 1.82, 1.82, pal["primary"])
    _rect(c, 8.35, 3.55, 3.42, 1.95, pal["primary"], radius=0.5)
    _runs(c, 10.05, 5.78, IMAGE_CAPTION, 8.5, pal["muted"], align="center")
    _footer(c, pal, 5, "图文页")


def data_page(c, pal):
    _brand(c, pal)
    _runs(c, deck.M, 1.12, DATA_EYEBROW, 10, pal["accent"], bold=True)
    _runs(c, deck.M, 1.5, DATA_TITLE, 36, pal["ink"], bold=True)
    _runs(c, deck.M, 2.2, DATA_SUB, 10.5, pal["muted"])
    base_y, top_y = 5.95, 3.0
    _line(c, 0.95, base_y, 7.25, base_y, pal["line"], 1.2)
    _rect(c, 0.95, 6.34, 6.3, 0.05, pal["secondary"])      # secondary axis band
    x = 1.2
    for i, (value, label) in enumerate(zip(DATA_VALUES, DATA_LABELS)):
        h = (value / 100.0) * (base_y - top_y)
        _rect(c, x, base_y - h, 0.88, h, pal["primary"] if i == len(DATA_VALUES) - 1 else pal["accent"])
        _runs(c, x + 0.34, base_y - h - 0.34, str(value), 13, pal["ink"], bold=True, align="center")
        _runs(c, x + 0.34, base_y + 0.1, label, 10, pal["muted"], align="center")
        x += 1.43
    _line(c, 8.55, 1.4, 8.55, 6.2, pal["line"], 0.9)
    _runs(c, 8.9, 1.45, "100+", 56, pal["ink"], bold=True)
    _runs(c, 8.92, 2.35, "会员企业", 12, pal["muted"])
    y = 3.0
    for value, label in DATA_STATS:
        _runs(c, 8.9, y, value, 17, pal["accent"], bold=True)
        _runs(c, 8.9, y + 0.34, label, 9.5, pal["muted"])
        _line(c, 8.9, y + 0.78, 12.3, y + 0.78, pal["line"], 0.7)
        y += 1.02
    _footer(c, pal, 6, "数据页")


def guest_page(c, pal):
    _brand(c, pal)
    _rect(c, deck.M, 1.3, 4.2, 4.75, pal["secondary"])
    _oval(c, 2.32, 1.95, 1.18, 1.18, pal["primary"])
    _rect(c, 1.52, 3.3, 2.78, 2.2, pal["primary"], radius=0.55)
    _runs(c, 2.9, 5.5, GUEST_CAPTION, 8.5, pal["muted"], align="center")
    _runs(c, 5.55, 1.28, GUEST_EYEBROW, 10, pal["accent"], bold=True)
    _runs(c, 5.55, 1.68, GUEST_NAME, 44, pal["ink"], bold=True)
    _runs(c, 5.57, 2.62, GUEST_ROLE, 13, pal["muted"])
    _line(c, 5.57, 3.05, 7.0, 3.05, pal["accent"], 1.8)
    _runs(c, 5.57, 3.28, GUEST_BIO, 12.5, pal["muted"], lead=1.5)
    _runs(c, 5.57, 5.45, GUEST_TIME, 11, pal["ink"], bold=True)
    _footer(c, pal, 7, "嘉宾介绍页")


def qa_page(c, pal):
    _rect(c, 0, 0, deck.W, deck.H, pal["sand"])
    _brand(c, pal)
    _runs(c, deck.M, 1.55, QA_TITLE, 96, pal["ink"], bold=True)
    _runs(c, 0.9, 4.05, QA_EN, 20, pal["accent"], bold=True)
    _line(c, 0.9, 4.55, 5.8, 4.55, pal["accent"], 1.6)
    _runs(c, 0.9, 4.72, QA_HINT, 10.5, pal["muted"])
    y = 1.42
    for num, q in deck.QA_ITEMS:
        _runs(c, 7.3, y, num, 11, pal["accent"], bold=True)
        _runs(c, 7.9, y - 0.06, q, 13.5, pal["ink"])
        _line(c, 7.3, y + 0.58, 12.4, y + 0.58, pal["line"], 0.7)
        y += 0.95
    _runs(c, 7.3, 5.5, QA_FOOT, 9.5, pal["muted"])
    _footer(c, pal, 8, "问答页")


def end_page(c, pal):
    _rect(c, 0, 0, deck.W, deck.H, pal["primary"])
    _rect(c, 0, deck.H - 0.16, deck.W, 0.16, pal["accent"])
    _rect(c, deck.M, 0.52, 0.165, 0.165, pal["secondary"])
    _runs(c, deck.M + 0.26, 0.47, BRAND_CN, 11, pal["white"])
    _runs(c, deck.M, 1.95, END_TITLE, 88, pal["white"], bold=True)
    _runs(c, deck.M + 0.04, 4.05, END_EN, 14, pal["secondary"])
    _line(c, deck.M, 4.45, deck.M + 2.4, 4.45, pal["accent"], 1.8)
    _runs(c, deck.M, 4.65, END_LINE, 12, pal["white"])
    _runs(c, deck.M, 5.02, EVENT_DATE + "  ·  " + EVENT_VENUE, 10, pal["secondary"])
    _runs(c, 10.9, 5.6, COVER_YEAR, 44, pal["secondary"], bold=True, align="right")


PAGES = [cover, agenda, section, text_page, image_page, data_page,
         guest_page, qa_page, end_page]


def build_pdf(out_dir, theme_name="default"):
    """Write deck/member-space-platform-<theme>.pdf, nine 16:9 pages."""
    register_fonts()
    pal = _palette(theme_name)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / ("member-space-platform-" + theme_name + ".pdf")
    c = Canvas(str(path), pagesize=(W_PT, H_PT), initialFontName=family(False))
    c.setTitle("会员空间平台 2026 会员大会 · 演示模板（" + theme_name + "）")
    c.setAuthor("会员空间平台")
    c.setSubject("16:9 nine-layout deck, theme " + theme_name)
    for fn in PAGES:
        fn(c, pal)
        c.showPage()
    c.save()
    return {"path": str(path), "theme": theme_name, "slides": len(PAGES),
            "size_in": [deck.W, deck.H], "size_pt": [W_PT, H_PT],
            "layouts": [name for name, _ in deck.LAYOUTS]}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="draw the 16:9 deck as PDF")
    parser.add_argument("--theme", default="default", choices=sorted(THEMES))
    parser.add_argument("--out", default=str(ROOT / "deck"))
    args = parser.parse_args(argv)
    print(build_pdf(args.out, args.theme))


if __name__ == "__main__":
    main()
