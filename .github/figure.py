"""Build the public activity figure from aggregate counts only."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json, sys, os

names = {'dais-radar':'ДАИС Радар', 'innopa':'Innopa', 'emilpetrov.ru':'emilpetrov.ru'}
zone = timezone(timedelta(hours=3))
today = datetime.now(zone).date()
week = today - timedelta(days=today.weekday())
months = 'янв фев мар апр мая июн июл авг сен окт ноя дек'.split()

def save(repo, dates):
    assert repo in names and dates
    counts = [0] * 12
    for d in dates:
        i = 11 + (d-week).days//7
        if 0 <= i < 12:
            counts[i] += 1
    data = dict(total=len(dates), latest=max(dates).isoformat(), week=week.isoformat(), counts=counts)
    Path('activity/'+repo+'.json').write_text(json.dumps(data)+'\n')

def drawing(small):
    w,h = (344,283) if small else (760,224)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
    """<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;fill:#1f2824;font-variant-numeric:tabular-nums}.dim{fill:#59665f}.ink{fill:#123f33}.white{fill:white}.bg{fill:#f6f8f7}@media(prefers-color-scheme:dark){.bg{fill:#161b22}text{fill:#edf3f0}.dim{fill:#acb8b2}}</style>""",
    '<rect width="100%" height="100%" rx="8" class="bg"/>']
    def text(x,y,value,size=14,weight=400,color='',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" class="{color}" text-anchor="{anchor}">{value}</text>')
    start = week-timedelta(weeks=11)
    end = week+timedelta(days=6)
    label = f'{start.day} {months[start.month-1]} — {end.day} {months[end.month-1]}'
    if small:
        text(14,24,'Коммиты по неделям',13,500,'dim')
        text(330,24,label,13,500,'dim','end')
    else:
        for x,name in [(21,'Проект'),(171,'За всё время'),(296,'Последний'),(413,'По неделям')]:
            text(x,32,name,14,500,'dim')
        text(739,32,label,14,500,'dim','end')
    for j,(repo,title) in enumerate(names.items()):
        d = json.loads(Path('activity/'+repo+'.json').read_text())
        shift = (week-date.fromisoformat(d['week'])).days//7
        if shift<0: raise ValueError('Invalid date')
        values = (d['counts']+[0]*min(12,shift))[-12:]
        latest = date.fromisoformat(d['latest']).strftime('%d.%m.%Y')
        n = int(d['total'])
        if small:
            y = 57+79*j
            text(14,y,title,15,600)
            text(153,y,latest,13,400,'dim')
            text(330,y,str(n)+' всего',14,600,'','end')
            left,top,step = 14,y+11,26.5
        else:
            y = 80+55*j
            text(21,y,title,17,600)
            text(238,y+1,n,23,650,'','end')
            text(296,y,latest,15,400,'dim')
            left,top,step = 413,y-21,27.5
        for i,v in enumerate(values):
            assert type(v) is int and 0<=v<=n
            k = sum(v>=t for t in [1,5,15,30])
            c = ['#87998e','#d6efe2','#92d7b4','#237957','#104a38'][k]
            x = left+i*step
            out.append(f'<rect x="{x}" y="{top}" width="{step-3}" height="31" rx="3" fill="{c}" opacity="{1 if k else 0.14}"/>')
            if v: text(x+(step-3)/2,top+20,v,12 if v<100 else 10,600,'white' if k>=3 else 'ink','middle')
    return '\n'.join(out+['</svg>',''])

def render():
    for small,file in [(False,'weekly'),(True,'mobile')]:
        Path('activity/'+file+'.svg').write_text(drawing(small),encoding='utf8',newline='\n')

if __name__=='__main__':
    repo=os.environ['GITHUB_REPOSITORY'].split('/')[1]
    save(repo,[datetime.fromisoformat(line.strip().replace("Z","+00:00")).astimezone(zone).date() for line in sys.stdin])
    render()
