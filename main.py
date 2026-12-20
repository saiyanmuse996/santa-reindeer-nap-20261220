#!/usr/bin/env python3
"""Santa's reindeer caught napping (iteration): rooftop snooze.

Pure-Python (stdlib only) scanline rasteriser, 2x supersampled.
Wordless scene: the reindeer sprawls asleep on the snowy roof ridge,
head on a gift pillow, sleep mask pushed up, drooling, dreaming of a
carrot, one hoof on the alarm clock's snooze, harness strap buckled
round its belly with the loose end and open buckle trailing on the
tiles. Santa stands by exasperated with a tray of two cocoa mugs,
tapping his boot, while the loaded sleigh waits and the moon yawns.
Writes /output/entry.png.
"""
import math, os, random, struct, zlib
S=2; W=H=1024; CW,CH=W*S,H*S
px=bytearray(CW*CH*3)
def C(h): return bytes((int(h[1:3],16),int(h[3:5],16),int(h[5:7],16)))
def mix(a,b,t): return bytes(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def span(y,x0,x1,col):
    y=int(y)
    if y<0 or y>=CH: return
    x0,x1=max(0,int(x0)),min(CW-1,int(x1))
    if x1<x0: return
    i=(y*CW+x0)*3; px[i:i+(x1-x0+1)*3]=col*(x1-x0+1)
def rect(x,y,w,h,col):
    for yy in range(int(y*S),int((y+h)*S)): span(yy,x*S,(x+w)*S-1,col)
def ellipse(cx,cy,rx,ry,col):
    for yy in range(int((cy-ry)*S),int((cy+ry)*S)+1):
        t=(yy/S-cy)/ry
        if abs(t)>=1: continue
        dx=rx*math.sqrt(1-t*t); span(yy,(cx-dx)*S,(cx+dx)*S,col)
def circle(cx,cy,r,col): ellipse(cx,cy,r,r,col)
def ring(cx,cy,rx,ry,w,col,a0=0,a1=360):
    steps=max(24,int(max(rx,ry)*2))
    for i in range(steps+1):
        a=math.radians(a0+(a1-a0)*i/steps)
        circle(cx+rx*math.cos(a),cy+ry*math.sin(a),w/2,col)
def poly(pts,col):
    ys=[p[1] for p in pts]
    for yy in range(int(min(ys)*S),int(max(ys)*S)+1):
        y=yy/S; xs=[]
        for i in range(len(pts)):
            x1,y1=pts[i]; x2,y2=pts[(i+1)%len(pts)]
            if (y1<=y<y2) or (y2<=y<y1): xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2): span(yy,xs[i]*S,xs[i+1]*S,col)
def line(x1,y1,x2,y2,w,col):
    d=max(abs(x2-x1),abs(y2-y1)); n=max(2,int(d*2))
    for i in range(n+1): circle(x1+(x2-x1)*i/n,y1+(y2-y1)*i/n,w/2,col)
def curve(pts,w,col):
    # Catmull-Rom through pts
    p=[pts[0]]+list(pts)+[pts[-1]]
    for i in range(1,len(p)-2):
        for j in range(21):
            t=j/20; t2,t3=t*t,t*t*t
            x=0.5*((2*p[i][0])+(-p[i-1][0]+p[i+1][0])*t+(2*p[i-1][0]-5*p[i][0]+4*p[i+1][0]-p[i+2][0])*t2+(-p[i-1][0]+3*p[i][0]-3*p[i+1][0]+p[i+2][0])*t3)
            y=0.5*((2*p[i][1])+(-p[i-1][1]+p[i+1][1])*t+(2*p[i-1][1]-5*p[i][1]+4*p[i+1][1]-p[i+2][1])*t2+(-p[i-1][1]+3*p[i][1]-3*p[i+1][1]+p[i+2][1])*t3)
            circle(x,y,w/2,col)
