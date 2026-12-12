"""Small reportlab helpers shared by the print pieces."""
from __future__ import annotations

import hashlib
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from theme import family, hexcolor, text_width

PT_PER_MM = 72.0 / 25.4

def mmpt(value: float) -> float:
    return value * PT_PER_MM

def tracking_width(text: str, size: float, tracking_pt: float, bold: bool = False) -> float:
    if not text:
        return 0.0
    w = text_width(text, size, bold)
    return w + tracking_pt * (len(text) - 1)

def draw_tracked(c: Canvas, x: float, y: float, text: str, size: float,
                 color: Color, tracking_pt: float = 0.0, bold: bool = False,
                 align: str = "left") -> float:
    """Draw text with letter spacing; returns the total width."""
    font = family(True) if bold else family(False)
    total = tracking_width(text, size, tracking_pt, bold)
    if align == "center":
        x -= total / 2.0
    elif align == "right":
        x -= total
    c.setFont(font, size)
    c.setFillColor(color)
    cursor = x
    for ch in text:
        c.drawString(cursor, y, ch)
        cursor += text_width(ch, size, bold) + tracking_pt
    return total

def rule(c: Canvas, x1: float, y1: float, x2: float, y2: float,
         color: Color, width: float = 0.6) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x1, y1, x2, y2)
    c.restoreState()

def dashed_rule(c: Canvas, x1: float, y1: float, x2: float, y2: float,
                color: Color, width: float = 0.5, dash: float = 2.0) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.setDash(dash, dash)
    c.line(x1, y1, x2, y2)
    c.restoreState()

def crop_marks(c: Canvas, page_w: float, page_h: float, bleed_pt: float,
               mark_pt: float = 4 * mm, gap_pt: float = 1.0) -> None:
    """Standard trim marks placed inside the bleed area."""
    c.saveState()
    c.setStrokeColor(HexColor("#000000"))
    c.setLineWidth(0.25)
    corners = [(bleed_pt, bleed_pt, 1, 1),
               (page_w - bleed_pt, bleed_pt, -1, 1),
               (bleed_pt, page_h - bleed_pt, 1, -1),
               (page_w - bleed_pt, page_h - bleed_pt, -1, -1)]
    for x, y, sx, sy in corners:
        c.line(x, y + sy * gap_pt, x, y + sy * (gap_pt + mark_pt))
        c.line(x + sx * gap_pt, y, x + sx * (gap_pt + mark_pt), y)
    c.restoreState()

def role_shape(c: Canvas, cx: float, cy: float, size: float, shape: str, color: Color) -> None:
    """Geometric role marker: colour + shape + label (never colour alone)."""
    c.saveState()
    c.setFillColor(color)
    c.setStrokeColor(color)
    h = size / 2.0
    if shape == "circle":
        c.circle(cx, cy, h, stroke=0, fill=1)
    elif shape == "square":
        c.rect(cx - h, cy - h, size, size, stroke=0, fill=1)
    elif shape == "diamond":
        p = c.beginPath()
        p.moveTo(cx, cy + h)
        p.lineTo(cx + h, cy)
        p.lineTo(cx, cy - h)
        p.lineTo(cx - h, cy)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    elif shape == "triangle":
        p = c.beginPath()
        p.moveTo(cx, cy + h)
        p.lineTo(cx + h, cy - h)
        p.lineTo(cx - h, cy - h)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    c.restoreState()

def pseudo_qr(c: Canvas, x: float, y: float, size: float, seed: str,
              color: Color, quiet: int = 2) -> None:
    """Deterministic签到码 block: finder patterns plus hash-driven modules."""
    modules = 21
    cell = size / (modules + quiet * 2)
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    bits = [((digest[i % len(digest)] >> (i % 8)) & 1) for i in range(modules * modules)]
    c.saveState()
    c.setFillColor(color)
    for row in range(modules):
        for col in range(modules):
            if not bits[row * modules + col]:
                continue
            in_finder = ((row < 7 and col < 7) or (row < 7 and col >= modules - 7)
                         or (row >= modules - 7 and col < 7))
            if in_finder:
                continue
            c.rect(x + (col + quiet) * cell, y + (modules - 1 - row + quiet) * cell,
                   cell, cell, stroke=0, fill=1)
    for fr, fc in ((0, 0), (0, modules - 7), (modules - 7, 0)):
        px = x + (fc + quiet) * cell
        py = y + (modules - 7 - fr + quiet) * cell
        c.rect(px, py, 7 * cell, 7 * cell, stroke=0, fill=1)
        c.setFillColor(HexColor("#FFFFFF"))
        c.rect(px + cell, py + cell, 5 * cell, 5 * cell, stroke=0, fill=1)
        c.setFillColor(color)
        c.rect(px + 2 * cell, py + 2 * cell, 3 * cell, 3 * cell, stroke=0, fill=1)
    c.restoreState()

def page_size_mm(w_mm: float, h_mm: float):
    return (mmpt(w_mm), mmpt(h_mm))