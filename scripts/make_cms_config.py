from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
def f(name, label=None, widget='string', required=False, **kw):return dict(name=name,label=label or name.replace('_',' ').title(),widget=widget,required=required,**kw)
def sel(n,opts,default=None,**kw):return f(n,widget='select',required=True,options=opts,**({'default':default} if default is not None else {}),**kw)
def ls(n,label=None,**kw):return f(n,label,widget='list',**kw)
def num(n,required=False,**kw):return f(n,widget='number',required=required,value_type='int',**kw)
def relation(n,collection,display,**kw):return f(n,widget='relation',collection=collection,search_fields=['id',display],value_field='id',display_fields=[display,'id'],**kw)
def ident(prefix):return f('id','Permanent ID (automatic)',widget='uuid',required=True,prefix=prefix,read_only=True,pattern=['^[A-Za-z0-9][A-Za-z0-9-]{1,79}$','Use 2–80 letters, digits and hyphens'],hint='Generated automatically. Existing IDs are preserved; no manual input needed.')
def vis():return f('visible','Display on website (public content only)',widget='boolean',default=True,required=True)
def coll(name,label,fields,summary,identifier='id'):
    return dict(name=name,label=label,folder='content/'+name,create=True,delete=False,publish=False,extension='yml',format='yaml',identifier_field=identifier,slug='{{slug}}',summary=summary,fields=fields)
