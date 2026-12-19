"""Guiding table cards: four A4 designs (registration, tea break, photo spot, restroom)."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import Color, white
from reportlab.pdfgen.canvas import Canvas

import pdfkit
from pdfkit import mmpt
from theme import (family, hexcolor, mix, register_fonts, text_width, BRAND_CN, EVENT_CN, EVENT_DATE, EVENT_VENUE)

CARDS = [
    {"key": "registration", "cn": "签到处", "en": "REGISTRATION",
     "line": "请出示签到码，领取胸牌与会议手册"},
    {"key": "tea", "cn": "茶歇区", "en": "TEA BREAK",
     "line": "咖啡、茶点与轻食 · 全天开放"},
    {"key": "photo", "cn": "拍照区", "en": "PHOTO SPOT",
     "line": "会员空间平台 · 留下你的会场瞬间"},
    {"key": "restroom", "cn": "洗手间", "en": "RESTROOM",
     "line": "由此前行约 30 米，位于走廊右侧"},
]


def _icon_registration(c, cx, cy, s):
    """Clipboard with a check mark."""
    c.rect(cx - s * 0.34, cy - s * 0.46, s * 0.68, s * 0.86, stroke=0, fill=1)
    c.setFillColor(hexcolor("#1F2A44"))
    c.rect(cx - s * 0.13, cy + s * 0.34, s * 0.26, s * 0.16, stroke=0, fill=1)
    c.setStrokeColor(hexcolor("#1F2A44"))
    c.setLineWidth(s * 0.055)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(cx - s * 0.16, cy - s * 0.02)
    p.lineTo(cx - s * 0.04, cy - s * 0.15)
    p.lineTo(cx + s * 0.22, cy + s * 0.14)
    c.drawPath(p, stroke=1, fill=0)


def _icon_tea(c, cx, cy, s):
    """Cup, saucer and steam."""
    p = c.beginPath()
    p.moveTo(cx - s * 0.32, cy + s * 0.22)
    p.lineTo(cx + s * 0.26, cy + s * 0.22)
    p.lineTo(cx + s * 0.14, cy - s * 0.28)
    p.lineTo(cx - s * 0.18, cy - s * 0.28)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setStrokeColor(hexcolor("#E8DCC8"))
    c.setLineWidth(s * 0.06)
    c.circle(cx + s * 0.34, cy + s * 0.02, s * 0.14, stroke=1, fill=0)
    c.setLineWidth(s * 0.045)
    c.line(cx - s * 0.4, cy - s * 0.34, cx + s * 0.36, cy - s * 0.34)
    for dx in (-0.14, 0.04, 0.22):
        p = c.beginPath()
        p.moveTo(cx + s * dx, cy + s * 0.36)
        p.curveTo(cx + s * (dx - 0.1), cy + s * 0.48, cx + s * (dx + 0.1), cy + s * 0.58,
                  cx + s * dx, cy + s * 0.7)
        c.drawPath(p, stroke=1, fill=0)


def _icon_photo(c, cx, cy, s):
    """Camera body with lens."""
    c.rect(cx - s * 0.46, cy - s * 0.3, s * 0.92, s * 0.6, stroke=0, fill=1)
    c.setFillColor(hexcolor("#1F2A44"))
    c.rect(cx - s * 0.16, cy + s * 0.29, s * 0.32, s * 0.12, stroke=0, fill=1)
    c.setFillColor(hexcolor("#1F2A44"))
    c.circle(cx, cy + s * 0.0, s * 0.19, stroke=0, fill=1)
    c.setFillColor(hexcolor("#E8DCC8"))
    c.circle(cx, cy + s * 0.0, s * 0.11, stroke=0, fill=1)
    c.setFillColor(hexcolor("#E4572E"))
    c.circle(cx + s * 0.33, cy + s * 0.16, s * 0.045, stroke=0, fill=1)


def _icon_restroom(c, cx, cy, s):
    """Large directional arrow."""
    c.setStrokeColor(hexcolor("#E4572E"))
    c.setLineWidth(s * 0.16)
    c.setLineCap(0)
    c.line(cx - s * 0.5, cy, cx + s * 0.32, cy)
    p = c.beginPath()
    p.moveTo(cx + s * 0.52, cy)
    p.lineTo(cx + s * 0.24, cy + s * 0.24)
    p.lineTo(cx + s * 0.24, cy - s * 0.24)
    p.close()
    c.setFillColor(hexcolor("#E4572E"))
    c.drawPath(p, stroke=0, fill=1)


def build_signage(out_path):
    register_fonts()
    w, h = mmpt(210), mmpt(297)
    c = Canvas(str(out_path), pagesize=(w, h), initialFontName=family(False))
    c.setTitle("会员空间平台 · 现场指引台卡")
    c.setAuthor("会员空间平台")
    for card in CARDS:
        c.setFillColor(white)
        c.rect(0, 0, w, h, stroke=0, fill=1)
        # primary header block
        c.setFillColor(hexcolor("#1F2A44"))
        c.rect(0, mmpt(201), w, mmpt(96), stroke=0, fill=1)
        c.setFillColor(hexcolor("#E4572E"))
        c.rect(0, mmpt(198), w, mmpt(3), stroke=0, fill=1)
        c.setFillColor(hexcolor("#E8DCC8"))
        c.rect(mmpt(16), mmpt(281), mmpt(3.4), mmpt(3.4), stroke=0, fill=1)
        pdfkit.draw_tracked(c, mmpt(21.5), mmpt(282), BRAND_CN, 9, white, mmpt(0.5))
        pdfkit.draw_tracked(c, mmpt(194), mmpt(282), EVENT_CN, 8,
                            mix("#1F2A44", "#FFFFFF", 0.75), mmpt(0.4), align="right")
        icon_cx, icon_cy, icon_s = mmpt(105), mmpt(244), mmpt(58)
        c.saveState()
        c.setFillColor(hexcolor("#E8DCC8"))
        if card["key"] == "restroom":
            _icon_restroom(c, icon_cx, icon_cy, icon_s)
        elif card["key"] == "registration":
            _icon_registration(c, icon_cx, icon_cy, icon_s)
        elif card["key"] == "tea":
            _icon_tea(c, icon_cx, icon_cy, icon_s)
        else:
            _icon_photo(c, icon_cx, icon_cy, icon_s)
        c.restoreState()
        # headline
        title = card["cn"]
        size = 88 if len(title) <= 4 else 76
        c.setFont(family(True), size)
        c.setFillColor(hexcolor("#1F2A44"))
        c.drawCentredString(mmpt(105), mmpt(152), title)
        pdfkit.draw_tracked(c, mmpt(105), mmpt(136), card["en"], 13, hexcolor("#E4572E"),
                            mmpt(4.0), bold=True, align="center")
        pdfkit.rule(c, mmpt(85), mmpt(128), mmpt(125), mmpt(128), hexcolor("#D8CDBA"), 0.6)
        c.setFont(family(False), 11.5)
        c.setFillColor(hexcolor("#6E7480"))
        c.drawCentredString(mmpt(105), mmpt(116), card["line"])
        if card["key"] == "restroom":
            pdfkit.draw_tracked(c, mmpt(105), mmpt(72), "由此前行  FOLLOW THE ARROW", 12,
                                hexcolor("#1F2A44"), mmpt(1.2), align="center")
        # footer band anchors the composition
        c.setFillColor(hexcolor("#F5EFE4"))
        c.rect(0, 0, w, mmpt(58), stroke=0, fill=1)
        c.setFillColor(hexcolor("#E4572E"))
        c.rect(0, mmpt(58), w, mmpt(0.9), stroke=0, fill=1)
        c.setFont(family(False), 10)
        c.setFillColor(hexcolor("#1F2A44"))
        c.drawCentredString(mmpt(105), mmpt(38), EVENT_VENUE)
        c.setFont(family(False), 7.5)
        c.setFillColor(hexcolor("#6E7480"))
        c.drawString(mmpt(16), mmpt(20), BRAND_CN + " · " + EVENT_CN)
        c.drawRightString(mmpt(194), mmpt(20), EVENT_DATE)
        c.showPage()
    c.save()
    return {"path": str(out_path), "pages": len(CARDS), "page_mm": [210, 297]}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="A4 wayfinding boards")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "cards" /
                                         "signage" / "signage-a4.pdf"))
    args = ap.parse_args(argv)
    print(build_signage(args.out))


if __name__ == "__main__":
    main()
