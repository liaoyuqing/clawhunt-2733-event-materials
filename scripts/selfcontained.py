import os,sys,unicodedata
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
F="STSong-Light"
pdfmetrics.registerFont(UnicodeCIDFont(F))
P,S,A,K,M="#1F2A44","#E8DCC8","#E4572E","#1A1E28","#6E7480"
C="示例科技有限公司|示例星河数据有限公司|示例云杉设计有限公司|示例北辰资本有限公司|示例青禾咨询有限公司".split("|")
D=[(a,int(b[:-1]),b[-1]) for a,b in (x.split(" ") for x in (
     "张伟 0m|李娜 1m|王磊 2m|陈屿舟 3g|刘知微 4m|黄鹤鸣 0g|徐怀瑾 1m|何书言 2p|郑川 3m|冯溪 4m|"
     "欧阳明月 0g|司马长风 1g|诸葛清和 2g|上官若水 3g|阿布都热合曼 4g|艾山·买买提 0g|周岚 1p|赵启明 2m|"
     "孙铭泽 3m|唐婉如 4m|许砚秋 0m|吴桐 1s|周予安 2s|邵棠 3s|沈亦然 4s|崔明澈 0s|罗一舟 1s|江照 2m|温言 3m|林清和 4g"
     ).split("|"))]
G=[(a,b) for a,b in (x.split(" ",1) for x in (
     "09:30 签到与迎宾|10:00 开幕致辞|10:20 主旨演讲：从场地到平台|11:00 会员服务升级发布|"
     "11:30 圆桌对话：产业资源的连接方式|12:00 午餐与自由交流|13:30 分论坛：增长与品牌|"
     "14:30 茶歇与对接洽谈|15:00 年度会员表彰|15:40 闭幕致辞与合影"
     ).split("|"))]
R={"g":("嘉宾","GUEST","#E4572E"),"m":("会员","MEMBER","#1F2A44"),
     "s":("工作人员","STAFF","#2F6F6B"),"p":("媒体","PRESS","#7A1F2B")}
def vlen(t):
    return sum(not (unicodedata.combining(c) or c in "\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f" or 0xE0100<=ord(c)<=0xE01EF) for c in t)
def fit(t,w,hi=104,lo=34):
    s=hi
    while s>lo and pdfmetrics.stringWidth(t,F,s)>w:
        s-=1
    return s
def put(c,x,y,t,z,col=P,mid=0):
    c.setFillColor(col)
    c.setFont(F,z)
    if mid:
        c.drawCentredString(x,y,t)
    else:
        c.drawString(x,y,t)
def box(c,x,y,w,h,col):
    c.setFillColor(col)
    c.rect(x,y,w,h,fill=1,stroke=0)
def hits(b,t):
    a=[]
    q=0
    while True:
        i=b.find(t,q)
        if i<0:
            return a
        a.append(i)
        q=i+2
def text_ops(p):
    r=open(p,"rb").read()
    pos=n=0
    while True:
        i=r.find(b"stream",pos)
        if i<0:
            break
        if r[i-6:i]==b"endstr":
            pos=i+7
            continue
        k=i+6
        while r[k:k+1] in (b"\r",b"\n"):
            k+=1
        j=r.find(b"endstream",k)
        if j<0:
            break
        b=r[k:j]
        pos=j+9
        if b"BT" not in b:
            continue
        n+=1
        e=[(a,0) for a in hits(b,b"Tf")]+[(a,1) for a in hits(b,b"Tj")]
        e.sort()
        assert e and e[0][1]==0,p
        assert sum(x[1] for x in e)>=3,p
    return n
def seats(out):
    c=canvas.Canvas(out,(200*mm,100*mm),pageCompression=0)
    for n,ci,r in D:
        assert 2<=vlen(n)<=6,n
        box(c,0,0,200*mm,3*mm,A)
        put(c,12*mm,84*mm,"会员空间平台",10)
        put(c,100*mm,55*mm,n,fit(n,172*mm),P,1)
        put(c,100*mm,36*mm,C[ci],13,K,1)
        c.showPage()
    c.save()
def badges(out):
    c=canvas.Canvas(out,(90*mm,120*mm),pageCompression=0)
    for n,ci,r in D:
        cn,en,rc=R[r]
        box(c,0,106*mm,90*mm,14*mm,rc)
        put(c,45*mm,110*mm,cn,13,"#FFFFFF",1)
        put(c,45*mm,107*mm,en,7,"#FFFFFF",1)
        put(c,45*mm,78*mm,n,fit(n,70*mm,36,17),P,1)
        put(c,45*mm,66*mm,C[ci],9,K,1)
        c.showPage()
    c.save()
