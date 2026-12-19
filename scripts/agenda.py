"""Agenda sheet: A5 single side and 100 x 210 mm tall strip.

The item count is the single variable: 3 to 10 rows are redistributed
automatically. Type sizes step down with the count but never below BODY_PT
(14 pt) and are always whole points: no half-point interpolation, so the type
stays crisp at 110 dpi previews and on press. When ten rows need the room, the
leading and padding shrink, not the type.
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

import pdfkit
from pdfkit import mmpt
from theme import (family, fit_size, hexcolor, register_fonts, text_width, BRAND_CN, EVENT_CN, EVENT_DATE, EVENT_EN, EVENT_VENUE)

AGENDA_FILE = Path(__file__).resolve().parents[1] / "data" / "agenda.json"

BODY_PT = 14                 # floor for every agenda entry line (time, title, speaker)
TITLE_MIN_PT = 14           # entry title floor; page title stays far above 18 pt
PAGE_TITLE_PT = {"a5": 30, "strip": 25}
TITLE_RAMP = {"a5": {3: 22, 4: 20, 5: 18, 6: 17, 7: 16, 8: 15, 9: 14, 10: 14},
              "strip": {3: 20, 4: 18, 5: 17, 6: 16, 7: 15, 8: 14, 9: 14, 10: 14}}

A5_MM = (148, 210)
STRIP_MM = (100, 210)
COUNTS = tuple(range(3, 11))       # the whole 3-10 sweep, not just the two ends


def load_items():
    data = json.loads(AGENDA_FILE.read_text(encoding="utf-8"))
    return data["items"]


def _rows(n, top, bottom, max_row):
    """Distribute n rows between top and bottom, capped so few items stay a block."""
    row_h = min((top - bottom) / n, max_row)
    start = top - ((top - bottom) - n * row_h) / 2.0
    return row_h, start


def _divider(y, row_h, body_off):
    """Hairline inside the gap between one row's speaker line and the next title."""
    return y - mmpt(min(row_h - 0.7, (body_off + row_h) / 2.0))


def _fit_int(text, max_width_pt, max_size):
    """Largest whole-point size that fits; never below BODY_PT.

    Integer steps only: a 0.5 pt tail would show as uneven stems at 110 dpi
    and on a plate, so the type ramp is 22/20/18/17/16/15/14 pt, nothing else.
    """
    size = int(max_size)
    while size > BODY_PT and text_width(text, size, bold=True) > max_width_pt:
        size -= 1
    return size


def _a5_page(c, count):
    """Draw one A5 page holding count items onto an already open canvas."""
    items = load_items()[:count]
    n = len(items)
    # brand row
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(14), mmpt(196), mmpt(3.2), mmpt(3.2), stroke=0, fill=1)
    pdfkit.draw_tracked(c, mmpt(19), mmpt(196.6), BRAND_CN, 7.5, hexcolor("#1F2A44"), mmpt(0.4))
    pdfkit.draw_tracked(c, mmpt(134), mmpt(196.6), EVENT_EN, 6, hexcolor("#6E7480"),
                        mmpt(0.5), align="right")
    # title block
    c.setFont(family(True), PAGE_TITLE_PT["a5"])
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(14), mmpt(168), "大会议程")
    pdfkit.draw_tracked(c, mmpt(14.6), mmpt(159.5), "AGENDA", 8.5, hexcolor("#E4572E"),
                        mmpt(2.2), bold=True)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(14), mmpt(155.5), mmpt(120), mmpt(0.8), stroke=0, fill=1)
    c.setFont(family(False), 8.5)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(14), mmpt(148.5), EVENT_DATE)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawRightString(mmpt(134), mmpt(148.5), EVENT_VENUE)
    # rows: type steps down with the count, leading takes the squeeze
    top, bottom = 140.0, 24.0
    row_h, start = _rows(n, top, bottom, 30.0)
    title_size = TITLE_RAMP["a5"][n]
    if n <= 4:
        t_off, body_off = 7.2, 14.5
    elif n <= 6:
        t_off, body_off = 6.4, 12.8
    elif n <= 8:
        t_off, body_off = 5.6, 11.4
    else:
        t_off, body_off = 4.7, 9.7
    for i, item in enumerate(items):
        y = mmpt(start - i * row_h)
        c.setFont(family(True), BODY_PT)
        c.setFillColor(hexcolor("#1F2A44"))
        c.drawString(mmpt(14), y - mmpt(t_off), item["time"])
        tsize = _fit_int(item["title"], mmpt(96), title_size)
        c.setFont(family(True), tsize)
        c.setFillColor(hexcolor("#1F2A44"))
        c.drawString(mmpt(40), y - mmpt(t_off), item["title"])
        c.setFont(family(False), BODY_PT)
        c.setFillColor(hexcolor("#6E7480"))
        c.drawString(mmpt(40), y - mmpt(body_off), item["speaker"])
        if i < n - 1:
            yy = _divider(y, row_h, body_off)
            pdfkit.rule(c, mmpt(14), yy, mmpt(134), yy, hexcolor("#D8CDBA"), 0.4)
    # footer
    pdfkit.rule(c, mmpt(14), mmpt(16), mmpt(134), mmpt(16), hexcolor("#D8CDBA"), 0.5)
    c.setFont(family(False), 6.2)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(14), mmpt(10.5), BRAND_CN + " · " + EVENT_CN + " · 议程以现场为准")
    c.drawRightString(mmpt(134), mmpt(10.5), f"{n} 项议程")
    c.showPage()
    return {"items": n, "page_mm": list(A5_MM), "title_pt": title_size,
            "body_pt": BODY_PT, "row_h_mm": round(row_h, 1), "body_off_mm": body_off}


