import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import foundry_agent as foundry  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
VALUES = {
    "agent_display_name": "Scenario assistant – with IQ", "agent_model_deployment": "agent",
    "agent_reasoning_effort": "low",
    "knowledge_base_mcp_endpoint": "https://srch.search.windows.net/knowledgebases/demo-knowledge/mcp?api-version=v1",
    "knowledge_base_connection": "knowledge-base",
    "public_context_mcp_endpoint": "https://srch.search.windows.net/knowledgebases/demo-public-context/mcp?api-version=v1",
    "public_context_connection": "public-context",
    "fabric_iq_mcp_endpoint": "https://api.fabric.microsoft.com/v1/mcp/dataPlane/workspaces/w/items/o/ontologyEndpoint",
    "fabric_iq_connection": "fabric-iq-scenario",
    "work_iq_mail_mcp_endpoint": "https://workiq.svc.cloud.microsoft/mcp",
    "work_iq_mail_connection": "work-iq",
}
WITHOUT_MAIL = {key: value for key, value in VALUES.items() if not key.startswith("work_iq_mail_")}
WITH_IQ = REPO / foundry.VARIANTS["with_iq"]
WITHOUT_IQ = REPO / foundry.VARIANTS["without_iq"]
SKILLS = ["workiq-preview-1", "business-plugins", "customer-meeting-prep", "discount-approval", "at-risk-renewal",
          "annterra-account-rules"]
# Any source marker, such as [W1] or [Web1].
MARKER = re.compile(r"\[([A-Za-z]+)\d+(?:\s*§\s*[\w.-]+)?\]")
# The scenario's facts reach an agent only through its tools and skills: the without-IQ variant shares the instructions.
SAMPLE_FACTS = ("Annterra", "Kristos", "Sabyn", "Aisha", "Lena Moreau", "Pieter Vos", "Caldenza", "Ostravir", "Onvexa",
                "Merrocept", "clause 7.2", "18.6", "CS-10482", "OPP-2207")


def mcp(tools):
    return [tool for tool in tools if tool["type"] == "mcp"]


