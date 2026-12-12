"""Render PDF pages to PNG and compose evidence contact sheets."""
from __future__ import annotations

from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

from theme import BUILD, font_file


def render_page(pdf_path, page_index, out_path, dpi=150, clip=None):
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


def _font(size, bold=True):
    try:
        return ImageFont.truetype(str(font_file(bold)), size)
    except Exception:
        return ImageFont.load_default()


def contact_sheet(paths, out_path, cols=3, pad=24, bg="#F5EFE4", caption=None,
                  caption_size=26, scale=None):
    """Tile PNGs into one sheet; captions are optional per-tile labels."""
    images = [Image.open(p).convert("RGB") for p in paths]
    if scale:
        images = [im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
                  for im in images]
    cell_w = max(im.width for im in images)
    cell_h = max(im.height for im in images)
    cap_h = (caption_size + 18) if caption else 0
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w + pad * (cols + 1),
                              rows * (cell_h + cap_h) + pad * (rows + 1)), bg)
    draw = ImageDraw.Draw(sheet)
    font = _font(caption_size)
    for idx, im in enumerate(images):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad) + (cell_w - im.width) // 2
        y = pad + r * (cell_h + cap_h + pad)
        sheet.paste(im, (x, y))
        if caption:
            label = caption[idx] if isinstance(caption, (list, tuple)) else caption
            tw = draw.textlength(label, font=font)
            draw.text((x + (im.width - tw) / 2, y + im.height + 4), label,
                      fill="#1F2A44", font=font)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out))
    return str(out)