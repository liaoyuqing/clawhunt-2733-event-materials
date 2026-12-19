"""16:9 presentation template: nine layouts rendered from one theme-driven script.

Every fill, rule and text colour is a theme reference (accent1/accent2/accent3,
dk2/lt1), and the theme XML colour scheme is written from the same palette, so
switching the primary colour recolours all nine layouts without touching layout code.
The theme major/minor font scheme is set to Noto Sans SC (latin + ea) and every
run references it (+mj-lt/+mj-ea/+mj-cs or +mn-lt/+mn-ea/+mn-cs), never a literal
typeface, so changing the theme font updates titles and body together.
"""
from __future__ import annotations

from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

from theme import BRAND_CN, EVENT_CN, EVENT_DATE, EVENT_EN, EVENT_VENUE, FONT_NAME, THEMES, mix

W = 13.333
H = 7.5
M = 0.82
GRAY = RGBColor(0x6E, 0x74, 0x80)
HAIRLINE = RGBColor(0xD8, 0xCD, 0xBA)

# theme slots used by the layouts
PRIMARY = MSO_THEME_COLOR.ACCENT_1
SAND = MSO_THEME_COLOR.ACCENT_2
ACCENT = MSO_THEME_COLOR.ACCENT_3
ON_PRIMARY = MSO_THEME_COLOR.BACKGROUND_1
INK = MSO_THEME_COLOR.TEXT_2


def _set_scheme(scheme, tag, hexvalue):
    node = scheme.find("a:" + tag, scheme.nsmap)
    for child in list(node):
        node.remove(child)
    clr = etree.SubElement(node, "{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr")
    clr.set("val", hexvalue.lstrip("#").upper())


def apply_theme(prs, theme_name):
    """Write the brand palette and Noto Sans SC font scheme into the PPTX theme."""
    p = THEMES[theme_name]
    tp = prs.slide_masters[0].part.part_related_by(RT.THEME)
    root = etree.fromstring(tp.blob)
    scheme = root.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}clrScheme")
    values = {
        "dk1": p["ink"],
        "lt1": "#FFFFFF",
        "dk2": p["primary"],
        "lt2": p["secondary"],
        "accent1": p["primary"],
        "accent2": p["secondary"],
        "accent3": p["accent"],
        "accent4": mix(p["primary"], "#FFFFFF", 0.55).hexval().replace("0x", "#"),
        "accent5": mix(p["primary"], "#FFFFFF", 0.25).hexval().replace("0x", "#"),
        "accent6": p["positive"],
        "hlink": p["accent"],
        "folHlink": mix(p["accent"], "#000000", 0.35).hexval().replace("0x", "#"),
    }
    for tag, value in values.items():
        _set_scheme(scheme, tag, value)
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    font_scheme = root.find(".//{%s}fontScheme" % a_ns)
    if font_scheme is None:
        raise ValueError("PPTX theme has no fontScheme")
    font_scheme.set("name", FONT_NAME)
    for group in ("majorFont", "minorFont"):
        node = font_scheme.find("{%s}%s" % (a_ns, group))
        if node is None:
            node = etree.SubElement(font_scheme, "{%s}%s" % (a_ns, group))
        for slot in ("latin", "ea", "cs"):
            child = node.find("{%s}%s" % (a_ns, slot))
            if child is None:
                child = etree.SubElement(node, "{%s}%s" % (a_ns, slot))
            child.set("typeface", FONT_NAME)
        script_fonts = {entry.get("script"): entry for entry in node.findall("{%s}font" % a_ns)}
        for script in ("Hans", "Hant"):
            entry = script_fonts.get(script)
            if entry is None:
                entry = etree.SubElement(node, "{%s}font" % a_ns)
                entry.set("script", script)
            entry.set("typeface", FONT_NAME)
    tp._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _strip_style(shp):
    """Drop the inherited p:style so no theme shadow/effect leaks onto the shape."""
    style = shp._element.find(qn("p:style"))
    if style is not None:
        shp._element.remove(style)


def rect(slide, x, y, w, h, fill=PRIMARY, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE,
         radius=None, name=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    _strip_style(shp)
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    if fill is None:
        shp.fill.background()
    elif isinstance(fill, RGBColor):
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.solid()
        shp.fill.fore_color.theme_color = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.theme_color = line if not isinstance(line, RGBColor) else line
        if isinstance(line, RGBColor):
            shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def line(slide, x1, y1, x2, y2, color=PRIMARY, width=1.0):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                      Inches(x2), Inches(y2))
    _strip_style(conn)
    if isinstance(color, RGBColor):
        conn.line.color.rgb = color
    else:
        conn.line.color.theme_color = color
    conn.line.width = Pt(width)
    conn.shadow.inherit = False
    return conn


