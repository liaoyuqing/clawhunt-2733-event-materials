import os,sys,zipfile
import xml.etree.ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
try: pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"));F="STSong-Light";X=0
except Exception:
 F="Helvetica";X=1;print("[warn] CJK CID unavailable; ASCII proof mode")
TH={'default':('#1F2A44','#E8DCC8','#E4572E'),'alt':('#20324F','#D9C7A8','#C2452C')}
P,S,A=TH['default']
C="示例科技|示例星河|示例云杉|示例北辰|示例青禾".split("|")
D=[(x[:-1],x[-1]) for x in (
 "张伟m|李娜m|王磊m|陈屿舟g|刘知微m|黄鹤鸣g|徐怀瑾m|何书言p|郑川m|冯溪m|"
 "欧阳明月g|司马长风g|诸葛清和g|上官若水g|阿布都热合曼g|艾山·买买提g|周岚p|赵启明m|"
 "孙铭泽m|唐婉如m|许砚秋m|吴桐s|周予安s|邵棠s|沈亦然s|崔明澈s|罗一舟s|江照m|温言m|林清和g"
 ).split("|")]
NA="Zhang Wei|Li Na|Wang Lei|Chen Yuzhou|Liu Zhiwei|Huang Heming|Xu Huaijin|He Shuyan|Zheng Chuan|Feng Xi|Ouyang Mingyue|Sima Changfeng|Zhuge Qinghe|Shangguan Ruoshui|Abdurehman|Aishan Maimaiti|Zhou Lan|Zhao Qiming|Sun Mingze|Tang Wanru|Xu Yanqiu|Wu Tong|Zhou Yuan|Shao Tang|Shen Yiran|Cui Mingche|Luo Yizhou|Jiang Zhao|Wen Yan|Lin Qinghe".split("|")
def NM(i): return "%s (G%02d)"%(NA[i],i+1) if X else D[i][0]
def CO(i): return "Example Co %d"%(i%5+1) if X else C[i%5]
G=[x for x in (
 "09:30 签到与迎宾|10:00 开幕致辞|10:20 主旨演讲：从场地到平台|11:00 会员服务升级发布|"
 "11:30 圆桌对话：产业资源的连接方式|12:00 午餐与自由交流|13:30 分论坛：增长与品牌|"
 "14:30 茶歇与对接洽谈|15:00 年度会员表彰|15:40 闭幕致辞与合影"
 ).split("|")]
R={"g":("嘉宾","GUEST","#E4572E"),"m":("会员","MEMBER","#1F2A44"),
 "s":("工作人员","STAFF","#2F6F6B"),"p":("媒体","PRESS","#7A1F2B")}
OP=[];PG=0
def q(c,x,y,t,z,col=None,mid=0):
 col=col or P;OP.append((PG,col,t));c.setFillColor(col);c.setFont(F,z)
 (c.drawCentredString if mid else c.drawString)(x,y,t)
def b(c,x,y,w,h,col): OP.append((PG,col,""));c.setFillColor(col);c.rect(x,y,w,h,fill=1,stroke=0)
def E(c):
 global PG
 c.showPage();PG+=1
def tri(c,x,y):
 for i,col in enumerate((P,S,A)): b(c,x+i*8*mm,y,6*mm,2*mm,col)
def ft(t,w,hi=104,lo=34):
 s=hi
 while s>lo and pdfmetrics.stringWidth(t,F,s)>w: s-=1
 return s
def fit_ok():
 for i in range(len(D)):
  n=NM(i);assert pdfmetrics.stringWidth(n,F,ft(n,172*mm))<=172*mm,n
 return len(D)
