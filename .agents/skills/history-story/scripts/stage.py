"""Moves the cut-outs. Every motion is a continuous curve sampled on every frame: one driver per figure,
everything it carries follows a beat late, and nothing ever moves at random."""
from pathlib import Path
import functools, math, zlib
import cv2
import numpy as np
from layers import W,H,Z,ZP,ss
pi=math.pi;G=12                                   # motion is worked out on a 12 px grid, then filled in smoothly

def ease(a,b,t):x=min(1,max(0,(t-a)/(b-a)));return x*x*x*(x*(6*x-15)+10)
def settle(t,f=2.,z=.62):
    if t<=0:return 0.
    w=2*pi*f;d=w*math.sqrt(1-z*z);return 1-math.exp(-z*w*t)*(math.cos(d*t)+z*w/d*math.sin(d*t))
def wave(t,hz,ph=0):return math.sin(2*pi*hz*t+ph)

gy,gx=np.mgrid[0:H//G+3,0:W//G+3].astype('f4');GX=(gx-.5)*G-.5;GY=(gy-.5)*G-.5     # centres of the grid cells, one cell of margin
class Field:
    """Where each point of the frame looks in the drawing. Calls run from the camera inwards."""
    def __init__(s):s.x,s.y=GX.copy(),GY.copy()
    def view(s,v):z,cx,cy=v;s.x=(s.x-W/2)/z+cx;s.y=(s.y-H/2)/z+cy;return s
    def move(s,dx,dy):s.x-=dx;s.y-=dy;return s
    def turn(s,deg,px,py,w=1.):
        t=np.radians(deg);c,q=np.cos(t),np.sin(t);dx,dy=s.x-px,s.y-py;nx,ny=c*dx+q*dy-dx,-q*dx+c*dy-dy;s.x=s.x+nx*w;s.y=s.y+ny*w;return s
    def size(s,kx,ky,px,py):s.x=px+(s.x-px)/kx;s.y=py+(s.y-py)/ky;return s
    def squash(s,k,px,py):return s.size(k**-.5,k,px,py)
    def swell(s,cx,cy,r,k):
        dx,dy=s.x-cx,s.y-cy;m=(1/k-1)*(1-ss(.8,2.2,np.sqrt(dx*dx+dy*dy)/r));s.x=s.x+dx*m;s.y=s.y+dy*m;return s
    def full(s,x0=0,y0=0,x1=W,y1=H):
        a,b=x0//G,y0//G;c,d=-(-x1//G)+2,-(-y1//G)+2;size=((c-a)*G,(d-b)*G);o=[]
        for q in (s.x,s.y):
            q=cv2.resize(q[b:d,a:c].astype('f4'),size,interpolation=cv2.INTER_LINEAR);i,j=y0-b*G+G,x0-a*G+G;o.append(q[i:i+y1-y0,j:j+x1-x0])
        return o

class Art:
    def __init__(s,im,at,z):s.im=im;s.at=at;s.z=z
def load(path,at,z):
    im=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    if im is None:raise ValueError('Missing '+str(path))
    return Art(im,at,z)

def lay(d,f,a,touch=(0,0,0,0),shadow=None,opacity=1.,below=None):
    """Draw one cut-out over the frame d (uint8 BGR), only where it lands."""
    h,w=a.im.shape[:2];ux=(f.x-a.at[0]+.5)*a.z-.5;uy=(f.y-a.at[1]+.5)*a.z-.5
    if touch[0]:ux=np.maximum(ux,2.)               # a figure cropped by the frame keeps going past its edge
    if touch[1]:uy=np.maximum(uy,2.)
    if touch[2]:ux=np.minimum(ux,w-3.)
    if touch[3]:uy=np.minimum(uy,h-3.)
    hit=(ux>-G*2)&(uy>-G*2)&(ux<w+G*2)&(uy<h+G*2)
    if not hit.any():return d
    r,c=np.where(hit);pad=0;x0,x1=max(0,(c.min()-2)*G),min(W,(c.max()+2)*G);y0,y1=max(0,(r.min()-2)*G),min(H,(r.max()+2)*G)
    if x1<=x0 or y1<=y0:return d
    q=Field.__new__(Field);q.x,q.y=ux,uy;mx,my=q.full(x0,y0,x1,y1);L=cv2.remap(a.im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
    al=L[...,3]
    if below is not None:
        m=np.float32(np.clip((below-np.arange(y0,y1))/3+.5,0,1))[:,None];L=np.uint8(L*m[...,None]);al=L[...,3]
    if shadow:
        dx,dy,blur,o,tint=shadow;e=int(blur*2.2);X0,Y0,X1,Y1=max(0,x0-e+min(0,dx)),max(0,y0-e+min(0,dy)),min(W,x1+e+max(0,dx)),min(H,y1+e+max(0,dy));k=6
        s=np.zeros((-(-(Y1-Y0)//k),-(-(X1-X0)//k)),'f4');t=cv2.resize(al,None,fx=1/k,fy=1/k,interpolation=cv2.INTER_AREA).astype('f4')/255
        s=cv2.warpAffine(t,np.float32([[1,0,(x0+dx-X0)/k],[0,1,(y0+dy-Y0)/k]]),s.shape[::-1]);s=cv2.GaussianBlur(s,(0,0),blur/k);s=cv2.resize(s,(X1-X0,Y1-Y0),interpolation=cv2.INTER_CUBIC)*o*opacity
        reg=d[Y0:Y1,X0:X1];fac=cv2.merge([1-s*(1-t) for t in tint]);reg[:]=cv2.multiply(reg,fac,dtype=cv2.CV_8U)
    reg=d[y0:y1,x0:x1]
    if opacity<1:L=cv2.convertScaleAbs(L,alpha=opacity);al=L[...,3]
    inv=cv2.bitwise_not(al);reg[:]=cv2.add(cv2.multiply(reg,cv2.merge([inv]*3),scale=1/255),L[...,:3]);return d

TINT=(.30,.14,.12)
class Figure:
    """One cut-out with its acting."""
    def __init__(s,dir,L,scene):
        s.L=L;s.sc=scene;s.name=L['name'];x0,y0,x1,y1=L['box'];s.x0,s.y0,s.x1,s.y1=x0,y0,x1,y1;s.h=y1-y0;s.w=x1-x0;s.act=L.get('act','alive');s.front={'front':True,'set':False}.get(L.get('near'),bool(L['touch'][3]))
        s.foot=(L['foot'],y1);s.crown=(L['crown'],y0);s.ph=(zlib.crc32(s.name.encode())%628)/100;s.dir=dir
        s.gain=1+.7*(1-min(1,s.h/H));s.lead=None
    @functools.lru_cache(maxsize=12)
    def art(s,k):return load(s.dir/s.L['drawings'][k]['file'],s.L['at'],Z)
    @functools.lru_cache(maxsize=2)
    def shut(s):return load(s.dir/s.L['shut'],s.L['at'],Z)
    @functools.lru_cache(maxsize=4)
    def flows(s,i,j):
        a,b=s.art(i).im,s.art(j).im;h,w=a.shape[:2];k=.4;g=lambda q:cv2.cvtColor(np.uint8(np.clip((lambda t:t[...,:3]+.5*(255-t[...,3:]))(cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_AREA).astype('f4')),0,255)),cv2.COLOR_BGR2GRAY)
        D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);A,B=g(a),g(b);up=lambda f:cv2.resize(cv2.GaussianBlur(f,(0,0),3),(w,h))/k;y,x=np.mgrid[0:h,0:w].astype('f4');return up(D.calc(A,B,None)),up(D.calc(B,A,None)),x,y
    @functools.lru_cache(maxsize=6)
    def blend(s,i,j,k):
        a,b=s.art(i).im,s.art(j).im;f,r,x,y=s.flows(i,j);go=lambda im,fl,m:cv2.remap(im,x+fl[...,0]*m,y+fl[...,1]*m,cv2.INTER_LINEAR);m=float(ss(.25,.75,k));return Art(cv2.addWeighted(go(a,r,k),1-m,go(b,f,1-k),m,0),s.L['at'],Z)
    @functools.lru_cache(maxsize=6)
    def lids(s,k):
        """The closed-eye drawing comes down over each eye as a curved lid with its own ink line."""
        im=s.art(0).im.copy();sh=s.shut().im
        for x,y,w,h in s.L['eyes']:
            yy,xx=np.mgrid[0:h,0:w].astype('f4');bow=((xx-w/2)/(w/2))**2;line=-.12*h+h*k+.16*h*(1-np.clip(bow,0,1.4))*(k-.25);m=1-ss(line-3,line+3,yy);m=np.maximum(m,ss(.80,.97,k))[...,None]
            reg=im[y:y+h,x:x+w];new=reg*(1-m)+sh[y:y+h,x:x+w]*m;odd=np.abs(reg.astype('f4')-sh[y:y+h,x:x+w]).max(2)>18;odd=cv2.GaussianBlur(cv2.dilate(odd.astype('u1'),np.ones((5,5))).astype('f4'),(0,0),1.5)
            e=(np.exp(-((yy-line)/3.6)**2)*(1-ss(.80,.97,k))*.95*odd)[...,None]*(reg[...,3:]/255.);reg[:]=np.uint8(np.clip(new*(1-e)+np.array([30,24,28,255])*e,0,255))
        return Art(im,s.L['at'],Z)
    def drawing(s,t,ev):
        """Which picture this is at time t, and the two moments around a change of face."""
        cur=0;last=None
        for at,k in ev:
            if k<len(s.L['drawings']) and s.L['drawings'][k]:
                if t>=at-.03:last=(at,cur,k);cur=k
        if last:
            at,i,k=last
            if s.act=='melt':q=ease(at,at+.75,t);return (s.blend(i,k,round(q,3)) if 0<q<1 else s.art(k if q>=1 else i)),None
            return (s.art(i),None) if t<at+.03 else (s.art(k),(k,t-at))
        if s.L.get('shut') and cur==0:
            nxt=min([a for a,_ in ev],default=1e9);c=.55+s.ph%.5;n=math.floor((t-c)/2.6)
            b=c+n*2.6 if n>=0 else 1e9
            if b+.4<nxt:
                k=ease(b,b+.10,t)*(1-ease(b+.15,b+.31,t))
                if k>=.995:return s.shut(),None
                if k>0:return s.lids(round(k,3)),None
        return s.art(cur),None
    def lean(s,t,ev):
        """The driver: how far the figure leans, and the jump it gives on a change of face."""
        a=(1.35*wave(t,.36,s.ph)+.35*wave(t,.15,s.ph*2))*s.gain;up=0.
        if s.act in('melt','still'):return 0.,0.
        for at,_ in ev:
            calm=1-ease(at-.2,at,t)*(1-ease(at+.5,at+1.6,t));dip=ease(at-.20,at-.02,t)*(1-ease(at-.02,at+.12,t))
            a=a*calm+(-1.4*settle(t-at,1.7,.7)*(1-ease(at+.5,at+1.6,t)) if t>at else 0);up+=-.008*s.h*dip+.0125*s.h*(settle(t-at)-ease(at+.35,at+1.3,t)*.6 if t>at else 0)
        return a,up
    def body(s,f,t,T,ev,lev):
        """Acting, outermost movement first."""
        L=s.L;fx,fy=s.foot;a=s.act
        if L.get('nudge'):f.move(L['nudge'][0]*W,L['nudge'][1]*H)
        breath=1+.0045*wave(t,.42,s.ph);hh=s.h
        if L.get('drift'):dx,dy,k=L['drift'];u=t/max(T,.1);f.move(dx*W*u,dy*H*u);f.size(1+(k-1)*u,1+(k-1)*u,fx,fy)
        if s.lead:                                   # carried by someone: their movement, later and smaller
            h=s.lead;q,up=h.lean(t-.16,lev);f.move(0,-up*.45-.0025*h.h*wave(t-.2,.42,h.ph)).turn(q*-.35,fx,fy)
            if a=='alive':return f
        if a in('alive','laugh') and s.L.get('enter')!='splash':
            f.squash(breath,fx,fy);rel=(fy-f.y)/hh;w=ss(.10,.80,rel)
            tl=[s.lean(t-d,ev) for d in (0,.07,.14)];q=[np.interp(np.clip(w,0,1),[0,.5,1],[v[i] for v in tl]) for i in (0,1)]
            f.y=f.y+q[1]*w
            if a=='laugh':b=(1-math.cos(2*pi*1.55*t+s.ph))/2;f.y=f.y+w*.0085*hh*(2*b-1);f.turn(.75*(b-.5),fx,fy-.25*hh,w)
            f.turn(q[0],fx,fy-.28*hh,w)
        elif a=='tilt':q,up=s.lean(t,ev);f.move(0,-up);f.squash(breath,fx,fy).turn(q*.75,fx,fy)
        elif a=='swing':f.turn(3.*math.exp(-.5*t)*wave(t,.4,1.1)+.55*wave(t,.31,s.ph),s.crown[0],s.y0-.30*H)
        elif a=='sail':f.move(7*wave(t,.16,s.ph),13*wave(t,.23,1.1)).turn(1.7*wave(t,.23),fx,fy)
        elif a=='float':f.move(0,.011*H*.8*wave(t,.30,s.ph)).turn(.9*wave(t,.21,s.ph),(s.x0+s.x1)/2,(s.y0+s.y1)/2)
        elif a=='swell':f.move(26*wave(t,.17),13*wave(t,.23,1.9)-8);f.y=f.y+5*np.sin(f.x/150+t*2.1)
        elif a=='pull':b=.5-.5*math.cos(2*pi*.55*t+s.ph*.3);f.move(-.010*W*b,0).turn(-1.5*b,fx,fy,ss(0,.9,(fy-f.y)/hh))
        elif a=='melt':
            k=ease(ev[0][0],ev[0][0]+.75,t) if ev else 0;f.squash((1-.07*math.sin(pi*k))*(1-.15*ease(.4,max(T,2.6)+.6,t)),fx,fy)
        if L.get('joint'):                            # an arm, a lid, a scoop: the part past the joint swings on its own
            jx,jy,px,py=[v*(W if i%2==0 else H) for i,v in enumerate(L['joint'])];dx,dy=px-jx,py-jy;n=math.hypot(dx,dy);al=((f.x-jx)*dx+(f.y-jy)*dy)/n/n;off=np.abs((f.x-jx)*dy-(f.y-jy)*dx)/n/n
            deg=L.get('arc',8);f.turn(deg*wave(t,L.get('rate',1.05),-.6),jx,jy,ss(-.05,.40,al)*(1-ss(.55,.95,off)))
        return f
    def entrance(s,f,t,at):
        """Brings the figure in. None while it is still off stage."""
        how=s.L.get('enter','none')
        if how=='none' or at is None:return f
        q=t-at;fx,fy=s.foot
        if q<0:return None
        if how=='drop':
            D=min(fy+40,H*.9);k=min(1,q/.30);f.move(0,-D*(1-k*k))
            if q>.30:p=q-.30;f.squash(1-.10*math.exp(-9*p)*math.cos(2*pi*2.6*p),fx,fy)
        elif how=='lower':f.move(0,-min(fy+40,H*.9)*(1-ease(-.45,1.05,q)))
        elif how=='rise':f.move(0,(H-s.y0+40)*(1-settle(q,1.35,.78)))
        elif how in('left','right'):f.move((-1 if how=='left' else 1)*(s.x1+40 if how=='left' else W-s.x0+40)*(1-settle(q,1.35,.80)),0)
        elif how=='slam':k=min(1,q/.26);f.move((W-s.x0+40)*(1-k*k)-(10*math.exp(-11*(q-.26))*math.sin(2*pi*3*(q-.26)) if q>.26 else 0),0)
        elif how=='splash':                           # bursts up, hangs for a moment, falls back
            q-=.22;k=settle(q,2.,.7)*(1-ease(.35,.95,q))              # waits for what falls in
            if k<.03:return None
            f.size(.82+.18*min(1,k*1.2),k,fx,fy)
        elif how=='pop':k=max(.02,settle(q,2.3,.60));f.size(k,k,(s.x0+s.x1)/2,(s.y0+s.y1)/2)
        return f
    def fast(s,t,at):return at is not None and s.L.get('enter','none') not in('none','lower','splash') and 0<=t-at<.34

# ---------- what is in the air ----------
RNG=np.random.default_rng(5);SEED=RNG.random((90,6))
def dots(d,pts,colour,blur=1.8,k=2):
    m=np.zeros((H//k,W//k),'f4')
    for x,y,rx,ry,o in pts:cv2.ellipse(m,(round(x*16/k),round(y*16/k)),(max(8,round(rx*16/k)),max(8,round(ry*16/k))),0,0,360,float(o),-1,cv2.LINE_AA,4)
    m=cv2.resize(cv2.GaussianBlur(m,(0,0),blur/k),(W,H),interpolation=cv2.INTER_LINEAR);m3=cv2.merge([m]*3);c=np.empty((H,W,3),'u1');c[:]=[round(v*255) for v in colour[::-1]];return cv2.blendLinear(d,c,1-m,m)
def air(d,kind,t,near=False):
    n=10 if near else 34;big=1.7 if near else 1;S=SEED[:n] if not near else SEED[50:50+n]
    if kind=='snow':return dots(d,[((a*(W+80)+26*wave(t,.14,g*6)-34*t*(.5+c))%(W+80)-40,(b*(H+80)+t*(85+150*c)*big)%(H+80)-40,(2.2+5.5*c*c)*big,(2.2+5.5*c*c)*big,.35+.4*e) for a,b,c,e,g,_ in S],(.95,.97,1))
    if kind in('dust','embers'):col=(1,.86,.55) if kind=='dust' else (1,.62,.18);return dots(d,[((a*(W+80)+60*wave(t,.07,g*6)+18*t*(c-.3))%(W+80)-40,(b*(H+80)-t*(14+60*c)*(2.2 if kind=='embers' else 1))%(H+80)-40,(1.6+3.4*c*c)*big,(1.6+3.4*c*c)*big,(.22+.4*e)*(.65+.35*wave(t,.4,g*6))) for a,b,c,e,g,_ in S],col,2.2)
    if kind=='rain':
        m=d.copy()
        for a,b,c,e,g,_ in SEED[:70 if not near else 12]:
            x=(a*(W+200)-260*t*(1+c))%(W+200)-100;y=(b*(H+200)+t*(1900+900*c))%(H+200)-100;cv2.line(m,(round(x*16),round(y*16)),(round((x-9)*16),round((y+70+50*c)*16)),(235,220,205),2,cv2.LINE_AA,4)
        return cv2.addWeighted(d,.72,m,.28,0)
    if kind=='coins':
        for a,b,c,e,g,h in (SEED[:11] if not near else SEED[60:63]):
            r=(24+20*c)*big;x=a*W;y=(b*(H+200)+t*(420+260*c)*big)%(H+200)-100;k=abs(wave(t,.8+.7*e,g*6));ax=(max(2,r*k),r);p=(round(x*16),round(y*16))
            for q,col in((1.16,(24,20,30)),(1,(60,196,252)),(.66,(34,158,232))):cv2.ellipse(d,p,(round(ax[0]*q*16)+8,round(ax[1]*q*16)+8),8*(g-.5),0,360,col,-1,cv2.LINE_AA,4)
        return d
    return d
def pour(d,f,at,col,t,view):
    """A stream falling from a lip: sawdust, sand, grain, water. Its colour comes from the drawing."""
    pts=[]
    for i in range(270):
        a,b,c,e,g,_=np.roll(SEED[i%90],i//90*2);life=.62+.2*c;q=(t/life+i/270+a)%1*life;x=at[0]*W+(b-.5)*70+(e-.5)*130*q;y=at[1]*H+60*q+1500*q*q/2*1.1;z,cx,cy=view;pts.append(((x-cx)*z+W/2,(y-cy)*z+H/2,(1.8+3.2*c)*z,(2.6+5*c*e)*z,.95*min(1,(life-q)/.1,q/.05)))
    return dots(dots(d,[(x,y,a+1.5,b+1.5,o*.7) for x,y,a,b,o in pts[::2]],tuple(v*.42 for v in col),1.0),pts,col,.9)
def ring(d,x,y,rx,ry,o):
    if o<=.01:return d
    e=14;x0,x1,y0,y1=[round(v) for v in(max(0,x-rx-e),min(W,x+rx+e),max(0,y-ry-e),min(H,y+ry+e))]
    if x1-x0<4 or y1-y0<4:return d
    m=np.zeros((y1-y0,x1-x0),'f4');cv2.ellipse(m,(round((x-x0)*16),round((y-y0)*16)),(round(rx*16),round(ry*16)),0,0,360,float(o),4,cv2.LINE_AA,4);m=cv2.GaussianBlur(m,(0,0),1.1)[...,None];r=d[y0:y1,x0:x1];r[:]=np.uint8(r*(1-m)+m*np.array([250,250,232]));return d

YY,XX=np.mgrid[0:H//4,0:W//4].astype('f4')
class Scene:
    def __init__(s,dir,info):
        s.i=s.base=info;s.dir=Path(dir);s.figs=[Figure(s.dir,L,info) for L in info['layers']];by={g.name:g for g in s.figs}
        for g in s.figs:g.lead=by.get(g.L.get('with') or '')
        s.open=any(g.front for g in s.figs) and not info.get('flat');s.plate=cv2.cvtColor(cv2.imread(str(s.dir/'plate.png')),cv2.COLOR_BGR2BGRA);s.soft={}
        k=info.get('key_colour');f=info.get('focus') or s.auto();s.focus=(f[0]*W,f[1]*H);big=max((g.h/H for g in s.figs),default=.4);s.close=min(1.48,max(1.20,1.60-.42*big))
        if info.get('pour'):
            x,y=info['pour'][0]*W,info['pour'][1]*H;s.col=(.88,.66,.27);g=by.get(info.get('pour_from') or '') or (s.figs[-1] if s.figs else None)
            if info.get('pour_colour'):s.col=tuple(int(info['pour_colour'].lstrip('#')[i:i+2],16)/255 for i in(0,2,4))
            elif g:
                im=g.art(0).im;u,v=[int((p-o)*Z) for p,o in zip((x,y),g.L['at'])];q=im[max(0,v-90):v+30,max(0,u-60):u+60].reshape(-1,4);q=q[q[:,3]>240][:,:3]
                if len(q)>50:s.col=tuple(float(c) for c in np.percentile(q,62,axis=0)[::-1]/255)
    def auto(s):
        if not s.figs:return .5,.46
        g=max(s.figs,key=lambda g:g.w*g.h*(1.4 if g.L.get('blink') or g.L.get('poses') else 1));return min(.75,max(.25,(g.x0+g.x1)/2/W)),min(.72,max(.25,(g.y0+min(g.h,g.w*1.1)*.42)/H))
    def backdrop(s,b):
        b=round(b,1)
        if b not in s.soft:s.soft[b]=Art(cv2.GaussianBlur(s.plate,(0,0),b*ZP) if b>.2 else s.plate,(0,0),ZP)
        return s.soft[b]
    def frame(s,t,T,cam,ev,enter={}):
        """cam = (zoom, x, y) of the window at the subject's distance; ev = {figure: [[time, drawing]…]}; enter = {figure: time}"""
        z,cx,cy=cam;info=s.i;lim=lambda z,cx,cy:(z,min(W-W/2/z,max(W/2/z,cx)),min(H-H/2/z,max(H/2/z,cy)));cam=lim(z,cx,cy)
        far=lim(1+(z-1)*.5,W/2+(cam[1]-W/2)*.45,H/2+(cam[2]-H/2)*.40) if s.open else cam
        f=Field().view(far);blur=(1.3+1.7*max(0,z-1.1)*3 if s.open else 0)
        if info.get('water'):
            a,b=[v*H for v in info['water']];w=ss(a,a+60,f.y)*(1-ss(b-60,b+1,f.y));f.x=f.x+w*3.2*np.sin(f.y/34+t*2.1);f.y=f.y+w*2.*np.sin(f.x/90+t*1.7)
        P=s.backdrop(min(4.5,blur)).im;m=Field.__new__(Field);m.x=np.clip((f.x+.5)*ZP-.5,0,P.shape[1]-1.01);m.y=np.clip((f.y+.5)*ZP-.5,0,P.shape[0]-1.01);mx,my=m.full();d=cv2.remap(P,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[...,:3].copy()
        kind=info.get('air','none')
        if kind not in('none','coins'):d=air(d,kind,t)
        if info.get('light'):d=s.glow(d,far,t)
        for n,g in enumerate(s.figs):
            e=ev.get(g.name,[]);lev=ev.get(g.lead.name,[]) if g.lead else []
            near=1+.010*n if g.front else 1;v=(lambda q:(q[0]*near,q[1],q[2]))(cam if g.front or not s.open else far);base=Field().view(v);f=g.entrance(base,t,enter.get(g.name))
            if f is None:continue
            a,fresh=g.drawing(t,e);f=g.body(f,t,T,e,lev)
            if fresh:
                k,q=fresh
                for x,y,r in [v for v in g.L['drawings'][k].get('spots',[]) if v[2]<.16*g.w+12][:3]:f.swell(x,y,max(12,r*.95),.76+.24*settle(q+.02,3.,.6))
            sh=None if info.get('night') and not g.front else ((24,18,34,.48,TINT) if g.front else (7,9,13,.20,TINT))
            if g.lead or (g.front and n and s.figs[n-1].front):sh=(0,-10,18,.40,TINT)
            if g.act=='swell' or g.L.get('drift'):sh=None
            wet=info.get('water') and not g.front and info['water'][0]*H-4<=g.y1<=info['water'][1]*H
            if wet and enter.get(g.name) is None:
                r=Field().view(v);r.x=r.x+4*np.sin(r.y/22+t*2.6);by=g.y1;r.y=2*by-r.y-4;r=g.body(r,t,T,e,lev);line=(by-v[2])*v[0]+H/2;q=d[int(max(0,line)):].copy();d=lay(d,r,a,opacity=.36);d[:int(max(0,line))]=d[:int(max(0,line))]
                for j in range(3):
                    u=(t*.42+j/3)%1;d=ring(d,(g.foot[0]-v[1])*v[0]+W/2,line+8,(g.w*.5+300*u)*v[0],(g.w*.05+56*u)*v[0],math.sin(pi*u)*.5)
            d=lay(d,f,a,g.L['touch'] if g.front or g.L['touch'][1] else (0,0,0,0),sh)
            if info.get('pour') and g.name==(info.get('pour_from') or s.figs[-1].name):d=pour(d,f,info['pour'],s.col,t,v)
        tone=info.get('tone')
        if tone in('night','days'):                  # a passing night: nothing but light changes
            k=1. if tone=='night' else ease(.10*T,.45*T,t)*(1-ease(.62*T,.95*T,t));d=cv2.multiply(d,(1-.22*k,1-.50*k,1-.66*k,1),dtype=cv2.CV_8U)
        if kind!='none':d=air(d,kind,t+9,True) if kind!='coins' else air(air(d,kind,t),kind,t+3,True)
        return d
    def glow(s,d,v,t):
        x,y=s.i['light'][0]*W,s.i['light'][1]*H;sx,sy=(x-v[1])*v[0]+W/2,(y-v[2])*v[0]+H/2;r=(300+8*wave(t,.3))/4;g=np.exp(-((XX-sx/4)**2+(YY-sy/4)**2)/(2*r*r))*.36;g=cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)
        fac=cv2.merge([1-g*c for c in(.25,.62,1)]);return cv2.bitwise_not(cv2.multiply(cv2.bitwise_not(d),fac,dtype=cv2.CV_8U))
    def fast(s,t,enter):return any(g.fast(t,enter.get(g.name)) for g in s.figs)

# ---------- camera ----------
def camera(move,view,u,focus,close=1.4):
    """Window at time u (0..1) of one framing. It starts in motion and never stops dead before a cut."""
    fx,fy=focus;u=.8*u+.2*(u*u*(3-2*u));mid=(W/2,H/2);mix=lambda a,b,k:a+(b-a)*k
    if view=='close':z0,z1=(close-.04,close+.04) if move!='pull' else (close+.04,close-.04);return mix(z0,z1,u),fx,fy+.06*H
    if view=='mid':z0,z1=(1.26,1.19);return mix(z0,z1,u),mix(fx,mid[0],.35),mix(fy+.05*H,mid[1],.35)
    if move=='push':return mix(1.045,1.15,u),mix(mid[0],fx,.6*u),mix(mid[1],fy,.6*u)
    if move=='pull':return mix(1.18,1.05,u),mix(fx,mid[0],.4+.6*u),mix(fy,mid[1],.4+.6*u)
    if move in('pan-left','pan-right'):k=u if move=='pan-right' else 1-u;return 1.13,mix(W*.445,W*.555,k),mix(mid[1],fy,.3)
    if move in('rise','sink'):k=u if move=='sink' else 1-u;return 1.15,mix(mid[0],fx,.3),mix(H*.435,H*.565,k)
    return mix(1.06,1.085,u),mid[0],mid[1]