def _theme_font(run, major):
    """Reference the theme font scheme on the latin, ea and cs script slots."""
    rpr = run._r.get_or_add_rPr()
    prefix = "+mj-" if major else "+mn-"
    for tag in ("a:latin", "a:ea", "a:cs"):
        old = rpr.find(qn(tag))
        if old is not None:
            rpr.remove(old)
    for tag, suffix in (("a:latin", "lt"), ("a:ea", "ea"), ("a:cs", "cs")):
        node = etree.SubElement(rpr, qn(tag))
        node.set("typeface", prefix + suffix)


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=None, name=None, wrap=False, major=None):
    """One paragraph; runs may be a string or a list of (text, size, color, bold).

    Every run references the theme font scheme: titles/display type (>= 20 pt
    by default) use +mj-lt/+mj-ea/+mj-cs, body and labels use +mn-*. Pass
    major=True/False to override the 20 pt threshold for an individual box.
    """
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    para = tf.paragraphs[0]
    para.alignment = align
    if spacing:
        para.line_spacing = spacing
    if isinstance(runs, str):
        items = [(runs, size, color, bold)]
    elif isinstance(runs, tuple):
        items = [runs]
    else:
        items = list(runs)

    def new_para():
        p = tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.line_spacing = spacing
        return p

    cur = para
    for item in items:
        rtext, rsize, rcolor, rbold = item
        for k, seg in enumerate(str(rtext).split("\n")):
            if k > 0:
                cur = new_para()
            run = cur.add_run()
            run.text = seg
            run.font.size = Pt(rsize)
            run.font.bold = rbold
            if isinstance(rcolor, RGBColor):
                run.font.color.rgb = rcolor
            else:
                run.font.color.theme_color = rcolor
            _theme_font(run, rsize >= 20 if major is None else major)
    if name:
        box.name = name
    return box


def brand_mark(slide, dark=False):
    rect(slide, M, 0.52, 0.165, 0.165, fill=ACCENT if not dark else SAND)
    text(slide, M + 0.26, 0.47, 4.0, 0.3, BRAND_CN, size=11,
         color=ON_PRIMARY if dark else INK)


def footer(slide, page, label, dark=False):
    color = ON_PRIMARY if dark else GRAY
    text(slide, M, 7.0, 6.0, 0.26, [("会员空间平台  /  " + label, 8.5, color, False)])
    text(slide, 10.6, 7.0, 1.9, 0.26, [(f"{page:02d}", 8.5, color, False)], align=PP_ALIGN.RIGHT)


def notes(slide, layout):
    slide.notes_slide.notes_text_frame.text = "layout: " + layout


# ------------------------------------------------------------------ layouts
def slide_cover(prs, layout):
    s = prs.slides.add_slide(layout)
    rect(s, 0, 0, W, H, fill=SAND, name="bg")
    rect(s, 9.72, 0, W - 9.72, H, fill=PRIMARY, name="panel")
    rect(s, 9.72, 0, 0.07, H, fill=ACCENT, name="accent rule")
    brand_mark(s)
    text(s, M, 1.95, 8.2, 0.3, ("2026 会员大会  ·  " + EVENT_EN, 12, ACCENT, True))
    text(s, M, 2.4, 8.6, 2.3, "会员空间平台", size=58, color=INK, bold=True)
    text(s, M, 3.95, 8.4, 0.5, "从场地运营方到产业资源连接平台", size=21, color=INK)
    line(s, M, 4.78, M + 2.2, 4.78, color=ACCENT, width=2.2)
    text(s, M, 5.02, 8.4, 0.3, EVENT_DATE + "  ·  " + EVENT_VENUE, size=12, color=GRAY)
    text(s, 9.98, 0.55, 3.0, 0.3, "MEMBER SPACE", size=10, color=ON_PRIMARY)
    text(s, 9.98, 5.55, 3.0, 1.1, "2026", size=62, color=ON_PRIMARY, bold=True)
    line(s, 9.98, 5.42, 12.55, 5.42, color=ACCENT, width=1.6)
    text(s, 9.98, 6.6, 3.0, 0.3, "ANNUAL MEMBER SUMMIT", size=9, color=SAND)
    notes(s, "cover")
    return s


