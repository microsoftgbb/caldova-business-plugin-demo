import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "qa_consistency", Path(__file__).resolve().parents[1] / "qa_consistency.py"
)
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


class ContentScopeTests(unittest.TestCase):
    def test_dependency_build_and_design_files_are_not_demo_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (
                "app/node_modules/package/README.md",
                "app/dist/bundle.json",
                "app/dist-server/bundle.json",
                "app/.impeccable/design.json",
                "infra/.terraform/provider/schema.json",
            ):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("4.5" + "%", encoding="utf-8")
            with patch.object(qa, "ROOT", root):
                self.assertEqual(list(qa.files()), [])

    def test_first_party_content_still_reports_restricted_figures(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "content" / "sharepoint" / "sales-hub" / "guide.md"
            path.parent.mkdir(parents=True)
            path.write_text("Restricted rebate: 4.5" + "%", encoding="utf-8")
            with patch.object(qa, "ROOT", root), patch.object(qa, "errors", []):
                self.assertEqual(list(qa.files()), [path])
                qa.check_restricted(path, path.read_text(encoding="utf-8"))
                self.assertEqual(len(qa.errors), 1)
                self.assertIn("content/sharepoint/sales-hub/guide.md:1", qa.errors[0])


if __name__ == "__main__":
    unittest.main()
