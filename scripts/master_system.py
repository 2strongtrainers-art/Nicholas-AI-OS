#!/usr/bin/env python3
"""Build the Nicholas-AI-OS offline command center from public repository contracts."""

from __future__ import annotations

import argparse
import configparser
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


REPO = "https://github.com/2strongtrainers-art/Nicholas-AI-OS"
ROOT = Path(__file__).resolve().parents[1]

REPOSITORIES = (
    ("Nicholas-AI-OS", "Workflow routing, project code, and acceptance checks", "Owned source", REPO),
    ("ARGUS Prime Forensics", "Defensive evidence and synthetic acceptance fixtures", "Owned source", "https://github.com/2strongtrainers-art/argus-prime-forensics"),
    ("Terrain Environmental GIS", "Browser-based terrain and environmental analysis", "Owned source", "https://github.com/2strongtrainers-art/terrain-environmental-gis"),
    ("REA", "Reference for reviewing owner-approved source and documenting how it works", "External reference", "https://github.com/morluto/rea"),
)

# Missions assemble existing components. The capability registry remains the source
# of adapter names, and the workflow monitors remain the source of artifact contracts.
MISSIONS = (
    ("system-health", "Check the system", "Find which workflows have source, a run receipt, or a missing check.", (
        ("offline", "Audit workflow definitions", "Run the existing policy audit with `python3 scripts/master_system.py audit`. It reads the checkout and makes no API calls.", "scripts/workflow_ops.py"),
        ("connection", "Read the existing watchdog receipt", "Use GitHub Actions to check the run, job assertions and artifact age before relying on a result.", ".github/workflows/automation-backbone-watchdog.yml"),
        ("reference", "Review the repo portfolio", "Check each referenced project for deployable source and reuse an existing host where verified.", "docs/ACQUIRED_APP_DEPLOYABILITY.md"),
    )),
    ("website", "Improve TriValley.fit", "Move from Google search evidence to a verified Wix or Training Companion improvement.", (
        ("connection", "Read Search Console evidence", "Use existing GSC Wizard access for indexed pages, queries and landing pages. Use Wix for a scoped edit only after checking the existing offer path.", "website/wix/releases/search-20261207/manifest.json"),
        ("connection", "Check public journeys", "Use the existing GitHub Chromium and iPhone-profile QA to check public navigation without making a payment.", ".github/workflows/trivalley-site-qa.yml"),
        ("reference", "Record the release", "Record the source, deployed revision and exact public assertion in the release receipt.", "website/wix/README.md"),
    )),
    ("source-review", "Understand and improve owned code", "Turn a source review into a small change with a testable acceptance check.", (
        ("offline", "Start with selected source", "Choose the owned repository and a small set of relevant files. Compare the current behavior with the requested behavior and write the acceptance check.", "docs/PARALLEL_WORK_COORDINATION.md"),
        ("reference", "Consult REA when it adds evidence", "Use the upstream reference for bounded static analysis of owned or authorized source. Review dependencies and provenance before installing anything.", "https://github.com/morluto/rea"),
        ("connection", "Prove the change", "Use the project's existing PR checks and record the exact commit and assertions that passed.", "WORKFLOW_ROUTER.md"),
    )),
    ("automation", "Recover an n8n workflow", "Follow the existing n8n mesh from reviewed export to a real staging receipt.", (
        ("offline", "Review the versioned workflow", "Start with the existing mesh contracts and synthetic tests. Keep live credentials, workflow exports with private settings, and client inputs in the authorized environment.", "workflows/n8n/README.md"),
        ("blocked", "Verify the existing private runner", "Require an authorized health check, one successful staging execution and a replay showing no duplicated side effects before any activation.", ".github/workflows/n8n-mesh-ci.yml"),
        ("connection", "Record the Chief handoff", "Use the established evidence-only handoff and check the recipient's actual acknowledgment independently.", "docs/N8N_CHIEF_UNIFIED_HANDOFF.md"),
    )),
    ("research", "Run a public-source research job", "Choose a source-backed research path with an explicit cost and evidence boundary.", (
        ("offline", "Use existing sources first", "Set the question, date window, source criteria, and the artifact or decision the research should support.", "WORKFLOW_ROUTER.md"),
        ("connection", "Verify the existing Hermes runner", "Before using Hermes, verify the authorized Linux runner and explicit openrouter/free route. Keep paid fallback disabled and check the actual job receipt.", "services/ai-switchboard/HERMES_DEPLOYMENT.md"),
        ("reference", "Review with the Chief", "Link the dated sources and scope before claiming the result was delivered or acknowledged.", "chief_of_staff/README.md"),
    )),
    ("content", "Prepare content using existing assets", "Turn a source or idea into a reviewable TriValley draft package.", (
        ("connection", "Retrieve the approved inputs", "Find the latest authorized media, voice references and prior drafts in the connected asset owner. Keep private artifacts out of public GitHub.", "docs/MUSE_VIDEO_HANDOFF.md"),
        ("connection", "Use Content Studio's draft workflow", "Read existing source and acceptance receipts before any action. Verify cost and authorization separately before voice generation, rendering with external providers, or publication.", ".github/workflows/trivalley-content-studio.yml"),
        ("reference", "Reuse the tested render path", "Follow the existing video runbook and record scope, host and output before calling a video delivered.", "docs/VIDEO_ENGINE.md"),
    )),
    ("chief", "Run the Chief of Staff review", "Turn approved inputs and project receipts into one decision brief.", (
        ("offline", "Replay a synthetic briefing", "Run `python3 -m chief_of_staff.brief chief_of_staff/example.snapshot.json --state /tmp/nicholas-master-example.sqlite3` in the repository. Use synthetic inputs for a public receipt.", "chief_of_staff/brief.py"),
        ("connection", "Read the authorized artifacts", "Use Library, Drive or Notion in the current session. Give the Chief only the references and context needed to review the task.", ".agents/skills/trivalley-chief-of-staff/SKILL.md"),
        ("reference", "Preserve the evidence chain", "Keep owners, exact run assertions and acknowledgments distinct in the existing review format.", "docs/AI_SESSION_BOOTSTRAP.md"),
    )),
    ("prototype", "Prototype a tool at zero new cost", "Choose a local static prototype or an existing GitHub code path before using hosted services.", (
        ("offline", "Build and preview locally", "Open the command center or a static prototype on the current device. Use synthetic data for any public example.", "scripts/master_system.py"),
        ("connection", "Use existing GitHub QA", "Use standard public-repo runners for deterministic checks. Read the workflow first for third-party effects or providers.", ".github/workflows/workflow-control-ci.yml"),
        ("blocked", "Review Replit only when needed", "Use an existing workspace as a reference. AI changes, reactivation and publishing require independently verified zero-cost availability.", "WORKFLOW_ROUTER.md"),
    )),
)


