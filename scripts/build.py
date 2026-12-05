#!/usr/bin/env python3
"""Validate canonical YAML, construct reverse indices, render page bodies and prepare Jekyll source.
--preview renders the same bodies and adapted LWT shell offline, without Ruby.
"""
import argparse, collections, csv, datetime, html, json, os, pathlib, re, shutil, sys, unicodedata
from urllib.parse import urlsplit, unquote
import yaml, mistune, bleach
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
ROOT=pathlib.Path(__file__).resolve().parents[1]
ROLES={'pi':'Principal Investigator','faculty':'Faculty','postdoc':'Postdoctoral Researchers','phd':'Ph.D. Students','master':"Master's Students"}
SAMPLE_COLUMNS=['dataset_id','sample_id','species','cultivar','genotype','tissue','treatment','biological_replicate','library_type','biosample','experiment_accession','run_accession','platform','file_format','notes']
DEFAULTS={
'members':dict(name_zh='',title='',status='active',visible=True,image='',join_year=None,graduation_year=None,expected_graduation_year=None,degree='',research_interests=[],email='',orcid_url='',github_url='',scholar_url='',website_url='',biography='',current_affiliation='',current_position='',display_order=100),
'publications':dict(title='',authors='',journal='',year=None,doi='',member_ids=[],species=[],tags=[],status='published',visible=True,featured=False,dataset_links=[],summary='',abstract='',abstract_source='',abstract_kind='summary',volume='',issue='',pages='',pdf_url='',code_url=''),
'datasets':dict(title='',species=[],assays=[],cultivar='',genotype='',tissue='',design='',stage='',platform='',kit='',reference_genome='',sample_count=None,run_count=None,file_formats=[],origin='Original',description='',accessions=[],verification='',additional_url='',status='pending',visible=True),
'samples':dict(**{k:'' for k in SAMPLE_COLUMNS})}

def data(folder):
    result=[]
    for f in sorted((ROOT/'content'/folder).glob('*.yml')):
        d=yaml.safe_load(f.read_text(encoding='utf8'))
        if not isinstance(d,dict):raise ValueError(f'{f}: expected YAML object')
        r={**DEFAULTS[folder],**d};r['_file']=f
        for k,default in DEFAULTS[folder].items():
            if r[k] is None and default is not None:r[k]=default
        result.append(r)
    return result

def valid_url(u):
    if not isinstance(u,str):return False
    try:
        p=urlsplit(u);return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password and not any(x.isspace() for x in u)
    except ValueError:return False

def image_path(v):
    if not isinstance(v,str) or not v.startswith(('assets/images/','assets/uploads/')):return False
    if any(ord(c)<32 or ord(c)==127 or c in '\\?#%:<>' for c in v):return False
    p=pathlib.PurePosixPath(v)
    if '..' in p.parts or p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.gif','.svg'):return False
    try:
        target=(ROOT/v).resolve()
        return any(target.is_relative_to((ROOT/'assets'/folder).resolve()) for folder in ('images','uploads')) and target.is_file()
    except (OSError,ValueError):return False

def normalize_image(v):
    # Decap may store URL-encoded paths; decode once and then validate repository-relative paths.
    return unquote(str(v or '')).lstrip('/')

