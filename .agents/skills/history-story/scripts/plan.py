"""Turn a checked, bilingual story into a bounded list of Flowith calls: key frames, their layers, two voices."""
import json, os, subprocess as sp, tempfile, re
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
ACTS=('alive','laugh','tilt','swing','sail','float','swell','pull','melt','burst','still');ENTERS=('none','drop','lower','rise','left','right','slam','pop','splash')
AIRS=('none','snow','rain','dust','embers','coins');CAMERAS=('push','pull','pan-left','pan-right','rise','sink','hold')

def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,data):
    p=Path(p);tmp=p.with_suffix(p.suffix+'.part');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');tmp.replace(p)

def research(subject):
    # A local, already configured research client. No external write access required.
    prompt=(ROOT/'references/director.md').read_text(encoding='utf8')+'\nSubject data (JSON string): '+json.dumps(subject,ensure_ascii=False)
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'answer.json'
        sp.run(['codex','--search','exec','--skip-git-repo-check','--ephemeral','-s','read-only','--output-schema',str(ROOT/'references/story.schema.json'),'-o',str(out),'-'],input=prompt,text=True,cwd=td,check=True,timeout=780,stdout=sp.DEVNULL)
        return load(out)

def verify(j):
    if j.get('verified') is not True:raise ValueError('Evidence check failed: '+str(j.get('correction','unknown subject')))
    if not all(str(j.get(x,'')).strip() for x in ['subject','correction','staging','look']):raise ValueError('Missing editorial notes')
    sources=j['sources'];ids={s['id'] for s in sources};urls={s['url'] for s in sources}
    if len(ids)!=len(sources) or len(urls)<3 or len({urlsplit(u).hostname for u in urls})<2:raise ValueError('Need three distinct sources and two hosts')
    for s in sources:
        url=urlsplit(s['url'])
        if url.scheme!='https' or not url.hostname or not all(s[x].strip() for x in ('title','pinpoint','support')):raise ValueError('Incomplete source '+s['id'])
    if len(j['beats'])!=12:raise ValueError('Need 12 aligned beats')
    sounds=load(ROOT/'references/story.schema.json')['properties']['beats']['items']['properties']['sound']['enum']
    for i,b in enumerate(j['beats'],1):
        if not b['refs'] or not set(b['refs'])<=ids:raise ValueError('Uncited beat '+str(i))
        if not b.get('scenes') or b['sound'] not in sounds:raise ValueError('Incomplete beat '+str(i))
        for lang,limit in [('en',29),('zh',14)]:
            if any(not s.strip() or len(s.strip())>limit for s in b[lang].split('|')):raise ValueError(f'Split long {lang} cue in beat {i} with |')
    totals=[len(' '.join(b['en'].replace('|',' ') for b in j['beats']).split()),sum(len(b['zh'].replace('|','')) for b in j['beats'])]
    if not(154<=totals[0]<=226 and 280<=totals[1]<=450):raise ValueError(f'Voice length out of range: {totals}')
    for i,b in enumerate(j['beats'],1):      # about 14 s of speech; catch it before anything is paid for
        if len(b['en'].replace('|',' ').split())>30 or len(b['zh'].replace('|',''))>56:raise ValueError(f'Beat {i} is too long to sit on one picture. Move a sentence to the next beat.')
    stage_check(j)
    for lang in ['en','zh']:
        if len(j['poster_'+lang])!=2 or not all(w.strip() for w in j['poster_'+lang]):raise ValueError('Need a two-line cover')
    return totals

def scenes(j):return [s for b in j['beats'] for s in b['scenes']]

