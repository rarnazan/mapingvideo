"""Turn drawings on one flat colour into clean cut-outs that sit exactly where the key frame had them."""
from pathlib import Path
import hashlib, json, math
import cv2
import numpy as np

W,H=1080,1920
Z=1.36                     # cut-outs are stored this much larger than the frame, so a close-up stays sharp
ZP=1.24                    # the same for the background
VERSION='12'

def ss(a,b,x):
    x=np.clip((x-a)/(b-a+1e-9),0,1);return x*x*(3-2*x)

def read(path):
    im=cv2.imread(str(path),cv2.IMREAD_COLOR)
    if im is None:raise ValueError('Cannot read '+str(path))
    h,w=im.shape[:2]
    if abs(w/h-9/16)>.05:raise ValueError('Expected a 9:16 drawing: '+Path(path).name)
    return im.astype('f4')/255

def fill_frame(im,z):
    return cv2.resize(im,(round(W*z),round(H*z)),interpolation=cv2.INTER_AREA if im.shape[1]>W*z else cv2.INTER_CUBIC)

def matte(im,colour='green',name=''):
    """Key out the flat colour and take its tint off the edges. Returns premultiplied BGRA, 0..1."""
    b,g,r=im[...,0],im[...,1],im[...,2]
    if colour=='magenta':
        ex=np.minimum(r,b)-g;b,r=b-np.maximum(ex,0),r-np.maximum(ex,0)
    else:
        m=np.maximum(r,b);ex=g-m;g=np.minimum(g,m)
    a=ss(.14,.88,1-np.clip((ex-.05)/.40,0,1)).astype('f4');a=np.minimum(a,cv2.GaussianBlur(a,(0,0),1.0)*1.06)
    n,lab,st,_=cv2.connectedComponentsWithStats((a>.35).astype('u1'))
    keep=np.zeros(n,bool);big=st[1:,4].max() if n>1 else 0
    for i in range(1,n):keep[i]=st[i,4]>=max(big*.004,40)
    near=cv2.dilate(keep[lab].astype('u1'),np.ones((5,5)));a=a*near
    cover=float((a>.5).mean())
    if not .0015<cover<.93:raise ValueError(f'{name}: no clean cut-out on flat {colour} ({cover:.0%} covered)')
    return np.dstack([b*a,g*a,r*a,a]).astype('f4')

def m_free(a,o):return float(((a>.5)&(o<.2)).sum()/max(1,(a>.5).sum()))

def small(im,w=324):
    h=round(w*16/9);q=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    if q.shape[2]==4:q=q[...,:3]+.5*(1-q[...,3:])
    return cv2.cvtColor(np.clip(q,0,1).astype('f4'),cv2.COLOR_BGR2GRAY)

