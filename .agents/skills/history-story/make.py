#!/usr/bin/env python3
"""One command from a subject (or a verified local story) to a bilingual short."""
from pathlib import Path
import sys, argparse, os, tempfile, shutil, subprocess as sp
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('subject',nargs='?');ap.add_argument('--out',default='history-output');ap.add_argument('--job');ap.add_argument('--story');ap.add_argument('--canvas',default=os.getenv('HISTORY_CANVAS') or os.getenv('FLOWITH_CANVAS'));ap.add_argument('--budget',default=os.getenv('HISTORY_BUDGET'));ap.add_argument('--max-credits',type=int,default=None);ap.add_argument('--yes',action='store_true',help='Submit within platform limits without the local prompt.');ap.add_argument('--plan-only',action='store_true');ap.add_argument('--assemble',action='store_true',help='Use existing job media, no hosted calls.');ap.add_argument('--cut',help='Render an existing cut.json.');ap.add_argument('--demo',action='store_true',help='Rebuild the included Tudor episode.');ap.add_argument('--preview',action='store_true');ap.add_argument('--lang',choices=['both','en','zh'],default='both');ap.add_argument('--no-fallback',action='store_true');ap.add_argument('--sheet',action='store_true',help='Only conform and draw a review page of every shot (seconds, not minutes).')
    a=ap.parse_args()
    if not all(shutil.which(t) for t in ('ffmpeg','ffprobe')):ap.error('Install FFmpeg and ffprobe before running.')
    from render import render,sheet
    if a.cut:
        print(render(a.cut,a.out,a.lang,a.preview));return
    if a.demo:a.job,a.story,a.assemble=str(ROOT/'example/job'),None,not a.sheet;os.environ.setdefault('HISTORY_MAX_DRAWINGS','90')
    from plan import load,save,research,blueprint
    from assemble import conform
    job=Path(a.job or Path(a.out).with_name(Path(a.out).name+'-work')).resolve();job.mkdir(exist_ok=True,parents=True);story=job/'story.json'
    if a.story:
        incoming=load(a.story)
        if story.exists() and incoming!=load(story) and any(job.glob('S*.png')):raise ValueError('Use a new --job for another story. Existing media belong to the previous script.')
        save(story,incoming)
    if not story.is_file():
        if not a.subject or not 1<=len(a.subject)<=2000:ap.error('Give one historical name or event (1–2,000 characters).')
        if a.assemble or a.sheet:ap.error('Copy checked story.json into --job before assembly.')
        save(story,research(a.subject.strip()))
    j=load(story)
    if a.subject and a.subject.lower().strip()!=j.get('subject','').lower().strip() and (job/'requests.json').exists() and not a.story:
        original=job/'topic.txt'
        if original.is_file() and original.read_text()!=a.subject:raise ValueError('Use a new --job for another subject.')
    if a.subject:(job/'topic.txt').write_text(a.subject)
    calls=blueprint(job,j)
    if a.plan_only:return
    if not (a.assemble or a.sheet):
        if not a.canvas:ap.error('Set HISTORY_CANVAS once to the Flowith canvas ID (or pass --canvas).')
        from flow import Flow,generate
        generate(job,Flow(a.canvas,a.budget),calls,a.max_credits,a.yes,not a.no_fallback)
    plan=conform(job,not a.no_fallback)
    if a.sheet:
        for l in (('en','zh') if a.lang=='both' else (a.lang,)):print(sheet(plan,a.out,l))
        return
    print(render(plan,a.out,a.lang,a.preview))
    for name in ('story.json','sources.md','review.json','receipt.json'):
        if (job/name).exists():shutil.copyfile(job/name,Path(a.out)/name)

if __name__=='__main__':
    try:main()
    except (RuntimeError,ValueError,FileNotFoundError,sp.SubprocessError) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
