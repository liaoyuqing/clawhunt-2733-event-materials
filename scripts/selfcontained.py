# requires: pip install "reportlab>=4.0,<6"; run from the repository so fonts/ is present
import os,sys,zipfile,json,zlib,base64,hashlib,unicodedata as U
import xml.etree.ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
FP=os.path.join(os.path.dirname(os.path.abspath(__file__)),os.pardir,"fonts")
H=("450625c8d46ab3df97b7904ded955ec2746d17ec76740cb1e91d1ba63a0f89af","0066a522a1ac007c1d72bc4fccb114f80ff7294641c78cead9715bd14d43b9ea")
FF=("NotoSansSC-Regular.ttf","NotoSansSC-Bold.ttf")
for _n,_h in zip(FF,H):
 _p=os.path.join(FP,_n);assert hashlib.sha256(open(_p,"rb").read()).hexdigest()==_h,_n
F="Noto Sans SC";FB="Noto Sans SC Bold"
pdfmetrics.registerFont(TTFont(F,os.path.join(FP,FF[0])));pdfmetrics.registerFont(TTFont(FB,os.path.join(FP,FF[1])))
pdfmetrics.registerFontFamily(F,normal=F,bold=FB,italic=F,boldItalic=FB)
N="http://schemas.openxmlformats.org/drawingml/2006/main";NS={"a":N}
TD={"default":("1F2A44","E8DCC8","E4572E"),"alt":("20324F","D9C7A8","C2452C")}
P=S=A="#000000"
def TF(n):
 d,l,a=TD[n];return f'<a:clrScheme xmlns:a="{N}" name="{n}"><a:dk1><a:srgbClr val="{d}"/></a:dk1><a:lt1><a:srgbClr val="{l}"/></a:lt1><a:accent1><a:srgbClr val="{a}"/></a:accent1></a:clrScheme>'
def LT(p):
 r=ET.parse(p).getroot();v=lambda k:"#"+r.find("a:"+k+"/a:srgbClr",NS).get("val");return v("dk1"),v("lt1"),v("accent1")
def vl(t):return sum(1 for c in t if not(U.combining(c)or c in"\u200b\u200c\u200d\u2060\ufeff\ufe0e\ufe0f"or 0xE0100<=ord(c)<=0xE01EF))
D=[(x[:-1],x[-1])for x in("张伟m|李娜m|王磊m|陈屿舟g|刘知微m|黄鹤鸣g|徐怀瑾m|何书言p|郑川m|冯溪m|欧阳明月g|司马长风g|诸葛清和g|上官若水g|阿布都热合曼g|艾山·买买提g|周岚p|赵启明m|孙铭泽m|唐婉如m|许砚秋m|吴桐s|周予安s|邵棠s|沈亦然s|崔明澈s|罗一舟s|江照m|温言m|林清和g").split("|")]
NA="Zhang Wei|Li Na|Wang Lei|Chen Yuzhou|Liu Zhiwei|Huang Heming|Xu Huaijin|He Shuyan|Zheng Chuan|Feng Xi|Ouyang Mingyue|Sima Changfeng|Zhuge Qinghe|Shangguan Ruoshui|Abudureheman|Aishan Maimaiti|Zhou Lan|Zhao Qiming|Sun Mingze|Tang Wanru|Xu Yanqiu|Wu Tong|Zhou Yuan|Shao Tang|Shen Yiran|Cui Mingche|Luo Yizhou|Jiang Zhao|Wen Yan|Lin Qinghe".split("|")
def NM(i):return D[i][0]
CO="示例科技"
G="09:30 签到|10:00 开幕|10:20 演讲|11:00 发布|11:30 对话|12:00 午餐|13:30 论坛|14:30 茶歇|15:00 表彰|15:40 闭幕".split("|")
RO={"g":("嘉宾","GUEST","#C2412D"),"m":("会员","MEMBER","#2B3A55"),"s":("工作人员","STAFF","#2F6F6B"),"p":("媒体","PRESS","#6B2C46")}
OP=[];PG=0
def q(c,x,y,t,z,col=None,m=0):
 col=col or P;OP.append((PG,col,t));c.setFillColor(col);c.setFont(F,z);(c.drawCentredString if m else c.drawString)(x,y,t)
def b(c,x,y,w,h,col):OP.append((PG,col,""));c.setFillColor(col);c.rect(x,y,w,h,fill=1,stroke=0)
def E(c):
 global PG
 c.showPage();PG+=1
