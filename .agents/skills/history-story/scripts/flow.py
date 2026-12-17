"""Flowith adapter using the bundled official CLI; resumable per asset."""
import concurrent.futures as cf, pathlib, json, os, subprocess as sp, time, urllib.request, threading
from urllib.parse import urlsplit
from plan import ROOT,load,save
from render import probe
from PIL import Image

def check_key(path):
    with Image.open(path) as im:
        if min(im.size)<400 or abs(im.width/im.height-9/16)>.05:raise ValueError('Expected a full-bleed vertical drawing: '+path.name)
        im.verify()

class Refused(RuntimeError): pass
class Failed(RuntimeError): pass

class Flow:
    def __init__(self,canvas,budget=None):
        self.canvas=canvas; self.budget=budget
        self.cw=ROOT/'scripts/cw.mjs'
    def call(self,tool,args):
        args=args.copy()
        if tool!='get_task' and self.canvas:args['canvasId']=self.canvas
        command=['node',str(self.cw),'--quiet','--json']
        if self.budget:command.extend(['--budget',self.budget])
        command.extend(['call',tool,'-'])
        r=sp.run(command,input=json.dumps(args),text=True,capture_output=True,timeout=170)
        try:
            j=json.loads(r.stdout);res=j['answer']
            if isinstance(res,str):raise Refused(f'{tool}: {res[:400]}')
            assert isinstance(res,dict)
        except (ValueError,KeyError,AssertionError):raise Refused(f'{tool}: no structured response. Verify Flowith sign-in; if a paid call timed out, check the card before resending.')
        if r.returncode or j.get('isError') or res.get('status') in ('needs_budget','over_budget','needs_top_up','needs_approval','not_started','refused','needs_canvas','error'):
            raise Refused(f'{tool}: '+str(res.get('message') or res.get('next') or res.get('status') or 'tool refused'))
        return res

def quote_args(calls):
    steps=[]
    for c in calls:
        a=c['args'];s={'kind':c['kind'],'label':c['key']}
        for k in ('model','resolution','aspectRatio','durationSeconds','generateAudio','quality','prompt'):
            if k in a and (k!='prompt' or c['kind']=='audio'):s[k]=a[k]
        if c['kind']=='audio':s['audioKind']='voiceover'
        if c['take']:s['references']=len(c['take'])
        same=next((q for q in steps if c['kind']=='image' and {k:v for k,v in q.items() if k not in('label','count')}=={k:v for k,v in s.items() if k!='label'}),None)
        if same:same['count']+=1
        else:steps.append(dict(s,count=1) if c['kind']=='image' else s)
    return steps

def check_media(path,kind):
    if kind=='image':check_key(path);return
    p=probe(path);s=next(x for x in p['streams'] if x['codec_type']==kind)
    seconds=float(p['format']['duration'])
    if kind=='audio' and seconds<10:raise ValueError('Narration asset too short')

def download(url,out):
    u=urlsplit(url);host=u.hostname or ''
    if u.scheme!='https' or not any(host==d or host.endswith('.'+d) for d in ('flowith.net','flowith.io','r2.dev')):raise Refused('Unrecognized asset CDN; save this card to the job folder.')
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'viral-shorts-kit/1.0'}),timeout=70) as resp,out.open('wb') as f:
        if urlsplit(resp.geturl()).scheme!='https' or resp.headers.get('Content-Type','').startswith('text/html'):raise ValueError('Provider returned HTML instead of media')
        size=0
        while buf:=resp.read(1<<18):
            size+=len(buf)
            if size>60_000_000:raise ValueError('Asset exceeds 60 MB; use a compressed local copy')
            f.write(buf)

