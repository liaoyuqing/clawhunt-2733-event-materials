import os,sys,unicodedata,zipfile
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
try:
 from reportlab.pdfbase.cidfonts import UnicodeCIDFont
 pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
 F="STSong-Light"
except Exception:
 F="Helvetica"
 print("[warn] CJK CID font unavailable; ASCII fallback")
CID=F=="STSong-Light"
P,S,A,K,M="#1F2A44","#E8DCC8","#E4572E","#1A1E28","#6E7480"
C="示例科技|示例星河|示例云杉|示例北辰|示例青禾".split("|")
D=[(x[:-1],x[-1]) for x in (
 "张伟m|李娜m|王磊m|陈屿舟g|刘知微m|黄鹤鸣g|徐怀瑾m|何书言p|郑川m|冯溪m|"
 "欧阳明月g|司马长风g|诸葛清和g|上官若水g|阿布都热合曼g|艾山·买买提g|周岚p|赵启明m|"
 "孙铭泽m|唐婉如m|许砚秋m|吴桐s|周予安s|邵棠s|沈亦然s|崔明澈s|罗一舟s|江照m|温言m|林清和g"
 ).split("|")]
G=[x for x in (
 "09:30 签到与迎宾|10:00 开幕致辞|10:20 主旨演讲：从场地到平台|11:00 会员服务升级发布|"
 "11:30 圆桌对话：产业资源的连接方式|12:00 午餐与自由交流|13:30 分论坛：增长与品牌|"
 "14:30 茶歇与对接洽谈|15:00 年度会员表彰|15:40 闭幕致辞与合影"
 ).split("|")]
R={"g":("嘉宾","GUEST","#E4572E"),"m":("会员","MEMBER","#1F2A44"),
 "s":("工作人员","STAFF","#2F6F6B"),"p":("媒体","PRESS","#7A1F2B")}
TX=[]
def T(cn,en): return cn if CID else en
def NM(n,i): return n if CID else "Guest %02d"%(i+1)
def CO(i): return C[i%5] if CID else "Example Co %d"%(i+1)
def vl(t): return sum(not (unicodedata.combining(c) or c in "\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f" or 0xE0100<=ord(c)<=0xE01EF) for c in t)
def ft(t,w,hi=104,lo=34):
 s=hi
 while s>lo and pdfmetrics.stringWidth(t,F,s)>w: s-=1
 return s
def q(c,x,y,t,z,col=P,mid=0):
 TX.append(t);c.setFillColor(col);c.setFont(F,z)
 (c.drawCentredString if mid else c.drawString)(x,y,t)
def b(c,x,y,w,h,col): c.setFillColor(col);c.rect(x,y,w,h,fill=1,stroke=0)
def to(p):
 r=open(p,"rb").read();n=r.count(b"/MediaBox")
 assert b"BT" in r and b"Tf" in r and r.count(b"Tj")>=3*n,p
 return n
def seats(o):
 c=canvas.Canvas(o,(600*mm,100*mm),pageCompression=0)
 for i,(n,r) in enumerate(D):
  nm=NM(n,i)
  b(c,0,0,600*mm,3*mm,A)
  q(c,12*mm,84*mm,T("会员空间平台","Member Space"),10)
  q(c,100*mm,55*mm,nm,ft(nm,172*mm),P,1)
  q(c,100*mm,36*mm,CO(i),13,K,1)
  q(c,14*mm,9.5*mm,T("席位 ","Seat ")+str(i+1),8,P)
  b(c,200*mm,0,200*mm,100*mm,S)
  b(c,214*mm,62*mm,34*mm,1.4*mm,A)
  q(c,214*mm,50*mm,T("把场地变成连接","Connect"),30,P)
  q(c,214*mm,34*mm,T("会员空间平台 · 2026 会员大会","Member Space · Summit"),10,M)
  q(c,214*mm,24*mm,T("2026 年 12 月 18 日","Dec 18, 2026"),10,M)
  b(c,400*mm,0,200*mm,100*mm,P)
  c.setStrokeColor("#B9AF9D");c.setDash(3,3)
  for x in (0,200,400): c.line(x*mm,0,x*mm,100*mm)
  c.showPage()
 c.save()
