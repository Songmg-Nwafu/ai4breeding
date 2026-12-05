import contextlib,io,json,pathlib,sys,unittest,yaml
import test_content
import build

class AdminV12Tests(unittest.TestCase):
    setUp=test_content.ContentTests.setUp
    tearDown=test_content.ContentTests.tearDown
    put=test_content.ContentTests.put
    def member(self,**kw):
        return {'id':'member-12345678-1234-4234-8234-123456789abc','name':'Example','role':'phd','status':'active','join_year':2022,'image':'assets/uploads/test.png',**kw}
    def test_expected_year(self):
        self.put('members',self.member(expected_graduation_year=2027));_,ms,_,_=build.load();self.assertEqual(ms[0]['expected_graduation_year'],2027)
        self.put('members',self.member(expected_graduation_year=2027,status='graduated',graduation_year=2026,degree='PhD'))
        with self.assertRaisesRegex(ValueError,'expected_graduation_year is only'):build.load()
    def test_unicode_portrait_and_traversal(self):
        photo='assets/uploads/个人 照片(1).PNG';(build.ROOT/photo).write_bytes((build.ROOT/'assets/uploads/test.png').read_bytes())
        self.put('members',self.member(image='/'+photo));_,ms,_,_=build.load();self.assertEqual(ms[0]['image'],photo)
        self.put('members',self.member(image='assets/uploads/%E4%B8%AA%E4%BA%BA%20%E7%85%A7%E7%89%87%281%29.PNG'));_,ms,_,_=build.load();self.assertEqual(ms[0]['image'],photo)
        self.assertFalse(build.image_path('assets/uploads/../uploads/test.png'))
        self.assertFalse(build.image_path('assets/uploads/missing.png'))
        self.assertFalse(build.image_path('assets/uploads/test.png?query'))
    def test_duplicate_member_warning(self):
        self.put('members',self.member(email='Example@example.org'))
        self.put('members',self.member(id='member-other',name='Other',email='example@example.org'))
        out=io.StringIO()
        with contextlib.redirect_stderr(out):_,ms,_,_=build.load()
        self.assertEqual(len(ms),2);self.assertIn('possible duplicate member (email)',out.getvalue())
    def test_bilingual_config(self):
        config=yaml.safe_load((self.old/'admin/config.template.yml').read_text())
        def walk(fields):
            for f in fields:
                self.assertRegex(f['label'],r'[\u4e00-\u9fff]');self.assertRegex(f['hint'],r'[\u4e00-\u9fff]')
                if f.get('fields'):walk(f['fields'])
        for c in config['collections']:
            walk(c.get('fields',[]))
            for file in c.get('files',[]):walk(file['fields'])
            if 'folder' in c:
                ident=c['fields'][0];self.assertEqual(ident['widget'],'uuid');self.assertTrue(ident['read_only'])
        self.assertEqual(config['publish_mode'],'editorial_workflow')
