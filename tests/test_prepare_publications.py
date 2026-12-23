import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_publications import PLATFORMS, prepare
from scripts.validate_articles import ROOT


class PublicationPreparationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / "articles", self.root / "articles")

    def test_sample_requires_explicit_opt_in(self):
        with self.assertRaisesRegex(ValueError, "--allow-sample"):
            prepare(self.root, "sample-research", ["wechat"])
        self.assertFalse((self.root / "social").exists())

    def test_packets_use_the_correct_language_and_preserve_the_body(self):
        paths = prepare(self.root, "sample-research", list(PLATFORMS), allow_sample=True)
        self.assertEqual(len(paths), len(PLATFORMS))
        for path in paths:
            platform = path.parent.name
            with self.subTest(platform=platform):
                filename, _ = PLATFORMS[platform]
                source = self.root / "articles/methodology/sample-research" / filename
                body = source.read_text(encoding="utf-8").split("---", 2)[2].strip()
                text = path.read_text(encoding="utf-8")
                self.assertIn("SAMPLE — DO NOT PUBLISH", text)
                self.assertTrue(text.endswith(body + "\n"))

    def test_existing_draft_is_preserved_and_no_new_packet_is_created(self):
        existing, = prepare(self.root, "sample-research", ["wechat"], allow_sample=True)
        existing.write_text("Manual edit", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            prepare(self.root, "sample-research", ["x", "wechat"], allow_sample=True)
        self.assertEqual(existing.read_text(encoding="utf-8"), "Manual edit")
        self.assertFalse((self.root / "social/x/sample-research.md").exists())


if __name__ == "__main__":
    unittest.main()