def rrect(x,y,w,h,r,col):
    rect(x+r,y,w-2*r,h,col); rect(x,y+r,w,h-2*r,col)
    for cx,cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]: circle(cx,cy,r,col)
def grad(top,bot):
    for yy in range(CH):
        t=yy/CH; span(yy,0,CW-1,mix(top,bot,t))
def star(cx,cy,r,col):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rr=r if i%2==0 else r*0.45
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    poly(pts,col)
def heart(cx,cy,r,col):
    circle(cx-r*0.5,cy-r*0.25,r*0.55,col); circle(cx+r*0.5,cy-r*0.25,r*0.55,col)
    poly([(cx-r,cy),(cx+r,cy),(cx,cy+r*1.25)],col)
FONT={
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 01010 00100 00100 00100 01010 10001",
'Y':"10001 01010 00100 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
'0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
'2':"01110 10001 00001 00110 01000 10000 11111",'3':"11110 00001 00001 01110 00001 00001 11110",
'4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
'6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
'8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
'?':"01110 10001 00001 00010 00100 00000 00100",'!':"00100 00100 00100 00100 00100 00000 00100",
'.':"00000 00000 00000 00000 00000 00000 00100",'-':"00000 00000 00000 01110 00000 00000 00000",
' ': "00000 00000 00000 00000 00000 00000 00000",'*':"00000 10101 01110 10101 00000 00000 00000",
'#':"01010 01010 11111 01010 11111 01010 01010",'@':"01110 10001 10111 10101 10000 10001 01110"}
def text(x,y,s,scale,col,spacing=None):
    sp=spacing if spacing is not None else scale*1.6
    cx=x
    for ch in s.upper():
        g=FONT.get(ch,FONT[' ']).split()
        for r,row in enumerate(g):
            for c,v in enumerate(row):
                if v=='1': rect(cx+c*scale,y+r*scale,scale*0.92,scale*0.92,col)
        cx+=5*scale+sp
    return cx
def textw(s,scale,spacing=None):
    sp=spacing if spacing is not None else scale*1.6
    return len(s)*(5*scale+sp)-sp
def save(path="/output/entry.png"):
    out=bytearray()
    for y in range(H):
        out.append(0)
        for x in range(W):
            r=g=b=0
            for dy in range(S):
                base=((y*S+dy)*CW+x*S)*3
                for dx in range(S):
                    i=base+dx*3; r+=px[i]; g+=px[i+1]; b+=px[i+2]
            n=S*S; out+=bytes((r//n,g//n,b//n))
    def chunk(t,d):
        c=struct.pack(">I",len(d))+t+d
        return c+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(out),9))+chunk(b"IEND",b"")
    try:
        os.makedirs(os.path.dirname(path) or ".",exist_ok=True); open(path,"wb").write(png)
    except OSError:
        os.makedirs("output",exist_ok=True); open("output/entry.png","wb").write(png); path="output/entry.png"
    print(len(png),path)
    return png
INK=C("#1d2440"); RED=C("#c1272d"); RED_D=C("#8c1c21"); GOLD=C("#f2b544"); GOLD_D=C("#c9852a")
BROWN=C("#a56a3c"); BROWN_D=C("#6f4525"); TAN=C("#d9a066"); CREAM=C("#f3e2c2")
WHITE=C("#ffffff"); SNOW=C("#eef5ff"); SNOW_SH=C("#bcd6f5"); PINE=C("#1f5c46"); PINE_D=C("#143d30")
SKIN=C("#f2c09a"); TEAL=C("#2a9d8f"); PURPLE=C("#7b5ea7"); PINK=C("#ff9eb5")
random.seed(11)
grad(C("#101c42"),C("#3d6396"))
for _ in range(110):
    circle(random.uniform(0,1024),random.uniform(0,700),random.uniform(1.5,3.2),C("#cfe2ff"))
