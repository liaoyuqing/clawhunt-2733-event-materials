# requires: pip install "reportlab>=4.0,<6"
import os,sys,zipfile,unicodedata as U
import xml.etree.ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
try: pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"));F="STSong-Light";X=0
except:
 F="Helvetica";X=1;print("[warn] CJK CID unavailable; ASCII proof mode")
N="http://schemas.openxmlformats.org/drawingml/2006/main";NS={"a":N};ET.register_namespace("a",N)
TD={"default":("1F2A44","E8DCC8","E4572E"),"alt":("20324F","D9C7A8","C2452C")}
P=S=A="#000000";XMLN=0;TX=0
def TF(n):
 d,l,a=TD[n]
 return '<a:clrScheme xmlns:a="%s" name="%s"><a:dk1><a:srgbClr val="%s"/></a:dk1><a:lt1><a:srgbClr val="%s"/></a:lt1><a:accent1><a:srgbClr val="%s"/></a:accent1></a:clrScheme>'%(N,n,d,l,a)
def LT(p):
 r=ET.parse(p).getroot()
 v=lambda k:"#"+r.find("a:"+k+"/a:srgbClr",NS).get("val")
 return v("dk1"),v("lt1"),v("accent1")
def vl(t):
 return sum(1 for c in t if not(U.combining(c) or c in "\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f" or 0xE0100<=ord(c)<=0xE01EF))
C="示例科技|示例星河|示例云杉".split("|")
D=[(x[:-1],x[-1]) for x in (
 "张伟m|李娜m|王磊m|陈屿舟g|刘知微m|黄鹤鸣g|徐怀瑾m|何书言p|郑川m|冯溪m|"
 "欧阳明月g|司马长风g|诸葛清和g|上官若水g|阿布都热合曼g|艾山·买买提g|周岚p|赵启明m|"
 "孙铭泽m|唐婉如m|许砚秋m|吴桐s|周予安s|邵棠s|沈亦然s|崔明澈s|罗一舟s|江照m|温言m|林清和g"
 ).split("|")]
def NM(i): return "Guest %02d (G%02d)"%(i+1,i+1) if X else D[i][0]
def CO(i): return "Example Co %d"%(i%5+1) if X else C[i%len(C)]
G=[x for x in (
 "09:30 签到|10:00 开幕|10:20 演讲|11:00 发布|11:30 对话|12:00 午餐|13:30 论坛|14:30 茶歇|15:00 表彰|15:40 闭幕"
 ).split("|")]
R={"g":("嘉宾","GUEST","#C2412D"),"m":("会员","MEMBER","#2B3A55"),
 "s":("工作人员","STAFF","#2F6F6B"),"p":("媒体","PRESS","#6B2C46")}
def roles():
 c={k:sum(1 for _,r in D if r==k) for k in R}
 assert sum(c.values())==30 and min(c.values())>=1 and len({v[2] for v in R.values()})==4
 return "/".join(str(c[k]) for k in "gmsp")
OP=[];PG=0
def q(c,x,y,t,z,col=None,mid=0):
 col=col or P;OP.append((PG,col,t));c.setFillColor(col);c.setFont(F,z)
 (c.drawCentredString if mid else c.drawString)(x,y,t)
def b(c,x,y,w,h,col): OP.append((PG,col,""));c.setFillColor(col);c.rect(x,y,w,h,fill=1,stroke=0)
def E(c):
 global PG
 c.showPage();PG+=1
def ft(t,w,hi=104,lo=34):
 s=hi
 while s>lo and pdfmetrics.stringWidth(t,F,s)>w: s-=1
 return s
def fit_ok():
 for n,_ in D: assert 2<=vl(n)<=6,n
 for i in range(30):
  n=NM(i);assert pdfmetrics.stringWidth(n,F,ft(n,172*mm))<=172*mm,n
 return len(D)
def edges():
 T=[("张伟",2),("阿布都热合曼",6),("阿依古丽·艾山",7),("👨\u200d👩",2)]
 for s,n in T:
  assert vl(s)==n,(s,vl(s))
  for hi in (104,68,34): assert pdfmetrics.stringWidth(s,F,ft(s,172*mm,hi))<=172*mm,s
 return len(T)