def agenda(out,layout):
    w,h=(148*mm,210*mm) if layout=="a5" else (100*mm,210*mm)
    c=canvas.Canvas(out,(w,h),pageCompression=0)
    for num in (3,10):
        box(c,0,h-26*mm,w,26*mm,P)
        put(c,10*mm,h-14*mm,"2026 会员大会议程",18,"#FFFFFF")
        y=h-32*mm
        items=0
        for t,s in G[:num]:
            put(c,10*mm,y,t,14,A)
            put(c,28*mm,y,s,14,P)
            items+=1
            y-=(h-48*mm)/num
        assert items==num,(layout,num)
        assert 1+2*items==(7 if num==3 else 21),(layout,num)
        c.showPage()
    c.save()
def slide(c,bg,bars,texts):
    if bg:
        box(c,0,0,960,540,bg)
    for x,y,w,h,col in bars:
        box(c,x,y,w,h,col)
    for x,y,t,z,col in texts:
        put(c,x,y,t,z,col)
def deck(out):
    c=canvas.Canvas(out,(960,540),pageCompression=0)
    slide(c,P,[(620,0,340,540,S)],
          [(72,400,"2026 会员大会",40,"#FFFFFF"),(72,240,"把场地变成连接",30,"#FFFFFF"),(72,160,"会员空间平台",12,A)])
    c.showPage()
    slide(c,None,[(0,0,360,540,S),(72,430,220,3,P)],[])
    put(c,72,450,"大会议程",28,P)
    for i,(t,s) in enumerate(G[:3]):
        put(c,420,430-i*58,t,16,A)
        put(c,510,430-i*58,s,16,P)
    c.showPage()
    slide(c,S,[(0,0,960,120,P),(72,180,80,3,A)],
          [(72,300,"01",90,P),(72,240,"平台升级",40,P),(72,60,"会员空间平台",14,"#FFFFFF")])
    c.showPage()
    slide(c,None,[(640,60,260,420,S)],
          [(72,440,"从场地到平台",34,P),(72,350,"01 空间即服务",22,A),
           (72,290,"02 会员即网络",22,P),(72,230,"03 活动即内容",22,P)])
    c.showPage()
    slide(c,None,[(560,80,340,380,S),(72,110,100,3,A)],
          [(72,440,"场景与空间",34,P),(72,380,"让每一次见面",22,K),(72,340,"都成为连接",22,K)])
    c.setFillColor(P)
    c.circle(730,300,58,fill=1,stroke=0)
    c.rect(660,170,140,90,fill=1,stroke=0)
    c.showPage()
    slide(c,None,[(0,440,960,100,S),(72,120,816,3,A)],[])
    put(c,72,470,"数据与规模",28,P)
    for i,v in enumerate((62,74,88,100)):
        box(c,100+i*120,160,54,v*2.4,P)
    put(c,100,120,"会员增长",12,M)
    put(c,100,140,"2022—2025",12,M)
    c.showPage()
    slide(c,None,[(72,110,240,300,S),(360,330,60,3,A)],
          [(360,390,"主旨嘉宾",30,P),(360,340,"林清和",26,K),(360,300,"示例机构 · 首席策略官",16,M)])
    c.setFillColor(P)
    c.circle(192,330,48,fill=1,stroke=0)
    c.rect(142,210,100,80,fill=1,stroke=0)
    c.showPage()
    slide(c,P,[(72,250,80,3,A)],
          [(72,380,"问答",44,"#FFFFFF"),(72,320,"Q & A",20,S),(72,260,"欢迎提问",18,"#FFFFFF")])
    c.showPage()
    slide(c,P,[(72,90,60,3,A)],
          [(72,320,"谢谢",64,"#FFFFFF"),(72,260,"THANK YOU",20,S),(72,70,"会员空间平台",12,S)])
    c.showPage()
    c.save()
def sign(out):
    c=canvas.Canvas(out,(210*mm,297*mm),pageCompression=0)
    for t,en in (("签到处","REGISTRATION"),("茶歇区","TEA BREAK"),
                  ("拍照区","PHOTO SPOT"),("洗手间方向","RESTROOM")):
        box(c,0,210*mm,210*mm,87*mm,P)
        box(c,0,0,210*mm,58*mm,S)
        box(c,20*mm,203*mm,60*mm,3*mm,A)
        put(c,20*mm,250*mm,t,44,"#FFFFFF")
        put(c,20*mm,232*mm,en,18,S)
        put(c,20*mm,30*mm,"会员空间平台",12,M)
        c.showPage()
    c.save()
def main():
    out=sys.argv[1] if len(sys.argv)>1 else "build"
    os.makedirs(out,exist_ok=True)
    ps=[os.path.join(out,n+".pdf") for n in ("seat-cards-30","badges-30","agenda-a5","agenda-strip","deck-nine-layouts","signage-a4")]
    seats(ps[0]);badges(ps[1]);agenda(ps[2],"a5");agenda(ps[3],"strip");deck(ps[4]);sign(ps[5])
    assert [text_ops(p) for p in ps]==[30,30,2,2,9,4]
    print("SELF-CONTAINED OK (seats=30, badges=30, agenda=4, deck=9, signage=4, text_ops>=3/page)")
if __name__=="__main__":
    main()