def tracked_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True,
    )
    return set(result.stdout.decode("utf-8").split("\0")) - {""}


def repository_inventory(registry: dict, gitmodules: str) -> list[dict]:
    result = {
        url.casefold(): {"name": name, "role": role, "state": state, "url": url}
        for name, role, state, url in REPOSITORIES
    }
    modules = configparser.ConfigParser(interpolation=None)
    modules.read_string(gitmodules)
    candidates = [
        (modules[section].get("url", ""), "Git submodule reference")
        for section in modules.sections() if section.startswith('submodule "')
    ]
    pattern = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?", re.ASCII)
    declared = registry.get("external_repositories", {}).get("repositories", [])
    candidates.extend((f"https://github.com/{name}", "Capability registry reference") for name in declared)
    for url, role in candidates:
        match = pattern.fullmatch(url)
        if not match or set(match[1].split("/")) & {".", ".."}:
            continue
        name = match[1]
        canonical = f"https://github.com/{name}"
        result.setdefault(canonical.casefold(), {"name": name, "role": role, "state": "External reference", "url": canonical})
    return list(result.values())


def build_inventory(paths: set[str], registry: dict, monitor_config: dict, gitmodules: str) -> dict:
    missions = [
        {"id": key, "title": title, "summary": summary, "steps": [
            {"kind": kind, "label": label, "detail": detail, "source": source}
            for kind, label, detail, source in steps
        ]}
        for key, title, summary, steps in MISSIONS
    ]
    missing = sorted({
        step["source"] for mission in missions for step in mission["steps"]
        if not step["source"].startswith("https://github.com/") and step["source"] not in paths
    })
    if missing:
        raise ValueError(f"Missing mission source(s): {', '.join(missing)}")
    workflows = sorted(
        path for path in paths
        if (path.startswith((".github/workflows/", "workflows/")) and path.endswith((".yml", ".yaml")))
        or (path.startswith("workflows/n8n/") and path.endswith(".json"))
    )
    return {
        "schema_version": 1,
        "mode": "Offline · zero new spend",
        "missions": missions,
        "capabilities": [
            {"id": name, "adapter": adapter} for name, adapter in sorted(registry["routing"].items())
        ],
        "skills": sorted(path for path in paths if path.startswith((".agents/skills/", "skills/"))
                         and PurePosixPath(path).name == "SKILL.md"),
        "workflows": workflows,
        "artifact_contracts": [
            {"workflow": workflow, "prefix": monitor["artifact_prefix"], "scope": monitor["scope"]}
            for workflow, monitor in sorted(monitor_config["monitors"].items()) if "artifact_prefix" in monitor
        ],
        "repositories": repository_inventory(registry, gitmodules),
    }


def render_html(template: str, data: dict) -> str:
    marker = "__MASTER_SYSTEM_DATA__"
    if template.count(marker) != 1:
        raise ValueError("Expected one command-center data placeholder")
    payload = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
    return template.replace(marker, payload)


def inventory(root: Path) -> dict:
    import yaml

    registry = yaml.safe_load((root / "capabilities.yaml").read_text(encoding="utf-8"))
    monitors = json.loads((root / ".github/workflow-health.json").read_text(encoding="utf-8"))
    gitmodules = (root / ".gitmodules").read_text(encoding="utf-8")
    return build_inventory(tracked_paths(root), registry, monitors, gitmodules)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("inventory", help="Emit the tracked public capability inventory as JSON")
    plan = actions.add_parser("plan", help="Show the steps for a selected mission")
    plan.add_argument("mission", choices=[mission[0] for mission in MISSIONS])
    build = actions.add_parser("build", help="Write a standalone HTML command center")
    build.add_argument("output", type=Path)
    actions.add_parser("audit", help="Run the existing workflow policy audit offline")
    args = parser.parse_args()

    if args.action == "audit":
        from workflow_ops import audit

        report = audit(ROOT)
        print(json.dumps(report, indent=2))
        return int(bool(report["errors"]))

    data = inventory(ROOT)
    if args.action == "build":
        template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
        args.output.write_text(render_html(template, data), encoding="utf-8")
    else:
        result = data if args.action == "inventory" else next(
            mission for mission in data["missions"] if mission["id"] == args.mission
        )
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
