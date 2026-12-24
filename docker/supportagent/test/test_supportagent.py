"""The support agent template: the hook, the requirements check and
docker/new-supportagent. No network, no Docker.

    python3 -B -m unittest discover -s agentlink/docker/supportagent/test
"""
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest

TEMPLATE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TEMPLATE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hook = _load("task_only")
requirements = _load("requirements_check")

CASE = {"situatie": "De import liep vast.", "vraag": "Er komt niets binnen.",
        "moet_bevatten": ["de import"]}


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = os.path.realpath(self.tmp.name)
        self.bron = os.path.join(base, "bron")
        self.werk = os.path.join(base, "werk")
        self.secret = os.path.join(base, "home", "agent.json")
        for path in (self.bron, self.werk, os.path.dirname(self.secret)):
            os.makedirs(path)
        open(self.secret, "w").close()
        os.symlink(self.secret, os.path.join(self.bron, "link"))

    def decide(self, name, cwd=None, **args):
        raw = json.dumps({"tool_name": name, "tool_input": args})
        return hook.decide(raw, "diag", (self.bron, self.werk), cwd or self.werk)[0]

    def test_the_tools_of_the_task_pass(self):
        self.assertEqual(self.decide("mcp__diag__read_records"), 0)

    def test_another_server_and_a_bare_prefix_are_refused(self):
        self.assertEqual(self.decide("mcp__other__read"), 2)
        self.assertEqual(self.decide("mcp__diag__"), 2)
        self.assertEqual(self.decide("mcp__diagx__read"), 2)

    def test_every_other_tool_is_refused(self):
        for name in ("Bash", "Write", "Edit", "WebFetch", "Agent", "ToolOfANewCli"):
            self.assertEqual(self.decide(name, command="id"), 2, name)

    def test_unreadable_input_is_refused(self):
        for raw in ("", "nee", "[]", '{"tool_name": 3}', '{"tool_name": "Read", "tool_input": 1}'):
            self.assertEqual(hook.decide(raw, "diag", (self.bron,), self.werk)[0], 2, raw)

    def test_reading_inside_the_source_and_the_profile(self):
        self.assertEqual(self.decide("Read", file_path=os.path.join(self.bron, "src", "a.al")), 0)
        self.assertEqual(self.decide("Read", file_path="KENNIS.md"), 0)
        self.assertEqual(self.decide("Grep", pattern="fTransfer", path=self.bron), 0)
        self.assertEqual(self.decide("Grep", pattern="fTransfer"), 0)
        self.assertEqual(self.decide("Glob", pattern="**/*.md"), 0)
        self.assertEqual(self.decide("Glob", pattern=self.bron + "/**/*.al"), 0)

    def test_reading_outside_is_refused(self):
        self.assertEqual(self.decide("Read", file_path=self.secret), 2)
        self.assertEqual(self.decide("Read", file_path="../home/agent.json"), 2)
        self.assertEqual(self.decide("Read", file_path=self.bron + "x/a"), 2)
        self.assertEqual(self.decide("Read"), 2)
        self.assertEqual(self.decide("Grep", pattern="key", path="/"), 2)
        self.assertEqual(self.decide("Glob", pattern="/**/agent.json"), 2)
        self.assertEqual(self.decide("Glob", pattern="../home/*"), 2)
        self.assertEqual(self.decide("Glob", pattern="*", path=os.path.dirname(self.secret)), 2)
        self.assertEqual(self.decide("Grep", pattern="key", path=["/"]), 2)

    def test_a_symlink_out_of_the_source_is_refused(self):
        self.assertEqual(self.decide("Read", file_path=os.path.join(self.bron, "link")), 2)

    def test_a_workdir_outside_is_refused(self):
        self.assertEqual(self.decide("Grep", cwd=os.path.dirname(self.secret), pattern="key"), 2)

    def test_without_a_server_name_no_mcp_tool_passes(self):
        raw = json.dumps({"tool_name": "mcp____x", "tool_input": {}})
        self.assertEqual(hook.decide(raw, "", (self.bron,), self.werk)[0], 2)


