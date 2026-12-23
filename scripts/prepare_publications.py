"""Prepare platform-specific editorial packets without publishing."""
from __future__ import annotations

import argparse
from pathlib import Path

from scripts.validate_articles import ROOT, SLUG, read_article, validate

PLATFORMS = {
    "wechat": ("index-zh.qmd", "在公众号编辑器中排版；检查封面、图片、图注和引用。"),
    "zhihu": ("index-zh.qmd", "用问题引出正文；保留研究方法和来源链接。"),
    "xueqiu": ("index-zh.qmd", "先写主要发现与局限性；保留必要的风险说明。"),
    "x": ("index.qmd", "Adapt into a thread; verify each post's length and keep caveats with claims."),
    "substack": ("index.qmd", "Add a subject line and preview text; check charts and links in email preview."),
}

def prepare(root: Path, slug: str, platforms: list[str], allow_sample: bool = False) -> list[Path]:
    if not SLUG.fullmatch(slug):
        raise ValueError("slug must be in kebab-case")
    errors = validate(root)
    if errors:
        raise ValueError("\n".join(errors))
    matches = [
        path.parent
        for path in (root / "articles").glob("*/*/index.qmd")
        if path.parent.name == slug
    ]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one article with slug {slug!r}")
    article = matches[0]
    outputs = {}
    for platform in dict.fromkeys(platforms):
        filename, guidance = PLATFORMS[platform]
        source = article / filename
        metadata, body = read_article(source)
        sample = metadata["status"] == "sample"
        if sample and not allow_sample:
            raise ValueError("sample articles require --allow-sample")
        label = "SAMPLE — DO NOT PUBLISH" if sample else "DRAFT — EDITORIAL REVIEW REQUIRED"
        target = root / "social" / platform / f"{slug}.md"
        outputs[target] = (
            f"<!-- {label}\n"
            f"Source: {source.relative_to(root).as_posix()}\n"
            f"Platform: {platform}\n"
            f"Adaptation: {guidance}\n"
            "Before posting: verify facts, figures, caveats, and citations against the source. "
            "Replace article-relative links and images in the platform editor and preview the result. "
            "Record the source commit and publication URL after posting.\n"
            "-->\n\n"
            f"# {metadata['title']}\n\n{body.strip()}\n"
        )

    for target in outputs:
        if target.exists():
            raise FileExistsError(f"will not overwrite {target}")
    for target, text in outputs.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    return list(outputs)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--platform", action="append", choices=PLATFORMS)
    parser.add_argument("--allow-sample", action="store_true")
    args = parser.parse_args()
    try:
        paths = prepare(ROOT, args.slug, args.platform or list(PLATFORMS), args.allow_sample)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    for path in paths:
        print(path.relative_to(ROOT).as_posix())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())