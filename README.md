# MaLab Website v1.1

A minimal black-and-white academic website for a plant biology laboratory, using Jekyll, an adapted Greene Lab Website Template (LWT) layout, a Python content build layer, Decap CMS and GitHub Pages.

## Start here

- **[中文部署手册](docs/DEPLOYMENT_zh.md)** — first deployment and OAuth setup.
- **[中文维护手册](docs/ADMIN_GUIDE_zh.md)** — add members, archive graduates, add articles, manage data and review changes.
- [Data curation notes](docs/DATA_CURATION.md) · [Bibliography sources](docs/SOURCES.md) · [Testing and limitations](docs/TEST_REPORT.md).

### Offline preview (no Ruby required)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/build.py --preview
python -m http.server 8000 --directory _preview
```

Open http://localhost:8000. The preview uses the same content and page templates; it is not the Jekyll production build. The admin page deliberately remains unconfigured until the GitHub repo and OAuth proxy are configured.

### Production build (Ruby 3.3 and Bundler)

```bash
bundle install
python scripts/build.py
bundle exec jekyll build --source _jekyll --destination _site
python scripts/check_links.py _site
python -m http.server 8000 --directory _site
```

`_jekyll/`, `_site/` and `_preview/` are generated and should not be committed. GitHub Actions builds and deploys automatically after merging a pull request to `main`.

## v1.1 changes

- Required local portrait upload for publicly visible members (JPG, PNG, WebP). CMS handles photo upload to `assets/uploads/`.
- People and Alumni overview shows at most four members per group; `View all & search` opens the complete directory. Profile pages are retained.
- Member profiles show public email, GitHub and other provided links, plus all explicitly linked publications.
- All eight papers have an editorial abstract-style summary, labeled as such, and original-source links. Authorized original abstracts can be supplied through CMS.

## Source of truth

- `site.yml`: lab identity, home page, public contact and deployment settings.
- `content/members/*.yml`: permanent IDs, member role and status. Keep alumni in the same collection.
- `content/publications/*.yml`: papers; `member_ids` and `dataset_links` are the authoritative relationships.
- `content/datasets/*.yml`: datasets, accessions and experimental design; reverse publication links are derived.
- `content/samples/*.yml`: sample/run rows.
- `templates/`, `_layouts/`, `_includes/`, `assets/`: page rendering and styling.
- `admin/`: Decap CMS config, login page, DOI lookup assistant.
- `oauth/`: separately deployed Cloudflare Worker (GitHub OAuth bridge).
- `scripts/`: validation, build, DOI import and previous-catalog migration.

### Data stewardship

Initial content: 8 publications, 13 data-resource records (6 original and 7 reused), 4 sample/run records, 13 publication–dataset links. One resource is a microarray dataset, not sequencing. The member directory is intentionally empty until verified names, roles, portraits and bios are provided. Dataset accessions marked pending or reported need further verification. The old catalog remains an export target, not a second editable master.

### Attribution

The Jekyll layout skeleton is adapted from [Greene Lab Website Template](https://github.com/greenelab/lab-website-template), BSD-3-Clause; its original notice is retained in `LICENSE.md`. This package is a customized, reduced implementation, not a complete vendored copy of upstream LWT. The page templates, CMS schema, data model and build layer are tailored for MaLab. Decap CMS is loaded from jsDelivr. The website package does not contain raw sequencing data or publisher PDFs; those remain subject to their original terms. Before publishing, confirm the laboratory's choice of license for its new content.