def seats(o):
 c=canvas.Canvas(o,(600*mm,100*mm),pageCompression=0)
 for i,(n,r) in enumerate(D):
  nm=NM(i)
  b(c,0,0,600*mm,3*mm,A)
  q(c,12*mm,84*mm,"Member Space" if X else "会员空间平台",10)
  q(c,100*mm,55*mm,nm,ft(nm,172*mm),None,1)
  q(c,100*mm,36*mm,CO(i),13,"#1A1E28",1)
  q(c,14*mm,9.5*mm,("Seat " if X else "席位 ")+str(i+1),8)
  b(c,200*mm,0,200*mm,100*mm,S)
  b(c,214*mm,62*mm,34*mm,1.4*mm,A)
  q(c,214*mm,50*mm,"把场地变成连接",30)
  q(c,214*mm,34*mm,"会员空间平台 · 2026 会员大会",10)
  q(c,214*mm,24*mm,"2026 年 12 月 18 日",10)
  b(c,400*mm,0,200*mm,100*mm,P)
  c.setStrokeColor("#B9AF9D");c.setDash(3,3)
  for x in (0,200,400): c.line(x*mm,0,x*mm,100*mm)
  E(c)
 c.save()
def badges(o):
 c=canvas.Canvas(o,(90*mm,120*mm),pageCompression=0)
 for i,(n,r) in enumerate(D):
  nm=NM(i);cn,en,rc=R[r]
  b(c,0,106*mm,90*mm,14*mm,rc)
  q(c,45*mm,110*mm,en if X else cn,13,"#FFFFFF",1)
  q(c,45*mm,107*mm,en,7,"#FFFFFF",1)
  q(c,45*mm,78*mm,nm,ft(nm,70*mm,36,17),None,1)
  q(c,45*mm,66*mm,CO(i),9,"#1A1E28",1)
  E(c)
 c.save()
def agenda(o,lay):
 w,h=(148*mm,210*mm) if lay=="a5" else (100*mm,210*mm)
 c=canvas.Canvas(o,(w,h),pageCompression=0)
 for num in (3,10):
  b(c,0,h-26*mm,w,26*mm,P)
  q(c,10*mm,h-14*mm,"2026 会员大会议程",18,"#FFFFFF")
  y=h-32*mm;items=0
  for t in G[:num]:
   q(c,10*mm,y,t[:5],14)
   q(c,28*mm,y,t[6:],14)
   items+=1;y-=(h-48*mm)/num
  assert items==num,(lay,num)
  E(c)
 c.save()
def deck(o):
 c=canvas.Canvas(o,(960,540),pageCompression=0)
 L=[(P,[(620,0,340,540,S)],[(72,400,"2026 会员大会",40,"#FFFFFF"),(72,240,"把场地变成连接",30,"#FFFFFF")]),
 (0,[(0,0,360,540,S),(72,430,220,3,P)],[(72,450,"大会议程",28)]),
 (S,[(0,0,960,120,P),(72,180,80,3,A)],[(72,300,"01",90),(72,240,"平台升级",40)]),
 (0,[(640,60,260,420,S)],[(72,440,"从场地到平台",34),(72,350,"01 空间即服务",22), (72,290,"02 会员即网络",22),(72,230,"03 活动即内容",22)]),
 (0,[(560,80,340,380,S),(72,110,100,3,A)],[(72,440,"场景与空间",34),(72,380,"让每一次见面",22,"#1A1E28"),(72,340,"都成为连接",22,"#1A1E28")]),
 (0,[(0,440,960,100,S),(72,120,816,3,A)],[(72,470,"数据与规模",28),(100,120,"会员增长",12,"#6E7480")]),
 (0,[(72,110,240,300,S),(360,330,60,3,A)],[(360,390,"主旨嘉宾",30),(360,340,"林清和",26,"#1A1E28"),(360,300,"示例机构 · 首席策略官",16,"#6E7480")]),
 (P,[(72,250,80,3,A)],[(72,380,"问答",44,"#FFFFFF"),(72,260,"欢迎提问",18,S)]),
 (P,[(72,90,60,3,A)],[(72,320,"谢谢",64,"#FFFFFF"),(72,220,"THANK YOU",16,S)])]
 ok=0
 for idx,(bg,bars,texts) in enumerate(L):
  assert all(len(t) in (4,5) for t in texts)
  if bg: b(c,0,0,960,540,bg)
  for x,y,w,h,col in bars: b(c,x,y,w,h,col)
  for x,y,t,z,*r in texts: q(c,x,y,t,z,r[0] if r else None)
  tri(c,780,510);q(c,900,30,str(idx+1),10)
  if idx==1:
   for j,t in enumerate(G[:3]): q(c,420,430-j*58,t[6:],16)
  if idx==5:
   for i,v in enumerate((62,74,88,100)): b(c,100+i*120,160,54,v*2.4,P)
  if idx==6:
   c.setFillColor(P);c.circle(192,330,48,fill=1,stroke=0);c.rect(142,210,100,80,fill=1,stroke=0)
  E(c);ok+=1
 c.save()
 return ok
