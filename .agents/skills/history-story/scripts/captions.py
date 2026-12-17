"""Retain the verified text. Match its letters to ASR timestamps, not the reverse."""
import difflib, unicodedata, os, re, json, hashlib
from pathlib import Path
import numpy as np
from sound import SR,read,trim
import subprocess as sp


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if c.isalnum())


def transcribe(x,lang,cache):
    from faster_whisper import WhisperModel
    model=os.getenv('HISTORY_ASR','small');stamp=hashlib.sha256(x.tobytes()+model.encode()+lang.encode()).hexdigest()
    if cache.exists():
        info=json.loads(cache.read_text())
        if info.get('hash')==stamp:return info['words']
    # Decode with FFmpeg directly so PyAV's keyword API does not matter.
    args={'device':'cpu','compute_type':'int8','cpu_threads':min(4,os.cpu_count() or 2)}
    if os.getenv('HISTORY_MODEL_CACHE'):args['download_root']=os.environ['HISTORY_MODEL_CACHE']
    model=WhisperModel(model,**args)
    from scipy.signal import resample_poly
    segs,_=model.transcribe(resample_poly(x,1,3).astype('f'),language=lang,beam_size=4,word_timestamps=True,condition_on_previous_text=False)
    words=[[w.start,w.end,w.word] for s in segs for w in s.words]
    cache.write_text(json.dumps({'hash':stamp,'words':words},ensure_ascii=False,indent=1));return words


def align(lines,words,seconds,lang):
    pages=[];indices=[]
    for s in lines:
        indices.append(len(pages));pages.extend(p.strip() for p in s.split('|') if norm(p))
    target='';starts=[]
    for p in pages:starts.append(len(target));target+=norm(p)
    actual='';times=[]
    for a,b,word in words:
        w=norm(word);actual+=w;times.extend(np.linspace(max(a,b-.74),b,len(w),endpoint=False))
    blocks=difflib.SequenceMatcher(None,target,actual,autojunk=False).get_matching_blocks()
    anchors={i+q:times[j+q] for i,j,n in blocks for q in range(n)}
    coverage=len(anchors)/max(1,len(target));missing=max(np.diff([-1]+list(anchors)+[len(target)]))-1
    if not anchors or coverage<(.63 if lang=='zh' else .77) or missing>max(len(target)*.12,32):
        raise ValueError(f'{lang}: transcript differs from script ({coverage:.0%} aligned). Check the recording and ASR cache; do not publish unverified captions.')
    anchors.setdefault(0,.08);anchors[len(target)]=seconds-.1
    x=sorted(anchors);timing=np.interp(starts,x,[anchors[k] for k in x]);timing[0]=min(timing[0],.16)
    for i in range(1,len(timing)):timing[i]=max(timing[i],timing[i-1]+.25)
    for i in reversed(range(len(timing))):timing[i]=min(timing[i],seconds-.25*(len(timing)-i))
    if timing[0]<0:raise ValueError('Too many captions for the recording')
    cues=[[round(float(a),3),p] for a,p in zip(timing,pages)]
    return cues,[0.]+[cues[i][0] for i in indices[1:]]+[round(seconds*24)/24],round(coverage,4)


def prepare_voice(source,job,lang):
    x=read(source);n=len(x)//480;silence=np.mean(x[:n*480].reshape(n,480)**2,axis=1)<.004**2
    spans=np.where(np.diff(np.r_[False,silence,False].astype('i')))[0].reshape(-1,2)/100
    gaps=[];cap=.33 if len(x)>86*SR else .51
    for a,b in spans:
        if a==0 and b>.18:gaps.append((0,b-.12))
        elif b-a>cap+.07 and b<len(x)/SR-.01:gaps.append((float(a+cap*.55),float(b-cap*.45)))
    x=trim(x,gaps);length=len(x)/SR
    rate=np.clip(length/78,.90,1.14) if length<60.5 or length>87 else 1.
    if rate!=1:
        x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'atempo={rate:.5f}','-f','f32le','-'],input=x.astype('<f4').tobytes()),'<f4').copy()
    if not 59.3<=len(x)/SR<=89.16:raise ValueError(f'{lang} take is {length:.1f}s; revise its word count or replace the voice file. No automatic paid retries.')
    import wave
    with wave.open(str(job/f'{lang}-cut.wav'),'wb') as f:
        f.setparams((1,2,SR,0,'NONE','none'));f.writeframes(np.round(np.clip(x,-1,1)*32767).astype('<i2').tobytes())
    return x