for (x,y,r) in [(120,110,15),(330,70,11),(700,90,13),(930,300,11)]:
    star(x,y,r,C("#ffe9a8"))
# yawning moon top-right
circle(892,128,78,C("#ffe9a8")); ring(892,128,78,78,7,INK)
circle(862,104,15,C("#f2cf7e")); circle(924,158,11,C("#f2cf7e"))
ring(862,124,17,12,7,INK,15,165); ring(922,124,17,12,7,INK,15,165)
ellipse(892,164,15,19,C("#8c4a3a")); ring(892,164,15,19,6,INK)
ellipse(838,152,17,10,PINK); ellipse(946,152,17,10,PINK)
# distant pines + houses silhouette
for x in (30,120,900,985):
    poly([(x,640),(x+55,470),(x+110,640)],PINE_D)
    poly([(x+12,560),(x+55,430),(x+98,560)],PINE)
    ellipse(x+55,452,34,13,SNOW)
# rooftop
poly([(0,1024),(0,760),(512,648),(1024,760),(1024,1024)],C("#5a3a4a"))
poly([(0,1024),(0,792),(512,684),(1024,792),(1024,1024)],C("#74455c"))
# roof tiles arcs
for row in range(4):
    y=800+row*58
    for x in range(-40,1060,92):
        ring(x+(row%2)*46,y,46,30,7,C("#5f3749"),0,180)
# snow cap on ridge
curve([(0,768),(256,706),(512,652),(768,706),(1024,768)],40,SNOW)
curve([(0,786),(256,724),(512,670),(768,724),(1024,786)],16,SNOW_SH)
# chimney left with smoke + stocking? smoke curls
rrect(66,470,104,220,10,C("#8c4a42")); rrect(52,448,132,36,10,C("#6e3833"))
ellipse(118,448,66,17,SNOW)
for (x,y,r) in [(118,408,24),(142,362,31),(118,310,38),(152,252,45)]:
    circle(x,y,r,mix(C("#3d6396"),WHITE,0.55))
# string lights along ridge
cols=[RED,GOLD,TEAL,PINK,C("#7fd4ff")]
for i in range(17):
    x=24+i*61; y=752-abs(x-512)*0.0 - (512-abs(x-512))*0.19 + 26
    y=778-(512-abs(x-512))*0.19
    line(x-30,y-8,x,y+8,4,INK); circle(x,y+16,11,cols[i%5]); circle(x-3,y+12,4,WHITE)
# ---- sleigh right background, waiting, gifts ----
ellipse(838,760,168,26,SNOW_SH)
curve([(676,752),(838,786),(986,748)],13,GOLD_D)
ring(972,724,34,34,12,GOLD_D,270,470)
poly([(690,664),(972,664),(922,748),(730,748)],RED)
poly([(690,664),(972,664),(956,700),(706,700)],RED_D)
curve([(706,716),(838,744),(950,712)],9,GOLD)
for i,x in enumerate(range(730,940,52)):
    circle(x,690,10,cols[i%5])
# gifts in sleigh
rrect(756,500,96,92,8,PURPLE); rect(794,500,18,92,GOLD); rect(756,536,96,16,GOLD)
ellipse(792,492,24,14,PURPLE); ellipse(818,492,24,14,PURPLE)
rrect(858,522,104,76,8,TEAL); rect(900,522,18,76,RED); rect(858,552,104,14,RED)
ellipse(898,514,22,13,RED); ellipse(924,514,22,13,RED)
# ---- reindeer huge, asleep sprawled on ridge center ----
ellipse(520,716,270,34,SNOW_SH)
# body
ellipse(632,548,238,150,BROWN); ring(632,548,238,150,10,INK)
ellipse(664,594,156,90,TAN)
# spots
for (x,y,r) in [(540,492,20),(624,456,16),(736,488,22),(796,548,17),(566,568,14)]:
    ellipse(x,y,r,r*0.7,CREAM)