AGENDA_ROWS = [
    ("09:30", "签到与迎宾", "会务组"),
    ("10:00", "开幕致辞", "会员空间平台 理事长"),
    ("10:20", "主旨演讲：从场地到平台", "林清和"),
    ("11:30", "圆桌对话：产业资源的连接方式", "欧阳明月 等"),
    ("13:30", "分论坛：增长与品牌", "品牌工作组"),
    ("15:00", "年度会员表彰", "理事会"),
]


def slide_agenda(prs, layout):
    s = prs.slides.add_slide(layout)
    brand_mark(s)
    text(s, M, 1.02, 7.0, 1.0, "大会议程", size=40, color=INK, bold=True)
    text(s, 11.0, 1.15, 1.5, 0.3, "AGENDA", size=11, color=ACCENT, bold=True,
         align=PP_ALIGN.RIGHT)
    line(s, M, 1.9, 12.52, 1.9, color=ACCENT, width=1.4)
    rect(s, 12.16, 1.83, 0.36, 0.14, fill=SAND)   # secondary tab: every layout carries
    y = 2.28                                        # primary + secondary + accent
    for i, (when, what, who) in enumerate(AGENDA_ROWS):
        text(s, M, y + 0.05, 1.0, 0.3, when, size=11, color=INK, bold=True)
        text(s, 1.95, y, 7.4, 0.4, what, size=17, color=INK)
        text(s, 9.55, y + 0.07, 2.95, 0.3, who, size=11.5, color=GRAY, align=PP_ALIGN.RIGHT)
        if i < len(AGENDA_ROWS) - 1:
            line(s, M, y + 0.62, 12.52, y + 0.62, color=HAIRLINE, width=0.75)
        y += 0.72
    footer(s, 2, "大会议程")
    notes(s, "agenda")
    return s


def slide_section(prs, layout):
    s = prs.slides.add_slide(layout)
    rect(s, 0, 0, W, H, fill=PRIMARY, name="bg")
    brand_mark(s, dark=True)
    text(s, M, 1.5, 3.0, 2.2, "01", size=108, color=ACCENT, bold=True)
    line(s, M + 0.02, 3.5, M + 2.4, 3.5, color=SAND, width=1.4)
    text(s, M, 3.72, 9.0, 1.0, "平台升级", size=54, color=ON_PRIMARY, bold=True)
    text(s, M, 4.85, 9.0, 0.4, "从场地运营方到产业资源连接平台", size=20, color=SAND)
    rect(s, 10.2, 4.3, 0.28, 0.28, fill=ACCENT, name="section marker")
    text(s, 10.2, 4.75, 2.6, 0.3, "2026 / STAGE IV", size=9, color=SAND)
    footer(s, 3, "章节页", dark=True)
    notes(s, "section")
    return s


BULLETS = [
    ("统一会员视图", "把 100 家会员企业的联系人、合同与活动参与统一到一条主数据。"),
    ("商机流转可追溯", "从线索到签约的每一步都有记录，招商工作台按阶段推进。"),
    ("知识库与 SOP", "把优秀实践沉淀成可复用的流程模板，新人按流程即可上手。"),
]


def slide_text(prs, layout):
    s = prs.slides.add_slide(layout)
    brand_mark(s)
    rect(s, M, 1.15, 0.055, 5.1, fill=ACCENT, name="side rule")
    text(s, M + 0.28, 1.12, 6.4, 0.3, "平台能力  /  CAPABILITIES", 10, ACCENT, True)
    text(s, M + 0.28, 1.5, 7.2, 1.0, "会员数据中台与 CRM", size=36, color=INK, bold=True)
    y = 2.95
    for title, desc in BULLETS:
        rect(s, M + 0.3, y + 0.07, 0.12, 0.12, fill=ACCENT)
        text(s, M + 0.58, y, 7.0, 0.36, title, size=17, color=INK, bold=True)
        text(s, M + 0.58, y + 0.38, 7.0, 0.4, desc, size=12.5, color=GRAY)
        y += 1.12
    rect(s, 9.55, 1.15, 2.98, 5.1, fill=SAND, name="quote panel")
    text(s, 9.9, 2.4, 2.3, 2.2, "把场地\n变成连接", size=24, color=INK, bold=True, spacing=1.1)
    line(s, 9.9, 4.55, 10.9, 4.55, color=ACCENT, width=1.6)
    text(s, 9.9, 4.75, 2.4, 0.6, "会员空间平台\n价值主张", size=9, color=GRAY, spacing=1.2)
    footer(s, 4, "正文页")
    notes(s, "text")
    return s


