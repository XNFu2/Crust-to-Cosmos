"""Original Crust to Cosmos pixel art. Needs Pillow and NumPy.

python -B tools/brand_art.py --write  # render into outputs/brand-v4/
python -B tools/brand_art.py          # validate existing PNGs there
"""

import argparse
import math
from pathlib import Path
from ctc_paths import outputs
from random import Random

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter


OUT = outputs(Path(__file__).resolve().parents[1]) / "brand-v4"
SIZES = (1024, 512, 256, 128, 64, 48, 32, 16)
W, H = 640, 360
INK, BLACK, DARK, STEEL, EDGE = "#0b1122", "#050c19", "#15243c", "#2c4560", "#578294"
RUST, COPPER, GOLD, HOT = "#913b31", "#ef6b29", "#ffb451", "#fff0b2"
PETROL, TEAL, ICE = "#247184", "#53c3c2", "#bcfff1"
Y, X = np.mgrid[0:H, 0:W]


def rgb(color):
    return np.array(ImageColor.getrgb(color), dtype=float)


def raster(arr):
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)))


def grade(a, b, t):
    return np.rint(rgb(a) * (1 - t) + rgb(b) * t).astype(int)


def ramp(field, stops):
    anchors = list(stops)
    colors = np.array([rgb(c) for c in stops.values()])
    return np.stack([np.interp(field, anchors, col) for col in colors.T], axis=-1)


def light(x, y, rx, ry):
    return np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2))[..., None]


def noise(rng, w, h):
    grain = Image.fromarray(np.uint8([rng.random() * 255 for _ in range(w*h)]).reshape(h, w))
    return np.asarray(grain.resize((W, H), Image.Resampling.BICUBIC)) / 255 - .5


def flare(d, x, y, size, color, white=HOT):
    d.line((x, y-size, x, y+size), color)
    d.line((x-size+1, y, x+size-1, y), color)
    if size > 3:
        d.rectangle((x-1, y-1, x+1, y+1), color)
    d.point((x, y), white)


def sky(rng):
    dust = sum(noise(rng, 14 * 2**i, 9 * 2**i) / 1.5**i for i in range(6))
    band = np.exp(-((Y + X * .48 - 237 + dust * 35) / 36) ** 2)
    colors = ramp(Y, {0:"#050e22", 62:"#102648", 120:"#195783",
                       172:"#4c9ab1", 203:"#ffb171", 245:"#e56855"})
    colors += (band * (.6+dust) * .8)[..., None] * [17, 62, 78]
    colors += light(455, 205, 115, 42) * [130, 55, 7]
    colors += light(376, 80, 94, 87) * [0, 28, 39]
    canvas = raster(colors)
    d = ImageDraw.Draw(canvas)
    for _ in range(1600):
        x, y = rng.randrange(W), rng.randrange(155)
        if rng.random() > .22 + band[y, x] * .66:
            continue
        col = tuple(np.uint8(np.clip(colors[y,x]+rng.uniform(.08, .9)**2*165, 0, 255)))
        d.point((x, y), col)
    for x, y, n in [(121,43,2), (284,82,3), (423,21,2), (201,119,2),
                    (245,28,3), (504,40,3), (541,85,2), (601,18,2), (78,81,3)]:
        flare(d, x, y, n, "#81bdcd", ICE)
    for x,y,l in [(238,80,36), (533,52,22), (558,36,56), (272,69,13)]:
        for i in range(l):
            d.point((x+i, y-round(i*.49)), tuple(grade(ICE, "#153452", (i/l)**.48)))
    return canvas