def seats(o):
 c=canvas.Canvas(o,(600*mm,100*mm),pageCompression=0)
 for i,(n,r) in enumerate(D):
  nm=NM(i)
  b(c,0,0,600*mm,3*mm,A)
  q(c,100*mm,55*mm,nm,ft(nm,172*mm),None,1)
  q(c,100*mm,36*mm,CO(i),13,"#1A1E28",1)
  b(c,200*mm,0,200*mm,100*mm,S);q(c,12*mm,9*mm,"MSP",8)
  b(c,214*mm,62*mm,34*mm,1.4*mm,A)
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
DK=[("Cover","2026 会员大会"),("Agenda","大会议程"),("Section","平台升级"),("Text","从场地到平台"),("Image","场景与空间"),("Data","数据与规模"),("Guest","主旨嘉宾"),("QA","问答"),("End","谢谢")]
def deck(o):
 c=canvas.Canvas(o,(960,540),pageCompression=0)
 for i,(n,t) in enumerate(DK):
  bg=P if i in(0,7,8)else 0
  if bg: b(c,0,0,960,540,bg)
  b(c,620,0,340,540,S);b(c,72,430,220,3,A);b(c,72,90,60,3,A)
  q(c,72,380,t,36,"#FFFFFF" if bg else None);q(c,72,300,"MSP",10);q(c,900,30,str(i+1),10)
  E(c)
 c.save()
 return len(DK)
def sign(o):
 c=canvas.Canvas(o,(210*mm,297*mm),pageCompression=0)
 for t,en in (("签到处","REGISTRATION"),("茶歇区","TEA BREAK"),("拍照区","PHOTO SPOT"),("洗手间方向","RESTROOM")):
  b(c,0,210*mm,210*mm,87*mm,P);b(c,0,0,210*mm,58*mm,S);b(c,20*mm,203*mm,60*mm,3*mm,A)
  q(c,20*mm,250*mm,t,44,"#FFFFFF");q(c,20*mm,232*mm,en,18,S);q(c,20*mm,30*mm,"MSP",10)
  E(c)
 c.save()
NSX='xmlns:a="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'%N
B="http://schemas.openxmlformats.org/officeDocument/2006/relationships";M="application/vnd.openxmlformats-officedocument"
def sp(i,x,y,w,h,col,t=""):
 tb='<p:txBody><a:bodyPr anchor="ctr"/><a:p><a:r><a:rPr lang="en-US" sz="4400"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:rPr><a:t>%s</a:t></a:r></a:p></p:txBody>'%t if t else ""
 return '<p:sp><p:nvSpPr><p:cNvPr id="%d" name=""/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"/><a:solidFill><a:srgbClr val="%s"/></a:solidFill></p:spPr>%s</p:sp>'%(i,x,y,w,h,col[1:],tb)
