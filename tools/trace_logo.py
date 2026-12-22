import sys; sys.path.insert(0,'/private/tmp/claude-501/s/946979085394/scratchpad'); from fit import glyph
import numpy as np, subprocess, re, os, json
from PIL import Image
from scipy import ndimage as nd
S="/private/tmp/claude-501/s/946979085394/scratchpad/"
D=os.path.expanduser("~/Desktop/King's Pine Logo/")
K=6
im=Image.open(D+"4b-v2-bolder.png").convert("L")
im=im.resize((im.width*K,im.height*K),Image.LANCZOS)
a=nd.gaussian_filter(np.asarray(im,float),K*0.32)
m=a<135
lab,n=nd.label(m); sl=nd.find_objects(lab); ar=nd.sum(m,lab,range(1,n+1))
G=[]
for i in range(n):
    if ar[i]>300*K*K:
        y,x=sl[i]; G.append([x.start,y.start,(lab[sl[i]]==i+1)])
top=[g for g in G if g[1]<600*K]; bot=sorted([g for g in G if g[1]>=600*K],key=lambda g:g[0])
top.sort(key=lambda g:g[0])
# split K + i stem
k=top[0]; cx=int(275.6*K)-k[0]; cy=int(383*K)-k[1]
stem=k[2].copy(); stem[:cy]=False; stem[:,:cx]=False
kk=k[2]&~stem
def trim(x,y,b):
    ys,xs=np.where(b); return [x+xs.min(),y+ys.min(),b[ys.min():ys.max()+1,xs.min():xs.max()+1]]
