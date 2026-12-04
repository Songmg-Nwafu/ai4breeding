# Verification report — v1.0

Completed in the development environment:

- 8 bibliographic records, 13 data-resource records (including one microarray dataset), 4 sample/run records, 13 publication-to-dataset associations imported from the previous catalog. Author lists and publication issue metadata were checked using linked published sources (`SOURCES.md`).
- Python content validation passed. Offline render produced 28 HTML pages and TSV exports. All internal links and anchor targets passed checks, both with root URLs and `/MaLab-Website` project path URLs.
- Seven Python unit tests passed: bidirectional relationships, synthetic graduation and stable ID, cross-publication reuse, unknown member references, missing graduation year, duplicate DOI, hidden data removal and sanitized Markdown. The fixtures are separate from live content. (Several checks share a single test.)
- Four Node tests for the OAuth Worker passed: secure random state/cookie redirect, invalid state rejection, missing configuration and mocked GitHub token exchange + write-permission check. Browser-side JavaScript syntax checked. OAuth tests are mocks, not live authentication.
- Jekyll staging source was generated successfully. GitHub Actions YAML and CMS YAML parsed. Actual `bundle exec jekyll build` was not run successfully in this environment: Ruby dependencies are missing and direct GitHub network resolution failed. The included GitHub workflow performs the real Jekyll build and checks the resulting site before publishing.
- Attempted Chromium preview automation was blocked by the environment's URL access policy (`ERR_BLOCKED_BY_ADMINISTRATOR`); no successful browser smoke test or screenshot was produced. Responsive layout and client-side filters still need manual browser verification.
- No GitHub repository or Cloudflare service was created, no OAuth secrets generated or stored, no deployment or real CMS login performed. CMS editorial flow and the worker popup handshake must be tested on the actual site using a trusted authorized account. Crossref lookup code is present, but live network import has not been tested in this environment.
- Initial member directory is empty because approved names, roles, photos and alumni history have not been supplied. Article authors are not treated as lab members by inference. Pending accession and dataset provenance information remains flagged; no raw-file download verification was performed.

## Implementation choices / scope

- The package uses a reduced, modified Greene Lab layout skeleton and new content/build components rather than a full clone of upstream LWT. Original BSD-3-Clause notice retained.
- DOI import is a separate lookup-and-copy helper for CMS, plus an optional CLI that can create/update YAML. It does not automatically fill all native CMS controls.
- Member ID is explicitly assigned once by the editor; graduation is a status change in Members & Alumni, not a separate custom dashboard wizard. Existing IDs and relationships are preserved.
- CMS editorial workflow prepares PRs; publish buttons disabled in CMS and approved PRs merged on GitHub. Mandatory review requires actual branch protection/rulesets configuration.
- The site repo is the master data source. Downloadable TSV exports are generated; automatic cross-repository write-back is not enabled. The prior catalog can be imported using the provided schema-aware script.
- Preview package is a Python-generated HTML rendering of the same content and page bodies/layout; it is not evidence of a successful Jekyll production build.

## Deployment acceptance checklist

1. GitHub Actions Pages production build and link-check green.
2. Visit deployed Home, People, Alumni, Publications and Data on desktop/mobile; verify filtering and reciprocal links.
3. Configure OAuth; confirm write-permitted editor can log in and an unpermitted account cannot edit.
4. Add approved member, data and publication records using CMS; review PR and merge. Verify page refresh and relationship links.
5. Archive a graduating member via status change; verify original URL and publications remain.
6. Verify archive accession availability, experimental design and release permissions, and import the actual approved roster before public announcement.

## v1.1 regression tests (2026-12-04)

- Nine Python tests pass, including required portrait validation and a synthetic six-member render test (four overview cards, all six on the full directory, correct member photo, email, GitHub, linked publication and abstract). Test members and photos are temporary fixtures and are not shipped as live content.
- Four OAuth mock tests pass unchanged. The actual GitHub OAuth login and CMS image upload still require deployment and manual acceptance testing.
- Thirty offline HTML pages generated; internal links and anchors pass for root and `/MaLab-Website` base URLs. Jekyll staging source generated. Production Jekyll build and browser rendering remain unverified in this environment.
- Eight editorial abstract-style summaries and source links are present; they are not the publisher's verbatim abstracts. Editors may replace them with authorized original abstracts. Initial public member roster remains empty pending approved real names, photos and contacts.