def badges(o):
 c=canvas.Canvas(o,(90*mm,120*mm),pageCompression=0)
 for i,(n,r) in enumerate(D):
  nm=NM(n,i);cn,en,rc=R[r]
  b(c,0,106*mm,90*mm,14*mm,rc)
  q(c,45*mm,110*mm,cn if CID else en,13,"#FFFFFF",1)
  if CID: q(c,45*mm,107*mm,en,7,"#FFFFFF",1)
  q(c,45*mm,78*mm,nm,ft(nm,70*mm,36,17),P,1)
  q(c,45*mm,66*mm,CO(i),9,K,1)
  c.showPage()
 c.save()
def agenda(o,lay):
 w,h=(148*mm,210*mm) if lay=="a5" else (100*mm,210*mm)
 c=canvas.Canvas(o,(w,h),pageCompression=0)
 for num in (3,10):
  b(c,0,h-26*mm,w,26*mm,P)
  q(c,10*mm,h-14*mm,T("2026 会员大会议程","Agenda"),18,"#FFFFFF")
  y=h-32*mm;items=0
  for t in G[:num]:
   q(c,10*mm,y,t[:5],14,A)
   q(c,28*mm,y,t[6:] if CID else "Session %d"%(items+1),14,P)
   items+=1;y-=(h-48*mm)/num
  assert items==num and 1+2*items==(7 if num==3 else 21),(lay,num)
  c.showPage()
 c.save()
def deck(o):
 c=canvas.Canvas(o,(960,540),pageCompression=0)
 L=[(P,[(620,0,340,540,S)],[(72,400,T("2026 会员大会","Summit"),40,"#FFFFFF"),(72,240,T("把场地变成连接","Connect"),30,"#FFFFFF")]),
 (0,[(0,0,360,540,S),(72,430,220,3,P)],[(72,450,T("大会议程","Agenda"),28,P)]),
 (S,[(0,0,960,120,P),(72,180,80,3,A)],[(72,300,"01",90,P),(72,240,T("平台升级","Upgrade"),40,P)]),
 (0,[(640,60,260,420,S)],[(72,440,T("从场地到平台","Venue"),34,P),(72,350,T("01 空间即服务","Space"),22,A),(72,290,T("02 会员即网络","Network"),22,P),(72,230,T("03 活动即内容","Content"),22,P)]),
 (0,[(560,80,340,380,S),(72,110,100,3,A)],[(72,440,T("场景与空间","Scenes"),34,P),(72,380,T("让每一次见面","Meet"),22,K),(72,340,T("都成为连接","Link"),22,K)]),
 (0,[(0,440,960,100,S),(72,120,816,3,A)],[(72,470,T("数据与规模","Data"),28,P),(100,120,T("会员增长","Growth"),12,M)]),
 (0,[(72,110,240,300,S),(360,330,60,3,A)],[(360,390,T("主旨嘉宾","Guest"),30,P),(360,340,T("林清和","Lin Qinghe"),26,K),(360,300,T("示例机构 · 首席策略官","Strategy"),16,M)]),
 (P,[(72,250,80,3,A)],[(72,380,T("问答","Q and A"),44,"#FFFFFF"),(72,260,T("欢迎提问","Questions"),18,"#FFFFFF")]),
 (P,[(72,90,60,3,A)],[(72,320,T("谢谢","Thank You"),64,"#FFFFFF")])]
 for idx,(bg,bars,texts) in enumerate(L):
  if bg: b(c,0,0,960,540,bg)
  for x,y,w,h,col in bars: b(c,x,y,w,h,col)
  for x,y,t,z,col in texts: q(c,x,y,t,z,col)
  q(c,900,30,str(idx+1),10,S)
  if idx==1:
   for j,t in enumerate(G[:3]): q(c,420,430-j*58,t[6:] if CID else "Session %d"%(j+1),16,A)
  if idx==5:
   for i,v in enumerate((62,74,88,100)): b(c,100+i*120,160,54,v*2.4,P)
  if idx==6:
   c.setFillColor(P);c.circle(192,330,48,fill=1,stroke=0);c.rect(142,210,100,80,fill=1,stroke=0)
  c.showPage()
 c.save()
