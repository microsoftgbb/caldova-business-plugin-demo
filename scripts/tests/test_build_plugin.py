import base64
import importlib.util
import sys
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location(
    "build_plugin", Path(__file__).resolve().parents[1] / "build_plugin.py"
)
bp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bp  # dataclasses resolve their module through sys.modules
spec.loader.exec_module(bp)

ROOT = "Caldova Sales"


class FakePlaybooks:
    """An existing plugin as the API returns it: tree() paths and get() bodies."""

    def __init__(self, sections, groups, contexts):
        self.sections, self.groups, self.contexts = sections, groups, contexts

    def tree(self, playbook_id, root):
        return dict(self.sections), set(self.groups), set(self.contexts)

    def get(self, playbook_id, path, kind, include=""):
        return self.contexts.get(path)


class ManifestTests(unittest.TestCase):
    def test_manifest_and_spec_describe_the_built_plugin(self):
        want = bp.desired_state(bp.load_manifest(), bp.Placeholders())
        per_section = {}
        for item, body in want.contexts.values():
            per_section[item.section] = per_section.get(item.section, 0) + 1
            self.assertLessEqual(len(body["summary"].encode()), bp.SUMMARY_LIMIT, item.id)
        # spec §6.1: 13 top-level items, Annterra Pharma 12, Kristos Pharma 4, Sabyn 4
        self.assertEqual(per_section, {"": 13, "Annterra Pharma": 12, "Kristos Pharma": 4, "Sabyn": 4})
        self.assertEqual(len(want.sections), 3)
        self.assertLessEqual(len(want.description), bp.DESCRIPTION_LIMIT)

    def test_only_mail_summaries_state_the_message_subject(self):
        want = bp.desired_state(bp.load_manifest(), bp.Placeholders())
        for item, body in want.contexts.values():
            self.assertEqual("\n\nMail subject: " in body["summary"], item.kind == "mail", item.id)
        self.assertEqual(bp.summary_markdown({"summary": "S", "when": "W"}, "RE: Renewal"),
                         "## Summary\n\nS\n\nMail subject: RE: Renewal\n\n## When to use\n\nW\n")

    def test_a_source_must_be_unambiguous(self):
        manifest = {"name": ROOT, "sections": [{"name": "", "groups": [{"name": "G", "items": [
            {"id": "T-01", "name": "x", "skill": "customer-meeting-prep", "web": "https://example.invalid/"}]}]}]}
        with self.assertRaises(bp.BuildError):
            bp.manifest_items(manifest)


class IdentifierTests(unittest.TestCase):
    def test_file_id_matches_the_documented_work_iq_form(self):
        # The Site reference example in the Playbook API docs uses this SPO_ identifier.
        documented = ("SPO_MmM3MTI2MDQtMTM3MC00NGU3LWExZjUtNDI2NTczZmRhODBhLDJkMjI0NGMzLTI1MWEtNDllYS05M2E4LTM5ZTFj"
                      "M2EwNjBmZSwwMDAwMDAwMC0wMDAwLTAwMDAtMDAwMC0wMDAwMDAwMDAwMDA_01EXAMPLEAAAAAAAAAAAAAAAAAAAAAAAAA")
        site = "contoso.sharepoint.com,2c712604-1370-44e7-a1f5-426573fda80a,2d2244c3-251a-49ea-93a8-39e1c3a060fe"
        built = bp.spo_file_id(site, "00000000-0000-0000-0000-000000000000", "01EXAMPLEAAAAAAAAAAAAAAAAAAAAAAAAA")
        self.assertEqual(built, documented)

    def test_latest_message_is_the_newest_sent_reply(self):
        messages = [
            {"id": "original", "subject": "Renewal: pricing", "receivedDateTime": "2026-11-02T09:00:00Z"},
            {"id": "reply", "subject": "RE: Renewal: pricing", "receivedDateTime": "2026-11-03T09:00:00Z"},
            {"id": "draft", "subject": "RE: Renewal: pricing", "receivedDateTime": "2026-11-04T09:00:00Z",
             "isDraft": True},
            {"id": "other", "subject": "RE: Something else", "receivedDateTime": "2026-11-05T09:00:00Z"},
        ]
        self.assertEqual(bp.latest_message(messages, "Renewal: pricing")["id"], "reply")
        self.assertIsNone(bp.latest_message(messages, "Missing"))

    def test_paths_are_encoded_segment_by_segment(self):
        self.assertEqual(bp.encoded("Caldova Sales/_context/Who's who/Plan & contract × Q3 — (v2).md"),
                         "Caldova%20Sales/_context/Who%27s%20who/"
                         "Plan%20%26%20contract%20%C3%97%20Q3%20%E2%80%94%20%28v2%29.md")


