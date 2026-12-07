from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
SS=3; W=1080
def s(v): return int(round(v*SS))
def P(pts): return [(s(x),s(y)) for x,y in pts]
INK=(24,18,20); LW=s(13)
img=Image.new("RGB",(s(W),s(W)),(255,206,60)); d=ImageDraw.Draw(img)
cx,cy=540,560
# sunburst
n=28
for i in range(n):
    if i%2: continue
    a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n
    d.polygon(P([(cx,cy),(cx+1500*math.cos(a0),cy+1500*math.sin(a0)),(cx+1500*math.cos(a1),cy+1500*math.sin(a1))]),fill=(255,176,32))
# halftone dots (comic) toward bottom-left and top-right corners
step=34
for gy in range(-1,W//step+2):
    for gx in range(-1,W//step+2):
        x=gx*step+(step/2 if gy%2 else 0); y=gy*step
        dist=math.hypot(x-0,y-W)/ (W*1.1)
        dist2=math.hypot(x-W,y-0)/(W*1.1)
        t=max(0,1-min(dist,dist2)*1.6)
        r=step*0.46*t
        if r>1.5: d.ellipse([s(x-r),s(y-r),s(x+r),s(y+r)],fill=(226,57,70))
def outline_ellipse(box,fill,w=LW):
    d.ellipse([s(box[0]),s(box[1]),s(box[2]),s(box[3])],fill=fill,outline=INK,width=w)
# scarf knot ends
d.polygon(P([(520,880),(380,990),(470,1010),(545,930)]),fill=(255,243,214),outline=INK,width=LW)
d.polygon(P([(560,880),(700,990),(610,1010),(535,930)]),fill=(255,243,214),outline=INK,width=LW)
# scarf
SC=(255,243,214)
outline_ellipse((185,185,895,915),SC)
# scarf pattern: red flowers
import random; random.seed(4)
for (fx,fy) in [(300,330),(380,250),(500,222),(620,225),(715,265),(790,350),(235,500),(850,490),(240,680),(845,680),(285,810),(800,810)]:
    for k in range(5):
        a=2*math.pi*k/5; px,py=fx+22*math.cos(a),fy+22*math.sin(a)
        d.ellipse([s(px-13),s(py-13),s(px+13),s(py+13)],fill=(226,57,70))
    d.ellipse([s(fx-9),s(fy-9),s(fx+9),s(fy+9)],fill=(255,206,60))
# face (hole in scarf)
SK=(244,184,140)
outline_ellipse((315,395,765,905),SK)
# hairline shadow under scarf

cap=Image.new("L",img.size,0); cd=ImageDraw.Draw(cap)
pts=[(250,330),(830,330)]
for xx in range(830,249,-10):
    pts.append((xx,455+105*((xx-540)/225)**2))
cd.polygon(P(pts),fill=255)
fm=Image.new("L",img.size,0); ImageDraw.Draw(fm).ellipse([s(315),s(395),s(765),s(905)],fill=255)
from PIL import ImageChops
m2=ImageChops.multiply(cap,fm)
img.paste(Image.new("RGB",img.size,(255,243,214)),(0,0),m2)
d=ImageDraw.Draw(img)
curve=[(xx,455+105*((xx-540)/225)**2) for xx in range(315,766,6)]
d.line(P(curve),fill=INK,width=s(11),joint="curve")
# scarf folds
d.line(P([(360,470),(420,420),(480,400)]),fill=(214,190,140),width=s(7))
d.line(P([(720,470),(660,420),(600,400)]),fill=(214,190,140),width=s(7))
# gray wisps
for (wx,wy,dx) in [(345,520,-1),(738,520,1)]:
    d.line(P([(wx,wy),(wx+dx*22,wy+30),(wx+dx*6,wy+62)]),fill=(170,170,178),width=s(9),joint="curve")
outline_ellipse_noop=None

# earrings
for ex in (322,758):
    d.ellipse([s(ex-14),s(715),s(ex+14),s(750)],fill=(255,200,0),outline=INK,width=s(6))
# cheeks
for bx in (402,678):
    bl=Image.new("RGBA",img.size,(0,0,0,0)); bd=ImageDraw.Draw(bl)
    bd.ellipse([s(bx-48),s(705),s(bx+48),s(765)],fill=(235,90,100,150)); img.paste(bl,(0,0),bl)
d=ImageDraw.Draw(img)
# eyes (side glance to the right)
for ex in (445,640):
    d.ellipse([s(ex-52),s(585),s(ex+52),s(665)],fill=(255,255,255),outline=INK,width=s(9))
    d.ellipse([s(ex+6),s(598),s(ex+44),s(648)],fill=INK)
    d.ellipse([s(ex+18),s(606),s(ex+30),s(618)],fill=(255,255,255))
# heavy lids
for ex in (445,640):
    d.pieslice([s(ex-52),s(585),s(ex+52),s(665)],180,360,fill=SK,outline=INK,width=s(9)) if False else None
    d.chord([s(ex-52),s(585),s(ex+52),s(665)],200,340,fill=SK,outline=INK,width=s(9))
# eyebrows: left angry-low, right raised arch
d.line(P([(380,570),(440,548),(500,566)]),fill=INK,width=s(20),joint="curve")
d.line(P([(588,520),(650,478),(725,500)]),fill=INK,width=s(20),joint="curve")
# nose
d.arc([s(500),s(650),s(585),s(735)],20,150,fill=INK,width=s(9))
# mouth open, mid-speech
d.ellipse([s(470),s(765),s(610),s(850)],fill=(130,20,35),outline=INK,width=s(10))
d.ellipse([s(500),s(808),s(580),s(846)],fill=(235,100,110))
d.rectangle([s(492),s(772),s(588),s(790)],fill=(255,255,255))
# wrinkles
for yy in (790,808):
    d.arc([s(372),s(yy-30),s(430),s(yy+30)],100,260,fill=(170,105,75),width=s(6))
    d.arc([s(650),s(yy-30),s(708),s(yy+30)],-80,80,fill=(170,105,75),width=s(6))
# raised finger hand (right)
HX=800
d.rounded_rectangle([s(HX+45),s(545),s(HX+100),s(840)],radius=s(27),fill=SK,outline=INK,width=LW)
d.rounded_rectangle([s(HX+52),s(556),s(HX+93),s(600)],radius=s(20),fill=(250,210,185),outline=INK,width=s(6))
for yy0 in (792,834,876):
    d.rounded_rectangle([s(HX-20),s(yy0),s(HX+125),s(yy0+46)],radius=s(23),fill=SK,outline=INK,width=s(11))
d.rectangle([s(HX+52),s(770),s(HX+93),s(806)],fill=SK)
d.ellipse([s(HX-48),s(765),s(HX+28),s(860)],fill=SK,outline=INK,width=s(11))
# speech bubble
bub=(115,150,455,265)
d.ellipse([s(bub[0]),s(bub[1]),s(bub[2]),s(bub[3])],fill=(255,255,255),outline=INK,width=LW)
d.polygon(P([(380,250),(430,330),(330,262)]),fill=(255,255,255),outline=INK,width=LW)
d.ellipse([s(bub[0]+10),s(bub[1]+10),s(bub[2]-10),s(bub[3]-10)],fill=(255,255,255))
d.polygon(P([(385,238),(420,300),(340,252)]),fill=(255,255,255))
f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s(56))
t="SANA NE!"
bb=d.textbbox((0,0),t,font=f); tw=bb[2]-bb[0]; th=bb[3]-bb[1]
mx=(bub[0]+bub[2])/2; my=(bub[1]+bub[3])/2
d.text((s(mx)-tw/2-bb[0],s(my)-th/2-bb[1]),t,font=f,fill=(226,40,60))
img=img.resize((W,W),Image.LANCZOS)
img.save("profil.png")
# circle preview
m=Image.new("L",(W,W),0); ImageDraw.Draw(m).ellipse([0,0,W,W],fill=255)
c=Image.new("RGB",(W,W),(255,255,255)); c.paste(img,(0,0),m)
c.resize((200,200),Image.LANCZOS).save("kucuk_onizleme.png")
c.save("daire_onizleme.png")
