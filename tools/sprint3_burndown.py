"""Rebuild the historical Sprint 3 issue-count burndown from the saved Jira export.

Run with Python and Pillow. No Jira credentials or network calls are required.
"""
from pathlib import Path
from datetime import datetime, timedelta
import csv
import json
import re
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/sprint4/burndown'
ZONE = ZoneInfo('America/Denver')
def dt(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(ZONE)
def member(value):
    return '4' in re.findall(r'\d+', str(value or ''))
def sprint_current(issue):
    return any(s['id'] == 4 for s in issue.get('currentFields', {}).get('Sprint', {}).get('value', []))

def reconstruct():
    source = json.loads((OUT / 'sprint-3-jira-history.json').read_text(encoding='utf-8'))
    start, end, close = [dt(source['sprint'][x]) for x in ('startDate','endDate','completeDate')]
    states, events, ever = {}, [], set()
    for issue in source['issues']:
        # Reverse the recorded changes from the current snapshot to creation state.
        scope, status = sprint_current(issue), issue['currentStatus']
        changes = sorted(issue['history'], key=lambda h: (dt(h['created']), int(h['id'])))
        for h in reversed(changes):
            for item in reversed(h['items']):
                if item['field'] == 'Sprint': scope = member(item.get('from'))
                elif item['field'] == 'status': status = item.get('fromString', status)
        states[issue['key']] = {'scope':scope, 'status':status, 'created':dt(issue['created']), 'summary':issue['summary']}
        if scope: ever.add(issue['key'])
        for h in changes:
            for item in h['items']:
                if item['field'] in ('Sprint','status'):
                    events.append((dt(h['created']), int(h['id']), issue['key'], item))
                    if item['field'] == 'Sprint' and (member(item.get('from')) or member(item.get('to'))): ever.add(issue['key'])
    def counts(at):
        active = [s for s in states.values() if s['scope'] and s['created'] <= at]
        return len(active), sum(s['status'] == 'Done' for s in active), sum(s['status'] != 'Done' for s in active)
    points, audit = [], []
    def apply(event):
        at, hid, key, item = event
        s=states[key]
        before=counts(at)
        if item['field']=='Sprint': s['scope']=member(item.get('to'))
        else: s['status']=item['toString']
        after=counts(at)
        if key in ever:
            audit.append({'timestamp':at.isoformat(), 'issue':key, 'field':item['field'], 'from':item.get('fromString',''), 'to':item.get('toString',''), 'scope':after[0], 'done':after[1], 'remaining':after[2]})
        return before,after
    events.sort(key=lambda e:(e[0],e[1],e[2]))
    for event in events:
        if event[0] <= start: apply(event)
    initial=counts(start)
    points.append((start,*initial,'Sprint start'))
    for event in events:
        if start < event[0] <= close:
            before,after=apply(event)
            if before!=after: points.append((event[0],*after,event[2]+' '+event[3]['field']))
    at_close=counts(close)
    points.append((close,*at_close,'Sprint closed'))
    later=[]
    for event in events:
        if event[0] > close:
            before,after=apply(event)
            if event[2] in ever and event[3]['field']=='status' and event[3].get('toString')=='Done':
                later.append({'issue':event[2], 'recorded_done':event[0].isoformat()})
    def write(name, rows, fields):
        with (OUT/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    write('sprint-3-burndown-events.csv',[dict(zip(['timestamp','scope','done','remaining','event'],[at.isoformat(),sc,dn,rem,label])) for at,sc,dn,rem,label in points],['timestamp','scope','done','remaining','event'])
    write('sprint-3-history-audit.csv',audit,['timestamp','issue','field','from','to','scope','done','remaining'])
    write('sprint-3-post-close-completions.csv',later,['issue','recorded_done'])
    summary={'start':start.isoformat(),'planned_end':end.isoformat(),'closed':close.isoformat(),'initial_scope':initial[0],'initial_remaining':initial[2],'close_scope':at_close[0],'close_done':at_close[1],'close_remaining':at_close[2],'ever_member_keys':sorted(ever,key=lambda k:int(k.split('-')[1])),'post_close_done':later,'exported_issues':len(source['issues'])}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))
    return start,end,close,points,summary

def chart(start,end,close,points,summary):
    from PIL import Image, ImageDraw, ImageFont
    img=Image.new('RGB',(1800,1000),'white'); d=ImageDraw.Draw(img)
    fonts=Path('C:/Windows/Fonts')
    def f(size,bold=False): return ImageFont.truetype(str(fonts/('arialbd.ttf' if bold else 'arial.ttf')),size)
    d.text((115,35),'Sprint 3 burndown',font=f(48,True),fill='#111827')
    d.text((115,100),'Recorded Jira issue count  |  America/Denver  |  November 1 to 15 2026',font=f(25),fill='#374151')
    left,top,right,bottom=125,245,1690,805
    def x(at): return left+(at-start).total_seconds()/(end-start).total_seconds()*(right-left)
    def y(n): return bottom-n/26*(bottom-top)
    for n in range(0,26,5):
        yy=y(n);d.line((left,yy,right,yy),fill='#e5e7eb',width=2)
        d.text((left-53,yy-16),str(n),font=f(24),fill='#374151')
    d.text((left,200),'Issues remaining',font=f(25,True),fill='#111827')
    for day in [1,3,5,7,9,11,13,15]:
        at=datetime(2026,11,day,tzinfo=ZONE)
        if at<start: at=start
        xx=x(at); d.line((xx,bottom,xx,bottom+8),fill='#6b7280',width=2)
        d.text((xx-33,bottom+18),f'Nov {day}',font=f(23),fill='#374151')
    def dashed(a,b,fill,width=3):
        import math
        length=math.dist(a,b)
        for i in range(0,int(length),22):
            t0=i/length;t1=min(i+12,length)/length
            d.line((a[0]+(b[0]-a[0])*t0,a[1]+(b[1]-a[1])*t0,a[0]+(b[0]-a[0])*t1,a[1]+(b[1]-a[1])*t1),fill=fill,width=width)
    dashed((x(start),y(summary['initial_remaining'])),(x(end),y(0)),'#6b7280',4)
    prev=points[0]
    for p in points[1:]:
        at=min(p[0],end)
        d.line((x(min(prev[0],end)),y(prev[3]),x(at),y(prev[3]),x(at),y(p[3])),fill='#176b91',width=6)
        prev=p
    d.ellipse((x(end)-7,y(7)-7,x(end)+7,y(7)+7),fill='#176b91')
    d.text((x(end)-450,y(7)-46),'7 remaining at closure',font=f(25,True),fill='#176b91')
    added=points[12][0]
    d.text((x(added)+28,y(24)+8),'12 scope additions on Nov 2',font=f(25),fill='#111827')
    d.line((115,160,180,160),fill='#176b91',width=6)
    d.text((195,143),'Actual remaining',font=f(25),fill='#111827')
    dashed((550,160),(615,160),'#6b7280',4)
    d.text((630,143),'Ideal for initial 12 issues',font=f(25),fill='#111827')
    d.text((115,890),'Ideal is an initial-scope guideline, not rebased after additions. Steps use recorded event times.',font=f(25),fill='#374151')
    d.text((115,935),'17 of 24 issues Done at closure; 7 later completions are reported separately. Exported November 30 2026.',font=f(25),fill='#374151')
    img.save(OUT/'sprint-3-burndown.png')

if __name__=='__main__':
    chart(*reconstruct())