def planet(canvas, rng, x, y, r, rings):
    # The terminator and the cloud belts follow the spherical surface.
    arr = np.asarray(canvas, float)
    dx, dy = (X-x)/r, (Y-y)/r
    u, v = .933*dx - .36*dy, .36*dx + .933*dy
    radius = np.hypot(dx, dy)
    z = np.sqrt(np.maximum(0, 1-radius**2))
    f = noise(rng, 35, 84) + .45 * noise(rng, 96, 180)
    lat = np.arcsin(np.clip(v*.978 - z*.205, -1, 1))
    bands = lat*76 + f*1.7 + np.sin(u*14+v*7)*.55
    belts = np.sin(bands) + np.sin(bands*.63) + 1.7*np.cos(bands*.21)
    shade = np.clip(.71*dx + .66*dy + .25*z + belts*.028, 0, 1)
    body = ramp(np.round(shade*28)/28,
                {0:"#102546", .15:"#1b4266", .48:"#217395", .85:"#4bc3ca", 1:"#d4ffdf"})
    body += light(x-r*.5, y-r*.55, r*.84, r*.8) * [0, -13, -17]
    body += ((belts+1) * (.25+shade*.75))[...,None] * [7, 9, 10]
    rim = np.exp(-np.abs(radius-1)*34) * (.36+.64*shade)
    body += rim[...,None]*[123, 192, 165]
    arr += (np.exp(-np.abs(radius-1)*11) * (.36+.64*shade))[...,None]*[23, 63, 70]
    if rings:
        orbit = np.hypot(u, v/.155)
        ringset = ramp(orbit, {1.18:"#417ba1",1.24:"#66bed1",1.41:"#8ee1dd",1.52:"#377293",
                               1.58:"#ffdfa7",1.63:"#ca8565",1.69:"#83bcc9",1.77:"#3a8aa5"})
        strength = np.interp(orbit,[1.15,1.25,1.48,1.5,1.53,1.54,1.57,1.62,1.64,1.66,1.73,1.74,1.76,1.78],
                           [0,.42,.83,0,0,.93,1,.9,.16,0,0,.65,.65,0])
        ring = np.where((radius > 1) | (v > 0), strength, 0)[...,None]
        body *= 1 - .39 * np.where(v>.04, np.interp(np.hypot(u-.03,(v-.03)/.155),
                                [1.15,1.26,1.57,1.61],[0, .95, 1, 0]), 0)[...,None]
        arr = np.where((radius<=1)[...,None], body, arr)
        arr = arr*(1-ring) + ringset*ring
    else:
        arr = np.where((radius<=1)[...,None], body, arr)
    return raster(arr)