def normname(v):return ''.join(c for c in unicodedata.normalize('NFKC',str(v or '')).casefold() if c.isalnum())
def normdoi(v):return re.sub(r'^https?://(?:dx\.)?doi\.org/|^doi:\s*','',str(v).strip(),flags=re.I).lower()
def load():
    cfg=yaml.safe_load((ROOT/'site.yml').read_text()); records={f:data(f) for f in DEFAULTS}; errors=[]; warnings=[]; indexes={}
    def err(r,msg):errors.append(f'{r.get("id",r.get("_file","record"))}: {msg}')
    def check_list(r,k):
        if not isinstance(r.get(k),list) or not all(isinstance(x,str) and x.strip() and '|' not in x for x in r[k]):err(r,f'{k} must be a list of nonempty strings');r[k]=[]
    def url(r,k):
        if r.get(k) and not valid_url(r[k]):err(r,f'{k} must be a valid HTTPS URL')
    def yr(r,k,required=False):
        v=r.get(k)
        if isinstance(v,str) and re.fullmatch(r'[0-9]{4}',v):v=int(v);r[k]=v
        if v is None or v=='':
            r[k]=None
            if required:err(r,f'{k} required')
        elif type(v)!=int or not 1900<=v<=2100:err(r,f'{k} must be integer 1900–2100');r[k]=None
    for folder,rs in records.items():
        idx={};indexes[folder]=idx
        for r in rs:
            id=r.get('id');
            if not isinstance(id,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{1,79}',id):err(r,'invalid ID');continue
            if id.lower() in idx:err(r,'duplicate ID')
            if r['_file'].stem.lower()!=id.lower():err(r,'ID must match filename; IDs are immutable')
            idx[id.lower()]=r
            if folder!='samples' and type(r.get('visible')) is not bool:err(r,'visible must be boolean')
            if folder!='samples' and not str(r.get('name' if folder=='members' else 'title','')).strip():err(r,'name/title is required')
    ms,ps,ds,ss=(records[k] for k in DEFAULTS)
    for r in ms:
        if r.get('role') not in ROLES:err(r,'invalid member role')
        if r['status'] not in ('active','graduated','departed'):err(r,'invalid member status')
        yr(r,'join_year',r.get('role') in ('phd','master'))
        yr(r,'graduation_year',r['status']=='graduated')
        yr(r,'expected_graduation_year')
        if r['expected_graduation_year'] and (r['status']!='active' or r.get('role') not in ('phd','master')):err(r,'expected_graduation_year is only for active students / 预计毕业年份仅限在读学生')
        if r['join_year'] and r['expected_graduation_year'] and r['expected_graduation_year']<r['join_year']:err(r,'expected graduation precedes joining / 预计毕业年份早于入组年份')
        if r['status']=='graduated' and (r.get('role') not in ('phd','master') or not r['degree']):err(r,'graduated students require student role and degree')
        if r['status']=='active' and r['graduation_year']:err(r,'active member must not have graduation_year / 在读或在职成员不能填写实际毕业年份，请使用预计毕业年份字段')
        if r['join_year'] and r['graduation_year'] and r['graduation_year']<r['join_year']:err(r,'graduation precedes joining')
        if type(r['display_order'])!=int:err(r,'display_order must be integer')
        if r['image']:
            r['image']=normalize_image(r['image'])
            if not image_path(r['image']) or not r['image'].lower().endswith(('.jpg','.jpeg','.png','.webp')):err(r,f'portrait must be an existing JPG, PNG or WebP in assets/images or assets/uploads: {r["image"]!r} / 请检查图片路径、格式及是否提交到当前分支')
        elif r['visible']:err(r,'portrait required for public member')
        if r['email'] and not re.fullmatch(r'[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+',str(r['email'])):err(r,'invalid public email')
        check_list(r,'research_interests')
        for k in ('orcid_url','github_url','scholar_url','website_url'):url(r,k)
    for key in ('name','name_zh','email'):
        seen_members={}
        for r in ms:
            value=normname(r.get(key)) if key!='email' else str(r.get(key) or '').strip().casefold()
            if not value:continue
            if value in seen_members:warnings.append(f'{r.get("id")}: possible duplicate member ({key}) with {seen_members[value]} / 疑似重复成员，请审核')
            else:seen_members[value]=r.get('id')
    dois=set()
    for p in ps:
        p['doi']=normdoi(p['doi']);yr(p,'year',True)
        if not p['journal']:err(p,'journal required')
        if p['status'] not in ('published','preprint','accepted'):err(p,'invalid publication status')
        if p['doi']:
            if not re.fullmatch(r'10\.\d{4,9}/[^\s<>"{}]+',p['doi']):err(p,'invalid DOI')
            if p['doi'] in dois:err(p,'duplicate DOI')
            dois.add(p['doi'])
        if p['visible'] and p['status']=='accepted':err(p,'accepted/unpublished records must be hidden')
        for k in ('member_ids','species','tags'):check_list(p,k)
        for id in p['member_ids']:
            if id.lower() not in indexes['members']:err(p,f'unknown member {id}')
        if len(set(x.lower() for x in p['member_ids']))!=len(p['member_ids']):err(p,'duplicate member link')
        for k in ('pdf_url','code_url','abstract_source'):url(p,k)
        if p['abstract_kind'] not in ('summary','authorized'):err(p,'invalid abstract_kind')
        if not isinstance(p['abstract'],str):err(p,'abstract must be text')
        if p['visible'] and p['status'] in ('published','preprint') and not (str(p['abstract']).strip() or str(p['summary']).strip()):warnings.append(f'{p.get("id")}: abstract pending')
        if not isinstance(p['dataset_links'],list):err(p,'dataset_links must be list');p['dataset_links']=[]
        seen=set()
        for link in p['dataset_links']:
            if not isinstance(link,dict):err(p,'invalid dataset link');continue
            id=str(link.get('dataset_id','')).lower()
            if id not in indexes['datasets']:err(p,f'unknown dataset {id}')
            if id in seen:err(p,f'duplicate dataset link {id}')
            seen.add(id)
            if link.get('relationship') not in ('Original','Reused','Derived'):err(p,'invalid relationship')
        if not p['authors']:warnings.append(f'{p.get("id")}: author metadata pending')
    for d in ds:
        for k in ('species','assays','file_formats'):check_list(d,k)
        if not d['species'] or not d['assays']:err(d,'species and assays required')
        if d['origin'] not in ('Original','Reused','Derived'):err(d,'invalid origin')
        if d['status'] not in ('public','pending','restricted'):err(d,'invalid data status')
        if d['visible'] and d['status']=='restricted':err(d,'restricted data must be hidden')
        if not isinstance(d['accessions'],list):err(d,'accessions must be list');d['accessions']=[]
        seen=set()
        for a in d['accessions']:
            if not isinstance(a,dict) or not a.get('repository') or not a.get('accession') or not valid_url(a.get('url')):err(d,'accession requires repository, accession and HTTPS URL');continue
            key=str(a['accession']).upper()
            if key in seen:err(d,'duplicate accession within dataset')
            seen.add(key)
            if not re.fullmatch(r'(?:[SED]R[PRXS]|[SED]RS|PRJ(?:NA|CA|EB|DB)|SAM(?:N|C|EA|D)|GSE|GSM|CRA|CRR|CRX|CRS)\d+',key):warnings.append(f'{d.get("id")}: nonstandard accession {key}')
        if d['status']=='public' and not d['accessions']:err(d,'public status requires an accession')
        for k in ('sample_count','run_count'):
            if d[k] is not None and (type(d[k])!=int or d[k]<0):err(d,f'{k} must be nonnegative integer')
        url(d,'additional_url')
    seen=set()
    for s in ss:
        if str(s['dataset_id']).lower() not in indexes['datasets']:err(s,'unknown dataset')
        if not s['sample_id'] or not s['run_accession']:err(s,'sample ID and run accession required')
        k=(str(s['dataset_id']).lower(),str(s['run_accession']).upper())
        if k in seen:err(s,'duplicate run in dataset')
        seen.add(k)
    cfg['hero_image']=normalize_image(cfg.get('hero_image'))
    if cfg.get('hero_image') and not image_path(cfg['hero_image']):errors.append('site.yml: invalid hero_image')
    for k in ('site_url','oauth_base_url'):
        if cfg.get(k) and (not valid_url(cfg[k]) or urlsplit(cfg[k]).path not in ('','/') or urlsplit(cfg[k]).query or urlsplit(cfg[k]).fragment):errors.append(f'site.yml: {k} must be HTTPS origin without path')
        if cfg.get(k):cfg[k]=cfg[k].rstrip('/')
    if errors:raise ValueError('\n'.join(errors))
    for w in warnings:print('WARNING:',w,file=sys.stderr)
    members=[m for m in ms if m['visible']]; publications=[p for p in ps if p['visible'] and p['status'] in ('published','preprint')]; datasets=[d for d in ds if d['visible'] and d['status']!='restricted']
    mid={m['id'].lower():m for m in members};did={d['id'].lower():d for d in datasets}
    for m in members:m.update(path='/people/'+m['id'].lower()+'/',role_label={'pi':'Principal Investigator','faculty':'Faculty','postdoc':'Postdoctoral Researcher','phd':'Ph.D. Student','master':"Master's Student"}[m['role']],publications=[])
    for d in datasets:d.update(path='/data/'+d['id'].lower()+'/',repositories=sorted(set(a['repository'] for a in d['accessions'])),publications=[],publication_titles=[],samples=[s for s in ss if str(s['dataset_id']).lower()==d['id'].lower()])
    publications.sort(key=lambda p:(-p['year'],p['title'].lower()))
    datasets.sort(key=lambda d:(d['origin']!='Original',d['title'].lower()))
    members.sort(key=lambda m:(m['display_order'],m['join_year'] or 0,m['name'].lower()))
    for p in publications:
        links=[]
        for link in p['dataset_links']:
            d=did.get(link['dataset_id'].lower())
            if not d:continue
            links.append({**link,'dataset':d});d['publications'].append({**link,'publication':p});d['publication_titles'].append(p['title'])
        p['dataset_links']=links;p['members']=[mid[id.lower()] for id in p['member_ids'] if id.lower() in mid];p['member_ids']=[m['id'] for m in p['members']];p['member_names']=[m['name'] for m in p['members']];p['path']='/publications/'+p['id'].lower()+'/'
        p['bibtex']='@article{'+p['id'].lower()+',\n'+',\n'.join('  '+k+' = {'+str(v).replace('{','').replace('}','')+'}' for k,v in [('title',p['title']),('author',p['authors'].replace('; ',' and ')),('journal',p['journal']),('year',p['year']),('doi',p['doi']),('volume',p['volume']),('number',p['issue']),('pages',p['pages'])] if v)+'\n}'
        for m in p['members']:m['publications'].append(p)
    for p in publications:
        others={l['publication']['id']:l['publication'] for link in p['dataset_links'] for l in link['dataset']['publications'] if l['publication']['id']!=p['id']};p['related']=sorted(others.values(),key=lambda x:-x['year'])
    return cfg,members,publications,datasets

def md(s):
    # Explicit allowlist; raw HTML and scripts never run in public biography/summary fields.
    return Markup(bleach.clean(mistune.create_markdown(escape=True)(str(s or '')),tags=['p','ul','ol','li','em','strong','a','h2','h3','h4','blockquote','code','pre','br'],attributes={'a':['href','title']},protocols=['https','mailto'],strip=True))

def tsv(path,fields,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(rows)

def exports(out,ms,ps,ds):
    dest=out/'metadata';
    dfields=['id','title','species','assays','cultivar','genotype','tissue','design','stage','platform','kit','reference_genome','sample_count','run_count','file_formats','origin','accessions','verification','additional_url','status','description']
    tsv(dest/'datasets.tsv',dfields,[{k:('; '.join(d[k]) if k in ('species','assays','file_formats') else json.dumps(d[k],ensure_ascii=False) if k=='accessions' else d[k]) for k in dfields} for d in ds])
    tsv(dest/'publications.tsv',['id','title','year','journal','doi','authors','species','status'],[{**p,'species':'; '.join(p['species'])} for p in ps])
    tsv(dest/'dataset_publication_map.tsv',['dataset_id','publication_id','relationship','sample_subset','notes'],[{'dataset_id':link['dataset']['id'],'publication_id':p['id'],'relationship':link['relationship'],'sample_subset':link.get('sample_subset',''),'notes':link.get('notes','')} for p in ps for link in p['dataset_links']])
    tsv(dest/'samples.tsv',SAMPLE_COLUMNS,[s for d in ds for s in d['samples']]);
    for d in ds:
        if d['samples']:tsv(dest/'samples'/(d['id'].lower()+'.tsv'),SAMPLE_COLUMNS,d['samples'])

def build(cfg,ms,ps,ds,preview,base,repo,oauth):
    out=ROOT/('_preview' if preview else '_jekyll');shutil.rmtree(out,ignore_errors=True);out.mkdir()
    shutil.copytree(ROOT/'assets',out/'assets',ignore=shutil.ignore_patterns('.gitkeep'))
    shutil.copytree(ROOT/'admin',out/'admin',ignore=shutil.ignore_patterns('config.template.yml'))
    cms=yaml.safe_load((ROOT/'admin/config.template.yml').read_text());
    if repo and not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo):raise ValueError('Invalid repository: expected OWNER/REPOSITORY')
    if oauth and (not valid_url(oauth) or urlsplit(oauth).path not in ('','/') or urlsplit(oauth).query or urlsplit(oauth).fragment):raise ValueError('Invalid OAuth base URL: expected HTTPS origin')
    cms['backend']['repo']=repo or 'OWNER/REPOSITORY';cms['backend']['base_url']=oauth.rstrip('/') if oauth else 'https://YOUR-OAUTH-WORKER.example.com';cms['site_url']=(cfg.get('site_url') or '')+base if cfg.get('site_url') else '';cms['public_folder']='/assets/uploads';cms['display_url']=cms['site_url'] or None
    (out/'admin/config.yml').write_text(yaml.safe_dump(cms,sort_keys=False,allow_unicode=True),encoding='utf8')
    (out/'admin/settings.js').write_text('window.MALAB_ADMIN_READY = '+json.dumps(bool(repo and oauth))+';\n')
    env=Environment(loader=FileSystemLoader(ROOT/'templates'),autoescape=select_autoescape(['html']),trim_blocks=True,lstrip_blocks=True);env.filters['md']=md
    shell_env=Environment(autoescape=True);shell=(ROOT/'_layouts/default.html').read_text();
    for name in ('head','header','footer'):shell=shell.replace('{% include '+name+'.html %}',(ROOT/'_includes'/(name+'.html')).read_text())
    shell=shell_env.from_string(shell);site={**cfg,'baseurl':base}
    if not preview:
        for k in ('_layouts','_includes'):shutil.copytree(ROOT/k,out/k)
        (out/'_config.yml').write_text(yaml.safe_dump({**cfg,'baseurl':base,'url':cfg.get('site_url') or '', 'markdown':'kramdown','exclude':[]},sort_keys=False),encoding='utf8')
    def page(path,title,template,**context):
        f=out/path.strip('/')/'index.html';f.parent.mkdir(parents=True,exist_ok=True)
        body=env.get_template(template).render(base=base,cfg=cfg,**context)
        # User text containing Liquid delimiters remains literal in generated pages.
        body=body.replace('{','&#123;').replace('}','&#125;')
        info={'title':title,'description':title+' | '+cfg['title'],'layout':'default'}
        f.write_text(shell.render(page=info,site=site,content=Markup(body)) if preview else '---\n'+yaml.safe_dump(info,allow_unicode=True)+'---\n'+body,encoding='utf8')
    active=[m for m in ms if m['status']=='active']; alumni=[m for m in ms if m['status']!='active']
    groups=[(label,[m for m in active if m['role']==role]) for role,label in ROLES.items()];groups=[g for g in groups if g[1]]
    ag=[]
    for year in sorted(set(m['graduation_year'] or 0 for m in alumni),reverse=True):ag.append((str(year) if year else 'Former members',[m for m in alumni if (m['graduation_year'] or 0)==year]))
    recent=sorted(ps,key=lambda p:(not p['featured'],-p['year']))[:3]
    page('/','Home','home.html',stats=[(len(active),'Current members'),(len(alumni),'Alumni'),(len(ps),'Publications'),(len(ds),'Data resources')],recent=recent)
    limit=4
    for path,title,intro,full_groups in [('/people/','People','Meet the faculty, postdoctoral researchers and students of MaLab.',groups),('/people/alumni/','Alumni','Former members and graduates of our laboratory.',ag)]:
        full_path=path+'all/'
        counts={label:len(items) for label,items in full_groups}
        page(path,title,'people.html',heading=title,intro=intro,groups=[(label,items[:limit]) for label,items in full_groups],overview=True,counts=counts,all_path=full_path,overview_path=path)
        page(full_path,'All '+title,'people.html',heading='All '+title,intro=intro,groups=full_groups,overview=False,counts=counts,all_path=full_path,overview_path=path)
    for m in ms:page(m['path'],m['name'],'member.html',m=m)
    years=sorted(set(p['year'] for p in ps),reverse=True)
    page('/publications/','Publications','publications.html',pub_groups=[(y,[p for p in ps if p['year']==y]) for y in years],years=years,members=ms,pub_species=sorted(set(x for p in ps for x in p['species'])))
    for p in ps:page(p['path'],p['title'],'publication.html',p=p)
    page('/data/','Data','data.html',datasets=ds,species=sorted(set(x for d in ds for x in d['species'])),assays=sorted(set(x for d in ds for x in d['assays'])),origins=sorted(set(d['origin'] for d in ds)),repositories=sorted(set(x for d in ds for x in d['repositories'])))
    for d in ds:page(d['path'],d['title'],'dataset.html',d=d,sample_columns=[x for x in SAMPLE_COLUMNS if any(s.get(x) for s in d['samples'])])
    exports(out,ms,ps,ds)
    (out/'admin/record-index.json').write_text(json.dumps({'members':[{k:m.get(k,'') for k in ('id','name','name_zh','email')} for m in ms], 'publications':[{k:p.get(k,'') for k in ('id','doi','title')} for p in ps]},ensure_ascii=False),encoding='utf8')
    print(f'{out}: {len(ms)} members, {len(ps)} publications, {len(ds)} datasets, {sum(len(d["samples"]) for d in ds)} sample runs, {sum(len(p["dataset_links"]) for p in ps)} links')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');ap.add_argument('--validate-only',action='store_true');ap.add_argument('--baseurl',default=os.environ.get('PAGES_BASE_PATH',''));ap.add_argument('--repo',default=os.environ.get('GITHUB_REPOSITORY',''));ap.add_argument('--oauth',default=os.environ.get('OAUTH_BASE_URL',''));a=ap.parse_args()
    if a.baseurl and (not re.fullmatch(r'/[A-Za-z0-9._-]+',a.baseurl) or '..' in a.baseurl):raise SystemExit('Invalid baseurl: use /repository or empty')
    try:
        cfg,ms,ps,ds=load()
        if not a.validate_only:build(cfg,ms,ps,ds,a.preview,a.baseurl,a.repo or cfg.get('repository'),a.oauth or cfg.get('oauth_base_url'))
        else:print('Content validation passed.')
    except (ValueError,KeyError,TypeError) as e:sys.exit(str(e))
if __name__=='__main__':main()