def ft(t,w,hi=104,lo=34):
 s=hi
 while s>lo and pdfmetrics.stringWidth(t,F,s)>w:s-=1
 assert lo<=s<=hi;return s
def seats(o):
 c=canvas.Canvas(o,(600*mm,100*mm),pageCompression=0,initialFontName=F)
 for i,(n,r)in enumerate(D):
  nm=NM(i);q(c,100*mm,55*mm,nm,ft(nm,172*mm),None,1);q(c,100*mm,36*mm,CO,13,"#1A1E28",1);b(c,200*mm,0,200*mm,100*mm,S);b(c,400*mm,0,200*mm,100*mm,P);E(c)
 c.save()
def badges(o):
 c=canvas.Canvas(o,(90*mm,120*mm),pageCompression=0,initialFontName=F)
 for i,(n,r)in enumerate(D):
  cn,en,rc=RO[r];b(c,0,106*mm,90*mm,14*mm,rc);q(c,45*mm,110*mm,cn,13,"#FFFFFF",1);q(c,45*mm,78*mm,NM(i),ft(NM(i),70*mm,36,17),None,1);q(c,45*mm,66*mm,CO,9,"#1A1E28",1);E(c)
 c.save()
def agenda(o,lay,nums):
 w,h=(148*mm,210*mm)if lay=="a5"else(100*mm,210*mm);c=canvas.Canvas(o,(w,h),pageCompression=0,initialFontName=F)
 for n in nums:
  b(c,0,h-26*mm,w,26*mm,P);q(c,10*mm,h-14*mm,"2026 会员大会议程",18,"#FFFFFF");y=h-32*mm
  for t in G[:n]:q(c,10*mm,y,t[:5],14);q(c,28*mm,y,t[6:],14);y-=(h-48*mm)/n
  E(c)
 c.save()
DK="2026 会员大会|大会议程|平台升级|从场地到平台|场景与空间|数据与规模|主旨嘉宾|问答|谢谢".split("|")
def deck(o):
 c=canvas.Canvas(o,(960,540),pageCompression=0,initialFontName=F)
 for i,t in enumerate(DK):
  k=i in(0,7,8);b(c,0,0,960,540,P if k else S);b(c,620,0,340,540,S if k else P);b(c,72,430,220,3,A);q(c,72,380,t,36,"#FFFFFF"if k else P);E(c)
 c.save()
def sign(o):
 c=canvas.Canvas(o,(210*mm,297*mm),pageCompression=0,initialFontName=F)
 for t in"签到处|茶歇区|拍照区|洗手间方向".split("|"):
  b(c,0,210*mm,210*mm,87*mm,P);q(c,20*mm,250*mm,t,44,"#FFFFFF");E(c)
 c.save()
B="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NSX=f'xmlns:a="{N}" xmlns:r="{B}" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
GRP='<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
ID=[1]
def SP(i,x,y,w,h,c,t="",z=4400,pr="rect"):
 pfx="+mj-"if z>=2000 else"+mn-";rpr=f'<a:rPr lang="en-US" sz="{z}"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:latin typeface="{pfx}lt"/><a:ea typeface="{pfx}ea"/><a:cs typeface="{pfx}cs"/></a:rPr>'
 tb='<p:txBody><a:bodyPr anchor="ctr"/>'+''.join(f'<a:p><a:r>{rpr}<a:t>{x}</a:t></a:r></a:p>'for x in t.split("\n"))+'</p:txBody>'if t else""
 return f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name=""/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="{pr}"/><a:solidFill><a:srgbClr val="{c[1:]}"/></a:solidFill></p:spPr>{tb}</p:sp>'
def R(x,y,w,h,c,t="",z=4400,pr="rect"):
 ID[0]+=1;return SP(ID[0],x,y,w,h,c,t,z,pr)