def sign(o):
 c=canvas.Canvas(o,(210*mm,297*mm),pageCompression=0)
 for t,en in (("签到处","REGISTRATION"),("茶歇区","TEA BREAK"),("拍照区","PHOTO SPOT"),("洗手间方向","RESTROOM")):
  b(c,0,210*mm,210*mm,87*mm,P);b(c,0,0,210*mm,58*mm,S);b(c,20*mm,203*mm,60*mm,3*mm,A)
  q(c,20*mm,250*mm,t,44,"#FFFFFF");q(c,20*mm,232*mm,en,18,S)
  q(c,20*mm,30*mm,"会员空间平台",12,"#6E7480")
  E(c)
 c.save()
NS='xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
B="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
def sp(i,x,y,w,h,col,t=""):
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
 xml=[n for n in q.namelist() if n.endswith((".xml",".rels"))]
 for n in xml:
  try: ET.fromstring(q.read(n))
  except Exception: print("[fail] invalid XML part",n);sys.exit(2)
 assert len([x for x in q.namelist() if x.startswith("ppt/slides/slide") and x.endswith(".xml")])==9
 assert '<p:sldSz cx="12192000" cy="6858000"/>' in q.read("ppt/presentation.xml").decode()
 sx="".join(q.read("ppt/slides/slide%d.xml"%i).decode() for i in range(1,10))
 for c in (P,S,A): assert c[1:] in sx,c
 return len(ts),len(xml)
def main():
 global P,S,A,PG
 base=sys.argv[1] if len(sys.argv)>1 else "build"
 fit=fit_ok();sets={}
 for t,(p,s,a) in TH.items():
  P,S,A=p,s,a;o=os.path.join(base,t);os.makedirs(o,exist_ok=True)
  OP.clear();PG=0
  ps=[os.path.join(o,n+".pdf") for n in ("seat-cards-30","badges-30","agenda-a5","agenda-strip","deck-nine-layouts","signage-a4")]
  seats(ps[0]);badges(ps[1]);agenda(ps[2],"a5");agenda(ps[3],"strip");texts=deck(ps[4]);sign(ps[5])
  assert PG==77,PG
  pages=[{c for pg,c,t in OP if pg==i} for i in range(PG)]
  for i in range(PG): assert len([1 for pg,c,t in OP if pg==i and t])>=3,i
  assert all(set((P,S,A))<=pages[i] for i in range(64,73))
  slides,xml=pptx(o);assert slides==9
  sets[t]=pages[64:73]
 syn=sum(a!=b for a,b in zip(sets["default"],sets["alt"]))
 assert syn==9,syn
 print("SELF-CONTAINED OK (themes=2 layouts=9 colors_per_layout=3 synced=%d seats=30 badges=30 agenda=4 deck=9 signage=4 fits=%d xml=%d texts_ok=%d pptx=9 fonts=%s)"%(syn,fit,xml,texts,"Helvetica" if X else "STSong-Light"))
if __name__=="__main__": main()
