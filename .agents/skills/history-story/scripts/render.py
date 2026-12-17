"""A vertical short editor. Cuts, acting, type and sound all follow the narration clock."""
from pathlib import Path
import bisect, concurrent.futures as cf, functools, json, math, os, shutil, subprocess as sp, tempfile
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from sound import mix
from stage import Scene,camera
cv2.setNumThreads(1)
F=30
A=Path(__file__).resolve().parents[1]/'assets'
INK='#100e18'; GOLD='#ffce18'; PAPER='#ffefc5'; DUSK='#102338'

def chinese(s):return any('\u3400'<=c<='\u9fff' for c in s)
@functools.lru_cache(maxsize=120)
def font(name,size):
    if name=='zh':
        for file,k in [(os.getenv('CJK_FONT',''),0),(A/'NotoSansSC-Bold.otf',0),('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',2),('/System/Library/Fonts/PingFang.ttc',0),('C:/Windows/Fonts/msyhbd.ttc',0)]:
            if file and Path(file).is_file():return ImageFont.truetype(str(file),size,index=k)
        raise RuntimeError('Set CJK_FONT to a bold Simplified Chinese font file.')
    return ImageFont.truetype(str(A/(name+'.ttf')),size)

def txt(s,size=85,maxw=810,style='Poppins-ExtraBold',color=GOLD,stroke=7,shadow=4,edge=INK):
    kind='zh' if chinese(s) else style
    f=font(kind,size);b=f.getbbox(s,stroke_width=stroke);w=b[2]-b[0]
    if w>maxw:
        size=max(14,int(size*(maxw-2*stroke)/(w-2*stroke)));f=font(kind,size);b=f.getbbox(s,stroke_width=stroke);w=b[2]-b[0]
    img=Image.new('RGBA',(w+12,b[3]-b[1]+shadow+12));d=ImageDraw.Draw(img);p=6-b[0];q=6-b[1]
    if shadow:d.text((p,q+shadow),s,font=f,fill=edge,stroke_width=stroke+1,stroke_fill=edge)
    d.text((p,q),s,font=f,fill=color,stroke_width=stroke,stroke_fill=edge)
    return img

def sprite(im):return cv2.cvtColor(np.array(im),cv2.COLOR_RGBA2BGRA)
def paste(bg,fg,x,y,k=1,alpha=1):
    h,w=fg.shape[:2];r,c=bg.shape[:2]
    if k<.02 or alpha<.001:return
    if abs(k-1)>.002:fg=cv2.resize(fg,(max(1,round(w*k)),max(1,round(h*k))),interpolation=cv2.INTER_AREA if k<.72 else cv2.INTER_LINEAR)
    h,w=fg.shape[:2];left=round(x-w/2);top=round(y-h/2);l=max(0,left);t=max(0,top);rr=min(c,left+w);b=min(r,top+h)
    if l>=rr or t>=b:return
    crop=fg[t-top:b-top,l-left:rr-left];a=crop[:,:,3:4].astype('f')*(min(1,alpha)/255);region=bg[t:b,l:rr];region[:]=region+(crop[:,:,:3].astype('f')-region)*a

def stamp(t):
    t=round(t*1000);return f'{t//3600000:02d}:{t//60000%60:02d}:{t//1000%60:02d},{t%1000:03d}'

def tile(edit):return subs(edit)
def subs(edit,out=None):
    cues=edit['cues'];srt=[];end=edit['duration'];tiled=[]
    for i,(at,phrase) in enumerate(cues):
        tp=cues[i+1][0] if i+1<len(cues) else end-.08
        text=phrase.strip(); assert 0<=at<tp<=end and text and len(text)<44,(at,tp,text)
        srt.append(f'{i+1}\n{stamp(at)} --> {stamp(tp)}\n{text}\n\n');im=txt(text,85 if not chinese(text) else 89)
        tiled.append((round(at*F),round(tp*F),sprite(im)))
    if out:out.write_text(''.join(srt),encoding='utf8')
    return tiled