def stage_check(j):
    """Every mistake that would waste a drawing is caught here, before anything is paid for."""
    seen={};drawn=0;names=set()
    for n,b in enumerate(j['beats'],1):
        pages=[len(b['en'].split('|')),len(b['zh'].split('|'))]
        def at(c,what):
            if len(c)!=2 or not all(-1<=v<p for v,p in zip(c,pages)):raise ValueError(f'Beat {n}: {what} cue {c} is outside the captions {pages} (counted from 0; -1 = from the start)')
        for k,s in enumerate(b['scenes']):
            sid=s['id'];at(s['cue'],sid)
            if sid in seen:raise ValueError('Scene id used twice: '+sid)
            if not re.fullmatch(r'S\d\d',sid):raise ValueError('Scene ids are S01, S02 …: '+sid)
            if k and not all(v>w for v,w in zip(s['cue'],b['scenes'][k-1]['cue'])):raise ValueError(f'Beat {n}: scenes must start on later captions in both languages')
            for q in ('slate',):
                for l in ('en','zh'):
                    if (s.get(q) or {}).get(l) and (len(s[q][l])!=2 or (l=='en' and not all(c.isascii() or c in '’–' for c in ''.join(s[q][l])))):raise ValueError(f'{sid}: a slate is two short lines in plain letters, or nothing')
            if s.get('camera','push') not in CAMERAS or s.get('air','none') not in AIRS:raise ValueError(f'{sid}: unknown camera or air')
            if s.get('reuse'):
                if s['reuse'] not in seen or seen[s['reuse']].get('reuse'):raise ValueError(f"{sid} must reuse an earlier drawn scene")
                have={l['name']:len(l.get('poses',[])) for l in seen[s['reuse']]['layers']}
                for x in s.get('show',[]):
                    at(x['cue'],sid+' '+x['name'])
                    if x['name'] not in have or not 0<=x['pose']<=have[x['name']]:raise ValueError(f"{sid}: {s['reuse']} has no {x['name']} pose {x['pose']}")
            else:
                if not s.get('picture','').strip():raise ValueError(sid+' needs a picture')
                ls=s.get('layers',[]);drawn+=1+bool(ls)
                if len(ls)>4:raise ValueError(sid+': four cut-outs at most')
                own=set()
                for l in ls:
                    if not re.fullmatch('[a-z][a-z0-9]{1,15}',l['name']) or l['name'] in own or l['name']=='plate':raise ValueError(f"{sid}: layer names are short, lowercase and different: {l['name']}")
                    own.add(l['name']);drawn+=1+bool(l.get('blink'))
                    if l.get('act','alive') not in ACTS or l.get('enter','none') not in ENTERS:raise ValueError(f"{sid} {l['name']}: unknown act or enter")
                    if l.get('enter','none')!='none':at(l['enter_cue'],sid+' '+l['name'])
                    for x in l.get('poses',[]):at(x['cue'],sid+' '+l['name']);drawn+=1
                for l in ls:
                    if l.get('with') and l['with'] not in own:raise ValueError(f"{sid}: {l['name']} is carried by {l['with']}, which is not a layer")
            seen[sid]=s
    if j['beats'][0]['scenes'][:1]==[] or j['beats'][0]['scenes'][0]['cue']!=[0,0]:raise ValueError('The first scene starts on the first caption')
    if not 10<=len([s for s in seen.values() if not s.get('reuse')])<=22:raise ValueError('Draw 10 to 22 scenes; reuse the rest')
    if drawn>int(os.getenv('HISTORY_MAX_DRAWINGS','68')):raise ValueError(f'{drawn} drawings. Keep it at 68 or fewer: merge cut-outs that move together, or reuse scenes.')
    return drawn

