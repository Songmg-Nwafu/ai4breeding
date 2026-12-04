# MaLab Website v1.0 部署手册

## 1. 部署组成

公开网站：GitHub Pages；主分支：`main`；自动构建：GitHub Actions；数据编辑：Decap CMS；GitHub OAuth 认证：独立的 Cloudflare Worker。没有 MySQL 或常驻 Linux 服务器。GitHub Pages 无法独立处理 OAuth 客户端密钥，因此 Worker 不能省略（如果只使用 GitHub 编辑器则可以省略）。Worker 的实际套餐和用量费用以 Cloudflare 当前政策为准。

以下 `OWNER`、`REPOSITORY`、`YOUR-WORKER` 均为占位符。你需要使用实际实验室的 GitHub 用户名/Organization，不能照抄为真实地址。

## 2. 本地预览（推荐先做）

Mac / Linux：

```bash
cd MaLab-Website-v1.0
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/build.py --preview
python -m http.server 8000 --directory _preview
```

浏览器打开 `http://localhost:8000/`。Windows 可使用 PowerShell：`py -m venv .venv`，`.venv\Scripts\Activate.ps1`，然后执行相同 Python 命令。如果不安装任何依赖，也可使用交付的静态预览包，解压后在其目录中运行 `python3 -m http.server 8000`。不要直接双击 HTML（页面使用站点根路径）。

本地 Jekyll 构建另需 Ruby 3.3、Bundler：

```bash
bundle install
python scripts/build.py
bundle exec jekyll build --source _jekyll --destination _site
python scripts/check_links.py _site
python -m http.server 8000 --directory _site
```

预览模式不会连接或修改 GitHub。不要使用真实密钥做公开预览。

## 3. 建立实验室 GitHub 仓库

建议使用实验室 Organization，老师或长期管理者持有 Owner 权限。进入 https://github.com/new 创建公开仓库。

- 如果 `OWNER` 没有自己的主页仓库：仓库名称为 `OWNER.github.io`；网址为 `https://OWNER.github.io/`。
- 如果已经有主页：新建项目仓库 `MaLab-Website`；网址为 `https://OWNER.github.io/MaLab-Website/`。
- 默认分支设为 `main`。建议使用空仓库（不要自动初始化 README）。

修改根目录 `site.yml`。例如（示例名称必须换成你们真实的账号）：

```yaml
repository: OWNER/OWNER.github.io
site_url: https://OWNER.github.io
oauth_base_url: ''
```

`site_url` 仅填写 origin，不含项目路径。GitHub Actions 自动获取 base path；本地手动测试项目站可加 `--baseurl /MaLab-Website`（预览需按对应目录挂载）。不要上传 `_preview/`、`_jekyll/`、`_site/`、`.venv/`、私密配置、token 等。

初始化并上传源码：

```bash
git init -b main
git add .
git commit -m "Initialize MaLab Website v1.0"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

如果使用 SSH，可以把 remote 换成 `git@github.com:OWNER/REPOSITORY.git`。已有仓库请先 clone 并通过新分支提交；不要覆盖已有历史。

## 4. 配置 GitHub Pages

1. Settings → Pages → Build and deployment → Source 选择 **GitHub Actions**。
2. Actions → Deploy MaLab website → Run workflow，选择 `main`。
3. 等待 build/deploy 成功，在 Settings → Pages 查看真实 URL。
4. Settings → Environments → github-pages：将 deployment branch 限制为 `main`。
5. 在分支规则（Settings → Rules → Rulesets 或 Branches）中为 `main` 设置：Require a pull request before merging、至少 1 个审核批准、Require status checks to pass（选 `validate`，需要先运行一次），阻止 force push / deletion，并按实验室权限限制 bypass。若 GitHub 计划或组织策略不支持某项功能，需要管理员核实可用性；否则审核并非技术强制。

这个项目使用自定义 Pages Actions workflow，不使用旧版 LWT 的 `gh-pages` / first-time-setup 工作流。PR 检查构建一个 `review-site` artifact，可以在 Actions 下载，解压用本地 HTTP 预览。合并 `main` 自动发布。

## 5. 配置 Decap CMS 的 GitHub 登录（首次设置必做）

GitHub Pages 的 `/admin/` 是静态 CMS 前端。OAuth 客户端的 secret 不能放在仓库、网页、JS 或 YAML 中，必须作为 Cloudflare Worker 的 secret 保存。

### 5.1 创建 Worker

注册/登录 https://dash.cloudflare.com/，确认可使用 Workers。Mac/Linux 安装 Node.js 22（例如使用 nvm）。

```bash
cd oauth
npm install
npx wrangler login
```

修改 `oauth/wrangler.toml`：

```toml
name = "malab-cms-oauth"
main = "src/index.js"
compatibility_date = "2025-01-01"
[vars]
SITE_ORIGIN = "https://OWNER.github.io"
REPO = "OWNER/REPOSITORY"
```

若使用自定义域名，应将 `SITE_ORIGIN` 改为实际网页 origin（无路径、无末尾 `/`）。项目网站 `/MaLab-Website/` 仍使用 `https://OWNER.github.io` 作为 origin。执行 `npx wrangler deploy`，记录输出的 Worker HTTPS 地址，例如 `https://malab-cms-oauth.YOUR-SUBDOMAIN.workers.dev`。