def poster(pic,words,file,alt=False):
    img=ImageOps.fit(Image.open(pic).convert('RGB'),(1080,1920),method=Image.Resampling.LANCZOS)
    data=np.asarray(img,dtype=np.float32);v=np.clip((np.arange(1920)-1230)/680,0,1).reshape(-1,1,1)**1.55
    img=Image.fromarray((data*(1-v*.85)+np.array([11,28,47])*v*.85).astype('uint8')).convert('RGBA')
    layer=Image.new('RGBA',(1050,510));y=12
    for i,w in enumerate(words[:2]):
        sz=[144,209][i] if not chinese(w) else [144,164][i]
        part=txt(w,sz,950,'LilitaOne-Regular',PAPER if i==0 else '#ffcf24',13,9,DUSK)
        layer.alpha_composite(part,((layer.width-part.width)//2,y));y+=part.height-10
    layer=layer.crop(layer.getbbox());layer=layer.rotate(2.75,Image.Resampling.BICUBIC,expand=True)
    img.alpha_composite(layer,((1080-layer.width)//2,1595-layer.height//2));img.convert('RGB').save(file,quality=96,subsampling=0,optimize=True)

def lerp(p):return .5-.5*math.cos(math.pi*max(0,min(1,p)))

@functools.lru_cache(maxsize=3)
def scene(folder):
    d=Path(folder);return Scene(d,json.loads((d/'scene.json').read_text(encoding='utf8')))

def picture(root,shot,end,t):
    """One finished frame of the stage, without type. Fast entrances get real motion blur."""
    sc=scene(str(root/shot['art']));t0,t1=shot['from'],shot['to'];T=t1-t0;u=(t-shot['t'])/max(end-shot['t'],.1);q=t-t0
    ev={k:[[a-t0,i] for a,i in v] for k,v in shot.get('poses',{}).items()};enter={k:v-t0 for k,v in shot.get('enter',{}).items()}
    sc.i=dict(sc.base,**shot.get('look',{}));draw=lambda d:sc.frame(q+d,T,camera(shot.get('camera','push'),shot.get('view','wide'),min(1,max(0,u+d/max(end-shot['t'],.1))),sc.focus,sc.close),ev,enter)
    if not sc.fast(q,enter):return draw(0)
    return np.uint8(sum(draw(j/9*.5/F).astype('u2') for j in range(9))/9+.5)

YY,XX=np.mgrid[0:1920,0:1080].astype('f4')
VIG=cv2.merge([1-.26*(((XX-540)/1080)**2+((YY-960)/1920)**2)]*3)
def paint(root,edit,tiles,w,first=0,last=None):
    h=w*16//9;scale=w/1080;N=round(edit['duration']*F);last=N if last is None else last;shots=edit['shots']
    starts=[round(sh['t']*F) for sh in shots]+[N];pages=[a for a,b,fig in tiles]
    if starts!=sorted(set(starts)) or starts[0]!=0:raise ValueError('Shots need increasing times from zero')
    slate=[]
    for t0,t1,yr,city in edit.get('locations',[]):
        slate.append([t0,t1,sprite(txt(yr,111,751,'DMSerifDisplay-Regular',PAPER,4,4,DUSK)),sprite(txt(city,130,870,'DMSerifDisplay-Regular',PAPER,4,4,DUSK))])
    beats={}
    for i,shot in enumerate(shots):
        if shot.get('how') in ('wipe','iris'):
            for k in range(-5,6):beats[starts[i]+k]=(k,shot['how'])
    for fr in range(first,last):
        i=bisect.bisect_right(starts,fr)-1;t=fr/F;shot=shots[i];frame=picture(root,shot,starts[i+1]/F,t);frame=cv2.multiply(frame,VIG,dtype=cv2.CV_8U)
        if w!=1080:frame=cv2.resize(frame,(w,h),interpolation=cv2.INTER_AREA)
        if fr in beats:
            delta,how2=beats[fr];pr=lerp((delta+5)/10)
            if how2=='iris':
                radius=round(math.hypot(w,h)*.54*lerp(abs(delta)/5));mask=np.zeros((h,w),np.uint8)
                cv2.circle(mask,(w//2,h//2),max(2,radius),255,-1);frame[mask==0]=(47,28,12)
                cv2.circle(frame,(w//2,h//2),radius,(127,220,247),max(2,round(10*scale)),cv2.LINE_AA)
            else:
                x=round(w*(3.45*pr-1.72));sw=round(w*1.41)
                for d,c in [(0,(59,35,13)),(-37,(180,233,238)),(-78,(209,220,124)),(-120,(87,74,25))]:
                    mid=x+round(d*scale);diff=round(w*.31)
                    cv2.fillConvexPoly(frame,np.array([(mid+diff,0),(mid+sw+diff,0),(mid+sw-diff,h),(mid-diff,h)],np.int32),c,cv2.LINE_AA)
        for ta,tb,year,city in slate:
            if ta<=t<tb:
                for j,im in enumerate([year,city]):
                    q=lerp((t-ta-j*.09)/.21);r=lerp((tb-t)/.125);paste(frame,im,w*.5,h*(.125+j*.061)+scale*24*(1-q),scale*(.86+.14*q)*(.95+.05*r),q*r)
        idx=bisect.bisect_right(pages,fr)-1
        if idx>=0:
            start,stop,im=tiles[idx];age=fr-start
            if fr<stop:paste(frame,im,w*.5,h*.805,scale*([.94,.985][age] if age<2 else 1),.6 if age==0 else 1)
        yield frame

def part(root,edit,w,a,b,file,preview):
    """One worker's share of the film, encoded on its own."""
    tiles=tile(edit);h=w*16//9
    args=['ffmpeg','-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-framerate',str(F),'-i','-','-c:v','libx264','-preset','ultrafast' if preview else 'medium','-threads','2','-crf','20' if preview else '20','-maxrate','2600k' if preview else '4500k','-bufsize','9000k','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','60','-video_track_timescale','15360',str(file)]
    enc=sp.Popen(args,stdin=sp.PIPE)
    try:
        for frame in paint(root,edit,tiles,w,a,b):enc.stdin.write(memoryview(np.ascontiguousarray(frame)))
    finally:enc.stdin.close();code=enc.wait()
    if code:raise RuntimeError('ffmpeg encode failed')
    return b-a

def sheet(plan,out,lang='en',w=270):
    """Two frames of every shot on one page: the fastest way to see what needs fixing."""
    plan=Path(plan).resolve();e=json.loads(plan.read_text(encoding='utf8'))['edits'][lang];root=plan.parent/'stage';tiles=tile(e);ims=[]
    for i,sh in enumerate(e['shots']):
        end=e['shots'][i+1]['t'] if i+1<len(e['shots']) else e['duration']
        for k in (.16,.86):
            fr=round((sh['t']+(end-sh['t'])*k)*F);im=next(paint(root,dict(e,shots=[dict(x) for x in e['shots']]),tiles,w,fr,fr+1)).copy();cv2.putText(im,f"{i+1} {sh['scene']} {sh.get('view','')} {fr/F:.1f}s",(6,16),0,.45,(0,0,0),3,cv2.LINE_AA);cv2.putText(im,f"{i+1} {sh['scene']} {sh.get('view','')} {fr/F:.1f}s",(6,16),0,.45,(255,255,255),1,cv2.LINE_AA);ims.append(im)
    n=10
    while len(ims)%n:ims.append(np.zeros_like(ims[0]))
    out=Path(out);out.mkdir(exist_ok=True,parents=True);f=out/f'sheet-{lang}.jpg';cv2.imwrite(str(f),np.vstack([np.hstack(ims[i:i+n]) for i in range(0,len(ims),n)]),[cv2.IMWRITE_JPEG_QUALITY,88]);return f

def probe(file):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))

def check(movie,n,w):
    info=probe(movie);v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio');duration=float(v['duration']);drift=abs(duration-float(a['duration']))
    if not (v['width']==w and v['height']*9==16*w and v['codec_name']=='h264' and a['codec_name']=='aac' and int(v['nb_frames'])==n and 60<=duration<=90 and drift<=.084):raise ValueError('Duration, codec or stream length mismatch')
    return dict(width=w,height=v['height'],frames=n,seconds=duration,fps=F,drift=round(drift,4),bytes=movie.stat().st_size)

def render(plan,out,only='both',preview=False,workers=None):
    plan=Path(plan).resolve();out=Path(out);out.mkdir(exist_ok=True,parents=True);j=json.loads(plan.read_text(encoding='utf8'));root=plan.parent/'stage';files={k:(plan.parent/v).resolve() for k,v in j['files'].items()}
    if not all(p.is_relative_to(plan.parent) and p.is_file() for p in files.values()):raise ValueError('Missing media or asset outside the job')
    report={};w=432 if preview else 1080;workers=workers or max(1,min(8,(os.cpu_count() or 2)-1))
    for lang,e in j['edits'].items():
        if lang not in ('en','zh') or only not in ('both',lang):continue
        base=out/('film-'+lang);N=round(e['duration']*F);tiles=subs(e,base.with_suffix('.srt'))
        if 'cover' in files:poster(files['cover'],e['poster'],out/f'cover-{lang}.jpg')
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);wave=tmp/'mix.wav';mix(files,e,wave);starts=[round(s['t']*F) for s in e['shots']]+[N];goal=max(30,N/workers/1.6);cuts=[0]      # split at cuts, so no worker loads another's pictures
            for x in starts[1:-1]:
                if x-cuts[-1]>=goal and N-x>goal*.5:cuts.append(x)
            cuts.append(N);jobs=[(a,b,tmp/f'p{i:03d}.mp4') for i,(a,b) in enumerate(zip(cuts,cuts[1:]))];done=0
            with cf.ProcessPoolExecutor(max_workers=workers) as pool:
                for f in cf.as_completed([pool.submit(part,root,e,w,a,b,f,preview) for a,b,f in jobs]):done+=f.result();print(lang,done,'/',N,flush=True)
            (tmp/'list.txt').write_text(''.join(f"file '{f.as_posix()}'\n" for _,_,f in jobs));video=tmp/'cut.mp4'
            sp.run(['ffmpeg','-hide_banner','-v','error','-y','-f','concat','-safe','0','-i',str(tmp/'list.txt'),'-i',str(wave),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(video)],check=True)
            report[lang]=dict(check(video,N,w),cues=len(tiles),shots=len(e['shots']));shutil.move(str(video),str(base.with_suffix('.mp4')))
    if not report:raise ValueError('Requested language missing')
    (out/'qc.json').write_text(json.dumps(report,indent=2));return report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('plan');p.add_argument('out');p.add_argument('--lang',default='both');p.add_argument('--preview',action='store_true');x=p.parse_args();print(render(x.plan,x.out,x.lang,x.preview))
