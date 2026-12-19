"""Render PDF pages to PNG and compose evidence contact sheets.

PyMuPDF is optional and evidence-only: build_all imports this module lazily and
skips the evidence step when the import fails (or --no-render is passed). The
module only rasterises PDFs this repository just wrote and tiles the resulting
PNGs; it never executes embedded PDF JavaScript. Caption text in the evidence
sheets is drawn by PyMuPDF's own CJK face, never into the deliverable PDFs.
Captions are set with MuPDF's own built-in CJK face, not with a file on disk.
"""
from __future__ import annotations

from pathlib import Path


def _load_fitz():
    """Import the optional rasteriser on demand; never at module import time."""
    try:
        import fitz
        return fitz
    except Exception:
        return None


def available():
    """True when PyMuPDF can be imported, so callers can skip the evidence step."""
    return _load_fitz() is not None


def _missing():
    print("[skip] PyMuPDF not installed; render checks skipped")


def _rgb(hex_color, alpha=False):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r, g, b, 1.0) if alpha else (r, g, b)


def render_page(pdf_path, page_index, out_path, dpi=150, clip=None):
    fitz = _load_fitz()
    if fitz is None:
        _missing()
        return None
    doc = fitz.open(str(pdf_path))
    page = doc[page_index]
    if clip:
        # clamp the requested window to the page so a slightly oversized crop is harmless
        page.set_cropbox(fitz.Rect(*clip) & page.rect)
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(out))
    doc.close()
    return str(out)


def render_all(pdf_path, out_dir, prefix, dpi=150, limit=None):
    fitz = _load_fitz()
    if fitz is None:
        _missing()
        return []
    doc = fitz.open(str(pdf_path))
    made = []
    for i in range(len(doc)):
        if limit is not None and i >= limit:
            break
        out = Path(out_dir) / f"{prefix}-p{i + 1:02d}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        pix = doc[i].get_pixmap(dpi=dpi, alpha=False)
        pix.save(str(out))
        made.append(str(out))
    doc.close()
    return made


def _image_size(path):
    """Pixel size of a PNG, read by MuPDF itself (no Pillow dependency)."""
    fitz = _load_fitz()
    if fitz is None:
        return 1.0, 1.0
    pix = fitz.Pixmap(str(path))
    try:
        return float(pix.width), float(pix.height)
    finally:
        pix = None


def contact_sheet(paths, out_path, cols=3, pad=24, bg="#F5EFE4", caption=None,
                  caption_size=26, scale=None):
    """Tile PNGs into one sheet with optional Chinese captions below each tile."""
    fitz = _load_fitz()
    if fitz is None:
        _missing()
        return None
    sizes = [_image_size(p) for p in paths]
    if scale:
        sizes = [(w * scale, h * scale) for w, h in sizes]
    cell_w = max(w for w, _ in sizes)
    cell_h = max(h for _, h in sizes)
    cap_h = caption_size * 2.6 if caption else 0
    rows = (len(paths) + cols - 1) // cols
    width = cols * cell_w + pad * (cols + 1)
    height = rows * (cell_h + cap_h) + pad * (rows + 1)
    doc = fitz.open()
    page = doc.new_page(width=width, height=height)
    page.draw_rect(fitz.Rect(0, 0, width, height), color=None, fill=_rgb(bg))
    for idx, path in enumerate(paths):
        row, col = divmod(idx, cols)
        w, h = sizes[idx]
        x = pad + col * (cell_w + pad) + (cell_w - w) / 2
        y = pad + row * (cell_h + cap_h + pad)
        page.insert_image(fitz.Rect(x, y, x + w, y + h), filename=str(path))
        if caption:
            label = caption[idx] if isinstance(caption, (list, tuple)) else caption
            box = fitz.Rect(x + 2, y + h + 2, x + w - 2, y + h + cap_h)
            # shrink until the caption fits the tile width, so a long CJK label
            # never silently disappears (insert_textbox returns < 0 on overflow)
            size = float(caption_size)
            while size > 7 and fitz.get_text_length(label, fontname="china-s",
                                                    fontsize=size) > box.width:
                size -= 1.0
            page.insert_textbox(box, label, fontname="china-s", fontsize=size,
                                color=_rgb("#1F2A44"), align=1)
    pix = page.get_pixmap(dpi=72, alpha=False)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(out))
    doc.close()
    return str(out)
