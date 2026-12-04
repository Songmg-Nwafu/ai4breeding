# MaLab 网站管理与内容维护

登录 `https://你的实际网站/admin/`，使用有权限的 GitHub 账号。日常只需要填写表单，不需要修改 HTML。所有更新经 GitHub PR 审核，再自动发布。正式成员名单尚未提供，初始成员页面为空，而不是编造示例成员。

## 1. 添加老师、博士后或学生

Members & Alumni → New。永久 ID 如 `member-001`，由管理员分配，不能因姓名、身份或毕业而改变。不同成员不能重用 ID。

角色：`pi` 实验室负责人；`faculty` 其他教师；`postdoc` 博士后；`phd` 博士生；`master` 硕士生。输入英文姓名、中文姓名、职称、入组年份（学生必填）、研究方向、经授权公开的照片、个人简介、公开邮箱及 ORCID/GitHub 等链接。`status=active`，`visible=true`；`display_order` 越小越靠前。照片为必填项，点击 Portrait 上传 JPG、PNG 或 WebP（建议 800×1000 像素），必须取得本人公开授权。缺失照片或文件路径无效将阻止公开成员发布。保存草稿、提交审核并合并。

也可以在 GitHub 新建 `content/members/member-001.yml`，参考以下结构（以下纯示例，勿将占位姓名发布）：

```yaml
id: member-001
name: Example Name
name_zh: 示例姓名
role: phd
title: Ph.D. Student
status: active
join_year: 2024
degree: PhD
image: assets/uploads/member-001.jpg
research_interests:
  - Plant RNA modifications
  - Bioinformatics
biography: A short approved biography.
visible: true
display_order: 100
```

没有图片就省略 image。图片建议 JPG/WebP，约 400×500–800×1000，避免上传超大原图。

## 2. 学生毕业或人员离组

Members & Alumni → 搜索该成员 → Edit。保留原 `id`、`role`、入组年份与既往文章关系。

- 毕业：`status: graduated`，必须填写 `graduation_year` 和 `degree`，可选填写 `current_affiliation`、`current_position`。
- 离组但不是毕业：`status: departed`，不要求学位或毕业年。
- 若不再希望公开个人信息，设置 `visible: false` 并审核；公开 Git 历史仍可能包含以前的信息，不能用此字段保密。

发布后，当前成员列表自动移除该人；`/people/alumni/` 自动按毕业年份归档；`/people/member-001/` 不变，发表文章关联仍保留。CMS 中通过状态筛选管理 Alumni；并未另设一个自定义毕业按钮，直接编辑状态即可完成归档。对于同一成员后续学位转换，更新 role 并保留个人 ID；如需多个学位阶段历史，需后续扩展履历字段。

## 3. 添加文章

先到后台的 DOI import assistant（`/admin/import.html`），输入 DOI 并点击 Fetch metadata；从 Crossref 获取 title、authors、journal、year、volume、issue、pages；核对后复制至 Publications → New 的对应字段。助手不直接写入 GitHub，避免未经审核覆盖。也可手动填写（无 DOI 的公开成果允许省略 DOI）。命令行可直接新建或补充记录，见下方。

选择 `member_ids`（只选确认为实验室成员的作者，而非论文所有作者）；选择 Associated datasets，指定 Original、Reused 或 Derived，记录使用的样品子集。支持多个成员和数据集。添加 Code / PDF（仅合法公开链接）和自行撰写的 Abstract / editorial summary（或已获授权的原文摘要），可将 featured 打开使其在首页优先展示。论文只有一份记录，其个人主页及数据集页面的反向关系自动生成。正式出版年采用卷期年份，在线优先发表年可能不同。

命令行自动导入：

```bash
# 仅获取并打印，不写入
python scripts/fetch_publications.py --doi 10.1111/jipb.70231
# 新文章示例：把 DOI 和编号换成真实且未登记的值
python scripts/fetch_publications.py --doi 10.xxxx/your-paper --id PUB-009 --write
# 更新现有记录缺失的 bibliographic 字段，不覆盖已有值
python scripts/fetch_publications.py --all --write
```

