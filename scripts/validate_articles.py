"""Validate canonical Quarto articles before rendering."""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[1]
EDITIONS = {"index.qmd": "en", "index-zh.qmd": "zh-CN"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
INLINE_IMAGE = re.compile(r"!\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")


def read_article(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8-sig")
    match = FRONT_MATTER.match(text)
    if not match:
        raise ValueError("missing YAML front matter")
    metadata = yaml.safe_load(match.group(1))
    if not isinstance(metadata, dict):
        raise ValueError("front matter must be a YAML mapping")
    return metadata, text[match.end():]


def validate(root: Path) -> list[str]:
    root = root.resolve()
    article_root = root / "articles"
    directories = sorted({
        path.parent
        for filename in EDITIONS
        for path in article_root.rglob(filename)
    })
    if not directories:
        return ["articles/: no article editions found"]

    errors = []
    seen = {}
    for directory in directories:
        relative = directory.relative_to(article_root)
        label = f"articles/{relative.as_posix()}"
        if len(relative.parts) != 2 or not all(SLUG.fullmatch(part) for part in relative.parts):
            errors.append(f"{label}: expected articles/<category>/<slug> in kebab-case")
        slug = directory.name
        if slug in seen:
            errors.append(f"{label}: duplicate slug '{slug}' (also in {seen[slug]})")
        else:
            seen[slug] = label

        statuses = {}
        for filename, language in EDITIONS.items():
            path = directory / filename
            edition = f"{label}/{filename}"
            if not path.is_file():
                errors.append(f"{edition}: missing edition")
                continue
            try:
                metadata, body = read_article(path)
            except (OSError, ValueError, yaml.YAMLError) as exc:
                errors.append(f"{edition}: {exc}")
                continue

            title = metadata.get("title")
            if not isinstance(title, str) or not title.strip():
                errors.append(f"{edition}: title must be a non-empty string")
            if metadata.get("lang") != language:
                errors.append(f"{edition}: lang must be {language}")
            status = metadata.get("status")
            if status not in ("sample", "approved"):
                errors.append(f"{edition}: status must be sample or approved")
            else:
                statuses[filename] = status
            if not body.strip():
                errors.append(f"{edition}: article body is empty")

            for first, second in INLINE_IMAGE.findall(body):
                target = first or second
                try:
                    url = urlsplit(target)
                    if url.scheme in ("https", "http") and url.netloc:
                        continue
                    if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                        raise ValueError("expected an article-relative image or an HTTP(S) URL")
                    asset = (directory / unquote(url.path)).resolve()
                    if not asset.is_relative_to(directory.resolve()) or not asset.is_file():
                        raise ValueError("local image is missing or outside the article directory")
                except (OSError, ValueError) as exc:
                    errors.append(f"{edition}: image {target!r}: {exc}")

        if len(set(statuses.values())) > 1:
            errors.append(f"{label}: edition statuses must match")
        if "approved" in statuses.values():
            try:
                if not (directory / "sources.md").read_text(encoding="utf-8-sig").strip():
                    errors.append(f"{label}/sources.md: source notes are empty")
            except (OSError, UnicodeError):
                errors.append(f"{label}/sources.md: approved articles require readable source notes")

    return errors


def main() -> int:
    errors = validate(ROOT)
    if errors:
        print("\n".join(errors))
        return 1
    print("Article validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())