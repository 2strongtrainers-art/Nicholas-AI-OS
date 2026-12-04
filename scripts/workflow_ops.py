#!/usr/bin/env python3
"""Read-only Actions inventory and scoped execution evidence. Never dispatches jobs.

Audit uses PyYAML; live health uses only the standard library and GITHUB_TOKEN.
Only public-safe metadata is emitted, never logs, tokens, titles or API errors.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request


class EvidenceError(Exception):
    """Safe category, deliberately excludes provider exception text."""


def timestamp(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else None
    except (ValueError, TypeError, AttributeError):
        return None


def audit(root):
    import yaml

    # YAML 1.1 interprets the Actions key `on` as a boolean. Change only bool
    # resolution, and reject duplicate keys rather than silently keeping one.
    class ActionsLoader(yaml.SafeLoader):
        yaml_implicit_resolvers = {
            key: [(tag, regex) for tag, regex in values
                  if tag != "tag:yaml.org,2002:bool"]
            for key, values in yaml.SafeLoader.yaml_implicit_resolvers.items()
        }

    def mapping(loader, node):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node)
            if key in result:
                raise ValueError("duplicate YAML key")
            result[key] = loader.construct_object(value_node)
        return result

    ActionsLoader.add_constructor("tag:yaml.org,2002:map", mapping)
    rows, errors = [], []
    paths = sorted((root / ".github/workflows").glob("*.y*ml"))
    for path in paths:
        try:
            data = yaml.load(path.read_text(), Loader=ActionsLoader)
            if not isinstance(data, dict) or not isinstance(data.get("jobs"), dict):
                raise ValueError("invalid workflow")
            triggers = data.get("on", {})
            triggers = [triggers] if isinstance(triggers, str) else list(triggers)
            jobs = data["jobs"]
            if not isinstance(data.get("permissions"), dict):
                errors.append(f"{path.name}: explicit workflow permission map required")
            for name, job in jobs.items():
                if "uses" in job:  # reusable workflow defines its own runtime
                    continue
                limit = job.get("timeout-minutes")
                if type(limit) is not int or not 1 <= limit <= 60:
                    errors.append(f"{path.name}/{name}: timeout must be 1..60 minutes")
            rows.append({
                "workflow": path.name, "triggers": triggers, "jobs": len(jobs),
                "self_hosted": any("self-hosted" in str(j.get("runs-on")) for j in jobs.values()),
                "concurrency": "concurrency" in data,
                "mutable_action_refs": sum(
                    bool(s.get("uses")) and not s["uses"].startswith("./")
                    and not re.search(r"@[0-9a-f]{40}$", s["uses"])
                    for j in jobs.values() for s in j.get("steps", [])),
            })
        except (ValueError, TypeError, AttributeError, yaml.YAMLError):
            errors.append(f"{path.name}: invalid or duplicate-key YAML")
    if not rows:
        errors.append("no workflows found")
    config = json.loads((root / ".github/workflow-health.json").read_text())
    scheduled = {r["workflow"] for r in rows if "schedule" in r["triggers"]}
    if scheduled != set(config["monitors"]):
        errors.append("scheduled workflows must exactly match monitored workflows")
    for name, monitor in config["monitors"].items():
        if not 1 <= monitor.get("max_age_hours", 0) <= 336 or not monitor.get("jobs"):
            errors.append(f"{name}: invalid monitor limits/jobs")
    return {"kind": "static_inventory", "workflows": len(rows),
            "self_hosted_workflows": sum(r["self_hosted"] for r in rows),
            "scheduled_workflows": len(scheduled), "errors": errors, "inventory": rows}


def evaluate(monitor, runs, jobs, artifacts, now):
    """Ignore PR/manual runs; a green wrapper never proves downstream delivery."""
    runs = [r for r in runs if r.get("head_branch") == "main"
            and r.get("event") in {"schedule", "push"}]
    if not runs:
        return {"state": "MISSING", "reason": "No main schedule/push execution observed"}
    run = max(runs, key=lambda r: r.get("created_at", ""))
    checked = timestamp(run.get("created_at"))
    base = {"run_id": run["id"], "attempt": run.get("run_attempt", 1),
            "source_sha": run.get("head_sha"), "observed_run_at": run.get("created_at"),
            "event": run.get("event"), "assertion": monitor["scope"],
            "downstream_acknowledgment": "unobserved"}
    if checked is None or checked > now:
        return dict(base, state="UNKNOWN", reason="Invalid execution timestamp")
    if (now - checked).total_seconds() > monitor["max_age_hours"] * 3600:
        return dict(base, state="STALE", reason="Latest execution exceeded freshness window")
    if run.get("status") != "completed":
        return dict(base, state="PENDING", reason="Latest execution has not completed")
    if run.get("conclusion") != "success":
        return dict(base, state="FAILED", reason="Latest execution did not succeed")
    for expected in monitor["jobs"]:
        matches = [j for j in jobs if j.get("name") == expected]
        if not matches or any(j.get("conclusion") != "success" for j in matches):
            return dict(base, state="BLOCKED", reason=f"Required job absent or not successful: {expected}")
    steps = [s for j in jobs for s in j.get("steps", [])]
    for expected in monitor.get("steps", []):
        matches = [s for s in steps if s.get("name") == expected]
        if not matches or any(s.get("conclusion") != "success" for s in matches):
            return dict(base, state="BLOCKED", reason=f"Required work absent or skipped: {expected}")
    prefix = monitor.get("artifact_prefix")
    if prefix and not any(a.get("name", "").startswith(prefix) and not a.get("expired")
                          and a.get("size_in_bytes", 0) > 0 for a in artifacts):
        return dict(base, state="BLOCKED", reason="Required unexpired evidence artifact absent")
    return dict(base, state="RUN_VERIFIED", reason="Required execution assertions passed; scope limited as stated")


class GitHub:
    def __init__(self, repository, token):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", repository):
            raise EvidenceError("invalid_repository")
        self.base = f"https://api.github.com/repos/{repository}/"
        self.token = token

    def get(self, path):
        # Fixed relative endpoints only. Never follow redirects with credentials.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None
        request = urllib.request.Request(self.base + path, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "nicholas-workflow-health"})
        try:
            with urllib.request.build_opener(NoRedirect).open(request, timeout=15) as response:
                payload = response.read(4_000_001)
            if len(payload) > 4_000_000:
                raise EvidenceError("response_too_large")
            return json.loads(payload)
        except urllib.error.HTTPError as error:
            raise EvidenceError(f"github_http_{error.code}") from None
        except (OSError, ValueError):
            raise EvidenceError("github_unavailable_or_invalid_response") from None

    def pages(self, path, field):
        values = []
        for page in range(1, 6):
            separator = "&" if "?" in path else "?"
            data = self.get(f"{path}{separator}per_page=100&page={page}")
            batch = data[field]
            values.extend(batch)
            if len(batch) < 100:
                return values
        raise EvidenceError("pagination_limit")


def health(root, client, now, current_run=None):
    config = json.loads((root / ".github/workflow-health.json").read_text())
    rows = []
    for filename, monitor in config["monitors"].items():
        try:
            encoded = urllib.parse.quote(filename, safe="")
            workflow = client.get(f"actions/workflows/{encoded}")
            if workflow.get("state") != "active":
                row = {"state": "BLOCKED", "reason": "Workflow is not active"}
            else:
                # API branch filter plus pure evaluator prevents PR results from
                # masking production failures. Manual health checks cannot clear them.
                runs = client.get(f"actions/workflows/{encoded}/runs?branch=main&per_page=100")["workflow_runs"]
                runs = [r for r in runs if str(r["id"]) != str(current_run)
                        and r.get("event") in {"schedule", "push"} and r.get("head_branch") == "main"]
                if runs:
                    latest = max(runs, key=lambda r: r.get("created_at", ""))
                    run_id, attempt = int(latest["id"]), int(latest.get("run_attempt", 1))
                    jobs = client.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
                    artifacts = client.pages(f"actions/runs/{run_id}/artifacts", "artifacts") if monitor.get("artifact_prefix") else []
                else:
                    jobs, artifacts = [], []
                row = evaluate(monitor, runs, jobs, artifacts, now)
        except (EvidenceError, KeyError, TypeError, ValueError):
            row = {"state": "UNKNOWN", "reason": "GitHub evidence unavailable; no successful outcome inferred"}
        rows.append(dict(row, workflow=filename))
    return {"kind": "live_workflow_health", "observed_at": now.isoformat(),
            "state_counts": dict(Counter(r["state"] for r in rows)), "checks": rows,
            "paid_provider_calls": 0, "outbound_sends": 0, "mutations": 0,
            "github_compute_cost": "subject_to_account_quota; not_inspected",
            "chief_acknowledgment": "unobserved"}


def markdown(report, repository):
    lines = ["## Workflow operations", ""]
    if report["kind"] == "static_inventory":
        lines += [f"{report['workflows']} workflows; {report['scheduled_workflows']} scheduled; "
                  f"{report['self_hosted_workflows']} require a self-hosted runner.", "",
                  f"Policy violations: {len(report['errors'])}."]
        lines += [f"- {error}" for error in report["errors"]]
        lines += ["", "Mutable action references are inventoried for staged pinning; they are not a live capability claim."]
    else:
        lines += ["| Workflow | State | Execution | Scope / next check |", "|---|---|---|---|"]
        for row in report["checks"]:
            run_id = row.get("run_id")
            link = f"[Run {run_id}](https://github.com/{repository}/actions/runs/{run_id})" if run_id else "Unobserved"
            lines.append(f"| {row['workflow']} | {row['state']} | {link} | {row['reason']}; {row.get('assertion', '')} |")
        lines += ["", "RUN_VERIFIED confirms the named assertions only. Provider responses, publication, "
                  "physical-device acceptance and Chief acknowledgment require separate evidence. "
                  "This report reads GitHub metadata and sends no messages or model requests."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["audit", "health"])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repository = os.environ.get("GITHUB_REPOSITORY", "2strongtrainers-art/Nicholas-AI-OS")
    if args.mode == "audit":
        report = audit(args.root)
    else:
        token = os.environ.get("GITHUB_TOKEN", "")
        if not token:
            raise SystemExit("GitHub read token unavailable; no live result claimed")
        report = health(args.root, GitHub(repository, token), datetime.now(timezone.utc), os.environ.get("GITHUB_RUN_ID"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    rendered = markdown(report, repository)
    args.output.with_suffix(".md").write_text(rendered)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as handle:
            handle.write(rendered)
    print(f"{report['kind']}: evidence saved")
    # Monitoring reports operational failures in the artifact. API/contract
    # uncertainty fails the job so missing permissions cannot look healthy.
    return int(bool(report.get("errors")) or any(r["state"] == "UNKNOWN" for r in report.get("checks", [])))


if __name__ == "__main__":
    raise SystemExit(main())