def lock(im,ref,alpha):
    """Image models nudge what they redraw. Find the small shift and scale that put it back on the reference."""
    A,B=small(ref),small(im);m=cv2.resize(alpha,A.shape[::-1],interpolation=cv2.INTER_AREA);m=cv2.erode((m>.6).astype('u1'),np.ones((5,5)))*255
    if m.sum()<255*60:return im,0.
    def score(M):
        q=cv2.warpAffine(B,M,A.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP);k=cv2.warpAffine(m,M,A.shape[::-1],flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>0
        if k.sum()<60:return -1
        a,b=A[k]-A[k].mean(),q[k]-q[k].mean();return float((a*b).sum()/math.sqrt((a*a).sum()*(b*b).sum()+1e-9))
    eye=np.eye(2,3,dtype='f4');base=score(eye);best=(base,eye)
    ys,xs=np.where(m>0);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    starts=[eye]
    if base<.80:                                   # moved further than a nudge: look for it
        for k in (.88,.94,1,1.06,1.13):
            t=cv2.resize(B[y0:y1,x0:x1],None,fx=k,fy=k);u=cv2.resize(m[y0:y1,x0:x1],t.shape[::-1],interpolation=cv2.INTER_NEAREST)
            if t.shape[0]>A.shape[0] or t.shape[1]>A.shape[1]:continue
            r=cv2.matchTemplate(A,t,cv2.TM_CCORR_NORMED,mask=(u>0).astype('f4'));_,v,_,p=cv2.minMaxLoc(np.nan_to_num(r,posinf=0,neginf=0))
            starts.append(np.float32([[1/k,0,x0-p[0]/k],[0,1/k,y0-p[1]/k]]))
    for M0 in starts:
        try:_,M=cv2.findTransformECC(A,B,M0.copy(),cv2.MOTION_AFFINE,(3,90,1e-6),m,5)
        except cv2.error:M=M0
        for M in (M,M0):
            sx,sy=np.linalg.norm(M[:,0]),np.linalg.norm(M[:,1]);v=score(M)
            if .8<sx<1.25 and .8<sy<1.25 and abs(sx/sy-1)<.06 and abs(M[0,1])<.06 and v>best[0]+.004:best=(v,M)
    if best[1] is eye:return im,base
    M=best[1].copy();M[:,2]*=im.shape[1]/A.shape[1]
    return cv2.warpAffine(im,M,(im.shape[1],im.shape[0]),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT if im.shape[2]==4 else cv2.BORDER_REPLICATE),best[0]

def solid(im,key):
    """Where the model let the flat colour shine through the middle of a body, take the key frame's own pixels."""
    a=im[...,3];body=cv2.erode(np.float32(a>.06),np.ones((11,11)))>0;soft=body&(a<.97)
    if soft.mean()<.00002:return im
    m=cv2.GaussianBlur(cv2.dilate(np.float32(soft),np.ones((5,5))),(0,0),1.5)*np.float32(body);k=cv2.resize(key,a.shape[::-1],interpolation=cv2.INTER_CUBIC);m=m[...,None];o=im.copy();o[...,:3]=im[...,:3]*(1-m)+np.clip(k,0,1)*m;o[...,3:]=im[...,3:]*(1-m)+m;return o

def behind(key,plate,cuts):
    """The model likes to finish what was hidden. The key frame says who stands in front: where it plainly shows the set,
    or a figure further back, the cut-out on top is trimmed. cuts = back-to-front list of aligned cut-outs."""
    w,h=576,1024;q=lambda im:cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA);K=q(key);far=lambda c:cv2.GaussianBlur(np.abs(K-c).max(2),(0,0),3.5);out=[]
    small_=[q(c) for c in cuts];col=[c[...,:3]/np.maximum(c[...,3:],.05) for c in small_];d=[far(np.where(c[...,3:]>.3,v,K+1)) for c,v in zip(small_,col)];dp=far(q(plate)) if plate is not None else None
    for n,c in enumerate(small_):
        on=c[...,3]>.6;rival=np.full((h,w),9.,'f4')
        if dp is not None:rival=np.minimum(rival,dp)
        for m in range(n):rival=np.minimum(rival,np.where(small_[m][...,3]>.6,d[m],9.))
        cut=(on&(rival<.15)&(rival+.10<d[n])).astype('u1');O=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n));cut=cv2.morphologyEx(cut,cv2.MORPH_OPEN,O(7));cut=cv2.morphologyEx(cut,cv2.MORPH_CLOSE,O(21));cut=(cv2.GaussianBlur(np.float32(cut),(0,0),4)>.5).astype('u1');k,lab,st,_=cv2.connectedComponentsWithStats(cut);keep=np.zeros(k,bool)
        for i in range(1,k):keep[i]=st[i,4]>max(.012*on.sum(),300)
        cut=keep[lab]&on
        if cut.any():                                  # scraps left on their own, which the key frame does not show either
            rest=((c[...,3]>.1)&~cut).astype('u1');k,lab,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(rest,cv2.MORPH_OPEN,O(5)));big=1+int(np.argmax(st[1:,4])) if k>1 else 0
            gone=np.array([i>0 and i!=big and (d[n][lab==i]<.10).mean()<.45 for i in range(k)]);cut|=(cv2.dilate(np.float32(gone[lab]),O(13))>0)&(lab!=big)
        part=float(cut.sum()/max(1,on.sum()))
        out.append((cv2.dilate(np.float32(cut),O(3)),part) if .01<part<.85 else (None,part if part>=.85 else 0.))
    return out