member=coll('members','Members & Alumni',[ident('member-'),f('name','English name',required=True),f('name_zh','中文姓名'),sel('role',[{'label':l,'value':v} for v,l in [('pi','Principal Investigator'),('faculty','Faculty'),('postdoc','Postdoctoral Researcher'),('phd','Ph.D. Student'),('master',"Master's Student")]],'phd'),f('title','Academic title'),sel('status',['active','graduated','departed'],'active'),num('join_year'),num('graduation_year'),f('degree'),f('current_affiliation'),f('current_position'),f('image','Portrait (required)',widget='image',required=True,choose_url=False,hint='Upload a JPG, PNG or WebP photo approved for public display; recommended 800 × 1000 px.'),ls('research_interests'),f('email','Public email'),f('orcid_url'),f('github_url','Public GitHub profile URL',hint='https://github.com/username'),f('scholar_url'),f('website_url'),f('biography',widget='markdown'),num('display_order',default=100),vis()], '{{name}} · {{role}} · {{status}}')
member['view_filters']=[dict(label='Current members',field='status',pattern='active'),dict(label='Alumni / graduates',field='status',pattern='graduated|departed')]
pub=coll('publications','Publications',[ident('pub-'),f('doi','DOI (use the import assistant to fetch metadata)',hint='Optional for works without DOI. Open /admin/import.html to fetch title, authors and journal.'),f('title',required=True),f('authors','Authors (separate by semicolon)',widget='text'),f('journal',required=True),num('year',True),f('volume'),f('issue'),f('pages'),sel('status',['published','preprint','accepted'],'published'),relation('member_ids','members','name',multiple=True),ls('species'),ls('tags'),ls('dataset_links',label='Associated datasets',fields=[relation('dataset_id','datasets','title',required=True),sel('relationship',['Original','Reused','Derived'],'Original'),f('sample_subset'),f('notes')]),f('code_url'),f('pdf_url'),f('abstract','Abstract / editorial summary',widget='markdown',required=True,hint='Use your own summary, or a publisher/author abstract that you have permission to republish.'),sel('abstract_kind',[{'label':'Editorial summary (paraphrased)','value':'summary'},{'label':'Authorized original abstract','value':'authorized'}],'summary'),f('abstract_source','Abstract source URL',hint='Link to the article or PubMed record'),f('summary','Legacy research summary (optional)',widget='markdown'),f('featured',widget='boolean',default=False),vis()], '{{year}} · {{title}}')
dataset=coll('datasets','Data resources',[ident('dataset-'),f('title',required=True),ls('species',required=True),ls('assays','Sequencing technologies',required=True),f('cultivar'),f('genotype'),f('tissue'),f('design','Experimental design',widget='text'),f('stage'),f('platform'),f('kit','Sequencing kit / chemistry'),f('reference_genome'),num('sample_count'),num('run_count'),ls('file_formats'),sel('origin',['Original','Reused','Derived'],'Original'),f('description',widget='text',required=True),ls('accessions',fields=[f('repository',required=True),f('accession',required=True),f('url',required=True),f('note')]),f('verification',widget='text'),f('additional_url'),sel('status',['public','pending','restricted'],'pending'),vis()], '{{id}} · {{title}}')
sample=coll('samples','Sample / Run metadata',[ident('sample-'),relation('dataset_id','datasets','title',required=True),f('sample_id',required=True),f('run_accession',required=True)]+[f(k) for k in ['species','cultivar','genotype','tissue','treatment','biological_replicate','library_type','biosample','experiment_accession','platform','file_format','notes']], '{{dataset_id}} · {{run_accession}}')
settings=dict(name='settings',label='Website settings',delete=False,publish=False,files=[dict(name='site',label='Home & lab information',file='site.yml',fields=[f('title',required=True),f('institution',required=True),f('tagline',required=True),f('intro',widget='text',required=True),ls('research',fields=[f('title',required=True),f('description',widget='text',required=True)]),f('contact_email'),f('hero_image',widget='image',choose_url=False),f('repository',hint='OWNER/REPOSITORY'),f('site_url',hint='Origin only, no trailing slash or project path'),f('oauth_base_url')])])
config=dict(backend=dict(name='github',repo='OWNER/REPOSITORY',branch='main',base_url='https://YOUR-OAUTH-WORKER.example.com',auth_endpoint='auth',open_authoring=False),publish_mode='editorial_workflow',media_folder='assets/uploads',public_folder='/assets/uploads',show_preview_links=False,editor=dict(preview=False),collections=[member,pub,dataset,sample,settings])
# Bilingual UI only; persisted field names and option values remain unchanged.
ZH = {
'id':'永久编号（自动生成）','name':'英文姓名','name_zh':'中文姓名','role':'成员类别','title':'标题 / 名称','status':'状态','join_year':'入组年份','graduation_year':'实际毕业年份','expected_graduation_year':'预计毕业年份','degree':'学位','current_affiliation':'当前单位','current_position':'当前职位','image':'个人照片','research_interests':'研究方向','email':'公开邮箱','orcid_url':'ORCID 链接','github_url':'GitHub 主页','scholar_url':'Google Scholar 主页','website_url':'个人网站','biography':'个人简介','display_order':'展示顺序','visible':'公开展示','doi':'论文 DOI','authors':'作者名单','journal':'期刊名称','year':'发表年份','volume':'卷号','issue':'期号','pages':'页码或文章编号','member_ids':'关联实验室成员','species':'物种','tags':'研究关键词','dataset_links':'关联数据资源','dataset_id':'关联数据集','relationship':'数据使用关系','sample_subset':'使用的样品子集','notes':'备注','code_url':'代码链接','pdf_url':'合法公开的 PDF 链接','abstract':'摘要或研究简介','abstract_kind':'摘要类型','abstract_source':'摘要来源链接','summary':'旧版研究简介','featured':'首页代表性成果','assays':'测序技术','cultivar':'品种 / 生态型','genotype':'基因型','tissue':'组织','design':'实验设计及处理条件','stage':'发育时期','platform':'测序平台','kit':'测序试剂盒 / 化学版本','reference_genome':'参考基因组及版本','sample_count':'样品数量','run_count':'测序运行数量','file_formats':'文件格式','origin':'数据来源','description':'介绍','accessions':'数据库登录号列表','repository':'仓库或数据库','accession':'数据库登录号','url':'访问链接','note':'备注','verification':'核实说明','additional_url':'其他资源链接','sample_id':'实验样品编号','run_accession':'测序 Run 登录号','treatment':'处理条件','biological_replicate':'生物学重复','library_type':'文库类型','biosample':'BioSample 登录号','experiment_accession':'Experiment 登录号','file_format':'文件格式','institution':'所属单位','tagline':'网站副标题','intro':'实验室简介','research':'研究方向','contact_email':'实验室公开邮箱','hero_image':'首页图片','site_url':'网站域名','oauth_base_url':'OAuth 代理地址'}
HINT = {
'id':'系统自动生成，已有编号不变，无需手填。','name':'填写英文全名，与论文署名尽量一致。','name_zh':'可选；填写真实中文姓名。','role':'选择实际身份；毕业生保留原学生类别。', 'status':'在读 / 在职选 Active，毕业选 Graduated，其他离组选 Departed。','join_year':'学生必填，四位年份，如 2023。','graduation_year':'仅已毕业学生填写实际毕业年份；在读不填。','expected_graduation_year':'仅在读学生可选，预计年份不是实际毕业年份。','degree':'已毕业学生必填，如 PhD / MSc。','current_affiliation':'可选，毕业去向或当前公开单位。','current_position':'可选，当前公开职位。','image':'必须上传获准公开的 JPG、PNG 或 WebP；可用上方照片工具自动生成安全文件名。','research_interests':'英文关键词，多个关键词用英文逗号分隔。','email':'仅填写获准公开的邮箱。','github_url':'填写完整链接，如 https://github.com/username。','biography':'建议使用英文；支持 Markdown。','display_order':'默认 100；数字越小越靠前，同值自动排序。','visible':'开启后可在网站展示。公开仓库中的草稿也可被看到，请勿填入保密内容。','doi':'通过 DOI 导入助手查询后，可直接打开已预填的新增文章表单；也可手工录入。','authors':'保持论文作者顺序，使用英文分号分隔。','year':'四位正式发表年份。','member_ids':'通过英文名、中文名或邮箱搜索并选择已发布成员，无需记忆 ID。','dataset_id':'通过标题或 accession 搜索已发布数据集，无需输入 ID。','dataset_links':'同一篇文章可关联多个数据集，选择原始、复用或衍生关系。','abstract':'填写自行撰写的英文研究简介，或获得转载授权的原始摘要。','abstract_kind':'根据实际摘要来源选择，不将编辑性简介冒充原文。','abstract_source':'原始文章或 PubMed 的 HTTPS 链接。','pdf_url':'仅提供合法公开的 PDF 链接。','species':'填写物种学名；多个物种用英文逗号分隔。','accessions':'可添加多个 NCBI 或 GSA 登录号；确保链接与编号对应。','sample_count':'非负整数；未知留空。','run_count':'非负整数；未知留空。','site_url':'仅填写 HTTPS 域名，不包含仓库路径及末尾斜杠。','oauth_base_url':'已配置的 Worker HTTPS 地址，无需日常修改。','repository':'GitHub 仓库填写 OWNER/REPOSITORY；一般不修改。','hero_image':'上传获准公开的首页图片。','verification':'记录数据来源、登录号核实情况及尚未确认的信息。'}
OPT={'pi':'实验室负责人','faculty':'其他教师','postdoc':'博士后','phd':'博士生','master':'硕士生','active':'在读 / 在职','graduated':'已毕业','departed':'已离组','published':'正式发表','preprint':'预印本','accepted':'已接收未发表','Original':'自主产生','Reused':'复用公共数据','Derived':'衍生数据','public':'已公开','pending':'待核实 / 待公开','restricted':'受限','summary':'编辑性简介','authorized':'获授权原始摘要'}
config['slug']=dict(encoding='unicode',clean_accents=True,sanitize_replacement='-')
# Explicit collection labels, summaries and search fields.
for c,label in zip(config['collections'],['成员与毕业生','发表文章','测序数据资源','样品及测序 Run','网站设置']):c['label']+='（'+label+'）'
member['view_filters']=[dict(label='Current members（在读 / 在职）',field='status',pattern='^active$'),dict(label='Alumni（毕业及离组）',field='status',pattern='^(graduated|departed)$')]
member['summary']='{{name}} · {{name_zh}} · {{role}} · {{status}}'
dataset['summary']='{{title}}'
for fld in member['fields']:
    if fld['name']=='graduation_year':fld['widget']='malab_year'
    if fld['name']=='image':fld['pattern']=[r'^/?assets/(?:images|uploads)/.+\.(?:[Jj][Pp][Ee]?[Gg]|[Pp][Nn][Gg]|[Ww][Ee][Bb][Pp])$', '请选择 assets/images 或 assets/uploads 中的 JPG、PNG、WebP 照片。']
