#!/usr/bin/env python3
"""Optional Crossref enrichment for records or a new DOI; saves only after --write."""
import argparse, json, re, pathlib, urllib.request, urllib.parse, html, yaml
ROOT=pathlib.Path(__file__).resolve().parents[1]
def fetch(doi):
    doi=re.sub(r'^https?://(?:dx\.)?doi\.org/|^doi:\s*','',doi.strip(),flags=re.I)
    if not re.fullmatch(r'10\.\d{4,9}/\S+',doi):raise ValueError('Invalid DOI')
    req=urllib.request.Request('https://api.crossref.org/works/'+urllib.parse.quote(doi,safe=''),headers={'User-Agent':'MaLabWebsite/1.0 (bibliographic metadata import)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as r:m=json.load(r)['message']
    def clean(x):return html.unescape(re.sub(r'<[^>]*>','',str(x or '')))
    date=m.get('published-print') or m.get('published') or m.get('published-online') or {}
    return dict(doi=m['DOI'],title=clean((m.get('title') or [''])[0]),authors='; '.join(' '.join(filter(None,[a.get('given'),a.get('family')])) or a.get('name','') for a in m.get('author',[])),journal=clean((m.get('container-title') or [''])[0]),year=(date.get('date-parts') or [[None]])[0][0],volume=str(m.get('volume','')),issue=str(m.get('issue','')),pages=str(m.get('page',m.get('article-number',''))))
def main():
    p=argparse.ArgumentParser();p.add_argument('--doi');p.add_argument('--all',action='store_true');p.add_argument('--id');p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.all:
        for f in sorted((ROOT/'content/publications').glob('*.yml')):
            d=yaml.safe_load(f.read_text());
            if not d.get('doi'):continue
            try:
                meta=fetch(d['doi']);updated={**d,**{k:v for k,v in meta.items() if not d.get(k) and v}};print(d['id'],meta['authors'])
                if a.write:f.write_text(yaml.safe_dump(updated,sort_keys=False,allow_unicode=True))
            except Exception as e:print(f'WARNING {f.name}: {e}')
    elif a.doi:
        d=fetch(a.doi);print(yaml.safe_dump(d,sort_keys=False,allow_unicode=True))
        if a.write:
            if not a.id or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{1,79}',a.id):p.error('--write with --doi requires a valid --id')
            out=ROOT/'content/publications'/(a.id.lower()+'.yml');
            if out.exists():raise SystemExit('Record already exists')
            out.write_text(yaml.safe_dump(dict(id=a.id,**d,member_ids=[],species=[],tags=[],status='published',visible=True,featured=False,dataset_links=[]),sort_keys=False,allow_unicode=True))
    else:p.error('Provide --all or --doi')
if __name__=='__main__':main()