def slide_image(prs, layout):
    s = prs.slides.add_slide(layout)
    brand_mark(s)
    text(s, M, 1.12, 6.0, 0.3, "现场  /  ON SITE", 10, ACCENT, True)
    text(s, M, 1.5, 6.6, 1.4, "会员空间的日常", size=36, color=INK, bold=True)
    text(s, M, 2.95, 6.2, 1.6, "工作日的下午，会员企业在共享客厅交换资源；\n每场活动结束后，参与记录自动回到会员档案。",
         size=13.5, color=GRAY, spacing=1.35)
    line(s, M, 4.42, M + 1.6, 4.42, color=ACCENT, width=1.8)
    text(s, M, 4.6, 5.6, 0.8, "空间是入口，连接才是产品。", size=15, color=INK, bold=True)
    # photo slot: silhouette composition drawn with native shapes
    rect(s, 7.6, 1.15, 4.92, 5.05, fill=SAND, name="photo slot")
    rect(s, 9.15, 1.85, 1.82, 1.82, fill=PRIMARY, shape=MSO_SHAPE.OVAL, name="silhouette head")
    rect(s, 8.35, 3.55, 3.42, 1.95, fill=PRIMARY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, 7.9, 5.78, 4.3, 0.3, "会员空间平台 · 现场影像", 8.5, GRAY, align=PP_ALIGN.CENTER)
    footer(s, 5, "图文页")
    notes(s, "image")
    return s


def slide_data(prs, layout):
    s = prs.slides.add_slide(layout)
    brand_mark(s)
    text(s, M, 1.12, 6.0, 0.3, "2026 年度数据  /  BY THE NUMBERS", 10, ACCENT, True)
    text(s, M, 1.5, 7.4, 0.9, "会员规模稳步增长", size=36, color=INK, bold=True)
    text(s, M, 2.2, 7.0, 0.3, "会员企业数量（家）· 按季度", 10.5, GRAY)
    base_y, top_y = 5.95, 3.0
    values = [62, 74, 88, 100]
    labels = ["Q1", "Q2", "Q3", "Q4"]
    line(s, 0.95, base_y, 7.25, base_y, color=HAIRLINE, width=1.2)
    rect(s, 0.95, 6.34, 6.3, 0.05, fill=SAND)     # secondary axis band, same reason
    x = 1.2
    for i, (value, label) in enumerate(zip(values, labels)):
        h = (value / 100.0) * (base_y - top_y)
        rect(s, x, base_y - h, 0.88, h, fill=PRIMARY if i == len(values) - 1 else ACCENT,
             name="bar " + label)
        text(s, x - 0.1, base_y - h - 0.34, 1.1, 0.3, str(value), size=13, color=INK,
             bold=True, align=PP_ALIGN.CENTER)
        text(s, x - 0.1, base_y + 0.1, 1.1, 0.3, label, size=10, color=GRAY,
             align=PP_ALIGN.CENTER)
        x += 1.43
    line(s, 8.55, 1.4, 8.55, 6.2, color=HAIRLINE, width=0.9)
    text(s, 8.9, 1.45, 4.0, 0.9, "100+", size=56, color=INK, bold=True)
    text(s, 8.92, 2.35, 3.6, 0.3, "会员企业", 12, GRAY)
    stats = [("48 场", "年度活动"), ("82%", "资源对接成功率"), ("4.8 / 5", "会员满意度")]
    y = 3.0
    for value, label in stats:
        text(s, 8.9, y, 3.6, 0.4, value, size=17, color=ACCENT, bold=True)
        text(s, 8.9, y + 0.34, 3.6, 0.3, label, size=9.5, color=GRAY)
        line(s, 8.9, y + 0.78, 12.3, y + 0.78, color=HAIRLINE, width=0.7)
        y += 1.02
    footer(s, 6, "数据页")
    notes(s, "data")
    return s

def slide_guest(prs, layout):
    s = prs.slides.add_slide(layout)
    brand_mark(s)
    rect(s, M, 1.3, 4.2, 4.75, fill=SAND, name="photo slot")
    rect(s, 2.32, 1.95, 1.18, 1.18, fill=PRIMARY, shape=MSO_SHAPE.OVAL, name="silhouette head")
    rect(s, 1.52, 3.3, 2.78, 2.2, fill=PRIMARY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.55,
         name="silhouette shoulders")
    text(s, 1.1, 5.5, 3.6, 0.3, "会员空间平台 · 嘉宾影像", 8.5, GRAY, align=PP_ALIGN.CENTER)
    text(s, 5.55, 1.28, 6.2, 0.3, "主旨演讲  /  KEYNOTE", 10, ACCENT, True)
    text(s, 5.55, 1.68, 6.2, 0.9, "林清和", size=44, color=INK, bold=True)
    text(s, 5.57, 2.62, 6.2, 0.3, "示例机构 · 首席策略官", 13, GRAY)
    line(s, 5.57, 3.05, 7.0, 3.05, color=ACCENT, width=1.8)
    text(s, 5.57, 3.28, 6.6, 1.9,
         "长期关注产业园区与会员制组织的增长路径，\n主持过多家会员平台的数字化升级项目。\n本次分享聚焦「从场地到平台」的三步路径。",
         size=12.5, color=GRAY, spacing=1.4)
    text(s, 5.57, 5.45, 6.2, 0.3, "10:20  ·  主会场", 11, INK, True)
    footer(s, 7, "嘉宾介绍页")
    notes(s, "guest")
    return s


