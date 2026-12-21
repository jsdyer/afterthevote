"""Compose the public evidence index, permanent records and their directory offline."""
from datetime import date
from html import escape as e
from urllib.parse import urlencode, urlsplit
from collections import Counter
import csv
import json
import re

from ballots import STATUS, CIVIC, validate
from search_metadata import add_search_metadata

BASE = 'https://opendata.vancouver.ca/'
DATASET = BASE+'explore/dataset/council-voting-records/'
API = BASE+'api/explore/v2.1/catalog/datasets/council-voting-records/records?'
MARCH = 'https://council.vancouver.ca/20260310/documents/'
UPDATE = MARCH+'r7.pdf'
ALLOCATION = MARCH+'regu20260310min.pdf#page=16'
PAGES = {'A':[(1,4),(9,5),(22,6),(35,7),(48,8)],'B':[(1,9),(3,10),(7,11),(10,12),(14,13),(18,14),(21,15),(24,16),(26,17)]}
OUTCOMES = {'Public evidence':'public','Staff response':'response','Later decision':'decision','Postponed':'deferred','Scaled back':'reduced'}
POLICY = {
    'A':'Staff proposed keeping this work under the existing direction in Appendix A.',
    'Postponed':'Appendix B proposed postponing this work as staff reviewed priorities.',
    'Scaled back':'Appendix B proposed narrowing this work as staff reviewed priorities.',
}
def fmt(day):
    d = date.fromisoformat(day)
    return d.strftime('%b ')+str(d.day)+', '+str(d.year)

def source(url):
    parts = urlsplit(url)
    if parts.scheme!='https' or parts.netloc not in {'council.vancouver.ca','vancouver.ca','opendata.vancouver.ca'}:
        raise ValueError('Use a reviewed City source')
    return e(url)

def read(stage):
    registry=json.loads((stage/'files.json').read_text())
    data=json.loads((stage/'divisions.json').read_text())
    validate(data,registry)
    date.fromisoformat(registry['date'])
    slugs,items=set(),set()
    for c in registry['cases']:
        if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',c['slug']) or c['slug'] in slugs:
            raise ValueError('Duplicate or invalid motion slug')
        if not re.fullmatch('A(?:[1-9]|[1-4][0-9]|5[01])|B(?:[1-9]|1[0-9]|2[0-7])',c['item']) or c['item'] in items:
            raise ValueError('Invalid or repeated March appendix item')
        slugs.add(c['slug'])
        items.add(c['item'])
        if not all(c[k].strip() for k in ['request','headline','title','topic','office','open']):
            raise ValueError('Missing editorial field')
        d=data[next(iter(c['votes']))]['date']
        source(c['minutes'])
        if c['outcome'] not in OUTCOMES or (not c['steps'] and c['outcome'] not in POLICY):
            raise ValueError('Review date and decision evidence')
        if c['outcome']=='Public evidence' and not c['steps']:
            raise ValueError('No evidence')
        for step in c['steps']:
            date.fromisoformat(step['date'])
            if not d<=step['date']<=registry['date'] or not step['text'].strip():
                raise ValueError('Invalid chronology or empty evidence')
            source(step['link'])
        label,route = registry['related'][c['related']]
        if not label.strip() or not re.fullmatch(r'[a-z0-9-]+/[a-zA-Z0-9%/?=&_-]*',route):
            raise ValueError('Invalid CoolCode handoff')
    if registry['default'] not in slugs:
        raise ValueError('Choose a registered example')
    return registry,data

def division(no,label,data):
    r=data[no]
    tally=Counter(r['roster'].values())
    texts=['for','against','abstained','conflict','absent']
    counts=' · '.join(f'{tally[k]} {texts[i]}' for i,k in enumerate(STATUS) if tally[k])
    seats=''.join(f'<i class="v{i}"></i>'*tally[k] for i,k in enumerate(STATUS))
    members=[]
    for member,choice in sorted(r['roster'].items(),key=lambda x:x[0].split()[-1]):
        name=CIVIC.get(member.split(' ',1)[-1])
        if name and name[0]==member[0]:
            link='https://coolcode.ca/municipalballot/?'+urlencode({'area':'BC:Vancouver','year':'2022','q':name})
            record=f'<a href="{e(link)}" aria-label="{e(name)}, 2022 Municipal Ballot results">{e(name)} →</a>'
        else:
            record=e(member)
        members.append(f'<li>{record}<span>{e(choice)}</span></li>')
    raw=API+urlencode({'where':"vote_number='"+no+"'",'limit':100})
    return f'''<details class="division">
    <summary><span class="vlabel">{e(label)} · Vote {no} · {e(r['decision'])}</span>
    <span class="roll"><span class="seats" aria-hidden="true">{seats}</span><span>{counts}</span></span></summary>
    <p>{e(r['body'])} · {fmt(r["date"])}</p>
    <ul class="members">{''.join(members)}</ul>
    <p>Linked names open the 2022 election in Municipal Ballot. Other members appear by initial and surname.</p>
    <a href="{source(raw)}">City data for vote {no} · JSON →</a></details>'''