class FoundryAgentTests(unittest.TestCase):
    def copy(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        shutil.copytree(REPO / "agents", root / "agents")
        shutil.copytree(REPO / foundry.SKILLS_DIRECTORY, root / foundry.SKILLS_DIRECTORY)
        return root

    def test_the_reviewed_definitions_render_complete_agent_versions(self):
        tools = {}
        for variant, source in foundry.VARIANTS.items():
            body = foundry.render(REPO / source, VALUES, variant)
            self.assertEqual(set(body), {"description", "definition", "metadata"})
            definition = body["definition"]
            self.assertEqual((definition["kind"], definition["model"], definition["reasoning"], definition["harness"]),
                             ("prompt", "agent", {"effort": "low"}, foundry.HARNESS))
            self.assertEqual(definition["instructions"], (REPO / source / "instructions.md").read_text(encoding="utf-8"))
            self.assertEqual(body["description"], "Scenario assistant – with IQ")
            skills = {name: entry["sha256"] for name, entry in foundry.skill_set(REPO / source).items()}
            self.assertEqual(body["metadata"], {foundry.DIGEST_KEY: foundry.digest(body, skills),
                                                "source": source.split("/")[1], "variant": variant})
            # MCP tools authenticate through their connections: no headers and no per-request inputs.
            self.assertEqual([set(tool) for tool in mcp(definition["tools"])],
                             [foundry.TOOL_KEYS] * len(mcp(definition["tools"])))
            self.assertNotIn("structured_inputs", definition)
            self.assertNotIn("{{", json.dumps(body))
            tools[variant] = {tool["server_label"]: (tool["allowed_tools"], tool["project_connection_id"])
                              for tool in mcp(definition["tools"])}
            for tool in mcp(definition["tools"]):
                self.assertEqual(tool["require_approval"], "never")
                self.assertLessEqual(len(tool["server_description"]), 1024)
        self.assertEqual(tools["with_iq"], {
            "web_iq_public_context": (["knowledge_base_retrieve"], "public-context"),
            "work_iq": (["discover", "retrieve", "fetch"], "work-iq")})
        self.assertEqual(tools["without_iq"], {})

    def test_built_in_tools_are_off_except_reading_the_skills(self):
        built_ins = {}
        for variant, source in foundry.VARIANTS.items():
            definition = foundry.render(REPO / source, VALUES, variant)["definition"]
            toolset, = [tool for tool in definition["tools"] if tool["type"] == foundry.TOOLSET]
            self.assertEqual(toolset["default_config"], {"enabled": False})
            built_ins[variant] = [config["name"] for config in toolset["configs"]]
        # No shell, web or file writes; only the with-IQ agent reads files, its skills.
        self.assertEqual(built_ins, {"with_iq": ["filesystem_read"], "without_iq": []})

    def test_the_with_iq_agent_references_the_business_plugin_skills_by_name(self):
        body = foundry.render(WITH_IQ, VALUES, "with_iq")
        self.assertEqual(body["definition"]["skills"], [{"name": name} for name in SKILLS])
        self.assertNotIn("skills", foundry.render(WITHOUT_IQ, VALUES, "without_iq")["definition"])
        for name in SKILLS:
            files = foundry.skill_files(REPO, name)
            self.assertEqual(files[0][0], "SKILL.md")

    def test_the_work_iq_tool_only_discovers_and_reads(self):
        # Work IQ's server also offers tools that act: the tool allows only discover, retrieve and fetch.
        work = json.loads((WITH_IQ / "tools" / "WorkIQ.json").read_text(encoding="utf-8"))
        self.assertEqual(work["allowed_tools"], ["discover", "retrieve", "fetch"])
        self.assertIn("always with strategy grounding", work["server_description"])
        self.assertIn("Never send, reply, schedule, create, change or delete anything", work["server_description"])

    def test_the_digest_follows_the_content_not_the_metadata_or_skill_versions(self):
        body = foundry.render(WITH_IQ, VALUES, "with_iq")
        again = foundry.render(WITH_IQ, VALUES, "with_iq")
        self.assertEqual(body, again)
        skills = {name: entry["sha256"] for name, entry in foundry.skill_set(WITH_IQ).items()}
        self.assertEqual(foundry.digest({**body, "metadata": {"other": "x"}}, skills), body["metadata"][foundry.DIGEST_KEY])
        pinned = foundry.pin_skills(body, {name: "3" for name in SKILLS})
        self.assertEqual(foundry.digest(pinned, skills), body["metadata"][foundry.DIGEST_KEY])
        self.assertEqual(pinned["metadata"], body["metadata"])
        changed = foundry.render(WITH_IQ, {**VALUES, "agent_reasoning_effort": "medium"}, "with_iq")
        self.assertNotEqual(changed["metadata"][foundry.DIGEST_KEY], body["metadata"][foundry.DIGEST_KEY])
        with self.assertRaisesRegex(foundry.DefinitionError, "needs each skill's sha256"):
            foundry.digest(body)
        # Editing a skill's file changes the agent's digest, so the runner publishes both again.
        root = self.copy()
        path = root / foundry.SKILLS_DIRECTORY / "customer-meeting-prep" / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nOne more step.\n", encoding="utf-8")
        edited = foundry.render(root / foundry.VARIANTS["with_iq"], VALUES, "with_iq")
        self.assertNotEqual(edited["metadata"][foundry.DIGEST_KEY], body["metadata"][foundry.DIGEST_KEY])

    def test_pinning_needs_a_version_for_every_skill(self):
        body = foundry.render(WITH_IQ, VALUES, "with_iq")
        versions = {name: str(index) for index, name in enumerate(SKILLS, 1)}
        self.assertEqual(foundry.pin_skills(body, versions)["definition"]["skills"],
                         [{"name": name, "version": versions[name]} for name in SKILLS])
        self.assertEqual(body["definition"]["skills"], [{"name": name} for name in SKILLS])
        for broken in ({**versions, "at-risk-renewal": None}, {**versions, "at-risk-renewal": "../1"}):
            with self.subTest(broken=broken), self.assertRaisesRegex(foundry.DefinitionError, "at-risk-renewal"):
                foundry.pin_skills(body, broken)
        without = foundry.render(WITHOUT_IQ, VALUES, "without_iq")
        self.assertEqual(foundry.pin_skills(without, {}), without)

    def test_omitting_work_iq_leaves_out_exactly_that_tool(self):
        full = foundry.render(WITH_IQ, VALUES, "with_iq")
        # Without Work IQ, Terraform outputs no Work IQ connection, so its placeholders need no values.
        body = foundry.render(WITH_IQ, WITHOUT_MAIL, "with_iq", omit={"WorkIQ"})
        self.assertEqual(body["definition"]["tools"],
                         [tool for tool in full["definition"]["tools"] if tool.get("server_label") != "work_iq"])
        self.assertEqual({key: value for key, value in body["definition"].items() if key != "tools"},
                         {key: value for key, value in full["definition"].items() if key != "tools"})
        # Enabling Work IQ later changes the digest, so the runner publishes a new version.
        self.assertNotEqual(body["metadata"][foundry.DIGEST_KEY], full["metadata"][foundry.DIGEST_KEY])
        with self.assertRaisesRegex(foundry.DefinitionError, r"No value for \{\{work_iq_mail_mcp_endpoint\}\}"):
            foundry.render(WITH_IQ, WITHOUT_MAIL, "with_iq")

    def test_only_an_optional_tool_that_the_source_has_can_be_omitted(self):
        cases = {
            "Only an optional tool .* not WebIQPublicContext": (WITH_IQ, {"WebIQPublicContext"}),
            "Only an optional tool .* not MailTools": (WITH_IQ, {"WorkIQ", "MailTools"}),
            "has no WorkIQ tool to omit": (WITHOUT_IQ, {"WorkIQ"}),
            "not a string": (WITH_IQ, "WorkIQ"),
        }
        for message, (source, omit) in cases.items():
            with self.subTest(message), self.assertRaisesRegex(foundry.DefinitionError, message):
                foundry.render(source, VALUES, "with_iq", omit=omit)

    def test_a_model_without_reasoning_takes_no_reasoning_setting(self):
        body = foundry.render(WITHOUT_IQ, {**VALUES, "agent_reasoning_effort": None}, "without_iq")
        self.assertNotIn("reasoning", body["definition"])

    def test_every_placeholder_needs_a_known_value(self):
        with self.assertRaisesRegex(foundry.DefinitionError, r"No value for \{\{public_context_connection\}\}"):
            foundry.render(WITH_IQ, {**VALUES, "public_context_connection": ""}, "with_iq")
        root = self.copy()
        path = root / foundry.VARIANTS["without_iq"] / "agent.json"
        path.write_text(path.read_text(encoding="utf-8").replace("{{agent_display_name}}", "{{tenant_secret}}"),
                        encoding="utf-8")
        with self.assertRaisesRegex(foundry.DefinitionError, r"Unknown placeholder \{\{tenant_secret\}\}"):
            foundry.render(path.parent, VALUES, "without_iq")

    def test_tools_are_exact_read_only_mcp_tools_without_approval_steps(self):
        cases = {
            "require_approval must be never": {"require_approval": "always"},
            "allowed_tools must name at least one tool": {"allowed_tools": []},
            "server_description must be 1 to 1,024 characters": {"server_description": "x" * 1025},
            "keys must be exactly": {"authorization": "x"},
            "keys must be exactly allowed_tools": {"headers": {"Authorization": "Bearer " + "x"}},
            "type must be mcp": {"type": "openapi"},
            "server_label must be": {"server_label": "Work IQ"},
        }
        for message, change in cases.items():
            with self.subTest(message):
                root = self.copy()
                path = root / foundry.VARIANTS["with_iq"] / "tools" / "WorkIQ.json"
                path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **change}), encoding="utf-8")
                with self.assertRaisesRegex(foundry.DefinitionError, message):
                    foundry.load(path.parent.parent)

    def test_the_built_in_toolset_is_reviewed_like_a_tool(self):
        cases = {
            r'default_config must be \{"enabled": false\}': {"default_config": {"enabled": True}},
            "configs must enable distinct built-in tools": {"configs": [{"name": "shell", "enabled": False}]},
            "configs must enable distinct built-in tools from": {"configs": [{"name": "terminal", "enabled": True}]},
            "keys must be exactly configs, default_config, type": {"headers": {}},
        }
        for message, change in cases.items():
            with self.subTest(message):
                root = self.copy()
                path = root / foundry.VARIANTS["with_iq"] / "tools" / "CopilotBuiltIns.json"
                path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **change}), encoding="utf-8")
                with self.assertRaisesRegex(foundry.DefinitionError, message):
                    foundry.load(path.parent.parent)
        # A harness agent without one would get every built-in tool, shell and web included.
        root = self.copy()
        (root / foundry.VARIANTS["without_iq"] / "tools" / "CopilotBuiltIns.json").unlink()
        with self.assertRaisesRegex(foundry.DefinitionError, "needs a built-in toolset"):
            foundry.load(root / foundry.VARIANTS["without_iq"])

    def test_skills_and_built_in_tools_need_the_harness(self):
        root = self.copy()
        for source in foundry.VARIANTS.values():
            path = root / source / "agent.json"
            agent = json.loads(path.read_text(encoding="utf-8"))
            agent["definition"].pop("harness")
            path.write_text(json.dumps(agent), encoding="utf-8")
        with self.assertRaisesRegex(foundry.DefinitionError, "needs the Copilot harness"):
            foundry.load(root / foundry.VARIANTS["with_iq"])
        path = root / foundry.VARIANTS["with_iq"] / "agent.json"
        agent = json.loads(path.read_text(encoding="utf-8"))
        agent["definition"]["harness"] = {"type": "github_copilot_preview"}
        path.write_text(json.dumps(agent), encoding="utf-8")
        with self.assertRaisesRegex(foundry.DefinitionError, "harness must be exactly"):
            foundry.load(path.parent)

    def test_skills_are_named_once_and_found_with_matching_front_matter(self):
        cases = {
            "must hold exactly skills": {"skills": ["Customer Meeting Prep"]},
            "must hold exactly skills: distinct": {"skills": ["business-plugins", "business-plugins"]},
            "skills/missing-skill/SKILL.md is missing": {"skills": ["missing-skill"]},
        }
        for message, manifest in cases.items():
            with self.subTest(message):
                root = self.copy()
                (root / foundry.VARIANTS["with_iq"] / "skills.json").write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(foundry.DefinitionError, message):
                    foundry.load(root / foundry.VARIANTS["with_iq"])
        root = self.copy()
        path = root / foundry.SKILLS_DIRECTORY / "discount-approval" / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("name: discount-approval", "name: discounts", 1),
                        encoding="utf-8")
        with self.assertRaisesRegex(foundry.DefinitionError, "needs front matter with name: discount-approval"):
            foundry.load(root / foundry.VARIANTS["with_iq"])

    def test_a_skill_uploads_as_multipart_files_made_default(self):
        files = foundry.skill_files(REPO, "business-plugins")
        content_type, body = foundry.skill_upload(files)
        boundary = content_type.split("boundary=", 1)[1]
        self.assertTrue(content_type.startswith("multipart/form-data; boundary=skill-"))
        self.assertIn(b'Content-Disposition: form-data; name="files"; filename="SKILL.md"\r\nContent-Type: text/markdown',
                      body)
        self.assertIn(files[0][1], body)
        self.assertTrue(body.endswith(f'name="default"\r\n\r\ntrue\r\n--{boundary}--\r\n'.encode()))
        self.assertEqual(foundry.skill_upload(files), (content_type, body))

    def test_live_content_matches_with_or_without_a_top_level_folder(self):
        files = foundry.skill_files(REPO, "at-risk-renewal")

        def archive(prefix="", data=None):
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as bundle:
                for relative, content in files:
                    bundle.writestr(prefix + relative, content if data is None else data)
            return buffer.getvalue()

        self.assertTrue(foundry.skill_matches(archive(), files))
        self.assertTrue(foundry.skill_matches(archive("at-risk-renewal/"), files))
        self.assertFalse(foundry.skill_matches(archive(data=b"changed"), files))
        self.assertFalse(foundry.skill_matches(b"not a zip", files))

    def test_skill_urls_address_only_valid_names_and_versions(self):
        endpoint = "https://ai-demo.services.ai.azure.com/api/projects/demo/"
        base = "https://ai-demo.services.ai.azure.com/api/projects/demo/skills/business-plugins"
        self.assertEqual(foundry.skill_url(endpoint, "business-plugins"), f"{base}?api-version=v1")
        self.assertEqual(foundry.skill_url(endpoint, "business-plugins", versions=True), f"{base}/versions?api-version=v1")
        self.assertEqual(foundry.skill_url(endpoint, "business-plugins", "2", content=True),
                         f"{base}/versions/2/content?api-version=v1")
        for name, version in (("../other", None), ("Business", None), ("business-plugins", "../1")):
            with self.subTest(name=name, version=version), self.assertRaises(foundry.DefinitionError):
                foundry.skill_url(endpoint, name, version)

    def test_unknown_placeholders_fail_even_in_an_omitted_tool(self):
        root = self.copy()
        path = root / foundry.VARIANTS["with_iq"] / "tools" / "WorkIQ.json"
        tool = json.loads(path.read_text(encoding="utf-8"))
        tool["server_url"] = "{{work_iq_assertion}}"
        path.write_text(json.dumps(tool), encoding="utf-8")
        for omit in (frozenset(), {"WorkIQ"}):
            with self.subTest(omit=omit), self.assertRaisesRegex(foundry.DefinitionError,
                                                                 r"Unknown placeholder \{\{work_iq_assertion\}\}"):
                foundry.render(path.parent.parent, VALUES, "with_iq", omit=omit)
        with self.assertRaisesRegex(foundry.DefinitionError, r"Unknown placeholder \{\{work_iq_assertion\}\}"):
            foundry.validate(root)

    def test_definitions_keep_their_parts_in_their_own_files(self):
        root = self.copy()
        source = root / foundry.VARIANTS["with_iq"]
        shutil.copy(source / "tools" / "WorkIQ.json", source / "tools" / "WorkIQCopy.json")
        with self.assertRaisesRegex(foundry.DefinitionError, "its own server_label"):
            foundry.load(source)
        (source / "tools" / "WorkIQCopy.json").unlink()
        shutil.copy(source / "tools" / "CopilotBuiltIns.json", source / "tools" / "MoreBuiltIns.json")
        with self.assertRaisesRegex(foundry.DefinitionError, "at most one built-in toolset"):
            foundry.load(source)
        for key in ("instructions", "skills"):
            with self.subTest(key=key):
                root = self.copy()
                source = root / foundry.VARIANTS["with_iq"]
                agent = json.loads((source / "agent.json").read_text(encoding="utf-8"))
                agent["definition"][key] = "inline"
                (source / "agent.json").write_text(json.dumps(agent), encoding="utf-8")
                with self.assertRaisesRegex(foundry.DefinitionError, "must not inline instructions, tools or skills"):
                    foundry.load(source)

    def test_the_shared_files_must_stay_byte_identical(self):
        root = self.copy()
        self.assertEqual(foundry.validate(root), {
            "with_iq": {"tools": ["CopilotBuiltIns", "WebIQPublicContext", "WorkIQ"], "skills": SKILLS},
            "without_iq": {"tools": ["CopilotBuiltIns"], "skills": []}})
        path = root / foundry.VARIANTS["without_iq"] / "instructions.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nOne more rule.\n", encoding="utf-8")
        with self.assertRaisesRegex(foundry.DefinitionError, "instructions.md must be byte-identical in all variants"):
            foundry.validate(root)

    def test_the_shared_instructions_keep_the_reply_contract(self):
        text = (WITH_IQ / "instructions.md").read_text(encoding="utf-8")
        # Short enough to review in one read, and without braces, which some renderers read as variables.
        self.assertLessEqual(len(text.strip()), 8000)
        self.assertNotRegex(text, r"[{}]")
        self.assertEqual({match.group(1) for match in MARKER.finditer(text)}, {"Web", "W"})
        for line in ("- [W1] <plugin entry, Outlook, meeting or document> · <title or subject> · <sender or owner> · "
                     "<date> · <link>", "- [Web1] <page title> · <site> · <URL>"):
            self.assertIn(f"\n{line}\n", text)
        self.assertLess(text.index('A line "Sources"'), text.index('A line "Steps"'))
        # Foundry's runtime otherwise cites knowledge-base results in its own format.
        self.assertIn("never another citation format such as 【1:2†source】", text)
        # The instructions name each tool as its server label spells it, and the skill that drives Work IQ.
        opening = text[:text.index("RULES")].casefold()
        for tool in mcp([tool for _, tool in foundry.load(WITH_IQ)["tools"]]):
            self.assertIn(tool["server_label"].replace("_", " "), opening)
        self.assertIn("business-plugins skill", opening)
        self.assertEqual([fact for fact in SAMPLE_FACTS if fact.casefold() in text.casefold()], [])

    def test_status_compares_the_latest_version_with_the_rendered_digest(self):
        body = foundry.render(WITH_IQ, VALUES, "with_iq")
        latest = {"versions": {"latest": {"version": "3", "metadata": dict(body["metadata"])}}}
        self.assertEqual(foundry.status(None, body), "missing")
        self.assertEqual(foundry.status(latest, body), "current")
        latest["versions"]["latest"]["metadata"][foundry.DIGEST_KEY] = "0" * 64
        self.assertEqual(foundry.status(latest, body), "changed")
        self.assertEqual(foundry.status({"versions": {"latest": {"version": "1"}}}, body), "changed")

    def test_agent_urls_address_only_valid_agent_names(self):
        endpoint = "https://ai-demo.services.ai.azure.com/api/projects/demo/"
        self.assertEqual(foundry.agent_url(endpoint), "https://ai-demo.services.ai.azure.com/api/projects/demo/agents"
                                                      "?api-version=v1")
        self.assertEqual(foundry.agent_url(endpoint, "demo-with-iq", versions=True),
                         "https://ai-demo.services.ai.azure.com/api/projects/demo/agents/demo-with-iq/versions"
                         "?api-version=v1")
        for name in ("../other", "a" * 64, "-leading", "with space"):
            with self.subTest(name=name), self.assertRaises(foundry.DefinitionError):
                foundry.agent_url(endpoint, name)

    def test_the_cli_renders_and_validates_offline(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(WITHOUT_MAIL, handle)
        self.addCleanup(Path(handle.name).unlink)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(foundry.main(["render", "--source", str(WITH_IQ), "--values", handle.name,
                                           "--variant", "with_iq", "--omit", "WorkIQ"]), 0)
        body = json.loads(stdout.getvalue())
        self.assertEqual(body, foundry.render(WITH_IQ, WITHOUT_MAIL, "with_iq", omit={"WorkIQ"}))
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(foundry.main(["render", "--source", str(WITH_IQ), "--values", handle.name,
                                           "--variant", "with_iq"]), 1)
        self.assertIn("No value for {{work_iq_mail_mcp_endpoint}}", stderr.getvalue())
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(foundry.main(["validate"]), 0)
        self.assertEqual(set(json.loads(stdout.getvalue())), set(foundry.VARIANTS))


if __name__ == "__main__":
    unittest.main()