QA_ITEMS = [
    ("01", "会员权益体系今年有哪些变化？"),
    ("02", "资源对接如何保证匹配质量？"),
    ("03", "会员企业如何申请成为合作机构？"),
]


def slide_qa(prs, layout):
    s = prs.slides.add_slide(layout)
    rect(s, 0, 0, W, H, fill=SAND, name="bg")
    brand_mark(s)
    text(s, M, 1.55, 6.0, 1.9, "问答", size=96, color=INK, bold=True)
    text(s, 0.9, 4.05, 4.0, 0.4, "Q & A", size=20, color=ACCENT, bold=True)
    line(s, 0.9, 4.55, 5.8, 4.55, color=ACCENT, width=1.6)
    text(s, 0.9, 4.72, 5.0, 0.3, "现场提问  ·  每人 2 分钟", 10.5, GRAY)
    y = 1.42
    for num, q in QA_ITEMS:
        text(s, 7.3, y, 0.7, 0.3, num, 11, ACCENT, True)
        text(s, 7.9, y - 0.06, 4.5, 0.4, q, 13.5, INK)
        line(s, 7.3, y + 0.58, 12.4, y + 0.58, color=HAIRLINE, width=0.7)
        y += 0.95
    text(s, 7.3, 5.5, 5.0, 0.4, "扫码提交问题，主持人现场抽取", 9.5, GRAY)
    footer(s, 8, "问答页")
    notes(s, "qa")
    return s


def slide_end(prs, layout):
    s = prs.slides.add_slide(layout)
    rect(s, 0, 0, W, H, fill=PRIMARY, name="bg")
    rect(s, 0, H - 0.16, W, 0.16, fill=ACCENT, name="accent bar")
    rect(s, M, 0.52, 0.165, 0.165, fill=SAND)
    text(s, M + 0.26, 0.47, 4.0, 0.3, BRAND_CN, size=11, color=ON_PRIMARY)
    text(s, M, 1.95, 8.0, 1.8, "谢谢", size=88, color=ON_PRIMARY, bold=True)
    text(s, M + 0.04, 4.05, 6.0, 0.35, "THANK YOU", size=14, color=SAND)
    line(s, M, 4.45, M + 2.4, 4.45, color=ACCENT, width=1.8)
    text(s, M, 4.65, 9.0, 0.35, "会员空间平台  ·  2026 会员大会", 12, ON_PRIMARY)
    text(s, M, 5.02, 9.0, 0.35, EVENT_DATE + "  ·  " + EVENT_VENUE, 10, SAND)
    text(s, 10.2, 5.6, 2.4, 0.9, "2026", size=44, color=SAND, bold=True,
         align=PP_ALIGN.RIGHT)
    notes(s, "end")
    return s


LAYOUTS = [
    ("cover", slide_cover),
    ("agenda", slide_agenda),
    ("section", slide_section),
    ("text", slide_text),
    ("image", slide_image),
    ("data", slide_data),
    ("guest", slide_guest),
    ("qa", slide_qa),
    ("end", slide_end),
]


def build_deck(out_dir, theme_name="default") -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    apply_theme(prs, theme_name)
    blank = prs.slide_layouts[6]
    for name, fn in LAYOUTS:
        slide = fn(prs, blank)
        slide.notes_slide.notes_text_frame.text = "layout: " + name
    path = out / ("member-space-platform-" + theme_name + ".pptx")
    prs.save(str(path))
    return {"path": str(path), "theme": theme_name, "slides": len(LAYOUTS),
            "size_in": [W, H], "layouts": [name for name, _ in LAYOUTS]}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="build the 16:9 member-space deck")
    parser.add_argument("--theme", default="default", choices=sorted(THEMES))
    parser.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "deck"))
    args = parser.parse_args(argv)
    print(build_deck(args.out, args.theme))


if __name__ == "__main__":
    main()
