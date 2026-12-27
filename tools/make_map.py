"""Yolculuk haritası: gerçek yükselti ve kıyı verisinden, yıpranmış bir kurmay haritası gibi."""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
G=sys.argv[1]; OUT=sys.argv[2]
Z=7; X0,Y0=72,46
W=10*256; H=6*256
d=np.zeros((H,W),np.float32)
for x in range(10):
    for y in range(6):
        a=np.asarray(Image.open(f"{G}/t/{X0+x}_{Y0+y}.png").convert("RGB")).astype(np.float32)
        d[y*256:y*256+256,x*256:x*256+256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
def px(lon,lat):
    n=2**Z*256
    x=(lon+180)/360*n; r=math.radians(lat); y=(1-math.asinh(math.tan(r))/math.pi)/2*n
    return x-X0*256,y-Y0*256
# kadraj
L,T=px(25.35,42.75); R,_=px(45.15,40); w=R-L; h=w/2
print(w,h)
S=2; OW,OH=2048,1024; k=OW*S/w
im=Image.fromarray(d).transform((OW*S,OH*S),Image.AFFINE,(1/k,0,L,0,1/k,T),Image.BICUBIC)
e=np.asarray(im).astype(np.float32)
def P(lon,lat):
    x,y=px(lon,lat); return ((x-L)*k,(y-T)*k)
def mask(feats,hole=True):
    m=Image.new("L",(OW*S,OH*S),0); D=ImageDraw.Draw(m)
    for g in feats:
        polys=[g["coordinates"]] if g["type"]=="Polygon" else g["coordinates"]
        for p in polys:
            for i,r in enumerate(p):
                q=[P(*c[:2]) for c in r]
                if max(a[0] for a in q)<-50 or min(a[0] for a in q)>OW*S+50 or max(a[1] for a in q)<-50 or min(a[1] for a in q)>OH*S+50: continue
                D.polygon(q,fill=0 if i else 255)
    return np.asarray(m).astype(np.float32)/255
land=[]
for f in json.load(open(G+"/ne_10m_land.geojson"))["features"]:
    g=f["geometry"]; polys=[g["coordinates"]] if g["type"]=="Polygon" else g["coordinates"]
    keep=[]
    for p in polys:
        xs=[c[0] for c in p[0]]; ys=[c[1] for c in p[0]]
        if max(xs)<24 or min(xs)>47 or max(ys)<34 or min(ys)>44: continue
        keep.append([[ (min(max(c[0],-10),90),min(max(c[1],5),75)) for c in r] for r in p])
    if keep: land.append({"type":"MultiPolygon","coordinates":keep})
M=mask(land)
lakes=[f["geometry"] for f in json.load(open(G+"/ne_50m_lakes.geojson"))["features"]]
lk=mask(lakes)
M=M*(1-lk)
tr=[f["geometry"] for f in json.load(open(G+"/ne_50m_admin_0_countries.geojson"))["features"] if f["properties"].get("ADM0_A3")=="TUR"]
TR=nd.binary_dilation(mask(tr)>0.5,iterations=5).astype(np.float32)*(M>0.5)
# kabartma: iki yönden ışık
e=np.maximum(e,0); es=nd.gaussian_filter(e,1.6)
gy,gx=np.gradient(es); q=0.0125
def shade(az,al):
    a=math.radians(az); b=math.radians(al)
    n=np.sqrt(1+(gx*q)**2+(gy*q)**2)
    return np.clip((-gx*q*math.cos(a)*math.cos(b)-gy*q*math.sin(a)*math.cos(b)+math.sin(b))/n,0,1)
sh=0.7*shade(225,42)+0.3*shade(300,55)
sh=(sh-0.72)*1.55+0.72
# yükselti rengi: koyu zeytin ova, toprak plato, soluk doruk
st=[0,300,900,1500,2200,3200]; col=np.array([[74,70,50],[92,84,58],[118,102,70],[132,112,80],[150,134,104],[196,186,164]],np.float32)
c=np.stack([np.interp(e,st,col[:,i]) for i in range(3)],-1)
lan=c*sh[...,None]*1.12
sea_d=nd.distance_transform_edt(M<0.5)
s0=np.array([22,30,34],np.float32); s1=np.array([40,52,54],np.float32)
t=np.exp(-sea_d/60)[...,None]
sea=s0*(1-t)+s1*t
# kıyı dalga çizgileri
ln=(np.cos(np.minimum(sea_d,46)/46*2*np.pi*3.2)>0.9)*(sea_d<46)*(sea_d>5)*np.exp(-sea_d/26)
sea=sea+ln[...,None]*np.array([26,30,28])
Ms=nd.gaussian_filter(M,1.0)[...,None]
img=sea*(1-Ms)+lan*Ms
# sınır dışı: soluk ve koyu
trs=nd.gaussian_filter(TR,2.5)[...,None]; g=img.mean(-1,keepdims=True)
img=np.where(M[...,None]>0.02,img*trs+(g*0.46+np.array([10,10,10]))*(1-trs),img)
edge=np.abs(nd.gaussian_gradient_magnitude(M,1.6)); img=img*(1-np.clip(edge*3.2,0,0.75)[...,None])
b=nd.binary_dilation(mask(tr)>0.5,iterations=1)^nd.binary_erosion(mask(tr)>0.5,iterations=2)
hh=(np.indices(b.shape).sum(0)//14)%3>0
b=(b&hh&(M>0.5)).astype(np.float32); b=nd.gaussian_filter(b,1.0)[...,None]; img=img*(1-b*0.75)+np.array([44,24,18])*b*0.75
# boylam/enlem ağı
gr=Image.new("L",(OW*S,OH*S),0); D=ImageDraw.Draw(gr)
for lo in range(26,46,2):
    D.line([P(lo,la) for la in np.arange(34,44,0.5)],fill=255,width=2)
for la in range(35,44,2):
    D.line([P(lo,la) for lo in np.arange(24,47,0.5)],fill=255,width=2)
gr=np.asarray(gr).astype(np.float32)[...,None]/255; img=img*(1-gr*0.16)+np.array([200,184,140])*gr*0.10
img=np.asarray(Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((OW,OH),Image.LANCZOS)).astype(np.float32)
# kâğıt: lif, kat izi, leke, köşe karartması
r=np.random.default_rng(7)
n=nd.gaussian_filter(r.normal(0,1,(OH,OW)),0.8)*4+nd.gaussian_filter(r.normal(0,1,(OH,OW)),(0.7,5))*9
img+=n[...,None]
big=sum(nd.gaussian_filter(r.normal(0,1,(OH,OW)),s)*s for s in (24,60,120)); big/=big.std(); img*=(1+0.055*big)[...,None]
for x in (512,1024,1536):
    xs=np.arange(OW)-x-1.5*np.sin(np.arange(OW)); f=np.exp(-(np.arange(OW)-x)**2/6.0); f2=np.exp(-(np.arange(OW)-x-4)**2/50.0)
    img=img*(1-0.32*f-0.0*f2)[None,:,None]+(f2*13)[None,:,None]
f=np.exp(-(np.arange(OH)-512)**2/6.0); f2=np.exp(-(np.arange(OH)-516)**2/50.0); img=img*(1-0.32*f)[:,None,None]+(f2*13)[:,None,None]
yy,xx=np.mgrid[0:OH,0:OW]; v=((xx/OW-0.5)**2*1.1+(yy/OH-0.5)**2*1.5); img*=(1-1.15*np.clip(v-0.09,0,1))[...,None]
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(OUT,quality=92,method=6)
pts={"haydarpasa":(29.02,40.99),"izmit":(29.93,40.77),"arifiye":(30.36,40.71),"bilecik":(30.05,40.15),"eskisehir":(30.52,39.77),"polatli":(32.15,39.58),"ankara":(32.85,39.94),"kirikkale":(33.51,39.84),"yerkoy":(34.47,39.64),"kayseri":(35.49,38.74),"sivas":(37.02,39.75),"divrigi":(38.12,39.37),"erzincan":(39.49,39.75),"erzurum":(41.27,39.91),"sarikamis":(42.59,40.33),"kars":(43.1,40.61)}
print({n:(round(P(*p)[0]/S/OW,4),round(P(*p)[1]/S/OH,4)) for n,p in pts.items()})