class NewSupportagent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = os.path.join(self.tmp.name, "agent")

    def new(self, *extra, check=True):
        return subprocess.run(
            [os.path.join(os.path.dirname(TEMPLATE), "new-supportagent"), self.dir, "--id", "acme-support",
             "--name", "Acme-support", "--app", "acme", "--product", "Acme MES",
             "--customer", "Acme B.V.", "--mcp", "diag", *extra],
            capture_output=True, text=True, check=check)

    def fill(self):
        """What a person or agent writes after the template."""
        for name in ("CLAUDE.md", "KENNIS.md", "KLANT.md", "NORMEN.md"):
            path = os.path.join(self.dir, "werk", name)
            with open(path, encoding="utf-8") as handle:
                text = handle.read().replace("VUL IN:", "Gezondheidscheck: health_check.")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        path = os.path.join(self.dir, "supportagent.json")
        with open(path, encoding="utf-8") as handle:
            manifest = json.load(handle)
        manifest["healthCheck"] = "health_check"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle)
        for number in range(3):
            with open(os.path.join(self.dir, "toets", "%03d.json" % number), "w") as handle:
                json.dump(CASE, handle)
        os.makedirs(os.path.join(self.dir, "bron", "src"))
        with open(os.path.join(self.dir, "bron", "VERSIE"), "w") as handle:
            handle.write("1.4.0.9\n")

    def test_the_template_itself_does_not_meet_the_requirements(self):
        found = requirements.check(TEMPLATE)
        self.assertTrue(any(line.startswith("profiel:") for line in found))

    def test_a_new_agent_has_the_names_and_lists_what_is_open(self):
        result = self.new()
        self.assertIn("E5: 0 van de minstens 3", result.stdout)
        self.assertIn("E2: werk/KENNIS.md is nog niet ingevuld", result.stdout)
        self.assertIn("E4:", result.stdout)
        self.assertNotIn("E1:", result.stdout)
        self.assertNotIn("profiel:", result.stdout)
        with open(os.path.join(self.dir, "supportagent.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertEqual(manifest["customer"], "Acme B.V.")
        self.assertEqual(manifest["model"], "claude-fable-5-2")
        with open(os.path.join(self.dir, "claude-code", "managed-settings.json")) as handle:
            settings = json.load(handle)
        self.assertIn("mcp__diag", settings["permissions"]["allow"])
        self.assertTrue(os.access(os.path.join(self.dir, "task_only.py"), os.X_OK))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "test")))

    def test_a_filled_agent_meets_the_requirements(self):
        self.new()
        self.fill()
        self.assertEqual(requirements.check(self.dir), [])
        self.assertEqual(requirements.main([self.dir]), 0)

    def test_the_source_is_required_unless_skipped(self):
        self.new()
        self.fill()
        os.remove(os.path.join(self.dir, "bron", "VERSIE"))
        os.rmdir(os.path.join(self.dir, "bron", "src"))
        found = requirements.check(self.dir)
        self.assertEqual([line[:2] for line in found], ["E1", "E1"])
        self.assertEqual(requirements.check(self.dir, source=False), [])

    def test_each_requirement_is_checked(self):
        self.new()
        self.fill()
        path = os.path.join(self.dir, "claude-code", "managed-settings.json")
        with open(path) as handle:
            settings = json.load(handle)
        settings["permissions"]["allow"].append("Bash")
        settings["permissions"]["deny"].remove("Write")
        settings["permissions"]["defaultMode"] = "auto"
        settings["allowManagedHooksOnly"] = False
        settings["hooks"] = {}
        settings["model"] = "another"
        with open(path, "w") as handle:
            json.dump(settings, handle)
        claude = os.path.join(self.dir, "werk", "CLAUDE.md")
        with open(claude, encoding="utf-8") as handle:
            text = handle.read().replace("## Wanneer je klaar bent", "## Klaar")
        with open(claude, "w", encoding="utf-8") as handle:
            handle.write(text.replace("@KLANT.md", ""))
        os.remove(os.path.join(self.dir, "toets", "000.json"))
        found = "\n".join(requirements.check(self.dir))
        for wanted in ("E2: werk/CLAUDE.md haalt KLANT.md niet binnen", "E3:",
                       "E5: 2 van de minstens 3", "E6:", "E7: permissions.defaultMode",
                       "E7: allowManagedHooksOnly", "E7: Write staat niet",
                       "E7: permissions.allow staat meer toe", "E7: de hook"):
            self.assertIn(wanted, found)
        self.assertEqual(requirements.main([self.dir]), 1)

    def test_running_again_keeps_what_was_written(self):
        self.new()
        path = os.path.join(self.dir, "werk", "KENNIS.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("eigen kennis")
        self.assertIn("0 files", self.new().stdout)
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "eigen kennis")

    def test_bad_names_are_refused(self):
        self.assertEqual(self.new("--mcp", "a b", check=False).returncode, 64)
        self.assertEqual(self.new("--customer", 'A"B', check=False).returncode, 64)
        self.assertFalse(os.path.exists(self.dir))


if __name__ == "__main__":
    unittest.main()