def events(c,data):
    item=c['item']
    p=max(p for i,p in PAGES[item[0]] if int(item[1:])>=i)
    direction=POLICY['A' if item[0]=='A' else c['outcome']]
    original=data[list(c['votes'])[-1]]
    events=[
        dict(date=original['date'],title='The original vote',text=c['request'],votes=c['votes'],link=c['minutes']),
        dict(date='2026-03-02',title='The staff recommendation',text=direction+' The lead office listed was '+c['office']+'.',
             votes={},link=UPDATE+'#page='+str(p)),
        dict(date='2026-03-10',title='Council sets priorities',
             text='Council approved the proposed allocation of staff time across the whole report. '+(
                'A separate attempt to keep Cornwall and three other files in Appendix A failed.' if item=='B10' else
                'This was a vote on the overall workload, not a fresh vote on this motion alone.'),
             votes=({'11447':'Transfer amendment'} if item=='B10' else {})|{'11448':'Staff allocation'},link=ALLOCATION),
        *c['steps']
    ]
    return sorted(events,key=lambda r:r['date'])

def article(c,registry,data,root_link=''):
    parts=[]
    for step in events(c,data):
        day=step['date']
        source_label='City page' if '#page=' not in step['link'] else 'City PDF · p. '+step['link'].split('#page=')[1]
        votes=''.join(division(k,v,data) for k,v in step['votes'].items())
        parts.append(f'''<li class="event" data-day="{day}">
          <div class="when"><time datetime="{day}">{fmt(day)}</time>
          <a href="{source(step["link"])}">{source_label} →</a></div>
          <h3>{e(step['title'])}</h3><p>{e(step['text'])}</p>{votes}</li>''')
    first=data[list(c['votes'])[-1]]
    label,route=registry['related'][c['related']]
    check=f'<p><b>Timing</b> · {e(c["checkpoint"])}</p>' if c['checkpoint'] else ''
    link=(f'<a class="permalink" href="{root_link}motions/{c["slug"]}/">Open permanent record →</a>' if root_link else
          f'<a class="permalink" href="../../?file={c["slug"]}#compare">Compare with another motion →</a>')
    return f'''<article class="record" data-id="{c['slug']}" data-kind="{OUTCOMES[c["outcome"]]}">
      <div class="sheethead">
        <div class="line"><span class="ref">FILE {c['item']}</span><span class="stamp">{e(c['outcome'])}</span></div>
        <h2>{e(c['title'])}</h2>
        <p class="finding">{e(c['headline'])}</p>
        <div class="line tools">{link}<button type="button" class="print js">Print record</button></div>
      </div>
      <ol class="timeline">{''.join(parts)}</ol>
      <section class="limits"><h3>Reading the evidence</h3><p>{e(c['open'])}</p>{check}</section>
      <div class="after"><details><summary>Find the original item</summary><p>{e(first['title'])}</p>
      <p>March review · Appendix {c['item'][0]}, item {int(c['item'][1:])} · {e(c['office'])}</p></details>
      <a href="https://coolcode.ca/{e(route)}">{e(label)} →</a></div>
    </article>'''

def row(c,data,prefix):
    v=data[list(c['votes'])[-1]]
    needle=' '.join([c['item'],c['title'],c['topic'],c['office'],c['headline'],c['request'],c['outcome'],v['title'],v['date'],
                     *c['votes'],*[s['text']+' '+' '.join(s['votes']) for s in c['steps']]])
    return f'''<li data-words="{e(needle)}" data-outcome="{e(c['outcome'])}">
      <a href="{prefix}{c['slug']}/" data-open="{c['slug']}">
        <span class="ref">{c['item']}</span>
        <span><b>{e(c['title'])}</b><small>{e(c['outcome'])} · {fmt(v['date'])}</small></span>
        <span aria-hidden="true">→</span></a></li>'''