def generate(job,adapter,calls,max_credits=None,yes=False,allow_missing=True):
    ledger=job/'media-state.json';state=load(ledger) if ledger.exists() else {};mutex=threading.Lock()
    def record(k,**kw):
        with mutex:
            state[k]=dict(state.get(k,{}),**kw);save(ledger,state)
    pending=[x for x in calls if not (job/x['file']).is_file() and x['key'] not in state]
    if pending:
        q=adapter.call('quote_plan',{'steps':quote_args(pending)});save(job/'quote.json',q)
        total=q.get('total');print('Flowith estimate:',total,'credits for new requests.')
        if q.get('complete') is not True or not isinstance(total,(int,float)):raise Refused('Missing live price; no requests submitted')
        limit=q.get('askAboveCredits');large=limit is not None and any(x.get('credits',0)>limit for x in q.get('steps',[]))
        if large and not adapter.budget and not yes and not (max_credits and total<=max_credits):
            raise Refused('Review quote.json, then supply an approved Flowith budget or explicitly approve a maximum with --max-credits. Native approval still applies.')
        if max_credits is not None and total>max_credits:raise Refused('Quote exceeds your cap; no new request sent.')
        if not (yes or max_credits is not None or adapter.budget):
            if not os.isatty(0) or input('Submit the quoted media requests? [y/N] ').strip().lower()!='y':raise Refused('Quote saved. No media submitted.')
    def one(c):
        k=c['key'];file=job/c['file'];existing=state.get(k,{})
        if file.exists():check_media(file,c['kind']);return
        args=c['args'].copy()
        if c['take']:
            try:args['sources' if c['kind']=='image' else 'references']=[state[x]['card'] for x in c['take']]
            except KeyError as ex:raise Refused('Missing Flowith card reference for '+str(ex)+' — retain media-state.json or use native stages.') from ex
        if existing and existing.get('status')=='failed':raise Failed(k+' previously failed; the scene can do without it, or put a replacement in the job folder')
        url=existing.get('url');task=existing.get('task');res={}
        if not (url or task):
            if existing.get('status')=='submitting':raise Refused(k+' submission uncertain. Check its titled card before clearing this ledger entry.')
            record(k,status='submitting',kind=c['kind'])
            try:res=adapter.call(c['tool'],args)
            except Refused as ex:
                if 'no structured response' not in str(ex):
                    with mutex:state.pop(k,None);save(ledger,state)
                raise
            task=res.get('taskId');record(k,task=task,card=res.get('card'),credits=res.get('credits'),status='accepted')
        if not url:
            start=time.monotonic()
            while res.get('status')!='done' and task:
                res=adapter.call('get_task',{'taskId':task,'waitSeconds':35})
                if res.get('status') in ('failed','cancelled'):record(k,status='failed',reason=res.get('message'));raise Failed(k+': '+str(res.get('message','generation failed')))
                if time.monotonic()-start>1300:raise Refused(k+' is still running; resume using the same job directory.')
            url=next((x['url'] for x in res.get('results',[]) if x.get('kind')==c['kind'] and x.get('url')),None)
            if not url:record(k,status='failed');raise Failed(k+' returned no media')
            rec={'url':url,'status':'ready'}
            if res.get('credits') is not None:rec['credits']=res['credits']
            record(k,**rec)
        tmp=file.with_name('.part-'+file.name);download(url,tmp)
        try:check_media(tmp,c['kind'])
        except Exception as ex:
            tmp.unlink(missing_ok=True);record(k,status='failed',reason=str(ex));raise Failed(k+': decoded media invalid') from ex
        tmp.replace(file);record(k,status='saved');print('Saved',file.name,flush=True)
    # Drawings wait for the one they are made from: key frame → its layers → their other expressions.
    need={c['key']:c['take'] for c in calls};done=set();left={c['key']:c for c in calls}
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        running={}
        while left or running:
            for k in [k for k in left if set(need[k])<=done]:running[pool.submit(one,left.pop(k))]=k
            if not running:break
            for f in cf.wait(running,return_when=cf.FIRST_COMPLETED).done:
                k=running.pop(f)
                try:f.result();done.add(k)
                except Failed as ex:
                    if not allow_missing or k in ('en','zh') or '-' not in k:raise
                    print(ex,'; the edit will do without it.')
    save(job/'receipt.json',{'estimated_before':load(job/'quote.json').get('total') if (job/'quote.json').exists() else None,'asset_charges':{k:x.get('credits') for k,x in state.items() if x.get('credits') is not None}})
