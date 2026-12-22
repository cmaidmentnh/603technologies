import numpy as np, cv2
from scipy import ndimage as nd
def bez(P,t):
    t=t[:,None]; return (1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]
def unit(v): return v/(np.linalg.norm(v)+1e-9)
def fit(p,t0,t1):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; u=d/d[-1]; L=np.linalg.norm(p[-1]-p[0]); best=None
    if d[-1]<1e-6 or L<1e-6 or len(p)<4: return (0,np.array([p[0],p[0]+(p[-1]-p[0])/3,p[0]+(p[-1]-p[0])*2/3,p[-1]]))
    for _ in range(12):
        b1=3*(1-u)**2*u; b2=3*(1-u)*u*u; b0=(1-u)**3; b3=u**3
        A=np.stack([b1[:,None]*t0,b2[:,None]*t1],-1).reshape(-1,2); r=(p-(b0+b1)[:,None]*p[0]-(b2+b3)[:,None]*p[-1]).reshape(-1)
        a=np.linalg.lstsq(A,r,rcond=None)[0]; a=np.clip(a,L*.05,L*1.5)
        P=np.array([p[0],p[0]+t0*a[0],p[-1]+t1*a[1],p[-1]]); q=bez(P,u); e=np.linalg.norm(q-p,axis=1).max()
        if best is None or e<best[0]: best=(e,P)
        tt=np.linspace(0,1,600); B=bez(P,tt); u=np.array([tt[np.argmin(((B-x)**2).sum(1))] for x in p]); u[0]=0;u[-1]=1
    return best
