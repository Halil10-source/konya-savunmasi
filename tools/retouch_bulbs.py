from PIL import Image
import numpy as np
from concurrent.futures import ProcessPoolExecutor
"""Tek seferlik rötuş (0.24): haritalardaki silindir ampulleri duylu, sıcak telli ampule çevirir. Yeni çizimde gerekmez (ruinkit.light_bulb)."""
import os
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/scenes/front/')
B=[(579,332,6,9),(543,367,6,8),(507,381,6,9),(475,456,7,9),(466,555,6,8),(458,638,5,8),(448,707,6,9)]
B2=[(231,743,6,8),(303,775,6,9),(375,794,6,8)]
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def one(k):
    s,n=k; f=P+'s%d/%s.webp'%(s,n); a=np.asarray(Image.open(f).convert('RGB')).astype(np.float32).copy()
    for (x,y,w,h) in B+(B2 if s else []):
        x0,x1,y0,y1=x-2,x+w+2,y-1,y+h+2
        L=a[y0:y1,x0-2:x0].mean(1); Rr=a[y0:y1,x1:x1+2].mean(1); t=np.linspace(0,1,x1-x0)[None,:,None]
        L=np.stack([np.convolve(np.pad(L[:,c],1,'edge'),[.25,.5,.25],'valid') for c in range(3)],1); Rr=np.stack([np.convolve(np.pad(Rr[:,c],1,'edge'),[.25,.5,.25],'valid') for c in range(3)],1)
        a[y0:y1,x0:x1]=L[:,None]*(1-t)+Rr[:,None]*t
        q=16; N=26; cx,cy=x+w/2,y+5.9; ox,oy=int(cx)-N//2,int(cy)-N//2
        g=(np.arange(N*q)+.5)/q; X,Y=np.meshgrid(ox+g-cx,oy+g-cy)
        d=np.hypot(X,Y); neck=np.maximum(np.abs(X)-(1.15+ss(-3.6,-1.2,Y)*1.2),np.maximum(-3.7-Y,Y))      # armut biçimi
        sd=np.minimum(d-2.6,neck); glass=(sd<0).astype(np.float32); sock=((np.abs(X)<1.45)&(Y>-6.0)&(Y<-2.9)).astype(np.float32)
        rib=0.75+0.25*np.sin((Y+6)*5.5); sk=np.stack([np.full_like(X,v) for v in ((46,38,31) if n=='night' else (66,58,50))],2)*rib[...,None]*(1.15-0.35*(X/1.45)[...,None])
        if n=='night':
            e=ss(0,1,np.clip(d/2.7,0,1)); fil=np.exp(-((np.abs(X)-0.75)**2/0.12+(Y+0.2)**2/1.1))
            c=np.stack([255-14*e,238-92*e,196-138*e],2)+fil[...,None]*np.array([10,22,60]); al=glass*0.97
        else:
            e=np.clip(d/2.7,0,1); hl=np.exp(-((X+0.9)**2+(Y+1.0)**2)/0.35); c=np.stack([150+50*e**3,148+48*e**3,140+44*e**3],2)+hl[...,None]*100; al=glass*(0.34+0.4*e**3+0.5*hl)
        al=np.clip(al,0,1); al=al*(1-sock)
        def dn(v): return v.reshape(N,q,N,q,-1).mean((1,3))
        ca=dn((c*al[...,None])); aa=dn(al[...,None]); cs=dn(sk*sock[...,None]); as_=dn(sock[...,None])
        r=a[oy:oy+N,ox:ox+N]
        if n=='night':      # camın çevresindeki dar sıcak hâle
            gg=np.arange(N)+.5; XX,YY=np.meshgrid(ox+gg-cx,oy+gg-cy); D=np.hypot(XX,YY); r+=np.exp(-D*D/26.0)[...,None]*np.array([66,36,12])*(1-D/14).clip(0)[...,None]
        r[:]=r*(1-aa-as_)+ca+cs
    Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)).save(f,quality=97,method=4)
    return f
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex: print(len(list(ex.map(one,[(s,n) for s in range(4) for n in ('night','day')]))))