def blueprint(job,story,size='1K'):
    totals=verify(story);beats=story['beats'];calls=[];name=story['subject'][:40];first=None;key=story.get('matte','green')
    style='Original, full-bleed 9:16 hand-inked 2D editorial cartoon. Chunky navy outlines, tapered shadow hatching, simple expressive eyes, exaggerated gestures, cyan shadows, hot rose skies, vermilion accent, screenprint paper grain. Period-correct props, silhouettes clear on a phone. No titles, speech balloons, writing, logos or borders. No real-person likenesses. '+story['look']
    flat=('#00FF00' if key=='green' else '#FF00FF');ground=f'Fill everything else with one flat pure {key} {flat}, no shadow, no gradient, no texture.'
    nb=lambda k,f,take,prompt,size,model='gemini-nano-banana-3':calls.append(dict(key=k,file=f,kind='image',tool='edit_image',take=[take],args=dict(model=model,aspectRatio='9:16',resolution=size,title=k+' · '+name,prompt=prompt)))
    for s in scenes(story):
        if s.get('reuse'):continue
        sid=s['id'];args=dict(model='gpt-image-2',aspectRatio='9:16',resolution=size,title=sid+' · '+name,prompt=('New action frame; use image 1 only as style and cast lock. ' if first else '')+style+'\nShot: '+s['picture'])
        calls.append(dict(key=sid,file=sid+'.png',kind='image',tool='edit_image' if first else 'generate_image',take=[first] if first else [],args=args));first=first or sid
        ls=s.get('layers',[])
        if not ls:continue
        nb(sid+'-plate',sid+'-plate.png',sid,'Remove '+', '.join(l['what'] for l in ls)+', with their shadows and reflections. '+(s.get('plate','').strip()+' ' if s.get('plate') else '')+'Keep this exact place, with everything else where it is, in the same drawing style and colours, and paint in what was hidden behind them. Add nothing new: no people, no text.','1K','gpt-image-2')          # only the part behind the figures is used, so the cheap model is enough
        for l in ls:
            k=f"{sid}-{l['name']}";big='1K' if l.get('small') else '2K'
            nb(k,k+'.png',sid,f"Keep only {l['what']}, exactly as drawn: same pose, same size, same place in the frame, same ink lines, shading and colours. {(l.get('finish','').strip()+' ') if l.get('finish') else 'Complete any part that something else was covering. '}{ground}",big)
            for n,x in enumerate(l.get('poses',[]),1):nb(f'{k}-{n}',f'{k}-{n}.png',k,f"The same drawing with only this changed: {x['change']}. Everything else stays identical: shape, clothes, outline, size and position. {ground}",big)
            if l.get('blink'):nb(k+'-blink',k+'-blink.png',k,f'The same drawing with only the eyes changed: both eyes gently closed, drawn as two simple curved ink lines with lids in the colour of the face. Eyebrows, nose, mouth, hair, clothes, pose, size and position stay identical. {ground}',big)
    for lang in ['en','zh']:
        sep=' ' if lang=='en' else '';speech=sep.join(b[lang].replace('|',sep).strip() for b in beats).replace('"','').replace('“','').replace('”','')
        prompt=('Clean studio narration, one warm, witty US English storyteller. Brisk and conversational; natural pauses before reversals. Dry speech only, about 76 seconds. Read exactly: ' if lang=='en' else '普通话，青年说书人口吻，节奏松紧有度、反转前留半拍。约76秒。无音乐无音效，逐字读完：')
        args=dict(kind='voiceover',durationSeconds=76,title='VO '+lang.upper()+' · '+story['subject'][:40],prompt=prompt+'"'+speech+'"')
        calls.append(dict(key=lang,file='voice-'+lang+'.mp3',kind='audio',tool='generate_audio',take=[],args=args))
    notes=['# '+story['subject'],story['correction'],story['staging'],'## Evidence']
    notes.extend(f"**{s['id']}** · [{s['title']}]({s['url']}) — {s['pinpoint']}. {s['support']}" for s in story['sources'])
    notes.append('## Cut → evidence');notes.extend(f"**{i:02d}** · {', '.join(b['refs'])} · {b['en'].replace('|',' ')}  \n{b['zh'].replace('|','')}" for i,b in enumerate(beats,1))
    (job/'sources.md').write_text('\n\n'.join(notes)+'\n',encoding='utf8');save(job/'requests.json',calls)
    kinds=[sum(1 for c in calls if t(c)) for t in (lambda c:c['kind']=='image' and '-' not in c['key'],lambda c:c['key'].endswith('-plate'),lambda c:c['kind']=='image' and '-' in c['key'] and not c['key'].endswith('-plate'))]
    print('Checked',totals,f'(words / characters); {kinds[0]} scenes, {kinds[1]} backgrounds, {kinds[2]} cut-outs and expressions, 2 voices.');return calls
