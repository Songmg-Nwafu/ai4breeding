# MaLab v1.2.1 — 本地照片上传修复

在 v1.2 的基础上，仅移除个人照片字段的 CMS 正则校验，保留照片必填、禁止 URL 插入及构建阶段的路径、扩展名、文件存在性检查。管理员直接从本地上传 JPG/JPEG/PNG/WebP 即可。

将 admin/config.template.yml 和 scripts/make_cms_config.py 覆盖至网站仓库对应路径（若自行修改过配置，先比较差异），通过 PR 审核合并至 main，等待 GitHub Pages 部署完成，强制刷新 /admin/，打开原有草稿重新选择照片并保存。不要覆盖 content、assets、site.yml 或 OAuth 配置。

本地测试：配置差异仅涉及 image.pattern 与 image.hint；生成的 CMS config.yml 不再包含该 pattern；项目子路径预览构建成功，原有 13 项 Python 测试通过。实际浏览器上传尚未验证。如果仍然构建失败，请检查 PR 的成员 image 字段和照片实际文件路径；若照片是 HEIC 等格式，先转换为 JPEG。无需删除其他校验。