def glyph(b,K,off=(0,0)):
    b=np.pad(b,20*K); f=nd.gaussian_filter(b.astype(float),K*.5); m=(f>.5).astype(np.uint8)
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    for c in cs:
        if cv2.contourArea(c)<40*K*K: continue
        c=c[:,0,:].astype(float); n=len(c); c=np.stack([nd.gaussian_filter1d(c[:,j],K*.5,mode="wrap") for j in(0,1)],1)
        w=int(2.6*K); a=c-np.roll(c,w,0); z=np.roll(c,-w,0)-c
        ang=np.abs(np.degrees(np.arctan2(a[:,0]*z[:,1]-a[:,1]*z[:,0],(a*z).sum(1))))
        corners=[i for i in range(n) if ang[i]>48 and ang[i]==max(ang[(i+k)%n] for k in range(-w,w+1))]
        corners=[i for j,i in enumerate(corners) if j==0 or i-corners[j-1]>w//2]
        segs=[]; kn=corners
        if not kn: kn=[int(np.argmin(c[:,1]))]
        # line fit at corners: intersect neighbouring edges for sharp points
        pts={}
        def edge(i,s):  # points stepping away from corner
            idx=[(i+s*k)%n for k in range(int(1.6*K),int(4.5*K))]; q=c[idx]; mean=q.mean(0); d=np.linalg.svd(q-mean)[2][0]; return mean,d
        for i in kn:
            if not corners: pts[i]=c[i]; continue
            m1,d1=edge(i,-1); m2,d2=edge(i,1); A=np.stack([d1,-d2],1)
            if abs(np.linalg.det(A))>.25:
                s=np.linalg.solve(A,m2-m1); x=m1+d1*s[0]; pts[i]=x if np.linalg.norm(x-c[i])<4*K else c[i]
            else: pts[i]=c[i]
        S=[]
        for j,i in enumerate(kn):
            k=kn[(j+1)%len(kn)]; ln=(k-i)%n or n
            p=c[[(i+q)%n for q in range(ln+1)]].copy()
            if corners: p=np.r_[[pts[i]],p[int(2*K):-int(2*K)],[pts[k]]] if ln>5*K else np.array([pts[i],pts[k]])
            S.append((i,k,p))
        # classify lines
        lines={}
        for i,k,p in S:
            v=unit(p[-1]-p[0]); dev=np.abs(v[0]*(p-p[0])[:,1]-v[1]*(p-p[0])[:,0]).max() if np.linalg.norm(p[-1]-p[0])>1 else 1e9
            lines[i]=dev<1.0*K and corners
        for ax in(0,1):
            for i,k,p in S:
                if lines[i] and abs(pts[i][ax]-pts[k][ax])<2.5*K and abs(pts[i][1-ax]-pts[k][1-ax])>5*K:
                    v=(pts[i][ax]+pts[k][ax])/2; pts[i][ax]=pts[k][ax]=v
        T=lambda q:f"{(q[0]-20*K)/K+off[0]:.2f} {(q[1]-20*K)/K+off[1]:.2f}"
        d="M"+T(pts[S[0][0]])
        for i,k,p in S:
            if lines[i]: d+="L"+T(pts[k]); continue
            p[0]=pts[i]; p[-1]=pts[k]; N=len(p); h=int(3*K)
            # split at axis extrema and line/curve joins
            sm=np.stack([nd.gaussian_filter1d(p[:,j],K*2.0,mode="nearest") for j in(0,1)],1); g=np.gradient(sm,axis=0); ks=[0]
            tang={0:unit(p[min(h,N-1)]-p[0]),N-1:unit(p[-1]-p[max(0,N-1-h)])}
            LN=set()
            if corners:
                def run(P0):
                    best=0
                    for x in range(int(8*K),N-int(4*K),K):
                        v=unit(P0[x]-P0[0]); dv=np.abs(v[0]*(P0[:x+1]-P0[0])[:,1]-v[1]*(P0[:x+1]-P0[0])[:,0]).max()
                        if dv<.42*K: best=x
                        elif x>best+8*K: break
                    if best:
                        v=unit(P0[best]-P0[0])
                        if min(abs(v))>.04: return 0
                        best=int(best-max(9*K,.22*best))
                    return max(best,0)
                def snap(x,o):
                    v=unit(p[x]-p[o])
                    for ax in(0,1):
                        if abs(v[ax])<.035: v=v.copy(); v[ax]=0; v=unit(v); p[x][ax]=p[o][ax]
                    return v
                r0=run(p); r1=run(p[::-1])
                if r0>4*K: v=snap(r0,0); ks.append(r0); tang[r0]=v; tang[0]=v; LN.add((0,r0))
                if r1>4*K and N-1-r1>r0+4*K: v=snap(N-1-r1,N-1); ks.append(N-1-r1); tang[N-1-r1]=-v; tang[N-1]=-v; LN.add((N-1-r1,N-1))
            # initial straight run detection
            for ax in(0,1):
                s=np.sign(np.where(np.abs(g[:,ax])<.02,0,g[:,ax])); nz=[x for x in range(N) if s[x]]
                for a_,b_ in zip(nz,nz[1:]):
                    if s[a_]!=s[b_]:
                        x=(a_+b_)//2
                        if 7*K<x<N-7*K and all(not(a0-5*K<=x<=b0+5*K) for a0,b0 in LN): ks.append(x); t=np.zeros(2); t[1-ax]=np.sign(g[x,1-ax]) or 1; tang[x]=t
            ks=sorted(set(ks))+[N-1]; ks=[x for j,x in enumerate(ks) if j==0 or x==N-1 or any(x in z for z in LN) or x-ks[j-1]>5*K]
            if not corners: tang[0]=tang[N-1]=np.array([np.sign(p[h][0]-p[0][0]),0.])
            def rec(a_,b_,depth=0):
                e,P=fit(p[a_:b_+1:max(1,(b_-a_)//160)] if (b_-a_)%max(1,(b_-a_)//160)==0 else np.r_[p[a_:b_:max(1,(b_-a_)//160)],[p[b_]]],tang[a_],-tang[b_])
                if e<.45*K or b_-a_<8*K or depth>3: return "C"+" ".join(T(x) for x in P[1:])
                x=a_+int(np.argmax([0]+[0])) or (a_+b_)//2; tang[x]=unit(sm[min(x+h,N-1)]-sm[max(x-h,0)]); return rec(a_,x,depth+1)+rec(x,b_,depth+1)
            for a_,b_ in zip(ks,ks[1:]): d+=('L'+T(p[b_])) if (a_,b_) in LN else rec(a_,b_)
        out.append(d+"Z")
    return "".join(out)