Crossref 可能不可访问或返回错误，使用手工录入作为备用。命令行写入后仍需通过 GitHub PR 发布。当前 CMS DOI 助手为复制字段流程，未定制自动填充原生 CMS 表单。

## 4. 添加测序数据及样品

Data resources → New，设置永久 `id`，如 `Ta-DRS-001`。填写物种学名、品种、基因型、组织、处理、发育时期、测序技术、平台、试剂盒、样品数、run 数、参考基因组、文件格式及简要介绍。来源 `Original` 自主产生，`Reused` 外部复用，`Derived` 衍生数据。

Accessions 可重复添加：每条保存 Repository、Accession、HTTPS URL 和备注。一个数据集可能有多个 BioProject/SRA/GSA Study。只有确认已公开的 archive 才设 `status: public`；公开文章已有报道但 accession 未知可使用 `pending`，页面会显示待确认，不允许虚构登录号。未公开项目不要写进公开仓库。

Sample / Run metadata → New，选择数据集并填写 sample_id、BioSample、Experiment、Run accession、重复、文库和平台。每个 Run 一条记录。m6A-seq 的 IP/Input、DRS 的 RNA002/RNA004、POD5/FAST5/FASTQ 应明确记录。默认按 dataset_id 生成样品表和 TSV。

文章与数据的关系在 Publications 维护；数据详情页自动显示所有关联文章，不需重复修改。添加共享数据时选择现有 ID，不新建相同数据集。

## 5. 管理首页、内容审核与元数据导出

Website settings → Home & lab information，修改实验室名称、简介、研究方向、已获授权公开的照片和邮箱。仓库及 OAuth 参数原则上由 Owner 设置。提交后统计量自动计算。

审核：每次修改保存为草稿，移入 In Review，在 GitHub PR 页面检查 diff 和 Actions `validate`；审核批准后合并至 main。若 PR 同时添加文章和新数据，先确保所有引用在同一 PR 或已合并。构建失败时不要绕过检查。

数据页面提供 datasets.tsv、samples.tsv、dataset_publication_map.tsv 下载；另有 `/metadata/publications.tsv`。生成文件用于同步旧数据资源库；网站 `content/` 是唯一主数据源，不手动编辑生成 TSV。旧 catalog 可通过 `python scripts/seed.py /path/to/MaLab-Plant-Omics-Data` 一次迁移；默认遇到已有编号会报错，不会静默覆盖，只有明确确认才使用 `--replace`。此脚本适配前一版 TSV schema，后续任意格式的批量数据需要转换为该 schema 或独立 YAML。

## 6. 源码管理与权限

不要删除已发表文章或成员 ID，不要通过重命名文件改变链接；如需纠错，编辑原记录。Owner 负责授权和撤销权限；普通维护者以各自 GitHub 账号提交。管理员负责审阅内容、照片授权、数据公开状态、链接及论文引用。所有已发布的内容都在 GitHub 历史中可追踪。不要通过公开仓库传递敏感信息。

## v1.1 成员展示、联系方式与摘要

People 和 Alumni 概览默认每组最多显示 4 人（按原有排序）；点击 View all & search 进入完整可搜索目录。个人详情显示公开 Email、GitHub 链接和所有已关联论文；邮箱及 GitHub 可留空，不公开私人联系方式。新增论文时在 `member_ids` 选择实际参与发表的实验室成员（包含毕业生），系统自动维护个人主页论文列表。

文章详情的 Abstract 模块读取 `abstract`、`abstract_kind`（`summary` 或 `authorized`）和 `abstract_source`。初始 8 篇使用基于已发表研究的重新撰写英文简介，页面标明非逐字原文，并链接原文。若实验室持有转载许可，可将 `abstract_kind` 改为 `authorized`，填写授权原文；旧 `summary` 字段仍兼容。
