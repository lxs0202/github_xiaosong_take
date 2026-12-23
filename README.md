# Research Archive / 研究档案

Maintain approved English and Simplified Chinese research in Quarto, review changes in GitHub, and prepare local publication drafts. The bilingual sample contains no market data or findings.

## Local setup

Install Python 3.13 and the [Quarto CLI](https://quarto.org/docs/get-started/). From the repository root in Windows Command Prompt:

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m scripts.validate_articles
.venv\Scripts\python.exe -m unittest discover -s tests -v
quarto check
quarto render
quarto preview
```

On macOS/Linux, use `python3 -m venv .venv` and replace `.venv\Scripts\python.exe` with `.venv/bin/python`.

## Compose and review

1. Compose unpublished work in a private location. `drafts/` and `social/` are ignored by Git for local work; do not force-add confidential material or assume a public PR is private.
2. On a review branch, put the two candidate editions in `articles/<category>/<slug>/index.qmd` and `index-zh.qmd`. Use kebab-case paths, globally unique slugs, and YAML `title`, `lang` (`en` or `zh-CN`), and `status` (`approved` for candidates intended for publication; `sample` for demonstrations). Add `sources.md` with source, data licensing, and methodology notes for real research. Add links to both editions in `index.qmd` at the repository root.
3. Run analysis separately; include only verified and redistributable results, figures, and source notes. Quarto is configured not to run calculations. Prefer inline Markdown images with paths relative to their article directory; the validator checks these paths but does not check remote image availability or every Markdown image syntax.
4. Open a PR. Verify both renderings, dates, numeric claims, captions, assumptions, and citations. The `status` field is not approval; require review and passing CI before merge.

## Prepare platform drafts

```bat
.venv\Scripts\python.exe -m scripts.prepare_publications sample-research --allow-sample
```

For real articles, pass the slug without `--allow-sample`; optionally repeat `--platform` to select destinations. The command writes Markdown review packets under `social/` and refuses to overwrite existing files. These are source-language drafts with platform-specific editing instructions, not automatically adapted posts or platform-native exports. Archive or move edited drafts before regenerating.

Adapt and preview each post manually in the destination editor. Do not publish the sample. After posting, record the slug, platform, `published` status, actual publication date, URL, and source Git commit in `publishing/publication-log.csv`.

## Enable GitHub Pages

1. Initialize Git locally if needed and push to a GitHub repository. Confirm all tracked content is appropriate for the intended audience.
2. Protect `main`: require PR approval and the `build` status check; restrict direct pushes and bypasses.
3. Under **Settings → Pages**, choose **GitHub Actions**. Restrict the `github-pages` deployment environment to `main`.
4. Set the repository Actions variable `ENABLE_PAGES` to `true`. A subsequent push to `main` builds and deploys. PRs run checks without deploying.

The repository does not configure an AI provider or post to external platforms. An editor or AI assistant can propose translations and adaptations, but a human must verify facts, citations, and each final post.