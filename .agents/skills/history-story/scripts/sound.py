"""Short-form mix: 48 kHz speech edit, procedural foley and a ducked score."""
import subprocess as sp
import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
from pathlib import Path
SR=48000

def read(path,stereo=False):
    ch=2 if stereo else 1
    buf=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ar',str(SR),'-ac',str(ch),'-f','f32le','-'])
    a=np.frombuffer(buf,'<f4').copy()
    return a.reshape(-1,2) if stereo else a

def trim(x,spans):
    parts=[]; p=0
    for a,b in spans:
        i,j=round(a*SR),round(b*SR)
        if not p<=i<j<len(x): raise ValueError('Invalid pause removal')
        part=x[p:i].copy();n=min(144,len(part)//2)
        if n:
            part[-n:]*=np.linspace(1,0,n);x[j:j+n]*=np.linspace(0,1,n)
        parts.append(part);p=j
    return np.concatenate(parts+[x[p:]])

def effect(name,rng):
    t=np.arange(int(SR*1.7))/SR;pi=2*np.pi
    def pluck(f,d=.13,b=0):return np.sin(pi*(f*t+b*(1-np.exp(-22*t))))*np.exp(-t/d)*np.clip(t*1300,0,1)
    def noise(lo,hi):
        return signal.sosfilt(signal.butter(3,[lo,hi],btype='bandpass',fs=SR,output='sos'),rng.normal(size=len(t)))
    def offset(x,d):return np.pad(x,(round(d*SR),0))[:len(t)]
    def roll(f,d):return sum(pluck(f*i,d/i**.28)/np.sqrt(i) for i in (1,2.01,3.14,5.33))
    if name in ('bell','clink','cash','twinkle'):
        notes={'bell':[(0,1420)],'clink':[(0,1275),(.064,2212),(.135,1623)],'cash':[(0,1670),(.046,2270),(.14,1930),(.256,2658)],'twinkle':[(0,1319),(.07,1661),(.14,1976),(.24,2637)]}[name]
        x=sum(offset(roll(f,.3 if name in ['bell','twinkle'] else .11),a) for a,f in notes)
        x+=noise(3100,8800)*np.exp(-t/.021)
    elif name in ('pop','boing','drop','tick'):
        f,d,b={'pop':(165,.063,31),'drop':(1290,.052,-49),'tick':(1930,.017,0),'boing':(146,.167,17)}[name]
        x=pluck(f,d,b)+.21*pluck(f*1.99,d*.52,2*b)
        if name=='drop':x+=offset(pluck(1780,.029,-70),.107)*.27
        if name=='boing':x*=.7+.3*np.cos(68*t)
    elif name in ('swoosh','swipe','paper','dust'):
        lo,hi,s={'swoosh':(185,2200,.13),'swipe':(130,1550,.19),'paper':(870,9200,.12),'dust':(2700,12400,.48)}[name]
        x=noise(lo,hi)*np.exp(-((t-s)/(.6*s))**2)
        if name=='paper':x*=.65+.22*np.cos(188*t)+.24*np.sin(550*t)
    elif name in ('wave','slosh'):
        s=.78 if name=='wave' else .24
        x=(noise(145,800)+noise(900,5300)*.16)*np.sin(np.pi*np.minimum(t/(s*2),1))**1.9
        for _ in range(27): x+=offset(pluck(rng.uniform(620,1680),.017,-16)*.041,rng.uniform(.04,s*1.5))
    elif name in ('clang','hinge','thump','lock','crack'):
        x=pluck(68,.105,9)+.48*pluck(104,.07,4)+noise(160,7400)*np.exp(-t/.058)*1.22
        if name in ('clang','lock'):x+=sum(.25*pluck(f,.21) for f in (306,718,984,2110))+offset(x,.086)*.3
        if name=='hinge':x+=.64*pluck(317,.168,-8)+.35*pluck(384,.16,-10)
        if name=='crack':x+=noise(1120,8200)*np.exp(-t/.09)*2.4
    else: raise ValueError('Unknown effect: '+name)
    return (x/np.max(np.abs(x))*.246).astype('f')

def env(x):
    n=len(x)//480
    return np.sqrt((x[:n*480].reshape(n,-1)**2).mean(axis=1)+1e-10)

def pad(x,n):
    return np.pad(x[:n],[(0,max(0,n-len(x)))]+[(0,0)]*(x.ndim-1))

def mix(files,edit,out):
    rng=np.random.default_rng(903);N=round(edit['duration']*SR)
    speech=trim(read(files[edit['voice']]),edit.get('gaps',[]))
    if abs(N-len(speech))>SR*2 or len(speech)>N+.025*SR:raise ValueError('Voice/edit length mismatch; realign before rendering')
    speech=pad(speech,N);speech=signal.sosfilt(signal.butter(2,73,'highpass',fs=SR,output='sos'),speech).astype('f')
    q=env(speech);speech*=.174/max(.018,np.percentile(q,87));speech=np.tanh(speech*.94);stereo=np.repeat(speech[:,None],2,axis=1)
    if edit.get('music'):
        music=read(files[edit['music']],True)
        if len(music)<N:
            fade=min(SR,len(music)//4);w=np.linspace(0,1,fade)[:,None]
            if len(music)<SR:raise ValueError('Score too short')
            while len(music)<N:music=np.vstack([music[:-fade],music[-fade:]*(1-w)+music[:fade]*w,music[fade:]])
        music=music[:N];m=env(music);v=gaussian_filter1d(maximum_filter1d(q,17),5)
        gain=np.clip(.025/np.maximum(.01,gaussian_filter1d(m,53)),.072,.48)
        gain*=1.24-.39*np.clip(v/.16,0,1)
        g=np.arange(len(gain))*.01
        for a,b in edit.get('rests',[]):
            gain*=1-.78*np.minimum(np.clip((g-a+.09)/.18,0,1),np.clip((b+.16-g)/.23,0,1))
        gain*=np.clip((edit['duration']-g)/.89,0,1)**1.33
        music*=np.interp(np.arange(N)/SR,g,gain).astype('f')[:,None];stereo+=music
    for t,what,volume in edit.get('fx',[]):
        i=round(t*SR);wave=effect(what,rng)[:N-i];pan=rng.uniform(-.26,.26)
        stereo[i:i+len(wave)]+=wave[:,None]*np.array([1+pan,1-pan])*volume
    stereo[-5760:]*=np.linspace(1,0,5760)[:,None]
    # Compensate limiter lookahead; true peak cap is checked on the AAC output.
    sp.run(['ffmpeg','-y','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-', '-af','volume=1.19,alimiter=limit=0.83:attack=5:release=90:level=0:latency=1','-c:a','pcm_s24le',str(out)],input=stereo.astype('<f4').tobytes(),check=True)