member['fields'].insert(next(i for i,x in enumerate(member['fields']) if x['name']=='graduation_year')+1, f('expected_graduation_year','Expected graduation year',widget='malab_year'))
for fld in pub['fields']:
    if fld['name']=='member_ids':fld.update(search_fields=['name','name_zh','email','id'],display_fields=['name','name_zh'])
    if fld['name']=='dataset_links':
        fld['default']=[]
        fld['fields'][0].update(search_fields=['title','accessions.*.accession','id'],display_fields=['title','id'])
for fld in sample['fields']:
    if fld['name']=='dataset_id':fld.update(search_fields=['title','accessions.*.accession','id'],display_fields=['title','id'])
for fld in dataset['fields']:
    if fld['name']=='accessions':fld['default']=[]
    if fld['name'] in ('sample_count','run_count'):fld['min']=0
# Validate the form before saving, while retaining the existing data schema.
for fld in member['fields']:
    if fld['name'] in ('name','email'):fld['widget']='malab_member_text'
    if fld['name']=='degree':fld['widget']='malab_degree'
    if fld['name']=='join_year':fld['widget']='malab_year'
for fld in pub['fields']:
    if fld['name']=='doi':fld['widget']='malab_doi'
    if fld['name'] in ('title','journal'):fld['required']=True
    if fld['name']=='year':fld.update(min=1900,max=2100)