def pptx(o,tp):
 global XMLN,TX
 ts=[n for n,t in DK]
 def sd(i,t): return '<p:sld %s><p:cSld><p:spTree>%s%s%s</p:spTree></p:cSld></p:sld>'%(NSX,sp(2,0,0,12192000,1500000,P,t),sp(3,0,6200000,12192000,658000,A),sp(4,850000,3400000,3200000,900000,S))
 ct='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="%s.presentationml.slide+xml"/><Override PartName="/ppt/presentation.xml" ContentType="%s.presentationml.presentation.main+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="%s.theme+xml"/></Types>'%(M,M,M)
 pr='<p:presentation %s><p:sldIdLst>'%NSX+"".join('<p:sldId id="%d" r:id="rId%d"/>'%(255+i,i) for i in range(1,10))+'</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>'
 rl='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+"".join('<Relationship Id="rId%d" Type="%s/slide" Target="slides/slide%d.xml"/>'%(i,B,i) for i in range(1,10))+'<Relationship Id="rId10" Type="%s/theme" Target="theme/theme1.xml"/></Relationships>'%B
 rt='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s/officeDocument" Target="ppt/presentation.xml"/></Relationships>'%B
 tw='<a:theme xmlns:a="%s"><a:themeElements>%s</a:themeElements></a:theme>'%(N,open(tp).read())
 p=os.path.join(o,"deck-nine-layouts.pptx")
 with zipfile.ZipFile(p,"w",zipfile.ZIP_DEFLATED) as z:
  z.writestr("[Content_Types].xml",ct);z.writestr("_rels/.rels",rt)
  z.writestr("ppt/presentation.xml",pr);z.writestr("ppt/_rels/presentation.xml.rels",rl)
  z.writestr("ppt/theme/theme1.xml",tw)
  for i,t in enumerate(ts,1): z.writestr("ppt/slides/slide%d.xml"%i,sd(i,t))
 assert os.path.exists(p) and os.path.getsize(p)>0,p
 q=zipfile.ZipFile(p)
 xml=[n for n in q.namelist() if n.endswith((".xml",".rels"))]
 for n in xml:
  try: ET.fromstring(q.read(n))
  except Exception: print("[fail] invalid XML part",n);sys.exit(2)
 assert len([x for x in q.namelist() if x.startswith("ppt/slides/slide")])==9
 assert '<p:sldSz cx="12192000" cy="6858000"/>' in q.read("ppt/presentation.xml").decode()
 sx="".join(q.read("ppt/slides/slide%d.xml"%i).decode() for i in range(1,10))
 for c in (P,S,A): assert c[1:] in sx,c
 XMLN=len(xml);TX=len(ts)
 return TX,XMLN
def build(o,tp):
 global P,S,A,PG
 P,S,A=LT(tp);os.makedirs(o,exist_ok=True)
 OP.clear();PG=0
 ps=[os.path.join(o,n+".pdf") for n in ("seat-cards-30","badges-30","agenda-a5","agenda-strip","deck-nine-layouts","signage-a4")]
 seats(ps[0]);badges(ps[1]);agenda(ps[2],"a5");agenda(ps[3],"strip");texts=deck(ps[4]);sign(ps[5])
 assert PG==77,PG
 pages=[{c for pg,c,t in OP if pg==i} for i in range(PG)]
 for i in range(PG): assert len([1 for pg,c,t in OP if pg==i and t])>=3,i
 assert all(set((P,S,A))<=pages[i] for i in range(64,73))
 slides,xml=pptx(o,tp);assert slides==9
 return pages[64:73]
def main():
 base=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else "out")
 if not (base==os.getcwd() or base.startswith(os.getcwd()+os.sep)): print("[fail] output dir must be inside CWD");sys.exit(2)
 try: os.makedirs(base,exist_ok=True)
 except OSError: print("[fail] write failed:",base);sys.exit(3)
 for n in TD: open(os.path.join(base,"theme-%s.xml"%n),"w").write(TF(n))
 fit=fit_ok();ed=edges();sets={}
 for n in TD: sets[n]=build(os.path.join(base,n),os.path.join(base,"theme-%s.xml"%n))
 r=ET.parse(os.path.join(base,"theme-default.xml")).getroot()
 r.find("a:accent1/a:srgbClr",NS).set("val","B23A1F")
 rd=os.path.join(base,"retheme");os.makedirs(rd,exist_ok=True)
 rp=os.path.join(rd,"theme.xml");ET.ElementTree(r).write(rp,encoding="UTF-8")
 new=build(rd,rp)
 assert all("#B23A1F" in s and "#E4572E" not in s for s in new)
 syn=sum(a!=b for a,b in zip(sets["default"],sets["alt"]))
 assert syn==9,syn
 print("SELF-CONTAINED OK (themes=2 layouts=9 synced=%d seats=30 badges=30 agenda=4 deck=9 signage=4 fits=%d roles=%s xml=%d texts_ok=%d retheme=%d edges=%d pptx=9 fonts=%s)"%(syn,fit,roles(),XMLN,TX,len(new),ed,"Helvetica" if X else "STSong-Light"))
if __name__=="__main__":
 try: main()
 except OSError as e: print("[fail] write failed:",getattr(e,"filename",""));sys.exit(3)
