# Alev topunun kıvrımlarını derinleştirir: ışığın yerel karşıtlığı artar, soğuyan yerler kızıl-siyaha döner.
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as G
src,dst=sys.argv[1:3]
a=np.asarray(Image.open(src).convert('RGBA')).astype(np.float32)/255
N=288; out=a.copy()
R=np.random.default_rng(7)
def nz(r): 
    v=G(R.standard_normal((N*3,N)),r,mode='wrap'); return v/v.std()
soot=.62*nz(13)+.5*nz(6.5)+.3*nz(3.2)
fr=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,22,24,26,28,30,32,34,36,38,40,42,44,48,52,56,60,64,68,72,76,80]
for f in range(42):
    y,x=f//7,f%7; s=np.s_[y*N:(y+1)*N,x*N:(x+1)*N]
    c=a[s]; L=c[...,0]**2*8
    w=(c[...,3]>.02).astype(np.float32)
    def bl(v,r): return G(v*w,r)/np.maximum(G(w,r),1e-3)
    lg=np.log(L+.02)
    d1=lg-bl(lg,2.2); d2=lg-bl(lg,7.0)
    p=np.interp(fr[f],[0,4,14,24,40],[.6,1.6,2.6,1.7,.4])
    m=np.exp(p*(1.0*d1+.9*d2)-np.interp(fr[f],[0,6,20,40],[0,.15,.5,0]))
    # tabandan yukarı ve sağdan sola hafif sönüm: tek parça ışıklı pul gibi durmaz
    q=soot[N*2-int(fr[f]*3.1):][:N]          # is lekeleri ateşle birlikte yükselir
    q=q+.55*d2/np.maximum(np.abs(d2).std(),.05).clip(.05)*.4
    t=np.interp(fr[f],[0,5,14,24,36,60],[-2.4,-1.2,-.45,-.05,-.1,-1.2])
    dark=1/(1+np.exp(-(t-q)*3.2))              # 1: islenmiş, soğumuş kıvrım
    edge=np.clip(G(w,9)*1.6-.55,0,1)           # kenar ince: daha az ışık
    m=m*(1-dark*.93)*(.35+.65*edge)
    L2=L*np.clip(m,.02,1.7)
    g=c[...,1]**2*8*np.clip(np.interp(fr[f],[0,10,40,60],[.5,.4,.55,1.])*(1-dark*.75)*np.clip(m,.25,1.2)**.5,0,1)
    out[s][...,1]=np.sqrt(np.clip(g/8,0,1))
    out[s][...,0]=np.sqrt(np.clip(L2/8,0,1))
Image.fromarray((out*255+.5).clip(0,255).astype(np.uint8)).save(dst)