未写 secret 时 Worker 返回 503 属正常行为。

### 5.2 创建 GitHub OAuth App

在 GitHub Settings → Developer settings → OAuth Apps → New OAuth App 创建应用（Organization 也可在其 Settings 中创建）：

- Application name: MaLab Website CMS
- Homepage URL: 实际 GitHub Pages 网址（可带项目路径）
- Authorization callback URL: `https://YOUR-WORKER.workers.dev/callback`（使用 Worker 实际地址）

保存后复制 Client ID，生成 Client Secret。使用命令交互式填写：

```bash
npx wrangler secret put GITHUB_CLIENT_ID
npx wrangler secret put GITHUB_CLIENT_SECRET
npx wrangler deploy
```

不要将密钥写入文件或 shell 历史。认证使用 `public_repo` scope，适用于公开站点仓库；该 GitHub OAuth scope 可能对用户其他可写公开仓库也有权限，并非仅限一个仓库。Worker 额外检查当前用户对配置的站点仓库有 push 权限，但无法缩小 GitHub 发放 token 的 scope。只授权可信编辑者，开启双因素认证，管理员离组时撤销仓库权限和不再需要的 OAuth 授权。若组织强制细粒度 GitHub App 权限，可考虑迁移至相应认证服务。

### 5.3 告诉网站 Worker 地址

二选一：

- GitHub 仓库 Settings → Secrets and variables → Actions → Variables → New repository variable，名称 `OAUTH_BASE_URL`，值为 Worker HTTPS origin；此变量不是密钥。
- 或在 `site.yml` 直接填写 `oauth_base_url: https://YOUR-WORKER.workers.dev`，提交 PR。

重新运行 Deploy workflow，打开实际网站 `/admin/`，点击 GitHub 登录。管理者需要目标仓库的 Write 或更高权限，并通过 GitHub Organization 的应用访问政策（如果组织限制第三方 OAuth，需要 Owner 批准）。登录成功后，可看到 Members & Alumni、Publications、Data resources、Sample / Run metadata 和 Website settings。

### 5.4 发布测试

在 CMS 新增一个经授权的真实成员资料（不要用虚构人员做生产记录）。保存草稿，进入 Editorial Workflow 的 In Review，再打开 GitHub 中对应的 PR。确认检查通过、至少一位审核者批准，合并 main。检查网站更新。之后编辑成员状态 `graduated`，填毕业年份、学位和可选去向，经同样审核后验证该学生已转入 Alumni、原个人主页和文章关联仍存在。

CMS 的 publish 按钮在各 collection 中禁用；审核发布在 GitHub PR 页面完成。若只修改单个成员或论文即可在 CMS 中直接编辑；涉及多实体的变更可以用 GitHub 分支一次提交。先录入并发布被引用的成员/数据集，再添加文章关联，避免引用尚未合并的条目。

## 6. 日常检查、回滚与常见问题

- 构建报错：查看 Actions 日志，`python scripts/build.py --validate-only` 可快速定位元数据错误。
- 登录弹窗无响应：检查 Worker URL、Callback URL、SITE_ORIGIN、浏览器弹窗、组织 OAuth 限制及 HTTPS。`SITE_ORIGIN` 不要带项目路径。
- 403：核实 GitHub 用户有目标仓库 push 权限，且 OAuth 已获组织授权。
- CMS 无法加载：检查 jsDelivr CDN 可访问性；使用 GitHub 在线编辑器作为备用。Decap CMS 3.x 目前通过 CDN 加载，正式生产可审定具体版本后改为固定补丁版本并自行托管经过审查的资源。
- 网站显示 404：Pages Source 必须选 GitHub Actions；确认部署 workflow 成功、实际访问域名及 base path 正确。
- 校验成功但没有发布：确认 PR 已合并至 `main`；仅在分支上保存不会更新公开网站。
- 回滚：对已合并的 PR 创建 Revert PR，审核合并后自动重新部署。
- 不要在公开仓库（包括草稿分支、PR 和历史提交）保存私人信息、未公开 accession 或论文。`visible: false` 仅控制页面是否显示，并非访问控制。照片需授权。

## 7. 官方资料

- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- Decap GitHub backend: https://decapcms.org/docs/github-backend/
- OAuth proxy: https://decapcms.org/docs/backends-overview/#using-github-with-an-oauth-proxy
- Editorial workflow: https://decapcms.org/docs/editorial-workflows/
- Greene Lab template: https://github.com/greenelab/lab-website-template
