"""Conform a production to its two actual narrations: which scene, which framing, which expression, when."""
from pathlib import Path
import concurrent.futures as cf, json, os, shutil
import numpy as np
from plan import load,save,verify,scenes,ROOT
from captions import prepare_voice,align,transcribe
from sound import SR
from layers import prepare
from render import F


def frames(t0,t1,cues,busy,hold):
    """Cut a long scene into framings on caption starts, and never on top of a change of face."""
    D=t1-t0;n=1 if hold or D<3.3 else 2 if D<6.4 else 3 if D<9.6 else 4;cuts=[t0]
    for j in range(1,n):
        want=t0+D*j/n;ok=[c for c in cues if abs(c-want)<D/n*.45 and c-cuts[-1]>1.1 and t1-c>1.1 and all(not -.45<c-b<.75 for b in busy)]
        free=[want+d for d in (0,.3,-.3,.6,-.6,.9,-.9) if want+d-cuts[-1]>1.1 and t1-want-d>1.1 and all(not -.45<want+d-b<.75 for b in busy)]
        if ok:cuts.append(min(ok,key=lambda c:abs(c-want)))
        elif free:cuts.append(free[0])
    return cuts


def conform(job,allow_missing=True):
    job=Path(job);story=load(job/'story.json');verify(story);warnings=[];art={};files={}
    tweaks=load(job/'stage.json') if (job/'stage.json').is_file() else {}          # optional corrections per scene, kept apart from the checked story
    todo=[dict(s,**{k:v for k,v in tweaks.get(s['id'],{}).items() if k!='layers'}) for s in scenes(story) if not s.get('reuse')]
    for s in todo:
        s['layers']=[dict(l,**tweaks.get(s['id'],{}).get('layers',{}).get(l['name'],{})) for l in s.get('layers',[])]
        if not (job/(s['id']+'.png')).is_file():raise FileNotFoundError('Missing key frame '+s['id']+'.png')
    with cf.ProcessPoolExecutor(max_workers=max(1,min(6,(os.cpu_count() or 2)-1))) as pool:
        for s,info in zip(todo,pool.map(prepare,[job]*len(todo),todo,[story.get('matte','green')]*len(todo))):
            art[s['id']]=info;warnings+=info['notes'];print('Cut out',s['id'],[(l['name'],l['fit']) for l in info['layers']],flush=True)
    if warnings and not allow_missing:raise ValueError('; '.join(warnings))
    files['cover']=todo[0]['id']+'.png';shutil.copyfile(ROOT/'assets/score.mp3',job/'score.mp3');files['score']='score.mp3'
    plan={'subject':story['subject'],'title':story['subject'],'files':files,'edits':{}};coverage={}
    for n,lang in enumerate(('en','zh')):
        x=prepare_voice(job/f'voice-{lang}.mp3',job,lang);files[lang]=lang+'-cut.wav'
        words=transcribe(x,lang,job/f'asr-{lang}.json')
        cues,times,coverage[lang]=align([b[lang] for b in story['beats']],words,round((len(x)/SR+.70)*F)/F,lang);times[-1]=round((len(x)/SR+.70)*F)/F
        if coverage[lang]<.90:warnings.append(f'{lang}: check low confidence ASR spans against narration.')
        heads=[];i=0
        for b in story['beats']:heads.append(i);i+=sum(1 for p in b[lang].split('|') if any(c.isalnum() for c in p))
        when=lambda b,c:(-9. if c[n]<0 else cues[min(len(cues)-1,heads[b]+c[n])][0])
        seq=[(when(b,s['cue']),b,s) for b,beat in enumerate(story['beats']) for s in beat['scenes']];seq[0]=(0.,)+seq[0][1:];shots=[];fx=[];rests=[];slates=[]
        for k,(t0,b,s) in enumerate(seq):
            t1=seq[k+1][0] if k+1<len(seq) else times[-1];base=art[s.get('reuse') or s['id']];poses={};enter={};s=dict(s,**{q:v for q,v in tweaks.get(s['id'],{}).items() if q!='layers'})
            if t1-t0<.45:raise ValueError(f"{lang} {s['id']} would last {t1-t0:.2f} s; start it on an earlier caption")
            if t1-t0>14:warnings.append(f"{lang} {s['id']} stays for {t1-t0:.1f} s; give that beat another scene.")
            names={l['name']:len(l['drawings']) for l in base['layers']}
            if s.get('reuse'):
                for q in s.get('show',[]):
                    if q['name'] not in names:continue
                    if q.get('enter'):enter[q['name']]=max(t0+.04,when(b,q['cue'])-.10)
                    if q['pose']:poses.setdefault(q['name'],[]).append([when(b,q['cue']),q['pose']])
            else:
                for l in base['layers']:
                    for m,q in enumerate(l.get('poses',[]),1):poses.setdefault(l['name'],[]).append([when(b,q['cue']),m])
                    if l.get('enter','none')!='none':enter[l['name']]=max(t0+.04,when(b,l['enter_cue'])-.10)
            for v in poses.values():v.sort()
            busy=[t for v in poses.values() for t,_ in v if t>0]+[t for t in enter.values() if t>t0+.2]
            look=dict(scene=s['id'],art=s.get('reuse') or s['id'],camera=s.get('camera','push'),poses=poses,enter=enter,to=t1,look={q:s[q] for q in ('air','tone','light','water') if s.get('reuse') and s.get(q)});look['from']=t0
            cuts=frames(t0,t1,[c for c,_ in cues],busy,s.get('hold',False));order=[s.get('view','wide')]+[v for v in ('close','mid','close','wide') if v!=s.get('view','wide')]
            for m,t in enumerate(cuts):
                first=not shots;cut=dict(look,t=round(t,3),view=order[min(m,len(order)-1)],how='cut')
                if not m and not first:cut['how']=s.get('transition','cut')
                shots.append(cut)
            if (s.get('slate') or {}).get(lang):slates.append([round(t0+.15,3),round(min(t1-.05,t0+2.6),3)]+s['slate'][lang])
            for name,t in enter.items():
                how=next(l['enter'] for l in base['layers'] if l['name']==name)
                if how in ('drop','slam','pop'):fx.append([round(t+(.28 if how!='pop' else .05),3),{'drop':'thump','slam':'lock','pop':'pop'}[how],.5])
        for i,beat in enumerate(story['beats']):
            if beat['sound']!='none':fx.append([round(times[i]+.09,3),beat['sound'],.57])
            if i in (3,6,11):rests.append([times[i],min(times[i]+1.21,times[i+1])])
        fx.sort();plan['edits'][lang]={'voice':lang,'music':'score','duration':times[-1],'cues':cues,'poster':story['poster_'+lang],'shots':shots,'fx':fx,'rests':rests,'locations':slates}
    save(job/'cut.json',plan);save(job/'review.json',dict(warnings=warnings,matched_letters=coverage,layers={k:{l['name']:dict(match=l['fit'],expressions=sum(1 for d in l['drawings'][1:] if d)) for l in v['layers']} for k,v in art.items()},plates={k:v['plate'] for k,v in art.items()}))
    for w in warnings:print('REVIEW:',w)
    return job/'cut.json'