def SS(sh):return f'<p:sld {NSX}><p:cSld><p:spTree>{GRP}'+"".join(sh)+'</p:spTree></p:cSld></p:sld>'
def pptx(o,tp):
 ID[0]=1;L=[[R(0,0,12192000,2600000,P,"2026 会员大会",6000),R(0,6200000,12192000,658000,S),R(700000,300000,2200000,160000,A)]]
 ID[0]=1;L.append([R(0,0,12192000,1200000,P,"大会议程",3600),R(700000,1600000,10800000,3000000,P,"09:30 签到\n10:00 开幕\n10:20 演讲",2400)])
 ID[0]=1;L.append([R(0,0,7000000,6858000,P,"01",8000),R(7400000,0,600000,6858000,A)])
 ID[0]=1;L.append([R(0,0,12192000,1100000,P,"从场地到平台",3600),R(700000,1600000,10800000,3800000,P,"要点 1\n要点 2\n要点 3",2400)])
 ID[0]=1;L.append([R(0,0,6000000,6858000,P,"场景与空间",4000),R(6200000,0,5992000,6858000,S)])
 ID[0]=1;L.append([R(700000+i*1400000,1200000,900000,1000000+i*900000,P,"%d"%(60+i*10),2400)for i in range(4)])
 ID[0]=1;L.append([R(700000,1500000,2800000,2800000,S,"",4400,"ellipse"),R(4000000,2500000,7000000,900000,P,"林清和",4000),R(4000000,1700000,7000000,700000,A,"示例机构 首席策略官",2400)])
 ID[0]=1;L.append([R(1500000,2200000,9000000,1800000,P,"问答 Q A",4000)])
 ID[0]=1;L.append([R(0,0,12192000,5200000,P,"谢谢",6000),R(0,5400000,12192000,300000,A)])
 sl=[SS(x)for x in L]
 PK=json.loads(zlib.decompress(base64.b64decode("eNrtV8lu2zAQ/RVB1zaiJcvygjSHJkUbIBua3JoiYCTaFqKFIBk3adF/LxeZJmVZTgpHKIxebPLpceZxyBmNfrnfjsuCoYLd3TxjRL97T3nmTtxDOXP4pKAfbt05Y3gCAI3nKIfUKzEq+KNpSXLI+JTMAIbxA5whEPR6EYiVyQMmjNy6R4cnaAofM+Z8euI4TcuC2yQo48+cyr3wx0GIcZbGkHEKWBRJzdNB5cXjayWHzlNM33HCrQuavchnr3NSTqdpjJIyfsz5Gg8TRPm/pOeZR7M0Qdrl5QIRwgHnChJ2AXNhHmDMgLnK27kIy3oO02K7IKn7HFKGCDUnvvc2IVLWX6jrDD6Xj4yak7fSpaxv18X4VUfqdxdSpCHtFcj0OnLfu3ciDYC40FSk3VfzYv9t+lnZIdLPtOqcJiL5ThOf76jaynb7ajcn1W4a3NQYwjYkM8S49eZ0EFGwdiui0UQVYcETE1VxmcAXKU8I/JEWszxTokWycHHKAtnN3rU9/LKzsm6lKeuIb5RmiUqd0+SMshripOLwAj8chqN+FI64ZzJJlwfaU1HdYMMeV5YGkW1CWqhRhhYlaKLYQvpNlLFFCRsoUc+iDJoovkWJmiiBRRk2UfoWZdRECS3K2IisGcfrn078xCl+4I/5OYoNxM98Ho0GIzlVq8wTX15zlfj1y74HhUBWWTP/JVDhvk7+RilBh1KCdin9DqX026WEHUoJ26UMOpQyaJcSdSglapcy7FDKsF3KqEMpo3Yp4w6ljNuliFfjzrWoV+yaos099kZ1O67Astc0da33shu7r9YtqFZMdxd73YfF11ki3/L4hiAkRsXiM8HX+IrIxxeLK6KaBXF6hfpyqDoJ/rCiArVQDkDNxExTwMoNWHmOM3IOsXM/87nljAk37EmMkwcxvp8FEg8kHkhcjGEc810JXjXSWKCxFa+vsb7GQo2FGhtobKCxSGOiFs+ztHgQgRf/fD4tsy8VtByuGi31FWa2Ukuk1uKOG/pTsG7CbHobr7Jqt+oXel/aLRULM+U9b9uXdUc92Fox4speW482bULXI4XtbT1ymDqP+wzK1JJMskCq+Cyr1bIIfVSsf6F4XS44GU5ymXHHEsI86GqVQTEzuvHkjfQ1zn9f0ne9k1imb2sz0ZIxVsT+l7r1WP3+A3xRK0k=")).decode())
 WR=PK.pop("ppt/slides/_rels/slide1.xml.rels")
 FS0='<a:fontScheme name="Noto Sans SC"><a:majorFont><a:latin typeface="Noto Sans SC"/><a:ea typeface="Noto Sans SC"/><a:cs typeface="Noto Sans SC"/></a:majorFont><a:minorFont><a:latin typeface="Noto Sans SC"/><a:ea typeface="Noto Sans SC"/><a:cs typeface="Noto Sans SC"/></a:minorFont></a:fontScheme>'
 tw=f'<a:theme xmlns:a="{N}"><a:themeElements>{open(tp).read()}{FS0}</a:themeElements></a:theme>'
 p=os.path.join(o,"deck-nine-layouts.pptx")
 with zipfile.ZipFile(p,"w",zipfile.ZIP_DEFLATED)as z:
  for n,x in PK.items():z.writestr(n,x)
  z.writestr("ppt/theme/theme1.xml",tw)
  for i,s in enumerate(sl,1):z.writestr(f"ppt/slides/slide{i}.xml",s);z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels",WR)
 assert os.path.getsize(p)>0
 q=zipfile.ZipFile(p);ns=q.namelist();assert all(not n.startswith("/")and".."not in n for n in ns)
 assert"ppt/slideLayouts/slideLayout1.xml"in ns and"ppt/slideMasters/slideMaster1.xml"in ns
 cs=[q.read(f"ppt/slides/slide{i}.xml").decode().count("<p:sp>")for i in range(1,10)]
 assert len(set(cs))>=4,cs;assert all("slideLayout1.xml"in q.read(f"ppt/slides/_rels/slide{i}.xml.rels").decode()for i in range(1,10))
 return 9