def tools(cases):
    return '''<div class="filters js">
      <label for="term">Find a motion</label>
      <input id="term" type="search" placeholder="Try pets, A47 or 11254" autocomplete="off" maxlength="100">
      <label for="outcome">Evidence in this edition</label><select id="outcome"><option value="">All outcomes</option>'''+''.join(
           f'<option>{e(k)}</option>' for k in sorted(set(c['outcome'] for c in cases)))+'''</select>
      <div class="line"><span role="status" id="found"></span><button id="clear" type="button">Reset</button></div></div>'''

def show_page(path,tool,title,subtitle,content,prefix):
    page=f'''<!doctype html><html lang="en-CA"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{e(title)} · Vancouver · After the Vote</title>
    <meta name="description" content="{e(subtitle)}"><link rel="icon" href="{prefix}clock.svg" type="image/svg+xml">
    <link rel="stylesheet" href="{prefix}style.css"><script src="{prefix}app.mjs" type="module"></script>
    </head><body class="detail"><header class="bar"><nav class="wrap">
    <a href="{prefix}">← After the Vote</a><a href="{prefix}motions/">Motion index</a></nav></header>
    <main class="wrap"><div class="lead"><p class="eyebrow">Vancouver City Council</p>
    <h1>{e(title)}</h1><p>{e(subtitle)}</p><p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p></div>
    {content}</main><footer class="wrap"><a href="{prefix}#method">Sources and selection</a> · <a href="https://coolcode.ca/">CoolCode.ca</a> · By Jeffrey Dyer</footer></body></html>'''
    path.mkdir(parents=True)
    (path/'index.html').write_text(add_search_metadata(page,tool,category='ReferenceApplication'),encoding='utf-8')

def generate(stage,tool,page):
    registry,data=read(stage)
    cases=registry['cases']
    reviewed=fmt(registry['date'])
    default=registry['default']
    records={c['slug']:article(c,registry,data,'./') for c in cases}
    base=tool['url']
    directory=stage/'motions'
    top=list(sorted(cases,key=lambda c:(c['item'][0],int(c['item'][1:]))))
    intro=f'Selected files from the March 2026 workload review. Checked {reviewed}.'
    sub=dict(tool,title='Vancouver council motion index',description=intro,url=base+'motions/')
    rows=''.join(row(c,data,'./') for c in top)
    show_page(directory,sub,sub['title'],intro,tools(cases)+'<ul class="choices">'+rows+'</ul>','../')
    paths=[base,sub['url']]
    with (stage/'evidence.csv').open('w',encoding='utf-8',newline='') as f:
        sheet=csv.writer(f)
        sheet.writerow(['reviewed','appendix_item','motion','lead_office','date','step','description','vote_numbers','source','scope'])
        for i,c in enumerate(cases):
            for s in events(c,data):
                sheet.writerow([registry['date'],c['item'],c['title'],c['office'],s['date'],s['title'],s['text'],' '.join(s['votes']),s['link'],c['open']])
            slug=c['slug']
            info='March 2026 review · '+c['item']+' · '+c['office']+' · Checked '+reviewed+'.'
            child=dict(tool,title=c['title'],description=c['headline']+' '+info,url=base+'motions/'+slug+'/')
            nxt=cases[(i+1)%len(cases)]
            content=article(c,registry,data).replace(f'<h2>{e(c["title"])}</h2>', '<h2>What the record shows</h2>')+f'<a class="next" href="../{nxt["slug"]}/">Next file · {e(nxt["title"])} →</a>'
            show_page(directory/slug,child,c['title'],info,content,'../../')
            paths.append(child['url'])
    if tool['source']=='https://github.com/jsdyer/'+tool['id'] and tool['id']!='coolcode-tool-template':
        urls=''.join('<url><loc>https://coolcode.ca'+e(path)+'</loc></url>\n' for path in paths)
        (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+urls+'</urlset>\n',encoding='utf-8')
    values=dict(total=len(cases),checked=reviewed,filters=tools(cases),default=default,
                rows=''.join(row(c,data,'./motions/') for c in cases),featured=records[default],
                options=''.join(f'<option value="{c["slug"]}">{c["item"]} · {e(c["title"])}</option>' for c in cases),
                library=''.join(f'<template data-sheet="{k}">{r}</template>' for k,r in records.items() if k!=default))
    for tag,value in values.items():
        page=page.replace('<!-- '+tag+' -->',str(value))
    return page
