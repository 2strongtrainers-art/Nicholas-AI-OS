import json
from pathlib import Path
import unittest

from scripts import master_system


class CommandCenterTests(unittest.TestCase):
    def setUp(self):
        self.paths = {
            step[3] for _, _, _, steps in master_system.MISSIONS for step in steps
            if not step[3].startswith("https://")
        } | {
            ".agents/skills/example/SKILL.md",
            "workflows/n8n/example.json",
            "workflows/default-video.yaml",
            "private-untracked-looking/export.json",
        }
        self.registry = {
            "routing": {"code_automation": "GitHub", "prototype_fallback": "Replit"},
            "external_repositories": {"repositories": ["another/project"]},
        }
        self.monitors = {"monitors": {
            "example.yml": {"artifact_prefix": "example-artifact-", "scope": "Synthetic evidence"},
            "other.yml": {"scope": "Job status only"},
        }}
        self.gitmodules = '''[submodule "third_party/rea"]
    url = https://github.com/Morluto/rea.git
[submodule "third_party/example"]
    url = https://github.com/org/example.git
[submodule "third_party/credentialed"]
    url = https://user:secret@github.com/org/credentialed.git
'''

    def test_inventory_reuses_contracts_without_exposing_other_paths(self):
        result = master_system.build_inventory(self.paths, self.registry, self.monitors, self.gitmodules)
        self.assertEqual(result["capabilities"][0], {"id": "code_automation", "adapter": "GitHub"})
        self.assertIn(".agents/skills/example/SKILL.md", result["skills"])
        self.assertIn("workflows/n8n/example.json", result["workflows"])
        self.assertIn("workflows/default-video.yaml", result["workflows"])
        self.assertEqual([item["prefix"] for item in result["artifact_contracts"]], ["example-artifact-"])
        serialized = json.dumps(result)
        self.assertNotIn("private-untracked-looking", serialized)
        self.assertNotIn("user:secret", serialized)
        urls = [item["url"].casefold() for item in result["repositories"]]
        self.assertEqual(urls.count("https://github.com/morluto/rea"), 1)
        self.assertIn("https://github.com/org/example", urls)
        self.assertIn("https://github.com/another/project", urls)

    def test_missing_mission_source_is_a_build_failure(self):
        paths = self.paths - {"scripts/workflow_ops.py"}
        with self.assertRaisesRegex(ValueError, "scripts/workflow_ops.py"):
            master_system.build_inventory(paths, self.registry, self.monitors, self.gitmodules)

    def test_html_data_cannot_escape_its_script_element(self):
        template = Path(master_system.__file__).with_suffix(".html").read_text(encoding="utf-8")
        hostile = {"mode": "</script><script>alert(1)</script>"}
        output = master_system.render_html(template, hostile)
        self.assertNotIn("</script><script>alert(1)</script>", output)
        self.assertIn("\\u003c/script>", output)
        self.assertNotIn("__MASTER_SYSTEM_DATA__", output)


if __name__ == "__main__":
    unittest.main()
