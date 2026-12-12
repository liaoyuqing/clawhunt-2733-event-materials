import base64, os, re, sys, unicodedata, zlib
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

F = "STSong-Light"
pdfmetrics.registerFont(UnicodeCIDFont(F))
P, S, A, K, M = "#1F2A44", "#E8DCC8", "#E4572E", "#1A1E28", "#6E7480"
C = ["示例科技有限公司", "示例星河数据有限公司", "示例云杉设计有限公司", "示例北辰资本有限公司", "示例青禾咨询有限公司"]
D = [("张伟", 0), ("李娜", 1), ("王磊", 2), ("陈屿舟", 3), ("刘知微", 4), ("黄鹤鸣", 0),
     ("徐怀瑾", 1), ("何书言", 2), ("郑川", 3), ("冯溪", 4), ("欧阳明月", 0), ("司马长风", 1),
     ("诸葛清和", 2), ("上官若水", 3), ("阿布都热合曼", 4), ("艾山·买买提", 0), ("周岚", 1),
     ("赵启明", 2), ("孙铭泽", 3), ("唐婉如", 4), ("许砚秋", 0), ("吴桐", 1), ("周予安", 2),
     ("邵棠", 3), ("沈亦然", 4), ("崔明澈", 0), ("罗一舟", 1), ("江照", 2), ("温言", 3),
     ("林清和", 4)]
G = [("09:30", "签到与迎宾"), ("10:00", "开幕致辞"), ("10:20", "主旨演讲：从场地到平台"),
     ("11:00", "会员服务升级发布"), ("11:30", "圆桌对话：产业资源的连接方式"), ("12:00", "午餐与自由交流"),
     ("13:30", "分论坛：增长与品牌"), ("14:30", "茶歇与对接洽谈"), ("15:00", "年度会员表彰"),
     ("15:40", "闭幕致辞与合影")]
I = set("\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f")

def vlen(t):
    n = 0
    for c in t:
        if not (unicodedata.combining(c) or c in I or 0xE0100 <= ord(c) <= 0xE01EF):
            n += 1
    return n

def fit(t, w):
    s = 104
    while s > 34 and pdfmetrics.stringWidth(t, F, s) > w:
        s -= 1
    return s

def put(c, x, y, t, z, col=P, m=0):
    c.setFillColor(col)
    c.setFont(F, z)
    if m:
        c.drawCentredString(x, y, t)
    else:
        c.drawString(x, y, t)

def text_ops(p):
    tj = tf = 0
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", open(p, "rb").read(), re.S):
        raw = m.group(1).strip()
        try:
            body = zlib.decompress(raw)
        except Exception:
            try:
                body = zlib.decompress(base64.a85decode(raw.split(b"~>")[0], adobe=False))
            except Exception:
                continue
        if b"BT" not in body:
            continue
        seen = n = 0
        for op in re.findall(rb"[\d.]+ Tf|Tj|TJ", body):
            if op.endswith(b"Tf"):
                seen += 1
                tf += 1
            else:
                assert seen, p
                n += 1
        assert n >= 3, (p, n)
        tj += n
    return tj, tf

def pages(p):
    return len(re.findall(rb"/Type\s*/Page[^s]", open(p, "rb").read()))

def seats(out):
    c = canvas.Canvas(out, (200 * mm, 100 * mm))
    for n, ci in D:
        assert 2 <= vlen(n) <= 6, n
        c.setFillColor("#FFFFFF"); c.rect(0, 0, 200 * mm, 100 * mm, fill=1, stroke=0)
        c.setFillColor(A); c.rect(0, 0, 200 * mm, 3 * mm, fill=1, stroke=0)
        put(c, 12 * mm, 84 * mm, "会员空间平台", 10, P)
        put(c, 100 * mm, 55 * mm, n, fit(n, 172 * mm), P, 1)
        c.setFillColor(A); c.rect(83 * mm, 47 * mm, 34 * mm, 1.6 * mm, fill=1, stroke=0)
        put(c, 100 * mm, 36 * mm, C[ci], 13, K, 1)
        c.showPage()
    c.save()

def agenda(out):
    c = canvas.Canvas(out, A5)
    c.setFillColor(P); c.rect(0, 184 * mm, 148 * mm, 26 * mm, fill=1, stroke=0)
    put(c, 12 * mm, 196 * mm, "2026 会员大会议程", 18, "#FFFFFF")
    put(c, 12 * mm, 188 * mm, "2026 年 12 月 18 日 · 城市会客厅", 9, S)
    y = 170 * mm
    for t, s in G:
        put(c, 12 * mm, y, t, 14, A)
        put(c, 34 * mm, y, s, 14, P)
        c.setStrokeColor("#D8CDBA"); c.setLineWidth(0.3); c.line(12 * mm, y - 3 * mm, 136 * mm, y - 3 * mm)
        y -= 15.5 * mm
    c.showPage(); c.save()

def sign(out):
    c = canvas.Canvas(out, A4)
    for a, b, d in [("主视觉", "会员空间平台 2026 会员大会", "连接 · 共创 · 生长"),
                   ("动线", "从签到到主会场", "一层签到 → 二层主会场 → 三层洽谈区"),
                   ("签到", "签到处", "出示胸牌签到码 · 领取资料袋")]:
        c.setFillColor(P); c.rect(0, 210 * mm, 210 * mm, 87 * mm, fill=1, stroke=0)
        put(c, 20 * mm, 250 * mm, a, 44, "#FFFFFF")
        put(c, 20 * mm, 232 * mm, b, 20, S)
        c.setFillColor(A); c.rect(20 * mm, 203 * mm, 60 * mm, 3 * mm, fill=1, stroke=0)
        put(c, 20 * mm, 175 * mm, d, 18, P)
        put(c, 20 * mm, 30 * mm, "会员空间平台", 12, col=M)
        c.showPage()
    c.save()

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "build"
    os.makedirs(out, exist_ok=True)
    ps = [os.path.join(out, f) for f in ("seat-cards-30.pdf", "agenda-a5-10.pdf", "signage-a4.pdf")]
    seats(ps[0]); agenda(ps[1]); sign(ps[2])
    got = [pages(p) for p in ps]
    tj = tf = 0
    for p in ps:
        a, b = text_ops(p)
        tj += a; tf += b
    assert len(D) == 30 and got == [30, 1, 3] and tj > 0, got
    print("SELF-CONTAINED OK (cards=30, agenda=1, signage=3, text_ops=%d/%d)" % (tj, tf))

if __name__ == "__main__":
    main()
