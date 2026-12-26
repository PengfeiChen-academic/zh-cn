import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync_orcid_publications as sync


class PublicationSyncTests(unittest.TestCase):
    def test_publisher_and_doi_links_deduplicate(self):
        text = 'full_publications:\n  - title: "Existing"\n    link: "https://advanced.onlinelibrary.wiley.com/doi/abs/10.1002/adma.202209713"\n'
        dois, _ = sync.existing_keys(text)
        self.assertIn(sync.doi_key("https://doi.org/10.1002/ADMA.202209713"), dois)

    def test_only_self_doi_journal_articles_are_collected(self):
        record = {"group": [{"work-summary": [{"type": "journal-article", "title": {"title": {"value": "Paper"}}, "external-ids": {"external-id": [
            {"external-id-type": "doi", "external-id-value": "10.1234/related", "external-id-relationship": "part-of"},
            {"external-id-type": "doi", "external-id-value": "10.1234/self", "external-id-relationship": "self"}]}}]}]}
        self.assertEqual(sync.public_works(record), {"10.1234/self": "Paper"})

    def test_wrong_author_is_not_proposed(self):
        message = {"type": "journal-article", "DOI": "10.1234/test", "title": ["Test"], "author": [{"given": "Other", "family": "Chen"}]}
        with self.assertRaisesRegex(ValueError, "not identified"):
            sync.entry_from_crossref("10.1234/test", message)

    def test_write_prepends_new_entry_and_preserves_existing_bytes(self):
        original = 'full_publications:\n\n  - title: "Existing"\n    link: "https://doi.org/10.1234/old"\n    authors: "**P. Chen**‡"\n    extra_links:\n      - name: pdf\n        url: https://example.org/old.pdf\n'
        message = {"type": "journal-article", "DOI": "10.1234/new", "title": ["New paper"], "author": [{"given": "Pengfei", "family": "Chen"}], "published": {"date-parts": [[2026]]}, "container-title": ["Journal"], "volume": "1", "issue": "2", "article-number": "e3"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "publications.yaml"
            report = Path(directory) / "report.md"
            path.write_text(original, encoding="utf-8")
            args = ["sync", "--publications", str(path), "--report", str(report), "--write"]
            with patch("sys.argv", args), patch.object(sync, "public_works", return_value={"10.1234/new": "New paper"}), patch.object(sync, "fetch_json", side_effect=[{}, {"message": message}]):
                sync.main()
            updated = path.read_text(encoding="utf-8")
            self.assertTrue(updated.endswith(original[len("full_publications:\n"):]))
            self.assertEqual(updated.count('  - title:'), 2)
            with patch("sys.argv", args), patch.object(sync, "public_works", return_value={"10.1234/new": "New paper"}), patch.object(sync, "fetch_json", return_value={}):
                sync.main()
            self.assertEqual(path.read_text(encoding="utf-8"), updated)


if __name__ == "__main__":
    unittest.main()

