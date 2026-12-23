import tempfile
import unittest
from pathlib import Path

from scripts.validate_articles import validate


class ArticleValidationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def add_edition(self, category="research", lang="en", status="sample", body="Text."):
        directory = self.root / "articles" / category / "example"
        directory.mkdir(parents=True, exist_ok=True)
        filename = "index.qmd" if lang == "en" else "index-zh.qmd"
        (directory / filename).write_text(
            f"---\ntitle: Example\nlang: {lang}\nstatus: {status}\n---\n\n{body}\n",
            encoding="utf-8",
        )
        return directory

    def test_valid_sample_with_local_image(self):
        directory = self.add_edition(body="![Chart](figures/chart.svg)")
        self.add_edition(lang="zh-CN")
        figures = directory / "figures"
        figures.mkdir()
        (figures / "chart.svg").touch()
        self.assertEqual(validate(self.root), [])

    def test_missing_edition_and_image(self):
        self.add_edition(body="![Missing](figures/no.png)")
        errors = "\n".join(validate(self.root))
        self.assertIn("missing edition", errors)
        self.assertIn("local image is missing", errors)

    def test_source_notes_required_for_approval(self):
        directory = self.add_edition(status="approved")
        self.add_edition(lang="zh-CN", status="approved")
        self.assertIn("require readable source notes", "\n".join(validate(self.root)))
        (directory / "sources.md").write_text("Source and methodology", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

    def test_duplicate_slug_and_mismatched_status(self):
        self.add_edition()
        self.add_edition(lang="zh-CN", status="approved")
        self.add_edition(category="other")
        self.add_edition(category="other", lang="zh-CN")
        errors = "\n".join(validate(self.root))
        self.assertIn("duplicate slug", errors)
        self.assertIn("edition statuses must match", errors)

    def test_unapproved_article_cannot_live_in_canonical_tree(self):
        self.add_edition(status="draft")
        self.add_edition(lang="zh-CN", status="draft")
        self.assertIn("status must be sample or approved", "\n".join(validate(self.root)))


if __name__ == "__main__":
    unittest.main()