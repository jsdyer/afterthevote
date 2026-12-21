"""Extract named Vancouver divisions from a City council-voting-records CSV."""
from datetime import date
from pathlib import Path
import argparse, csv, json, re

ROOT = Path(__file__).resolve().parents[1]
STATUS = ['In Favour','In Opposition','Abstain','Declared Conflict','Absent']
CIVIC = {
    'Carr':'Adriane Carr', 'Bligh':'Rebecca Bligh', 'Boyle':'Christine Boyle', 'Dominato':'Lisa Dominato',
    'Fry':'Pete Fry', 'Kirby-Yung':'Sarah Kirby-Yung', 'Klassen':'Mike Klassen', 'Meiszner':'Peter Meiszner',
    'Montague':'Brian Montague', 'Sim':'Ken Sim', 'Zhou':'Lenny Zhou',
}
def numbers(register):
    return {'11448','11447'} | {
        no for c in register['cases'] for item in (c, *c['steps']) for no in item['votes']
    }

def validate(divisions, register):
    if set(divisions) != numbers(register):
        raise ValueError('Vote keys do not match the editorial register')
    for no,entry in divisions.items():
        date.fromisoformat(entry['date'])
        if not no.isdigit() or entry['decision'] not in {'Carried Unanimously','Carried','Lost'} or not entry['title']:
            raise ValueError('Review changed vote '+no)
        rows=entry['roster']
        if len(rows)!=11 or any(not m or v not in STATUS for m,v in rows.items()):
            raise ValueError('Incomplete or unknown council roster in '+no)
    if divisions['11448']['date']!='2026-03-10' or divisions['11448']['decision']!='Carried':
        raise ValueError('Review allocation decision')
    for c in register['cases']:
        original=divisions[next(iter(c['votes']))]['date']
        if any(divisions[k]['date']!=original for k in c['votes']) or original > '2025-12-31':
            raise ValueError('Check original date in '+c['item'])
        if divisions[list(c['votes'])[-1]]['decision']=='Lost':
            raise ValueError('Review final division')
        for s in c['steps']:
            if any(divisions[k]['date']!=s['date'] for k in s['votes']):
                raise ValueError('Check follow-up date in '+c['item'])

def extract(source,register):
    wanted=numbers(register)
    bynumber={}
    for row in csv.DictReader(source,delimiter=';'):
        key=row['vote_number'].lstrip('0')
        if key not in wanted:continue
        fields=dict(date=row['vote_date'],title=row['agenda_description'],decision=row['decision'],body=row['meeting_type'])
        current=bynumber.setdefault(key,dict(**fields,roster={}))
        if any(current[k]!=v for k,v in fields.items()):
            raise ValueError('Inconsistent rows in '+key)
        # Retain the public initial and surname. The role field can change between meetings.
        member=re.sub(r'^(Councillor|Mayor) ', '', row['council_member']).strip()
        if not member or member in current['roster']:
            raise ValueError('Missing or repeated member in '+key)
        current['roster'][member]=row['vote']
    validate(bynumber,register)
    return bynumber

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('destination',type=Path)
    args=cli.parse_args()
    register=json.loads((ROOT/'web/files.json').read_text())
    with args.source.open(encoding='utf-8-sig',newline='') as f:
        records=extract(f,register)
    with args.destination.open('x',encoding='utf-8') as f:
        json.dump(records,f,ensure_ascii=False,indent=2,sort_keys=True)
        f.write('\n')
