# MaLab v1.2：管理后台升级及使用说明

本次是增量升级，适用于原始 v1.1 及已安装 auto-ID 补丁的版本。无需重新配置 GitHub Pages、Cloudflare Worker、OAuth App 或 Secret。公开站点仍为英文，后台字段使用 English（中文）及中文填写提示。

## 1. 升级步骤（已部署的网站）

1. 下载并解压 v1.2 升级包。将其中 `admin/`、`scripts/`、`templates/`、`tests/`、`docs/` 的同名文件复制到现有仓库根目录下对应位置。**不要删除旧目录，不要使用整个初始网站覆盖线上仓库。**
2. 保留 `site.yml`、`content/`、`assets/uploads/`、`oauth/`、`.github/workflows/` 和原有配置。升级包不包含这些内容。`admin/config.template.yml` 是源配置，`admin/config.yml` 是构建产物，不需要手改。
3. 提交代码到新分支并通过 PR 合并到 main；等待现有 Deploy MaLab website 工作流成功。重新打开 `/admin/` 并强制刷新（Mac: Command+Shift+R）。不需要新增 GitHub Actions 变量。
4. 若以前的成员草稿校验失败，先将对应 PR 分支更新到最新 main（GitHub PR 的 Update branch 按钮，或由维护者合并 main），然后在 CMS 打开原草稿并修改字段、重新保存。仅重新运行旧提交不会获得新代码。重复人员草稿确认无用后可删除或关闭，不要同时合并。

命令行（在现有 Git 仓库中，先确认工作区干净，将 PATCH 替换为解压的真实目录）：

```bash
git switch main
git pull --ff-only origin main
git switch -c upgrade/admin-v1.2
PATCH=/path/to/MaLab-v1.2-admin-patch
for d in admin scripts templates tests docs; do
  cp -R "$PATCH/$d/." "$d/"
done
python -m unittest discover -s tests -v
node --test tests/admin_tools.test.cjs
python scripts/build.py --preview
python scripts/check_links.py _preview
git add admin scripts templates tests docs
git diff --cached --stat
git commit -m "Improve bilingual CMS and validation (v1.2)"
git push -u origin upgrade/admin-v1.2
```

在 GitHub 创建从 `upgrade/admin-v1.2` 到 `main` 的 Pull Request，等待检查通过后审核合并。若本地修改过上述文件，应先查看 diff 并保留自定义修改，而不是盲目覆盖。

## 2. 新增成员

- `Permanent ID (automatic)`：系统生成只读 UUID。旧编号不变，新成员不用填数字、查编号。文章、数据集、样品均同样处理。
- English name、Chinese name、Role、Academic title、Status 等均标注中文，选择项仍保存原英文机器值。英文网站展示及数据关联不受影响。
- 学生必须填写 Join Year；Active 状态实际毕业年份不适用，旧无效值可按“清除旧值”；在读学生可选 Expected graduation year。Graduated 必须填写实际毕业年份及 Degree。Departed 的实际毕业年允许留空以兼容历史记录。状态切换时禁用不适用字段并尽量清除旧值；保存前另有交叉字段校验。预计毕业年份填写后会显示在公开个人主页，可留空。
- Portrait 必填，直接上传 JPG / JPEG、PNG、WebP。Decap 默认媒体库的文件名规范化由全局 slug 设置控制；构建支持实际存在的中文、空格、括号文件名，阻止路径穿越及错误文件类型。若需要统一名称或压缩图片，可打开后台 Portrait tool：浏览器本地生成长边不超过 1600px 的 JPEG 和唯一文件名，下载后上传至 Portrait。此工具不直接写入 GitHub。请确认照片已获公开授权。
- 默认 Display Order 为 100；同顺序按入组年份、姓名排序，只有必要时才手动调整。
- 重复成员提示比较已发布成员的英文名、中文名和公开邮箱。姓名相同可能是不同的人，因此提示而不强制拒绝。构建还检查全部当前提交中的成员，疑似重复只警告。并行未合并的草稿不在已发布索引中，需审核时检查。重复 ID 仍阻止构建。
- 个人简介建议英文；GitHub 和 Email 可选且只填写公开信息。

## 3. 添加文章

在 Publications 新增文章表单填 DOI，点击 `Fetch metadata（自动填充文献信息）`。从 Crossref 获取 DOI、标题、作者、期刊、年份、卷期页码；若要覆盖已有非空字段，将先提示确认。仅修改当前编辑草稿，不自动提交。此功能使用固定版本 Decap 3.19.0 的实验性 editor bridge。若此接口在实际浏览器不可用，使用后台 DOI import（文献导入）助手：查询后点击 `Open prefilled publication form`，通过 Decap 官方动态默认值功能进入已预填的新文章表单。也可完整手工录入。

摘要必须由管理员补充自行撰写的英文简介或获得授权的原文摘要。系统不自动转载摘要，也不猜测作者和成员匹配。选择关联实验室成员（英文名、中文名、邮箱），并按数据标题或 accession 搜索已发布数据集。新增数据集应先审核合并，再关联；不会自动跨未合并草稿关联。新论文发表后自动出现在成员和数据集详情页。重复 DOI 在 CMS（已发布索引）和构建阶段检查；若已存在请编辑原论文。

## 4. 测序数据、样品及网站设置

所有字段（含嵌套 accession、使用关系、样品 Run 信息和网站设置）均有中文标签与提示。保留既有字段、值及关系，管理员按标题和 accession 选择数据集，不手填内部 ID。网站设置里的 repo、site_url、oauth_base_url 是部署参数，一般不要改。

## 5. 审核与发布

仍为 editorial_workflow：保存草稿 → In Review → 审核 GitHub PR → 合并 main → GitHub Actions 自动部署。没有放宽安全校验。公开 Git 仓库与 PR 中的内容可能被公众看到，`visible: false` 不是保密机制。

## 6. 测试范围及回退

已在初始 v1.1 源码基础上完成 Python 测试、JavaScript 纯逻辑测试、OAuth 模拟测试、根目录和项目路径静态预览生成/链接检查。实际 Decap 编辑器交互（包括 UUID、动态禁用字段、媒体上传、Crossref 在线自动填充、下拉检索）仍需在真实站点验证；未验证真实 OAuth 或 GitHub Pages 生产构建。若更新后后台出现问题，可 revert 此次升级提交；但若已经用新 `expected_graduation_year` 字段编辑记录，应保存数据并谨慎回退，避免旧 CMS 编辑器忽略新字段。