def patch(key,plate,alphas,more=False):
    """Keep the key frame's own background. Only what stood behind the figures comes from the redrawn plate."""
    h,w=key.shape[:2];plate=cv2.resize(plate,(w,h),interpolation=cv2.INTER_CUBIC)
    gone=np.zeros((h,w),'f4')
    for a in alphas:gone=np.maximum(gone,cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA))
    body=cv2.dilate((gone>.04).astype('u1'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
    clear=np.float32(1-body);plate,v=lock(np.clip(plate,0,1),key,clear)
    d=cv2.GaussianBlur(np.abs(key-plate).max(2),(0,0),5);odd=((d>.16)|(body>0)).astype('u1');odd=cv2.morphologyEx(odd,cv2.MORPH_CLOSE,np.ones((25,25)))
    n,lab=cv2.connectedComponents(odd);st=cv2.connectedComponentsWithStats(odd)[2];ids=np.unique(lab[body>0]);ids=ids[ids>0]          # shadows and reflections go with their owner
    if more:ids=np.unique(np.r_[ids,[i for i in range(1,n) if st[i,4]>odd.size*.0004]])                # the plate was asked to lose something else too
    m=np.isin(lab,ids).astype('u1')
    part=float(m.mean())
    if v<.55 or part>.80:return plate,round(v,3),1.
    ring=(cv2.dilate(m,np.ones((61,61)))>0)&(m==0)
    if ring.sum()>500:
        for c in range(3):plate[...,c]+=np.clip(np.median(key[...,c][ring]-plate[...,c][ring]),-.12,.12)
    soft=cv2.GaussianBlur(cv2.dilate(m,np.ones((13,13))).astype('f4'),(0,0),7)[...,None]
    return np.clip(key*(1-soft)+plate*soft,0,1),round(v,3),round(part,3)

def blobs(a,b,least=.00025,most=.06):
    """Where two versions of one drawing differ: eyes, mouths. Centres and half-heights in frame pixels."""
    d=(np.abs(a-b).max(2)>.20).astype('u1');d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((5,5)));d=cv2.morphologyEx(d,cv2.MORPH_CLOSE,np.ones((23,23)))
    n,lab,st,c=cv2.connectedComponentsWithStats(d);k=d.size;out=[]
    for i in sorted(range(1,n),key=lambda i:-st[i,4]):
        if least*k<st[i,4]<most*k:out.append((i,c[i],st[i]))
    return lab,out

def save(path,im):
    cv2.imwrite(str(path),np.round(np.clip(im,0,1)*255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])

def stamp(paths,extra):
    h=hashlib.sha256((VERSION+json.dumps(extra,sort_keys=True)).encode())
    for p in paths:
        s=Path(p).stat();h.update(f'{Path(p).name}{s.st_size}{int(s.st_mtime)}'.encode())
    return h.hexdigest()[:20]

def prepare(job,scene,colour='green'):
    """One drawn scene → job/stage/Sxx/: plate.png, one PNG per drawing, and scene.json with where everything sits."""
    job=Path(job);sid=scene['id'];out=job/'stage'/sid;key=job/(sid+'.png');notes=[]
    files=[key]+[p for p in sorted(job.glob(sid+'-*.png'))];mark=stamp(files,[scene,colour]);info=out/'scene.json'
    if info.is_file():
        j=json.loads(info.read_text())
        if j.get('mark')==mark:return j
    out.mkdir(parents=True,exist_ok=True);K=read(key);layers=[];alphas=[]
    raw=[]
    for L in scene['layers']:
        src=job/f"{sid}-{L['name']}.png"
        if not src.is_file():notes.append(f"{sid}: {L['name']} is missing; it stays part of the background.");continue
        try:raw.append((L,matte(read(src),colour,src.name)))
        except ValueError as e:notes.append(f'{e}; it stays part of the background.')
    placed=[]
    for n,(L,im) in enumerate(raw):
        name=L['name'];al=im[...,3];others=np.zeros(al.shape,'f4')                # compare with the key only where nothing else covers it
        for m,(_,o) in enumerate(raw):
            if m!=n:others=np.maximum(others,cv2.resize(o[...,3],al.shape[::-1],interpolation=cv2.INTER_AREA))
        if m_free(al,others)>.25:al=al*(1-cv2.dilate(np.float32(others>.2),np.ones((15,15))))
        im,fit=lock(im,K,al);placed.append((L,solid(im,K) if fit>.5 else im,fit))
    raw=placed
    plate=job/f'{sid}-plate.png';P0=None
    if raw and plate.is_file():P0,_=lock(np.clip(cv2.resize(read(plate),K.shape[1::-1],interpolation=cv2.INTER_CUBIC),0,1),K,1-np.clip(sum(cv2.resize(q[1][...,3],K.shape[1::-1],interpolation=cv2.INTER_AREA) for q in raw),0,1))
    for (L,im,fit),(hide,part) in zip(raw,behind(K,P0,[q[1] for q in raw]) if raw else []):
        name=L['name'];trim=lambda t:t if hide is None or L.get('whole') else t*(1-cv2.GaussianBlur(cv2.resize(hide,t.shape[1::-1],interpolation=cv2.INTER_LINEAR),(0,0),1.5)[...,None])
        im=trim(im);alphas.append(im[...,3].copy())
        if fit<.35:notes.append(f'{sid}: check that {name} sits where the key frame has it (match {fit:.2f}).')
        im=fill_frame(im,Z);a=im[...,3];ys,xs=np.where(a>.3);x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1;h,w=a.shape
        edge=lambda v,size:float((v>.5).mean())>.02
        touch=[bool(x0<=3*Z and edge(a[:,2],h)),bool(y0<=3*Z and edge(a[2],w)),bool(x1>=w-3*Z and edge(a[:,-3],h)),bool(y1>=h-3*Z and edge(a[-3],w))]
        low=a[max(y0,y1-round((y1-y0)*.08)):y1].sum(0);top=a[y0:y0+max(4,round((y1-y0)*.08))].sum(0);mid=lambda v:float((v*np.arange(w)).sum()/max(v.sum(),1e-6)/Z)
        full=[im];drawings=[]
        for k,p in enumerate(L.get('poses',[]),1):
            q=job/f'{sid}-{name}-{k}.png'
            if not q.is_file():notes.append(f'{sid}: {name} pose {k} is missing; the first drawing stays.');full.append(None);continue
            try:t=matte(read(q),colour,q.name);t,_=lock(t,cv2.resize(im,(t.shape[1],t.shape[0]),interpolation=cv2.INTER_AREA),t[...,3]);full.append(fill_frame(trim(t),Z))
            except ValueError as e:notes.append(str(e));full.append(None)
        eyes=[];shut=None;q=job/f'{sid}-{name}-blink.png'
        if L.get('blink') and q.is_file():
            try:
                t=matte(read(q),colour,q.name);t,_=lock(t,cv2.resize(im,(t.shape[1],t.shape[0]),interpolation=cv2.INTER_AREA),t[...,3]);t=fill_frame(trim(t),Z);lab,bl=blobs(im[...,:3],t[...,:3],.0004,.03);bl=bl[:2]
                if len(bl)==2 and abs(bl[0][1][1]-bl[1][1][1])>.6*max(bl[0][2][3],bl[1][2][3]):bl=bl[:1]
                if bl:
                    shut=im.copy()
                    for i,c,s in bl:
                        m=(lab==i).astype('u1');cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);o=np.zeros_like(m);cv2.fillConvexPoly(o,cv2.convexHull(np.vstack(cs)),1);o=cv2.dilate(o,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
                        f=cv2.GaussianBlur(o.astype('f4'),(0,0),1.6)[...,None];shut=shut*(1-f)+t*f;eyes.append([int(v) for v in cv2.boundingRect(o)])
            except ValueError as e:notes.append(str(e))
        box=[a for a in full if a is not None];al=np.max([b[...,3] for b in box],axis=0);ys,xs=np.where(al>.02);pad=10;X0,X1,Y0,Y1=max(0,xs.min()-pad),min(w,xs.max()+pad),max(0,ys.min()-pad),min(h,ys.max()+pad);rel={}
        for k,b in enumerate(full):
            if b is None:drawings.append(None);continue
            save(out/f'{name}-{k}.png',b[Y0:Y1,X0:X1]);d=dict(file=f'{name}-{k}.png')
            if k:
                prev=next(full[q] for q in range(k-1,-1,-1) if full[q] is not None);d['spots']=spots(prev,b)
            drawings.append(d)
        if shut is not None:save(out/f'{name}-shut.png',shut[Y0:Y1,X0:X1]);rel=dict(shut=f'{name}-shut.png',eyes=[[x-int(X0),y-int(Y0),ww,hh] for x,y,ww,hh in eyes])
        layers.append(dict(L,at=[X0/Z,Y0/Z],box=[x0/Z,y0/Z,x1/Z,y1/Z],foot=mid(low),crown=mid(top),touch=touch,trimmed=round(part,3),fit=round(fit,3),drawings=drawings,**rel))
    v=part=None
    if alphas and plate.is_file():
        P,v,part=patch(K,read(plate),alphas,bool(scene.get('plate','').strip()))
        if part==1.:notes.append(f'{sid}: the plate differs a lot from the key frame; used whole.')
    elif alphas:
        notes.append(f'{sid}: no plate; the drawing is used flat.');layers=[];P=K
    else:P=K
    save(out/'plate.png',fill_frame(P,ZP));j=dict(scene,layers=layers,mark=mark,plate=[v,part],notes=notes)
    info.write_text(json.dumps(j,ensure_ascii=False,indent=1,default=float));return j

def spots(a,b):
    """What a new expression changes. Those places swell open, so one clean swap reads as a movement."""
    return [[float(c[0]/Z),float(c[1]/Z),float(max(s[2],s[3])*.5/Z)] for i,c,s in blobs(a[...,:3],b[...,:3])[1][:4]]