Kk=trim(k[0],k[1],kk); st=trim(k[0],k[1],stem)
rest=top[1:]
print([(g[0]//K,g[1]//K,g[2].shape[1]//K) for g in rest])
dot=rest[0]
def merge(p,q):
    x0=min(p[0],q[0]);y0=min(p[1],q[1]);x1=max(p[0]+p[2].shape[1],q[0]+q[2].shape[1]);y1=max(p[1]+p[2].shape[0],q[1]+q[2].shape[0])
    b=np.zeros((y1-y0,x1-x0),bool)
    for g in(p,q): b[g[1]-y0:g[1]-y0+g[2].shape[0],g[0]-x0:g[0]-x0+g[2].shape[1]]|=g[2]
    return [x0,y0,b]
i_=merge(st,dot); IX=i_[0]
names=["K","i","n","g","'","s","P","tree","n2","e"]
L=[Kk,i_]+rest[1:]
assert len(L)==10,len(L)
# symmetric tree
t=L[7][2]; f=nd.gaussian_filter(t.astype(float),K*.4); t=(f+f[:,::-1])/2>.5; L[7]=trim(L[7][0],L[7][1],t)
L[2]=[L[2][0],L[8][1],L[8][2].copy()]
def mind(p,q,dx):
    x0=min(p[0],q[0]+dx)-5;y0=min(p[1],q[1]);w=max(p[0]+p[2].shape[1],q[0]+dx+q[2].shape[1])-x0+5;h=max(p[1]+p[2].shape[0],q[1]+q[2].shape[0])-y0
    A=np.zeros((h,w),bool);B=A.copy()
    A[p[1]-y0:p[1]-y0+p[2].shape[0],p[0]-x0:p[0]-x0+p[2].shape[1]]=p[2]
    B[q[1]-y0:q[1]-y0+q[2].shape[0],q[0]+dx-x0:q[0]+dx-x0+q[2].shape[1]]=q[2]
    if (A&B).any(): return 0
    return nd.distance_transform_edt(~A[::3,::3])[B[::3,::3]].min()*3
tgt=[11,14,11,9,9,46,11,11,11]
for j in range(1,10):
    p,q=L[j-1],L[j]; T=tgt[j-1]*K; lo,hi=-60*K,90*K
    while hi-lo>2:
        mid=(lo+hi)//2
        if mind(p,q,mid)<T: lo=mid
        else: hi=mid
    print(names[j-1],names[j],"was",round(mind(p,q,0)/K,1),"shift",round(hi/K,1)); q[0]+=hi
    if names[j]=="s":   # s must also clear g
        pass
def trace(b):
    b=np.pad(b,K*2); b=nd.gaussian_filter(b.astype(float),K*0.9)>.5; p=S+"g.pbm"; Image.fromarray(~b).convert("1").save(p)
    o=subprocess.run(["potrace","-s","-a","1.15","-O","3","-t","50","-u","10",p,"-o","-"],capture_output=True,text=True).stdout
    tr=re.search(r'translate\(([\d.]+),([\d.]+)\) scale\(([\d.]+),(-?[\d.]+)\)',o); d=" ".join(re.findall(r' d="([^"]+)"',o))
    return d,[float(v) for v in tr.groups()]
import cv2
def poly(b,istree=False):
    b=np.pad(b,4).astype(np.uint8); cs,_=cv2.findContours(b,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    for c in cs:
        if cv2.contourArea(c)<40*K: continue
        p=cv2.approxPolyDP(c,(1.5 if istree else 1.6)*K,True)[:,0,:].astype(float)-4
        if istree:
            w=b.shape[1]-8; cxx=(w-1)/2
            R=[(36.6,52.2),(19.1,54.2),(49.8,97.0),(29.2,98.8),(60.0,140.6),(36.0,141.4),(66.6,186.6),(21.8,186.6),(21.8,229.8)]
            P=[(cxx,-1.0*K)]+[(cxx+x*K,y*K) for x,y in R]+[(cxx-x*K,y*K) for x,y in reversed(R)]
            p=np.array(P)
        else:
            n=len(p)
            for ax in (0,1):
                for j in range(n):
                    q=(j+1)%n
                    if abs(p[j][ax]-p[q][ax])<2.2*K and abs(p[j][1-ax]-p[q][1-ax])>6*K:
                        v=(p[j][ax]+p[q][ax])/2; p[j][ax]=p[q][ax]=v
        out.append("M"+"L".join(f"{x/K:.2f} {y/K:.2f}" for x,y in p)+"Z")
    return "".join(out)
STRAIGHT=set()
def place(g,offx=0,offy=0,s=1/K):
    if g is L[1]:
        w=st[2].shape[1]; X=(st[0]-0)/K; dx=g[0]-IX; h=st[2].shape[0]; r=(dot[2].shape[0]+dot[2].shape[1])/4
        return (f'<rect x="{(st[0]+dx)/K+offx:.2f}" y="{st[1]/K+offy:.2f}" width="{w/K:.2f}" height="{h/K:.2f}"/>'
                f'<circle cx="{(st[0]+dx+w/2)/K+offx:.2f}" cy="{(dot[1]+dot[2].shape[0]/2)/K+offy:.2f}" r="{r/K:.2f}"/>')
    if id(g) in STRAIGHT:
        return f'<path transform="translate({g[0]/K+offx:.2f} {g[1]/K+offy:.2f})" fill-rule="evenodd" d="{poly(g[2],g is L[7])}"/>'
    return f'<path fill-rule="evenodd" d="{glyph(g[2],K,(g[0]/K+offx,g[1]/K+offy))}"/>'
x0=L[0][0]; x1=L[-1][0]+L[-1][2].shape[1]; W=(x1-x0)/K
# tagline: even spacing across the same inset
bw=sum(g[2].shape[1] for g in bot); inset=int(36*K); gap=((x1-x0)-2*inset-bw)/(len(bot)-1); cur=x0+inset
for g in bot: g[0]=int(cur); cur+=g[2].shape[1]+gap
y0=min(g[1] for g in L); y1=max(g[1]+g[2].shape[0] for g in bot); H=(y1-y0)/K
STRAIGHT|={id(L[0]),id(L[4]),id(L[7])}|{id(bot[j]) for j in (0,1,3,4,6,9,10)}
ps="".join(place(g,-x0/K,-y0/K) for g in L+bot); short="".join(place(g,-x0/K,-y0/K) for g in L)
H2=(max(g[1]+g[2].shape[0] for g in L)-y0)/K
tw=L[7][2].shape[1]/K; th=L[7][2].shape[0]/K; tree=place(L[7],-L[7][0]/K,-L[7][1]/K)
json.dump(dict(full=ps,W=W,H=H,short=short,H2=H2,tree=tree,tw=tw,th=th),open(S+"logo.json","w")); print(W,H,H2,tw,th)
F=D+"Final - v2/"; os.makedirs(F,exist_ok=True)
GREEN="#023D25"
def svg(n,w,h,body,bg=""): open(F+n+".svg","w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.2f} {h:.2f}">{bg}{body}</svg>')
for nm,c in(("green",GREEN),("white","#FFFFFF"),("black","#000000")):
    svg("kings-pine-logo-"+nm,W,H,f'<g fill="{c}">{ps}</g>'); svg("kings-pine-wordmark-"+nm,W,H2,f'<g fill="{c}">{short}</g>'); svg("kings-pine-tree-"+nm,tw,th,f'<g fill="{c}">{tree}</g>')
s=384/th; ic=f'<g fill="#fff" transform="translate({256-tw*s/2:.2f} {256-th*s/2:.2f}) scale({s:.4f})">{tree}</g>'
svg("kings-pine-icon",512,512,ic,f'<rect width="512" height="512" fill="{GREEN}"/>')
for f in sorted(os.listdir(F)):
    if f.endswith(".svg"):
        b=f[:-4]; subprocess.run(["rsvg-convert","-w","1024" if "icon" in b else "2400" if "tree" not in b else "800",F+f,"-o",F+b+".png"],check=True)
subprocess.run(["rsvg-convert","-f","pdf",F+"kings-pine-logo-green.svg","-o",F+"kings-pine-logo-green.pdf"],check=True)
