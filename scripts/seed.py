#!/usr/bin/env python3
"""Import the previous catalog once; existing IDs are never overwritten unless --replace is passed."""
import argparse,csv, pathlib, yaml
ROOT=pathlib.Path(__file__).resolve().parents[1]
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))
def split(s):return [i.strip() for i in (s or '').split(';') if i.strip()]
def put(folder,record,replace):
    path=ROOT/'content'/folder/(record['id'].lower()+'.yml')
    if path.exists() and not replace: raise SystemExit(f'{path} exists; use --replace only for deliberate re-import')
    path.write_text(yaml.safe_dump(record,sort_keys=False,allow_unicode=True,width=110),encoding='utf-8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('catalog',type=pathlib.Path);ap.add_argument('--replace',action='store_true');a=ap.parse_args(); src=a.catalog/'metadata'
    maps=read(src/'dataset_publication_map.tsv')
    species={'Arabidopsis':'Arabidopsis thaliana','maize':'Zea mays','Maize':'Zea mays','Wheat':'Triticum aestivum','Wolfberry':'Lycium barbarum','rice':'Oryza sativa','Multiple plant species':'Multiple species'}
    assaymap={'PacBio Iso-Seq':'Iso-Seq','Illumina RNA-seq':'RNA-seq','Illumina HiSeq X Ten RNA-seq':'RNA-seq','m6A-seq (IP/input)':'m6A-seq','Affymetrix ATH1 microarray':'Microarray'}
    for p in read(src/'publications.tsv'):
        id=p['publication_id']; links=[{'dataset_id':r['dataset_id'],'relationship':r['relationship'],'sample_subset':'' if r['sample_subset']=='Not curated' else r['sample_subset'],'notes':r['notes']} for r in maps if r['publication_id']==id]
        put('publications',dict(id=id,title=p['title'],year=int(p['year']),journal=p['journal'],doi=p['doi'],authors='',member_ids=[],species=[species.get(x,x) for x in split(p['species'])],tags=[],status='published',visible=True,featured=id in ('PUB-008','PUB-007'),dataset_links=links,code_url={'PUB-006':'https://github.com/cma2015/Wolfberry_m6A','PUB-008':'https://github.com/cma2015/PanGraphRNA'}.get(id,''),summary=''),a.replace)
    for d in read(src/'datasets.tsv'):
        acc=split(d['accession']); urls=split(d['data_url']); assert len(acc)==len(urls),d['dataset_id']
        records=[dict(repository=d['repository'],accession=x,url=u,note='') for x,u in zip(acc,urls)]
        extra=d['additional_resource'];
        if d['dataset_id']=='At-RNA-001':records.append(dict(repository='CNCB BioProject',accession='PRJCA058957',url=extra,note='Parent BioProject'));extra=''
        put('datasets',dict(id=d['dataset_id'],title=d['title'],species=split(d['species']),assays=[assaymap.get(x,x) for x in split(d['assay'])],cultivar=d['cultivar_or_accession'],tissue=d['tissue'],design=d['experimental_design'],origin=d['origin'],description=d['description'],accessions=records,verification=d['verification'],additional_url=extra,status='public' if records else 'pending',visible=True,platform='Illumina HiSeq X Ten' if d['dataset_id']=='At-RNA-001' else '',file_formats=['FASTQ'] if d['dataset_id']=='At-RNA-001' else [],sample_count=4 if d['dataset_id']=='At-RNA-001' else None,run_count=4 if d['dataset_id']=='At-RNA-001' else None),a.replace)
    samples=read(src/'samples.tsv')
    for s in samples:
        put('samples',dict(id=s['run_accession'],**s),a.replace)
if __name__=='__main__':main()