for c in config['collections']:
    # Apply labels and useful Chinese hints recursively, including nested list fields.
    def translate(fields,context):
        for fld in fields:
            n=fld['name']; zh=ZH[n]
            if n=='title':zh={'members':'职称','publications':'论文标题','datasets':'数据集名称','settings':'名称 / 标题'}.get(context,zh)
            if n=='repository':zh='数据库名称' if context=='datasets' else 'GitHub 仓库'
            if n=='name_zh':fld['label']='Chinese name（中文姓名）'
            else:fld['label']+='（'+zh+'）'
            fld['hint']=HINT.get(n, f'请填写{zh}；'+('必填。' if fld.get('required') else '可选，未知可留空。'))
            if n=='status' and context=='publications':fld['hint']='正式发表选 Published，已公开预印本选 Preprint；未发表的 Accepted 不得公开展示。'
            if n=='status' and context=='datasets':fld['hint']='Public 表示已公开且有数据库链接；Pending 为待核实；Restricted 不得公开展示。'
            if n=='repository' and context=='datasets':fld['hint']='例如 NCBI SRA、NCBI GEO 或 GSA。'
            if fld.get('pattern') and n=='id':fld['pattern'][1]+='（仅允许英文字母、数字和连字符）'
            if fld.get('options'):
                fld['options']=[dict(value=x['value'],label=x['label']+'（'+OPT.get(x['value'],x['value'])+'）') if isinstance(x,dict) else dict(value=x,label=x+'（'+OPT.get(x,x)+'）') for x in fld['options']]
            if fld.get('fields'):translate(fld['fields'],context)
    translate(c.get('fields',[]),c['name'])
    for file in c.get('files',[]):file['label']+='（首页与实验室信息）';translate(file['fields'],c['name'])
(ROOT/'admin/config.template.yml').write_text(yaml.safe_dump(config,sort_keys=False,allow_unicode=True),encoding='utf8')