def build_agenda_a5(out_path, count):
    """A5 148 x 210 mm single side, count items (3..10)."""
    register_fonts()
    c = Canvas(str(out_path), pagesize=(mmpt(A5_MM[0]), mmpt(A5_MM[1])),
               initialFontName=family(False))
    c.setTitle("会员空间平台 · 大会议程 A5")
    c.setAuthor("会员空间平台")
    info = _a5_page(c, count)
    c.save()
    return {"path": str(out_path), **info}


def _strip_page(c, count):
    """Draw one 100 x 210 mm strip page holding count items.

    Two lines per entry: the title, then the time and the speaker on one line.
    That keeps every line at BODY_PT even at ten rows, where a three-line entry
    would no longer fit the 100 mm width.
    """
    items = load_items()[:count]
    n = len(items)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(10), mmpt(197), mmpt(3), mmpt(3), stroke=0, fill=1)
    pdfkit.draw_tracked(c, mmpt(14.5), mmpt(197.6), BRAND_CN, 7, hexcolor("#1F2A44"), mmpt(0.4))
    c.setFont(family(True), PAGE_TITLE_PT["strip"])
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(10), mmpt(177), "大会议程")
    pdfkit.draw_tracked(c, mmpt(10.4), mmpt(170), "AGENDA", 7.5, hexcolor("#E4572E"),
                        mmpt(1.8), bold=True)
    c.setFillColor(hexcolor("#E4572E"))
    c.rect(mmpt(10), mmpt(166.5), mmpt(80), mmpt(0.7), stroke=0, fill=1)
    c.setFont(family(False), 7)
    c.setFillColor(hexcolor("#1F2A44"))
    c.drawString(mmpt(10), mmpt(160.5), EVENT_DATE)
    c.setFillColor(hexcolor("#6E7480"))
    c.setFont(family(False), 6.4)
    c.drawString(mmpt(10), mmpt(155.5), EVENT_VENUE)
    top, bottom = 148.0, 22.0
    row_h, start = _rows(n, top, bottom, 34.0)
    title_size = TITLE_RAMP["strip"][n]
    if n <= 4:
        t_off, body_off = 6.8, 14.8
    elif n <= 6:
        t_off, body_off = 6.0, 13.0
    elif n <= 8:
        t_off, body_off = 5.2, 11.2
    else:
        t_off, body_off = 4.6, 9.4
    for i, item in enumerate(items):
        y = mmpt(start - i * row_h)
        tsize = _fit_int(item["title"], mmpt(78), title_size)
        c.setFont(family(True), tsize)
        c.setFillColor(hexcolor("#1F2A44"))
        c.drawString(mmpt(10), y - mmpt(t_off), item["title"])
        c.setFont(family(True), BODY_PT)
        c.setFillColor(hexcolor("#E4572E"))
        c.drawString(mmpt(10), y - mmpt(body_off), item["time"])
        c.setFont(family(False), BODY_PT)
        c.setFillColor(hexcolor("#6E7480"))
        c.drawString(mmpt(28), y - mmpt(body_off), item["speaker"])
        if i < n - 1:
            yy = _divider(y, row_h, body_off)
            pdfkit.rule(c, mmpt(10), yy, mmpt(90), yy, hexcolor("#D8CDBA"), 0.35)
    pdfkit.rule(c, mmpt(10), mmpt(14), mmpt(90), mmpt(14), hexcolor("#D8CDBA"), 0.5)
    c.setFont(family(False), 5.8)
    c.setFillColor(hexcolor("#6E7480"))
    c.drawString(mmpt(10), mmpt(9), BRAND_CN + " · " + EVENT_CN)
    c.drawRightString(mmpt(90), mmpt(9), f"{n} 项")
    c.showPage()
    return {"items": n, "page_mm": list(STRIP_MM), "title_pt": title_size,
            "body_pt": BODY_PT, "row_h_mm": round(row_h, 1), "body_off_mm": body_off}


def build_agenda_strip(out_path, count):
    """100 x 210 mm tall strip, same data, two lines per entry."""
    register_fonts()
    c = Canvas(str(out_path), pagesize=(mmpt(STRIP_MM[0]), mmpt(STRIP_MM[1])),
               initialFontName=family(False))
    c.setTitle("会员空间平台 · 大会议程长条")
    c.setAuthor("会员空间平台")
    info = _strip_page(c, count)
    c.save()
    return {"path": str(out_path), **info}


def build_agenda_range(out_path, layout="a5"):
    """One PDF with one page per item count, 3 through 10."""
    register_fonts()
    size_mm = A5_MM if layout == "a5" else STRIP_MM
    draw = _a5_page if layout == "a5" else _strip_page
    c = Canvas(str(out_path), pagesize=(mmpt(size_mm[0]), mmpt(size_mm[1])),
               initialFontName=family(False))
    c.setTitle("会员空间平台 · 大会议程 3 至 10 项")
    c.setAuthor("会员空间平台")
    pages = []
    for n in COUNTS:
        pages.append(draw(c, n)["items"])
    c.save()
    return {"path": str(out_path), "layout": layout, "pages": len(pages),
            "counts": pages, "page_mm": list(size_mm)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="agenda sheet, 3 to 10 items")
    ap.add_argument("--items", type=int, default=10, choices=range(3, 11))
    ap.add_argument("--layout", default="a5", choices=["a5", "strip"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    fn = build_agenda_a5 if args.layout == "a5" else build_agenda_strip
    print(fn(args.out, args.items))


if __name__ == "__main__":
    main()