def bank(d, rng, x, y, width, h, palette):
    """Clustered cloud with sunset-lit undersides, drawn on whole pixels."""
    puffs = []
    for _ in range(width//4):
        u = rng.random()
        radius = 1 + h * (1-abs(2*u-1))**.65 * rng.uniform(.18, .85)
        puffs.append((int(x+u*width), y-int(rng.random()*radius), int(radius)))
    for j, color in enumerate(palette):
        for cx, cy, r in puffs:
            l = int(1.65*r)
            b = cy-j*(1+r//4)
            d.ellipse((cx-l, b-r, cx+l, max(b-r,min(y-j*2, b+r))), color)
            if j == 0:
                d.line((cx-r*2, y+r//4, cx+r*2, y+r//4), color)


def horizon(canvas, rng):
    d = ImageDraw.Draw(canvas)
    for x, y, w, h in [(497, 143, 176, 33), (268, 157, 100, 12), (152, 146, 140, 21),
                      (374, 172, 59, 8), (519, 163, 73, 10), (-12, 159, 238, 36), (594, 99, 69, 25)]:
        bank(d, rng, x, y, w, h, ["#ffbc8b", "#be8592", "#536a89", "#2c5379"])
    for _ in range(80):
        x, y = rng.randrange(W), rng.randrange(166, 203)
        d.line((x, y, x+rng.randint(6, 34), y), rng.choice(["#fcba8b", "#ffd797", "#dc9c8f"]))
    for i, (m, c1, c2) in enumerate([
            (181,"#736484","#dfa089"), (201,"#474e74","#9c7486"), (221,"#293c5c","#596080")]):
        profile = np.interp(X[0], np.arange(-20, 710, 46),
                            [rng.randint(-27, 23) for _ in np.arange(-20, 710, 46)])
        profile += np.interp(X[0], np.arange(0, 656, 12), [rng.randint(-7, 7) for _ in np.arange(0, 656, 12)])
        profile += np.exp(-((X[0]-456)/90)**2)*20
        for x in range(W):
            y = int(profile[x] + m + rng.uniform(-1.4,1.4))
            d.line((x, y, x, H), c1)
            if profile[x] < profile[min(x+4,W-1)]:
                d.line((x,y,x-rng.randint(1,7),y+rng.randint(2,10)), c2)
    # Backlit city in the valley.
    for i in range(2):
        base = 240+24*i
        color = ("#424464","#202e4c")[i]
        for _ in range(142):
            x = rng.randrange(W)
            w, y = rng.randint(4,14), base-rng.randrange(9,41)
            d.rectangle((x,y,x+w,base+15), color)
            if rng.random()<.5:
                d.line((x+2,y,x+2,y-10), color)
                d.point((x+2,y-10), GOLD)
            for u in range(x+1,x+w,3):
                for v in range(y+3, base,4):
                    if rng.random() < .31:
                        d.line((u,v,u+1,v), rng.choice([GOLD, "#b98168", "#bf8e87", TEAL]))
    return raster(np.asarray(canvas,float) + light(452,220,165,33)*[82,33,12])


def frame(d, x, y, w, h, step, ink=INK, edge=STEEL):
    """Gantry girder with riveted X bracing."""
    for j in range(y,y+h,step):
        b = min(j+step,y+h)
        d.line((x,j,x+w,b),ink,2)
        d.line((x+w,j,x,b),ink,2)
        d.line((x,j,x+w,j),ink,2)
        d.line((x,j-1,x+w,j-1),edge)
    for a in (x,x+w):
        d.rectangle((a-1,y,a+1,y+h), ink)
        d.line((a-2,y,a-2,y+h), edge)


def deck(d, x, y, width, glow=False):
    for z in range(x,x+width+1,5):
        d.line((z,y-5,z,y),INK)
    d.line((x,y-5,x+width,y-5),STEEL)
    d.rectangle((x-1,y,x+width+1,y+3),BLACK)
    d.line((x,y,x+width,y), GOLD if glow else EDGE)
    for z in range(x+2,x+width-1,10):
        d.line((z,y+1,z+2,y+1), HOT if glow else STEEL)


def rocket(d, rng, x, y):
    # Service tower and swing arms behind the vehicle.
    t = x+29
    frame(d,t,y+14,15,181,15)
    frame(d,t+15,y+22,6,166,11,DARK,STEEL)
    for a in (t-2,t+9,t+14):
        d.line((a,y+24,a,y+186),STEEL,2)
        d.line((a-1,y+24,a-1,y+186),EDGE)
        d.line((a,y+15,a,y-5),INK)
    d.line((t+4,y+13,t+4,y-15),INK,2)
    d.line((t+3,y+13,t+3,y-15),EDGE)
    for h in (23,54,89,128,165):
        arm = y+h
        d.line((t-19,arm,t,arm-12),DARK,2)
        d.line((t-19,arm,t+14,arm), INK, 5)
        d.line((t-19,arm,t,arm), EDGE)
        for a in range(t-21,t,4):
            d.line((a,arm+2,a+2,arm-2),STEEL)
        deck(d,t-4,arm-4,28)
        d.rectangle((t+2,arm-11,t+13,arm-5),DARK)
        d.line((t+3,arm-9,t+11,arm-9), GOLD)
        d.point((t+6,arm-9),DARK)
        flare(d,t+22,arm-5,2,COPPER)
    flare(d,t+4,y-15,3,COPPER)
    # Vehicle silhouette, ceramic tiles, interstages and guidance windows.
    def stage(cx, top, bottom, r, cone, side):
        palette = (["#ffdc87", "#e67e35", "#b1462c", "#723337", "#2e2134"] if side else
                   ["#ffffe0", "#d1f2ea", "#8ab7cb", "#496789", "#242f4d"])
        for i in range(bottom-top):
            width = round(r * min(1,(i/cone)**.71))
            row = top+i
            d.line((cx-width-1,row,cx+width+1,row),INK)
            for f,c in zip([-1,-.77,-.26,.24,.71],palette):
                d.line((cx+round(width*f),row,cx+width,row),c)
        for j in [top+cone,bottom-13,bottom-6]:
            d.line((cx-r,j,cx+r,j), INK,2)
            d.line((cx-r,j+2,cx+r-2,j+2), STEEL)
            d.line((cx-r,j+2,cx-r+2,j+2),ICE)
        d.rectangle((cx-r+2,bottom,cx+r-2,bottom+3), DARK)
        d.polygon([(cx-r+2,bottom+3),(cx+r-2,bottom+3),(cx+r,bottom+8),(cx-r,bottom+8)], INK)
        for j in range(cx-r+3,cx+r-1,2):
            d.line((j,bottom+4,j,bottom+7),STEEL)
        d.line((cx-r+1,bottom+8,cx+r-1,bottom+8),GOLD)
    stage(x,y,y+161,11,33,False)
    d.line((x,y-6,x,y), INK)
    for j in range(12,20):
        w = round(11*(j/33)**.71)
        d.line((x-w,y+j,x+w,y+j),COPPER)
        d.line((x+1,y+j,x+w,y+j),RUST)
    d.polygon([(x-8,y+28),(x-4,y+24),(x+3,y+24),(x+7,y+28)],INK)
    d.line((x-5,y+27,x-1,y+25),TEAL)
    for h in [40,76,104,135]:
        d.rectangle((x-11,y+h,x+11,y+h+5),DARK)
        for a in range(x-10,x+4,4):
            d.line((a,y+h,a,y+h+5),EDGE)
        d.line((x-11,y+h-1,x+5,y+h-1),INK)
        d.line((x-11,y+h+6,x+6,y+h+6),STEEL)
        d.line((x-11,y+h+7,x+1,y+h+7),ICE)
    d.rectangle((x-5,y+53,x+1,y+66),PETROL)
    d.polygon([(x-2,y+54),(x+1,y+60),(x-2,y+63),(x-5,y+60)],ICE)
    d.line((x-2,y+57,x-2,y+64),GOLD)
    for j in range(84,131,4):
        d.line((x-7,y+j,x-5,y+j),EDGE)
    d.line((x+6,y+50,x+6,y+148),DARK,2)
    for sign in (-1,1):
        a = x + sign*17
        d.polygon([(a,y+119),(a+sign*11,y+154),(a+sign*11,y+164),(a,y+155)],DARK,INK)
        d.line((a+sign*4,y+136,a+sign*10,y+155),COPPER,2)
        stage(a,y+70,y+159,5,18,True)
    deck(d,x-38,y+170,91,True)
    for offset in (-35,-19,20,36):
        frame(d,x+offset,y+175,10,31,10)
    bank(d,rng,x-67,y+185,73,14,["#cb7a53","#e4b290","#87a4af","#c4e5dc"])
    bank(d,rng,x+18,y+183,72,10,["#cc7652","#c49e92","#6e90a7","#97bcc8"])


def stack(d, x, y, r, h):
    d.polygon([(x-r,y),(x+r,y),(x+r+4,y+h),(x-r-4,y+h)],BLACK)
    for f, c in [(-.86,STEEL),(-.59,DARK),(.7,INK),(.89,COPPER)]:
        d.line((x+int(r*f),y,x+int((r+4)*f),y+h), c, max(1,r//2))
    for j in range(y+7,y+h,19):
        w = r+int((j-y)*4/h)
        d.rectangle((x-w,j,x+w,j+5), "#592733")
        d.rectangle((x-w,j,x-w//2,j+5), "#a65035")
        d.line((x-w,j,x+w,j),BLACK)
        d.line((x-w,j+6,x+w,j+6), BLACK)
    deck(d,x-r-2,y+1,r*2+4)
    flare(d,x+r,y-4,2,COPPER)


def shed(d,rng,x,y,width,h,lit):
    d.rectangle((x,y,x+width,y+h),INK)
    d.rectangle((x,y+1,x+width//4,y+h),DARK)
    d.line((x-2,y,x+width+2,y),BLACK,4)
    d.line((x-2,y-2,x+width+2,y-2),EDGE)
    for z in range(x+2,x+width,4):
        d.line((z,y+5,z,y+h), rng.choice([DARK,BLACK,INK]))
    for j in range(y+6,y+h-5,11):
        for z in range(x+3,x+width-4,5):
            if rng.random()<.55:
                c = rng.choice([GOLD,COPPER,HOT,RUST] if lit else [PETROL,TEAL,ICE,STEEL])
                d.rectangle((z,j,z+2,j+3),c)
                d.line((z,j+3,z+2,j+3), RUST if lit else PETROL)
        d.line((x,j+6,x+width,j+6), BLACK,2)
    for z in range(x,x+width,19):
        d.line((z,y,z,y+h),BLACK,3)
        d.line((z+1,y+2,z+1,y+h),STEEL)


def pipe(d, points, wide=6, warm=False):
    top = [BLACK, "#65323a", COPPER, GOLD] if warm else [BLACK,DARK,STEEL,EDGE]
    for j,c in enumerate(top):
        width = [wide+2,wide,wide//2,1][j]
        dy = [0,0,-wide//4,-wide//2+1][j]
        d.line([(x,y+dy) for x,y in points],c,width,joint="curve")
    for (x,y),(u,v) in zip(points,points[1:]):
        if y==v:
            for a in range(min(x,u)+12,max(x,u)-4,21):
                d.rectangle((a-2,y-wide//2-1,a+1,y+wide//2+1),BLACK)
                d.line((a-1,y-wide//2,a-1,y+wide//2),top[2])


def foundry(canvas,rng):
    d = ImageDraw.Draw(canvas)
    for x,y,w in [(224,162,5),(247,182,6),(268,174,5),(580,175,6),(604,149,8),(626,117,9)]:
        vapor = Random(x)
        for j in range(18):
            r = 3+j//2
            cx = x-j*j*.13
            cy = y-7-j*2.4
            for _ in range(4):
                xx,yy = cx+vapor.gauss(0,r*.65), cy+vapor.gauss(0,r*.42)
                d.ellipse((xx-r*1.3,yy-r,xx+r*1.3,yy+r),
                          tuple(grade("#ffbc83","#304463",min(1, .44+.056*j+vapor.random()*.23))))
        stack(d,x,y,w,146)
    rocket(d,rng,478,65)
    for x in range(-5,W,31):
        shed(d,rng,x,rng.randrange(237,268),rng.randrange(32,64),80,rng.random()<.7)
    for x in (287, 388):
        frame(d,x,179,14,158,15)
        flare(d,x,179,3,COPPER)
    # Upper blast furnace, charge chute, downcomers and service platforms.
    pipe(d,[(178,247),(292,171),(341,171)],8)
    pipe(d,[(174,259),(295,182),(342,182)],6,True)
    for z in range(198,289,7):
        j = 248-round((z-178)*.667)
        d.line((z,j-4,z,j+10),BLACK,2)
    for x in (308,371):
        pipe(d,[(x,270),(x,194),(x+9,185),(341,185)],11)
    d.polygon([(322,161),(356,161),(356,191),(374,240),(374,263),(362,302),
               (316,302),(304,263),(304,240),(322,191)], DARK,BLACK,3)
    for j in range(168,298):
        r = int(15+min(17,max(0,(j-191)*.37))-max(0,(j-263)*.31))
        for a, col in [(-1,STEEL),(-.9,INK),(-.56,DARK),(.3,INK),(.71,BLACK),(.97,RUST)]:
            d.line((339+int(a*r),j,339+r,j), col)
        if j%8==0:
            d.line((339-r,j,339+r,j), BLACK,2)
    for i in range(-2,3):
        pipe(d,[(339+i*6,173),(339+i*6,193),(339+i*13,241),(339+i*13,275)],5)
    for y,w in [(164,21),(188,26),(218,34),(241,40),(267,40)]:
        deck(d,339-w,y,w*2,y in (218,267))
        for x in range(340-w,338+w,7):
            d.line((x,y+4,x+3,y+8),BLACK,2)
            d.line((x,y+5,x+2,y+5),COPPER)
    for j in [193,251]:
        for i in range(-3,4):
            x = 339+i*(6 if j==193 else 9)
            d.rectangle((x-2,j,x+2,j+9),BLACK)
            d.rectangle((x-1,j+1,x+1,j+8),COPPER)
            d.line((x,j+2,x,j+7),HOT)
    d.rectangle((311,273,366,308),BLACK)
    for t,c in [(0,STEEL),(2,INK),(5,RUST),(7,COPPER),(9,GOLD),(11,HOT)]:
        x,y=339,279+t
        w=23-t
        d.polygon([(x-w,311),(x-w,y+5),(x-w+6,y),(x+w-6,y),(x+w,y+5),(x+w,311)],c)
    for x,y in [(209,262),(247,245),(384,255),(555,223),(602,199)]:
        shed(d,rng,x,y,58,78,True)
        deck(d,x-3,y+1,65)
    for j in (0,14):
        pipe(d,[(368,287+j),(398,287+j),(414,271+j),(582,271+j),(600,253+j),(646,253+j)],10,j>0)
        pipe(d,[(-2,260+j),(177,260+j),(204,287+j),(288,287+j),(306,269+j)],8)
    deck(d,416,264,190)
    for z in (458,540,585):
        frame(d,z,266,10,54,11)
    d.rectangle((0,309,W,H),BLACK)
    # Open casting channel, banks and spark showers.
    for w,c in [(25,RUST),(22,COPPER),(17,GOLD),(10,HOT)]:
        d.polygon([(339-w//2,304),(339+w//2,304),(438+3*w,360),(438-3*w,360)],c)
    for _ in range(78):
        y = rng.randrange(304,360)
        w = int((y-304)*.81)+9
        x = 339+int((y-304)*1.75)+rng.randint(-w,w)
        d.line((x,y,x+rng.randint(1,12),y),rng.choice([COPPER,GOLD,HOT]))
    for j in range(6):
        x,y=320+j*6,306+int(1.8**(j+1))
        d.line((x-19,y,x,y),RUST,3)
        d.line((x-8,y,x,y),GOLD,2)
    for j in range(85):
        x, y = rng.gauss(341,20), 309-int(rng.expovariate(.056))
        d.line((x,y,x+1,y-1),rng.choice([GOLD,COPPER,HOT]))
    for x,w in [(-12,311),(491,156)]:
        shed(d,rng,x,317,w,57,False)
        deck(d,x,315,w)
    pipe(d,[(201,361),(201,331),(217,315),(286,315),(286,292)],10)
    pipe(d,[(484,363),(532,315),(583,315),(604,294),(644,294)],12)
    frame(d,571,243,20,129,25,BLACK,DARK)
    deck(d,557,242,97,True)
    for x,y in [(299,241),(379,241),(424,263),(487,263),(276,243),(570,242)]:
        flare(d,x,y-3,3,TEAL,ICE)
    a = np.asarray(canvas,float)
    lightmap = np.clip((a[:,:,0:1]-144)/100,0,1)
    bloom = raster(a*lightmap).filter(ImageFilter.GaussianBlur(4))
    a += np.asarray(bloom)*.34
    for x,y,w,h,k in [(340,301,49,37,.8),(339,253,48,16,.42),(340,198,28,21,.36),
                      (399,344,85,42,.73),(486,231,50,18,.41),(590,239,49,21,.36)]:
        a += light(x,y,w,h)*np.array([168,48,5])*k
    return a


def landscape():
    rng = Random(782)
    c = planet(planet(sky(rng),rng,372,81,62,True),rng,570,52,12,False)
    a = foundry(horizon(c,rng),rng)
    shade = np.interp(X,[0,150,276,326,574,640],[.86,.76,.08,0,0,.42])[...,None]
    # Preserve a few pinpricks of starlight behind the upper-left title.
    shade = np.where((Y<81)[...,None] & (a[:,:,1:2]>85),shade*.48,shade)
    # Keep the bottom-right copyright string legible over the casting channel.
    shade += (1-shade)*np.interp(Y,[311,344,359],[0,.63,.77])[...,None]
    main = a*(1-shade)+shade*[4,12,26]
    cover = .14+.72*np.exp(-(((X-320)/229)**4+((Y-194)/91)**4))[...,None]
    cover += (1-cover)*np.interp(Y,[195,245,360],[0,.28,.35])[...,None]
    loading = a*(1-cover)+cover*[3,10,23]
    return raster(main),raster(loading)


def shade_loading(frame):
    """Apply once on the 640×360 grid, after compositing any animated sparks."""
    def smooth(v):
        v = v.clip(0, 1)
        return v*v*(3-2*v)

    pixels = np.asarray(frame, np.float32)
    x, y = (X.astype(np.float32)+.5)/W, (Y.astype(np.float32)+.5)/H
    # Feather across the foundry, fading back to warm iron near the bottom.
    mask = smooth((y-.57)/.145)*smooth((.964-y)/.10)*smooth((.49-abs(x-.5))/.096)
    strength = mask * (.16+.46*smooth((pixels.max(2)-48)/155))
    tinted = pixels + (np.array([4,15,29], np.float32)-pixels)*strength[...,None]
    return Image.fromarray(np.uint8(np.rint(tinted)))


def letter(ch):
    """Original 17 x 29 cut-corner lettering, with a wider M."""
    w = 21 if ch == "M" else 17
    m = Image.new("L",(w,29))
    d = ImageDraw.Draw(m)
    if ch in "COR":
        d.polygon([(3,0),(13,0),(16,3),(16,25),(13,28),(3,28),(0,25),(0,3)],255)
        d.rectangle((5,5,11,23 if ch!="R" else 11),0)
        if ch=="C":
            d.rectangle((9,9,16,19),0)
        if ch=="R":
            d.rectangle((0,0,4,28),255)
            d.rectangle((5,16,16,28),0)
            d.polygon([(7,15),(12,15),(16,22),(16,28),(11,28),(11,23)],255)
    elif ch=="U":
        d.polygon([(0,0),(4,0),(4,23),(11,23),(11,0),(16,0),(16,25),
                   (13,28),(3,28),(0,25)],255)
    elif ch=="S":
        d.polygon([(3,0),(16,0),(16,4),(5,4),(5,11),(13,11),(16,14),
                   (16,25),(13,28),(0,28),(0,24),(11,24),(11,16),(3,16),(0,13),(0,3)],255)
    elif ch=="T":
        d.rectangle((0,0,16,4),255)
        d.rectangle((6,0,10,28),255)
    elif ch=="M":
        d.polygon([(0,0),(5,0),(10,10),(15,0),(20,0),(20,28),(16,28),(16,10),
                   (11,20),(9,20),(4,10),(4,28),(0,28)],255)
    return m


def title():
    art = Image.new("RGBA",(300,84))
    d = ImageDraw.Draw(art)
    for y in (14,65):
        for x in [14,23,32]:
            d.line((x,y,x+4,y),COPPER if y==65 else TEAL)
            d.line((299-x,y,295-x,y),PETROL if y==65 else STEEL)
        d.line((41,y,258,y),PETROL)
        d.line((54,y,126,y),TEAL if y==14 else GOLD)
        d.line((173,y,245,y),TEAL)
        d.rectangle((139,y-1,161,y+1),(0,0,0,0))
        for x in (137,162):
            flare(d,x,y,2,GOLD)
        d.polygon([(149,y-5),(151,y-1),(156,y),(151,y+1),(149,y+5),
                   (147,y+1),(142,y),(147,y-1)],ICE if y==14 else GOLD)
    for word,x,accent,side in [("CRUST",14,True,RUST),("TO",123,True,RUST),
                               ("COSMOS",154,False,PETROL)]:
        mask = Image.new("L",art.size)
        for ch in word:
            m=letter(ch)
            if word=="TO":
                m = m.resize((10,17),Image.Resampling.NEAREST)
            mask.paste(m,(x,28 if word=="TO" else 22))
            x += m.width+4
        edge = mask.filter(ImageFilter.MaxFilter(5))
        for i in range(7):
            art.paste(BLACK,(0,i,300,84+i),edge)
        for i in range(5,0,-1):
            art.paste(side if i>2 else (COPPER if accent else "#1e526f"),(0,i,300,84+i),mask)
        colors = ({22:"#ffffcb",33:"#ffd076",36:"#ffb451",37:"#f78834",50:"#ffbf53"} if accent
                  else {22:"#faffff",33:"#c7ffff",36:"#9cf8f4",37:"#61d4e4",50:"#71f6ef"})
        face = ramp(np.mgrid[0:84,0:300][0],colors)
        a = np.asarray(mask)>0
        face[a & ~np.roll(a,1,axis=0)] = rgb("#ffffed")
        face[a & ~np.roll(a,1,axis=1)] += [20,25,19]
        face[a & ~np.roll(a,-1,axis=1)] *= .76
        art.paste(raster(face),(0,0),mask)
    for x,y in [(18,22),(97,22),(179,22),(249,22),(281,45)]:
        flare(d,x,y,4,"#ffffff")
    return art.resize((1200,336),Image.Resampling.NEAREST)


def icon():
    """A launch from the molten core of a fractured ore block."""
    a=Image.new("RGBA",(128,128))
    d=ImageDraw.Draw(a)
    rng=Random(990)
    d.ellipse((12,6,114,108),BLACK)
    d.ellipse((15,9,111,105),TEAL)
    d.ellipse((17,11,109,103),"#14395d")
    d.ellipse((19,13,107,101),"#101f40")
    for _ in range(78):
        x,y = rng.randint(16,105),rng.randint(12,66)
        if math.hypot(x-63,y-57)<42:
            d.point((x,y),rng.choice([TEAL,ICE,EDGE]))
    for x,y,n,c in [(43,24,4,ICE),(56,33,3,TEAL),(31,39,3,GOLD),(21,17,6,GOLD),
                    (68,19,2,TEAL),(106,41,4,GOLD),(116,31,2,ICE)]:
        flare(d,x,y,n,c)
    # Faceted block, broken basalt strata and copper seams.
    d.polygon([(12,60),(64,34),(116,60),(116,101),(64,127),(12,101)],BLACK)
    for sign in [-1,1]:
        def p(u,v):
            return 64+sign*u,86+v-u//2
        def tile(u,v,w,h,c):
            d.polygon([p(u,v),p(u+w,v),p(u+w,v+h),p(u,v+h)],c)
        stone = [DARK,"#23415a","#38536c","#416984"] if sign<0 else [INK,DARK,"#1e334f","#263655"]
        tile(1,0,47,36,stone[0])
        for j in range(110):
            u,v=rng.randint(2,40),rng.randint(1,30)
            tile(u,v,rng.randint(3,8),rng.randint(2,6),rng.choice(stone))
        for u,v,w,h in [(1,16,11,6),(11,12,7,7),(18,15,11,5),(26,19,14,4),(38,15,10,6),
                        (4,28,6,4),(31,5,8,4),(19,22,4,6),(34,26,4,5)]:
            tile(u,v-1,w,h+2,BLACK)
            tile(u,v,w,h,COPPER if sign<0 else RUST)
            tile(u,v,w-2,h//2,GOLD if sign<0 else COPPER)
            tile(u,v,2,1,HOT if sign<0 else GOLD)
        tile(0,0,48,4,PETROL)
        tile(0,0,48,2,ICE if sign<0 else TEAL)
        for u,v in [(2,5),(17,4),(40,3)]:
            tile(u,2,4,v,TEAL if sign<0 else PETROL)
    def diamond(x,y,w,h,c):
        d.polygon([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],c)
    diamond(64,61,48,23,TEAL)
    diamond(64,61,42,20,PETROL)
    diamond(64,61,36,17,INK)
    diamond(64,61,30,13,RUST)
    diamond(64,61,26,10,COPPER)
    diamond(64,61,19,8,GOLD)
    # Sweeping two-tone orbital arc wrapping around the cube.
    def orbit(start,end):
        return [(round(64+59*math.cos(t)+5*math.sin(t)),
                 round(68-26*math.cos(t)+15*math.sin(t))) for t in np.arange(start,end,-.023)]
    arc = orbit(3.56,-.47)
    d.line(arc, BLACK, 7)
    d.line(arc, COPPER, 4)
    d.line([(x,y-1) for x,y in arc], GOLD, 3)
    d.line([(x,y-2) for x,y in arc[9:-16]],HOT,1)
    flare(d,97,69,5,HOT,"#ffffff")
    # Vehicle axes run along the diagonal. Keep the jet, hull and porthole
    # legible as a single silhouette at desktop taskbar resolution.
    def q(x,y):
        return round(106+.78*x-.63*y),round(1+.63*x+.78*y)
    def hull(color,points):
        d.polygon([q(x,y) for x,y in points],color)
    hull(COPPER,[(-11,57),(11,57),(6,71),(3,68),(0,85),(-4,74),(-9,81),(-7,68)])
    hull(GOLD,[(-9,57),(9,57),(5,71),(3,68),(0,82),(-5,71),(-7,75)])
    hull(HOT,[(-5,58),(5,58),(0,78)])
    hull(BLACK,[(-13,41),(13,41),(10,63),(-10,63)])
    hull(STEEL,[(-9,52),(8,52),(7,60),(-7,60)])
    hull(BLACK,[(-9,31),(9,31),(24,44),(24,63),(12,56),
                (-12,56),(-24,63),(-24,44)])
    for s in [-1,1]:
        hull(COPPER,[(s*9,34),(s*21,45),(s*21,58),(s*10,52)])
        hull(GOLD,[(s*11,36),(s*21,45),(s*21,49),(s*11,41)])
    hull(BLACK,[(0,0),(7,7),(13,18),(16,29),(16,40),(12,56),
                (-12,56),(-16,40),(-16,29),(-13,18),(-7,7)])
    hull("#54879f",[(0,5),(6,12),(11,21),(13,31),(13,40),(10,53),
                (-10,53),(-13,40),(-13,31),(-11,21),(-6,12)])
    hull("#d0f7ef",[(0,5),(6,12),(9,24),(9,37),(5,53),
                     (-10,53),(-13,40),(-13,31),(-11,21),(-6,12)])
    hull("#ffffef",[(0,6),(3,17),(-6,30),(-9,50),(-13,40),(-13,31),(-11,21),(-6,12)])
    hull(COPPER,[(0,5),(6,12),(10,20),(-10,20),(-6,12)])
    hull(GOLD,[(0,5),(-6,12),(-10,20),(-4,20)])
    hull(RUST,[(5,11),(10,20),(6,20)])
    hull(INK,[(-10,20),(10,20),(11,22),(-11,22)])
    hull(PETROL,[(-11,47),(10,47),(9,51),(-10,51)])
    for r,c in [(10,STEEL),(8,BLACK),(6,PETROL),(4,TEAL)]:
        x,y=q(-2,34)
        d.ellipse((x-r,y-r,x+r,y+r),c)
    d.rectangle((x-4,y-4,x-1,y-1),ICE)
    return a


def render(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,art in zip(("main","loading"),landscape()):
        if name == "loading":
            art = shade_loading(art)
        art.resize((1920,1080),Image.Resampling.NEAREST).save(out/f"{name}.png")
    title().save(out/"title.png")
    mark = icon()
    for size in SIZES:
        method = Image.Resampling.LANCZOS if size<128 else Image.Resampling.NEAREST
        mark.resize((size,size),method).save(out/f"icon_{size}.png")


def validate(out):
    expected = {"main":(1920,1080),"loading":(1920,1080),"title":(1200,336)}
    expected.update({f"icon_{n}":(n,n) for n in SIZES})
    for name,dims in expected.items():
        with Image.open(out/f"{name}.png") as im:
            mode="RGB" if name in {"main","loading"} else "RGBA"
            im.load()
            if im.size!=dims or im.mode!=mode or im.format!="PNG":
                raise ValueError(f"{name} expected {dims} {mode} PNG")
            if mode=="RGBA" and im.getchannel("A").getextrema()!=(0,255):
                raise ValueError(f"{name} missing opaque or transparent pixels")
    print(f"Verified {len(expected)} PNGs in {out}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=OUT,help="target folder")
    parser.add_argument("--write",action="store_true",help="replace generated PNGs before validation")
    args=parser.parse_args()
    if args.write:
        render(args.out)
    validate(args.out)