def sign(o):
 c=canvas.Canvas(o,(210*mm,297*mm),pageCompression=0)
 for t,en in (("签到处","REGISTRATION"),("茶歇区","TEA BREAK"),("拍照区","PHOTO SPOT"),("洗手间方向","RESTROOM")):
  b(c,0,210*mm,210*mm,87*mm,P);b(c,0,0,210*mm,58*mm,S);b(c,20*mm,203*mm,60*mm,3*mm,A)
  q(c,20*mm,250*mm,t if CID else en,44,"#FFFFFF");q(c,20*mm,232*mm,en,18,S)
  q(c,20*mm,30*mm,T("会员空间平台","Member Space"),12,M)
  c.showPage()
 c.save()
NS='xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
B="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
def sp(i,x,y,w,h,col,t=""):
 if t: TX.append(t)
 tb='<p:txBody><a:bodyPr anchor="ctr"/><a:p><a:r><a:rPr lang="en-US" sz="4400"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:rPr><a:t>%s</a:t></a:r></a:p></p:txBody>'%t if t else ""
 return '<p:sp><p:nvSpPr><p:cNvPr id="%d" name=""/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"/><a:solidFill><a:srgbClr val="%s"/></a:solidFill></p:spPr>%s</p:sp>'%(i,x,y,w,h,col[1:],tb)
def pptx(o):
 ts=["Cover","Agenda","Section","Text","Image","Data","Guest","QA","End"]
 def sd(i,t): return '<p:sld %s><p:cSld><p:spTree>%s%s%s</p:spTree></p:cSld></p:sld>'%(NS,sp(2,0,0,12192000,1500000,P,t),sp(3,0,6200000,12192000,658000,A),sp(4,850000,3400000,3200000,900000,S))
 ct='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/></Types>'
 pr='<p:presentation %s><p:sldIdLst>'%NS+"".join('<p:sldId id="%d" r:id="rId%d"/>'%(255+i,i) for i in range(1,10))+'</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>'
 rl='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+"".join('<Relationship Id="rId%d" Type="%s/slide" Target="slides/slide%d.xml"/>'%(i,B,i) for i in range(1,10))+"</Relationships>"
 rt='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s/officeDocument" Target="ppt/presentation.xml"/></Relationships>'%B
 p=os.path.join(o,"deck-nine-layouts.pptx")
 with zipfile.ZipFile(p,"w",zipfile.ZIP_DEFLATED) as z:
  z.writestr("[Content_Types].xml",ct);z.writestr("_rels/.rels",rt)
  z.writestr("ppt/presentation.xml",pr);z.writestr("ppt/_rels/presentation.xml.rels",rl)
  for i,t in enumerate(ts,1): z.writestr("ppt/slides/slide%d.xml"%i,sd(i,t))
 q=zipfile.ZipFile(p)
 assert len([x for x in q.namelist() if x.startswith("ppt/slides/slide") and x.endswith(".xml")])==9
 assert '<p:sldSz cx="12192000" cy="6858000"/>' in q.read("ppt/presentation.xml").decode()
 sx="".join(q.read("ppt/slides/slide%d.xml"%i).decode() for i in range(1,10))
 for c in (P,S,A): assert c[1:] in sx,c
 return len(ts)
def main():
 o=sys.argv[1] if len(sys.argv)>1 else "build"
 os.makedirs(o,exist_ok=True)
 ps=[os.path.join(o,n+".pdf") for n in ("seat-cards-30","badges-30","agenda-a5","agenda-strip","deck-nine-layouts","signage-a4")]
 seats(ps[0]);badges(ps[1]);agenda(ps[2],"a5");agenda(ps[3],"strip");deck(ps[4]);sign(ps[5])
 assert [to(p) for p in ps]==[30,30,2,2,9,4]
 n=pptx(o)
 def d11(t): return any(t[i:i+11].isdigit() for i in range(len(t)-10))
 bad=[t for t in TX if "@" in t or d11(t) or any(w in t for w in ("电话","手机","身份证"))]
 assert not bad,bad[:3]
 print("SELF-CONTAINED OK (seats=30, badges=30, agenda=4, deck=9, signage=4, text_ops>=3/page, pptx=%d, pii=0, font=%s)"%(n,"STSong-Light" if CID else "fallback"))
if __name__=="__main__": main()