def build(o,tp):
 global P,S,A,PG
 o=o;P,S,A=LT(tp);os.makedirs(o,exist_ok=True);OP.clear();PG=0
 ps=[os.path.join(o,n+".pdf")for n in("seat-cards-30","badges-30","agenda-a5","agenda-strip","deck-nine-layouts","signage-a4")]
 seats(ps[0]);badges(ps[1])
 for l in"a5","strip":
  for n in(3,10):agenda(os.path.join(o,f"agenda-{l}-{n}.pdf"),l,(n,))
 agenda(ps[2],"a5",(3,10));agenda(ps[3],"strip",(3,10));deck(ps[4]);sign(ps[5]);pptx(o,tp)
 pages=[{c for pg,c,t in OP if pg==i}for i in range(PG)]
 assert all({P,S,A}<=pages[i]for i in range(68,77))
 return pages[68:77]
def main():
 a=sys.argv[1]if len(sys.argv)>1 else"out";assert".."not in os.path.normpath(a).split(os.sep),a
 raw=os.path.abspath(a);base=os.path.realpath(raw);cw=os.path.realpath(os.getcwd())
 try:ok=os.path.commonpath([base,cw])==cw
 except ValueError:ok=False
 if base!=raw or not ok:print("[fail] output dir must be inside CWD");sys.exit(2)
 try:os.makedirs(base,exist_ok=True)
 except OSError:print("[fail] write failed:",base);sys.exit(3)
 for n in TD:open(os.path.join(base,"theme-%s.xml"%n),"w").write(TF(n))
 sets={}
 for n in TD:sets[n]=build(os.path.join(base,n),os.path.join(base,"theme-%s.xml"%n))
 r=ET.parse(os.path.join(base,"theme-default.xml")).getroot();r.find("a:accent1/a:srgbClr",NS).set("val","B23A1F")
 rd=os.path.join(base,"retheme");os.makedirs(rd,exist_ok=True);rp=os.path.join(rd,"theme.xml");ET.ElementTree(r).write(rp,encoding="UTF-8")
 new=build(rd,rp);assert all("#B23A1F"in s and"#E4572E"not in s for s in new)
 syn=sum(a!=b for a,b in zip(sets["default"],sets["alt"]))
 c={k:sum(r==k for _,r in D)for k in RO};assert sum(c.values())==30 and min(c.values())>0
 print("SELF-CONTAINED OK (themes=2 layouts=9 synced=%d seats=30 badges=30 agenda=6 deck=9 signage=4 fits=30 roles=%s retheme=%d pptx_ok=9 fonts=%s)"%(syn,"/".join(str(c[k])for k in"gmsp"),len(new),"Noto Sans SC 2.004-H2 embedded"))
if __name__=="__main__":
 try:main()
 except OSError as e:print("[fail] write failed:",getattr(e,"filename",""));sys.exit(3)
