#!/usr/bin/env python3
"""Build the original Angry Stickman layered character for Rigby2D AutoRig.

Artwork is original project artwork. Each moving body part is a full-canvas
transparent PNG, with generous joint overlap for deformation and rotation.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import subprocess, sys, json, math

ROOT=Path(__file__).resolve().parent
ART=ROOT/"layers"
ART.mkdir(parents=True,exist_ok=True)
S=3
W,H=640,960
SW,SH=W*S,H*S
INK=(24,25,29,255)
SKIN=(247,220,195,255)
ORANGE=(238,119,43,255)
ORANGE_LIGHT=(255,160,75,255)
ORANGE_DARK=(166,68,34,255)
PANTS=(42,48,61,255)
PANTS_LIGHT=(67,76,92,255)
SHOE=(31,34,41,255)
WHITE=(250,249,245,255)
YELLOW=(255,205,58,255)

def layer(name, painter):
    im=Image.new("RGBA",(SW,SH),(0,0,0,0))
    d=ImageDraw.Draw(im)
    painter(d)
    im=im.resize((W,H),Image.Resampling.LANCZOS)
    im.save(ART/(name+".png"))

def line(d,pts,fill,width):
    pts=[(int(x*S),int(y*S)) for x,y in pts]
    d.line(pts,fill=fill,width=int(width*S),joint="curve")
    r=int(width*S/2)
    for x,y in pts:
        d.ellipse((x-r,y-r,x+r,y+r),fill=fill)

def ellipse(d,box,fill,outline=INK,w=5):
    b=tuple(int(v*S) for v in box)
    d.ellipse(b,fill=fill,outline=outline,width=int(w*S) if outline else 1)

def rr(d,box,r,fill,outline=INK,w=5):
    b=tuple(int(v*S) for v in box)
    d.rounded_rectangle(b,radius=int(r*S),fill=fill,outline=outline,width=int(w*S) if outline else 1)

# Rear limbs first; all pieces overlap at shoulders, elbows, hips and knees.
layer("01_upperarm_r",lambda d: line(d,[(385,285),(438,365)],SKIN,49))
layer("02_forearm_r",lambda d: line(d,[(438,365),(458,455)],SKIN,43))
def hand_r(d):
    ellipse(d,(436,432,482,478),SKIN,INK,5)
    line(d,[(468,450),(487,430)],SKIN,13)
layer("03_hand_r",hand_r)
layer("04_thigh_r",lambda d: line(d,[(355,530),(393,675)],PANTS,63))
layer("05_shin_r",lambda d: line(d,[(393,675),(380,835)],PANTS,48))
def foot_r(d):
    rr(d,(345,818,425,875),19,SHOE,INK,6)
    line(d,[(357,865),(417,865)],WHITE,5)
layer("06_foot_r",foot_r)
layer("07_upperarm_l",lambda d: line(d,[(255,285),(202,365)],SKIN,49))
layer("08_forearm_l",lambda d: line(d,[(202,365),(182,455)],SKIN,43))
def hand_l(d):
    ellipse(d,(158,432,204,478),SKIN,INK,5)
    line(d,[(172,450),(153,430)],SKIN,13)
layer("09_hand_l",hand_l)
layer("10_thigh_l",lambda d: line(d,[(285,530),(247,675)],PANTS,63))
layer("11_shin_l",lambda d: line(d,[(247,675),(260,835)],PANTS,48))
def foot_l(d):
    rr(d,(215,818,295,875),19,SHOE,INK,6)
    line(d,[(223,865),(283,865)],WHITE,5)
layer("12_foot_l",foot_l)
def pelvis(d):
    rr(d,(255,475,385,570),34,PANTS,INK,8)
    rr(d,(272,493,368,515),8,PANTS_LIGHT,None,0)
    rr(d,(309,493,331,517),5,YELLOW,INK,2)
    line(d,[(272,552),(368,552)],(104,112,124,255),4)
layer("13_pelvis",pelvis)
def torso(d):
    # Hoodie silhouette, seam panels, collar, zipper and pocket.
    rr(d,(239,245,401,520),48,ORANGE,INK,9)
    rr(d,(258,270,382,496),36,ORANGE_LIGHT,None,0)
    line(d,[(320,278),(320,484)],ORANGE_DARK,5)
    rr(d,(276,405,364,466),13,ORANGE_DARK,INK,3)
    line(d,[(283,415),(357,415)],ORANGE_LIGHT,4)
    # Hood and drawstrings.
    ellipse(d,(274,230,366,305),ORANGE_DARK,INK,6)
    ellipse(d,(288,244,352,292),ORANGE_LIGHT,None,0)
    line(d,[(302,292),(297,355)],WHITE,5)
    line(d,[(338,292),(343,355)],WHITE,5)
    ellipse(d,(291,349,303,361),YELLOW,INK,2)
    ellipse(d,(337,349,349,361),YELLOW,INK,2)
layer("14_torso",torso)
def neck(d):
    rr(d,(294,205,346,278),18,SKIN,INK,6)
layer("15_neck",neck)
def head(d):
    # Slightly angular, expressive head with ears, hairline, eyes and brows.
    ellipse(d,(245,75,395,235),SKIN,INK,9)
    ellipse(d,(230,137,260,184),SKIN,INK,5)
    ellipse(d,(380,137,410,184),SKIN,INK,5)
    # Hair cap and swept fringe.
    d.pieslice((int(245*S),int(65*S),int(395*S),int(190*S)),180,355,fill=(39,34,34,255),outline=INK,width=6*S)
    line(d,[(254,133),(278,108),(304,119),(328,91),(358,112),(385,131)],(39,34,34,255),17)
    # Eyes with irises and angry brows.
    ellipse(d,(278,147,307,179),WHITE,INK,3)
    ellipse(d,(333,147,362,179),WHITE,INK,3)
    ellipse(d,(289,154,302,172),INK,None,0)
    ellipse(d,(344,154,357,172),INK,None,0)
    line(d,[(274,139),(307,129)],INK,9)
    line(d,[(333,129),(366,139)],INK,9)
    # Nose and open speaking mouth.
    line(d,[(320,166),(313,190),(326,192)],(175,117,92,255),4)
    ellipse(d,(300,198,340,222),INK,None,0)
    line(d,[(306,204),(334,204)],WHITE,3)
    ellipse(d,(299,218,341,228),(160,70,66,255),None,0)
layer("16_head",head)

# Alternate mouth shapes are separate attachments so lip-sync can swap them.
def mouth_closed(d):
    line(d,[(302,211),(338,211)],INK,7)
layer("17_mouth_closed",mouth_closed)
def mouth_o(d):
    ellipse(d,(306,198,334,227),INK,None,0)
layer("18_mouth_o",mouth_o)

# Same-size PNG layers -> Rigby2D project. AutoRig creates bones, meshes and IK.
script=ROOT/"rigby_file.py"
if not script.exists():
    raise SystemExit("rigby_file.py not found")
project=ROOT/"angry_stickman_unrigged.rigby"
subprocess.run([sys.executable,str(script),"layers",str(ART),str(project),"--force"],check=True)
print("LAYERED_PROJECT="+str(project))