class DiffTests(unittest.TestCase):
    def setUp(self):
        skill = bp.Item("T-01", "Skill", "skill", "s", "", "G")
        mail = bp.Item("AN-08", "Mail", "mail", "m", "Account", "Emails")
        person = bp.Item("AN-12", "Person", "person", "p", "Account", "People")
        self.skill_md = b"# Skill\n"
        ref = {"sourceType": "WorkIQ", "itemType": "Mail", "identifiers": {"itemId": "AAMk1"}}
        self.paths = {i.id: bp.context_path(ROOT, i) for i in (skill, mail, person)}
        self.want = bp.Desired(ROOT, "About", {f"{ROOT}/Account": "Account section"},
                               [f"{ROOT}/_context/G", f"{ROOT}/Account/_context/Emails",
                                f"{ROOT}/Account/_context/People"], {
            self.paths["T-01"]: (skill, {"summary": "S1", "content": {
                "type": "text/markdown", "data": base64.b64encode(self.skill_md).decode()}}),
            self.paths["AN-08"]: (mail, {"summary": "S2", "reference": ref}),
            self.paths["AN-12"]: (person, {"summary": "S3", "reference": {
                "sourceType": "WorkIQ", "itemType": "Person", "identifiers": {"personId": "a@b"}}}),
        })

    @staticmethod
    def stored(data: bytes, name: str = "Skill.md") -> dict:
        import io
        import zipfile
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as package:
            package.writestr(name, data)
        return {"type": "application/zip", "data": base64.b64encode(buffer.getvalue()).decode()}

    def test_only_differences_and_extras_are_reported(self):
        extra = f"{ROOT}/_context/G/Old item.md"
        api = FakePlaybooks(
            sections={ROOT: "About", f"{ROOT}/Account": "Account section"},
            groups={f"{ROOT}/_context/G", f"{ROOT}/Account/_context/Emails"},
            contexts={
                self.paths["T-01"]: {"summary": "S1", "content": self.stored(b"# Older skill\n")},
                self.paths["AN-08"]: {"summary": "S2", "reference": {
                    "sourceType": "WorkIQ", "itemType": "Mail", "identifiers": {"itemId": "AAMk1"}, "locator": None}},
                extra: {"summary": "gone"},
            })
        changes = bp.diff(api, {"id": "pb", "description": "About"}, self.want)
        self.assertEqual([(c.action, c.kind, c.path, c.detail) for c in changes], [
            ("create", "group", f"{ROOT}/Account/_context/People", ""),
            ("update", "context", self.paths["T-01"], "content"),
            ("create", "context", self.paths["AN-12"], "person"),
            ("extra", "context", extra, ""),
        ])

    def test_an_identical_plugin_has_no_differences(self):
        api = FakePlaybooks(
            sections={ROOT: "About", f"{ROOT}/Account": "Account section"},
            groups=set(self.want.groups),
            contexts={path: ({"summary": body["summary"], "content": self.stored(self.skill_md)}
                             if item.kind == "skill" else dict(body))
                      for path, (item, body) in self.want.contexts.items()})
        self.assertEqual(bp.diff(api, {"id": "pb", "description": "About"}, self.want), [])


if __name__ == "__main__":
    unittest.main()
