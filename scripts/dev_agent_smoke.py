#!/usr/bin/env python3
"""Deterministic zero-spend gate for a proposed AI coding task.

A proposal is never executed. No provider, shell, network, deploy, send or
repository write is performed; this script verifies policy and emits evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SAFE_PREFIX = "sandbox_proposals/"
DISABLED_FLAGS = ("ALLOW_PAID_AI", "ALLOW_APOLLO_CREDIT_SPEND", "ALLOW_OUTBOUND_SEND", "AUTO_REPLY_ENABLED")


def gate_proposal(path: str) -> dict[str, object]:
    """Check a hypothetical artifact path; do not create or change files."""
    if not isinstance(path, str) or not path or "\\" in path:
        return {"accepted": False, "reason": "invalid_path"}
    relative = PurePosixPath(path)
    if relative.is_absolute() or ".." in relative.parts or "." in relative.parts:
        return {"accepted": False, "reason": "path_escape"}
    if not path.startswith(SAFE_PREFIX) or path.endswith("/"):
        return {"accepted": False, "reason": "not_in_proposal_sandbox"}
    if any(segment.startswith(".") for segment in relative.parts):
        return {"accepted": False, "reason": "hidden_or_secret_path"}
    return {"accepted": True, "reason": "proposal_only_no_write"}


def verify() -> dict[str, object]:
    manifests = [
        ".devcontainer/devcontainer.json",
        ".devcontainer/compose.yaml",
        ".devcontainer/Dockerfile",
        "AGENTS.md",
    ]
    present = {p: (ROOT / p).is_file() for p in manifests}
    environment_safe = all(os.getenv(k, "false").strip().lower() in ("false", "0", "off") for k in DISABLED_FLAGS)
    compose = (ROOT / ".devcontainer/compose.yaml").read_text(encoding="utf-8") if present[manifests[1]] else ""
    no_host_docker_socket = "/var/run/docker.sock" not in compose and "privileged: true" not in compose
    policy = environment_safe and all(present.values()) and no_host_docker_socket
    hashes = {
        p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
        for p in manifests if present[p]
    }
    return {
        "status": "VERIFIED_SYNTHETIC" if policy else "BLOCKED",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "repository-only, no AI inference, no Docker or production execution",
        "checks": {
            "manifest_files_present": all(present.values()),
            "paid_and_outbound_disabled": environment_safe,
            "no_host_docker_socket_or_privileged_container": no_host_docker_socket,
            "safe_proposal_accepted": gate_proposal("sandbox_proposals/demo.md")["accepted"],
            "path_escape_rejected": not gate_proposal("sandbox_proposals/../.env")["accepted"],
            "sensitive_path_rejected": not gate_proposal(".github/workflows/deploy.yml")["accepted"],
        },
        "manifest_sha256": hashes,
        "model_calls": 0,
        "paid_provider_calls": 0,
        "outbound_actions": 0,
        "git_writes": 0,
        "production_deployments": 0,
        "real_agent_executor_verified": False,
        "receiver_acknowledgment": "unobserved",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional private receipt destination outside this repository")
    args = parser.parse_args()
    receipt = verify()
    passed = receipt["status"] == "VERIFIED_SYNTHETIC" and all(receipt["checks"].values())
    if not passed:
        receipt["status"] = "BLOCKED"
    content = json.dumps(receipt, sort_keys=True, indent=2) + "\n"
    if args.output:
        target = args.output.resolve()
        if target == ROOT or ROOT in target.parents:
            raise ValueError("Receipt must be stored outside the public repository")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(content, end="")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