# hind leg kicked out right, hoof twitching (dream running)
curve([(800,608),(884,630),(930,590)],58,BROWN_D); curve([(800,608),(884,630),(930,590)],44,BROWN)
ellipse(942,584,34,26,BROWN_D); ring(942,584,34,26,7,INK)
ring(942,584,62,48,8,GOLD,300,390)
# front legs folded, one hoof on snooze button of alarm clock
curve([(470,632),(440,700),(486,740)],52,BROWN_D); curve([(470,632),(440,700),(486,740)],38,BROWN)
ellipse(498,746,36,25,BROWN_D); ring(498,746,36,25,7,INK)
# alarm clock under other hoof, bells, snoozed
circle(612,742,56,WHITE); ring(612,742,56,56,11,RED)
line(612,742,612,706,9,INK); line(612,742,640,756,9,INK); circle(612,742,8,RED)
circle(566,692,20,GOLD); circle(658,692,20,GOLD)
line(580,788,560,818,10,INK); line(644,788,664,818,10,INK)
curve([(566,642),(592,700),(604,714)],50,BROWN_D); curve([(566,642),(592,700),(604,714)],37,BROWN)
ellipse(606,712,34,24,BROWN_D); ring(606,712,34,24,7,INK)
# harness half-buckled: chest strap on, loose strap trailing with open buckle
curve([(624,414),(596,552),(624,692)],30,RED_D)
curve([(624,414),(596,552),(624,692)],21,RED)
for y in (470,552,634):
    circle(604 if y==552 else 616,y,12,GOLD)
curve([(536,668),(596,752),(540,832),(606,888)],20,RED_D)
curve([(536,668),(596,752),(540,832),(606,888)],13,RED)
rrect(582,866,52,40,8,GOLD); rrect(596,878,24,16,5,C("#74455c"))
# neck + head drooped left-down onto gift pillow
curve([(508,492),(448,506),(410,552)],104,BROWN_D); curve([(508,492),(448,506),(410,552)],86,BROWN)
rrect(286,622,176,104,12,TEAL); rect(364,622,20,104,GOLD); rect(286,662,176,18,GOLD)
ellipse(356,614,24,14,RED); ellipse(386,614,24,14,RED)
# antlers drooping
curve([(392,444),(340,364),(272,344)],17,BROWN_D)
curve([(346,380),(312,314),(342,264)],13,BROWN_D)
curve([(310,360),(246,332),(210,360)],12,BROWN_D)
curve([(466,432),(466,340),(522,292)],17,BROWN_D)
curve([(466,354),(418,292),(426,236)],13,BROWN_D)
curve([(472,332),(536,304),(574,328)],12,BROWN_D)
# ears flopped
ellipse(362,478,52,26,BROWN_D); ellipse(362,478,34,15,PINK)
ellipse(528,464,50,25,BROWN_D); ellipse(528,464,32,14,PINK)
# head
ellipse(444,540,128,104,BROWN); ring(444,540,128,104,10,INK)
ellipse(382,588,78,56,CREAM)
circle(320,576,27,RED); ring(320,576,27,27,7,INK); circle(310,566,9,WHITE)
# sleep mask pushed up on forehead
curve([(368,470),(444,444),(520,470)],40,TEAL)
star(444,454,17,GOLD)
# closed happy eye + brow
ring(444,532,34,24,10,INK,15,165)
ring(444,494,30,16,8,BROWN_D,200,340)
ellipse(514,576,30,18,PINK)
# drool + smile
curve([(376,624),(406,640),(438,632)],8,INK)
curve([(398,636),(394,668),(406,686)],9,C("#7fd4ff")); circle(408,692,10,C("#7fd4ff"))
# Santa hat flopped over one antler
# Zzz rising
def zed(x,y,w,h,col):
    line(x,y,x+w,y,13,col); line(x+w,y,x,y+h,13,col); line(x,y+h,x+w,y+h,13,col)
