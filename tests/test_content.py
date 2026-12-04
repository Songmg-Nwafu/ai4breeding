import unittest,sys,tempfile,shutil,pathlib,yaml,base64
from bs4 import BeautifulSoup
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import build
class ContentTests(unittest.TestCase):
    def setUp(self):
        self.old=build.ROOT;self.tmp=tempfile.TemporaryDirectory();build.ROOT=pathlib.Path(self.tmp.name);(build.ROOT/'site.yml').write_text('title: Fixture\n')
        for folder in build.DEFAULTS:(build.ROOT/'content'/folder).mkdir(parents=True)
        (build.ROOT/'assets/uploads').mkdir(parents=True)
        (build.ROOT/'assets/uploads/test.png').write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR9sAAAAASUVORK5CYII='))
        for id in ('Ta-HYB-001','At-RNA-001'):
            self.put('datasets',{'id':id,'title':id,'species':['Test species'],'assays':['RNA-seq'],'origin':'Original','description':'Fixture only','status':'pending','visible':True})
        self.put('publications',{'id':'PUB-003','title':'Fixture one','year':2020,'journal':'Fixture journal','doi':'10.9999/fixture1','authors':'Fixture Author','dataset_links':[{'dataset_id':'Ta-HYB-001','relationship':'Original'}]})
        self.put('publications',{'id':'PUB-008','title':'Fixture two','year':2026,'journal':'Fixture journal','doi':'10.9999/fixture2','authors':'Fixture Author','dataset_links':[{'dataset_id':'At-RNA-001','relationship':'Original'}]})
        self.put('samples',{'id':'CRR000000','dataset_id':'At-RNA-001','sample_id':'Fixture sample','run_accession':'CRR000000'})
    def tearDown(self):build.ROOT=self.old;self.tmp.cleanup()
    def put(self,folder,record):
        p=build.ROOT/'content'/folder/(record['id'].lower()+'.yml');p.write_text(yaml.safe_dump(record));return p
    def test_seed_links(self):
        _,m,p,d=build.load();self.assertEqual(len(p),2);self.assertEqual(len(d),2);self.assertEqual(sum(len(x['samples']) for x in d),1)
        for x in p:
            for link in x['dataset_links']:self.assertIn(x['id'],[z['publication']['id'] for z in link['dataset']['publications']])
    def test_graduation_and_reuse(self):
        m={'id':'member-test','name':'Test Only','role':'phd','status':'active','join_year':2022,'visible':True,'image':'assets/uploads/test.png'};self.put('members',m)
        p=build.ROOT/'content/publications/pub-008.yml';r=yaml.safe_load(p.read_text());r['member_ids']=[m['id']];r['dataset_links'].append({'dataset_id':'Ta-HYB-001','relationship':'Reused'});p.write_text(yaml.safe_dump(r));_,ms,ps,ds=build.load();self.assertEqual(ms[0]['status'],'active');path=ms[0]['path'];self.assertEqual(len(ms[0]['publications']),1);self.assertEqual(len(next(x for x in ds if x['id']=='Ta-HYB-001')['publications']),2)
        self.put('members',{**m,'status':'graduated','graduation_year':2026,'degree':'PhD'});_,ms,ps,ds=build.load();self.assertEqual(ms[0]['path'],path);self.assertEqual(ms[0]['status'],'graduated');self.assertEqual(len(ms[0]['publications']),1)
    def test_invalid_reference(self):
        p=build.ROOT/'content/publications/pub-008.yml';r=yaml.safe_load(p.read_text());r['member_ids']=['nonexistent'];p.write_text(yaml.safe_dump(r));
        with self.assertRaisesRegex(ValueError,'unknown member'):build.load()
    def test_graduation_without_year(self):
        self.put('members',{'id':'member-test','name':'Test Only','role':'phd','status':'graduated','join_year':2022,'degree':'PhD','image':'assets/uploads/test.png'})
        with self.assertRaisesRegex(ValueError,'graduation_year required'):build.load()
    def test_duplicate_doi(self):
        p=build.ROOT/'content/publications/pub-008.yml';r=yaml.safe_load(p.read_text());self.put('publications',{**r,'id':'PUB-TEST'})
        with self.assertRaisesRegex(ValueError,'duplicate DOI'):build.load()
    def test_hidden_records(self):
        d=build.ROOT/'content/datasets/at-rna-001.yml';r=yaml.safe_load(d.read_text());r['visible']=False;d.write_text(yaml.safe_dump(r));_,_,ps,ds=build.load();self.assertNotIn('At-RNA-001',[d['id'] for d in ds]);self.assertFalse(any(l['dataset']['id']=='At-RNA-001' for p in ps for l in p['dataset_links']))
    def test_markdown_sanitized(self):self.assertNotIn('<script>',str(build.md('<script>alert(1)</script>')))

    def test_required_portrait(self):
        r={'id':'member-test','name':'Test Only','role':'faculty','visible':True}
        self.put('members',r)
        with self.assertRaisesRegex(ValueError,'portrait required'):build.load()
        self.put('members',{**r,'image':'assets/uploads/missing.png'})
        with self.assertRaisesRegex(ValueError,'portrait must be an existing'):build.load()
        self.put('members',{**r,'image':'/assets/uploads/test.png'})
        _,ms,_,_=build.load();self.assertEqual(ms[0]['image'],'assets/uploads/test.png')
    def test_render_member_overview_contact_and_abstract(self):
        for folder in ('templates','_layouts','_includes','admin'):
            shutil.copytree(self.old/folder,build.ROOT/folder)
        shutil.copytree(self.old/'assets',build.ROOT/'assets',dirs_exist_ok=True)
        (build.ROOT/'site.yml').write_text((self.old/'site.yml').read_text())
        for i in range(6):
            self.put('members',{'id':f'member-test-{i}','name':f'Fixture {i}','role':'phd','join_year':2022,'image':'/assets/uploads/test.png','email':'fixture@example.org','github_url':'https://github.com/example','status':'active'})
        f=build.ROOT/'content/publications/pub-008.yml';r=yaml.safe_load(f.read_text());r.update(member_ids=['member-test-5'],abstract='A test abstract.',abstract_source='https://example.org/paper');f.write_text(yaml.safe_dump(r))
        cfg,ms,ps,ds=build.load();build.build(cfg,ms,ps,ds,True,'','', '')
        out=build.ROOT/'_preview'
        def soup(path):return BeautifulSoup((out/path).read_text(),'html.parser')
        self.assertEqual(len(soup('people/index.html').select('.person-card')),4)
        self.assertEqual(len(soup('people/all/index.html').select('.person-card')),6)
        profile=soup('people/member-test-5/index.html')
        self.assertTrue(profile.select_one('a[href="mailto:fixture@example.org"]'))
        self.assertTrue(profile.select_one('a[href="https://github.com/example"]'))
        self.assertTrue(profile.select_one('a[href="/publications/pub-008/"]'))
        self.assertIn('A test abstract.',soup('publications/pub-008/index.html').select_one('.abstract').get_text())
        self.assertTrue(profile.select_one('img[src="/assets/uploads/test.png"]'))