zed(548,330,44,52,C("#dbeafe")); zed(622,238,58,68,C("#dbeafe"))
star(500,272,12,GOLD)
# dream bubble: carrot + warm stable
circle(756,206,80,WHITE); ring(756,206,80,80,8,INK)
circle(684,272,22,WHITE); circle(648,312,14,WHITE)
poly([(726,184),(786,184),(756,272)],C("#f07f2e"))
for dx in (-18,0,18):
    curve([(756,184),(756+dx,154),(756+dx*1.6,134)],11,C("#3f9142"))
line(740,216,764,216,6,C("#c25e1a")); line(746,240,768,240,6,C("#c25e1a"))

# gifts peeking from sleigh behind reindeer
rrect(756,452,96,92,8,PURPLE); rect(794,452,18,92,GOLD); rect(756,488,96,16,GOLD)
ellipse(792,444,24,14,PURPLE); ellipse(818,444,24,14,PURPLE)
rrect(862,478,100,76,8,TEAL); rect(903,478,18,76,RED); rect(862,508,100,14,RED)
ellipse(902,470,22,13,RED); ellipse(928,470,22,13,RED)
# ---- Santa left, exasperated, two cocoa mugs, tapping foot ----
ellipse(150,884,120,24,SNOW_SH)
# legs/boots, one foot tapping
rect(104,764,44,96,RED_D); rect(168,764,44,96,RED_D)
rrect(84,848,84,38,12,INK)
rrect(160,824,84,38,12,INK)
ring(252,846,34,26,8,C("#dbeafe"),300,410)
# body
ellipse(158,646,112,142,RED); ring(158,646,112,142,10,INK)
rect(52,668,212,42,INK); rrect(128,672,58,34,6,GOLD); rrect(144,681,26,16,4,INK)
rrect(88,744,140,30,14,WHITE)
# arm on hip (left) + arm holding tray with two mugs (right)
curve([(78,590),(28,660),(84,716)],52,RED_D); curve([(78,590),(28,660),(84,716)],38,RED)
circle(90,720,27,SKIN); ring(90,720,27,27,7,INK)
curve([(232,620),(278,692),(318,692)],52,RED_D); curve([(232,620),(278,692),(318,692)],38,RED)
circle(324,690,26,SKIN); ring(324,690,26,26,7,INK)
ellipse(322,676,82,15,GOLD_D)
for x in (274,336):
    rrect(x,626,52,50,9,TEAL if x==274 else PURPLE)
    ring(x+58,650,17,17,8,TEAL if x==274 else PURPLE,-70,80)
    curve([(x+16,618),(x+8,598),(x+18,578)],7,WHITE)
    curve([(x+36,618),(x+28,598),(x+38,578)],7,WHITE)
# head, beard, hat
circle(158,470,76,SKIN); ring(158,470,76,76,9,INK)
poly([(92,492),(224,492),(158,656)],WHITE)
ellipse(158,520,66,44,WHITE)
ellipse(158,500,26,17,C("#e89a7a"))
# exasperated eyes looking at reindeer, one brow raised
circle(128,462,10,INK); circle(188,462,10,INK)
line(104,430,150,442,11,INK); line(166,424,212,412,11,INK)
ellipse(102,492,20,12,PINK); ellipse(214,492,20,12,PINK)
curve([(138,548),(158,540),(178,548)],8,INK)
poly([(84,424),(158,300),(238,424)],RED)
rrect(76,408,166,42,18,WHITE); circle(238,330,30,WHITE)
curve([(158,300),(214,316),(238,330)],44,RED)
# snow fall foreground
for _ in range(90):
    circle(random.uniform(0,1024),random.uniform(0,1024),random.uniform(2,4.5),WHITE)
circle(240,930,5,WHITE); circle(820,940,5,WHITE)
if __name__=="__main__":
    save()
