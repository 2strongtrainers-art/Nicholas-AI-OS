"""Offline AI With Nick intake. Run on a public-only candidate BEFORE git add.

The review pins cover the whole canonical job (including prose and URLs).
They are versioned review decisions, not a detector for secrets. Never pin a
new candidate automatically. The separate fixture replay checks the evidence.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from freshness_gate_teaching_fixture import run as freshness
from public_job_allowlist_teaching_fixture import run as allowlist
from retry_teaching_fixture import run as retry
from structured_output_teaching_fixture import run as structured

# code review ties each approved episode to a specific offline computation
ILLUSTRATED = "illustrated_workflow_v1"
MODE = "evidence_reel_v1"
APPROVED = {
    "ai-with-nick-timeout-trap-20261205": (
        retry, "e62f8bdff5922ccc0ce7ddc4bfa097443a7b93910378ea07202ce993ba01d770"),
    "ai-with-nick-valid-json-20261208": (
        structured, "6ae61e0f4f7eb0da00760e09956bccc17a9df9cb44c4440bddd403b765d4ba08"),
    "ai-with-nick-audit-freshness-20261210": (
        freshness, "873384fa2f8c4e077d6cea2d7537d4ca6572738e366f35f87980b435153375c7"),
    "ai-with-nick-public-job-allowlist-20261212": (
        allowlist, "2fa09a64d4b5ea7edda69fe4377cf1ff1bcb701414b91494f37bf364d77de4fb"),
    # Preserve the previously reviewed website pilot as a distinct route.
    "ai-with-nick-faceless-audit-v1": (
        None, "0b471bed0063ec8e6a6052a1961d5e84fc20507a7de36d690796d23ea0f92215"),
}
FIELDS = set("workflow_id request created_at visual_mode story_type automatic_publish "
             "allow_paid_media output_filename brand case_label evidence scenes".split())


def _reject(*_):
    raise ValueError("AI With Nick job refused. Check the reviewed schema and content.")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _reject()
        result[key] = value
    return result


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _belongs(job):
    return (job.get("story_type") == ILLUSTRATED
            or job.get("visual_mode") == MODE
            or str(job.get("workflow_id", "")).lower().startswith("ai-with-nick-")
            or str(job.get("brand", "")).strip().upper() == "AI WITH NICK"
            or str(job.get("output_filename", "")).lower().startswith("ai_with_nick_"))


def check_job(job):
    """Reject altered releases and rebuild the only evidence allowed out."""
    if type(job) is not dict:
        _reject()
    if not _belongs(job):
        return None
    name = job.get("workflow_id")
    if (type(name) is not str or name not in APPROVED
            or job.get("visual_mode") != MODE or job.get("brand") != "AI WITH NICK"
            or job.get("automatic_publish") is not False
            or job.get("allow_paid_media") is not False):
        _reject()
    run, approved = APPROVED[name]
    if run is not None:
        if set(job) != FIELDS or job.get("story_type") != ILLUSTRATED:
            _reject()
        e = job["evidence"]
        if type(e) is not dict or type(e.get("sources")) is not list:
            _reject()
        # Never copy additional caller metadata into the receipt.
        trace = run()
        clean = dict(kind=trace["kind"], network_calls=0, payment_attempts=0,
                     real_customer_data=False, sources=list(e["sources"]), trace=trace)
        if run is not retry:  # The first episode predates the model_calls field.
            clean["model_calls"] = 0
        if canonical(e) != canonical(clean):
            _reject()
    # Checks all nested fields and values, even allowed strings containing
    # unreviewed data. Object key order and JSON whitespace do not matter.
    if hashlib.sha256(canonical(job)).hexdigest() != approved:
        _reject()
    return clean if run is not None else None


def _decode(raw, name):
    try:
        job = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_reject)
        if type(job) is not dict or (name.startswith("faceless-") and not _belongs(job)):
            _reject()
        check_job(job)
        return job
    except (ValueError, TypeError, OverflowError, RecursionError, AssertionError):
        raise ValueError("Job rejected before dispatch. Check reviewed inputs.") from None


def load_job(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        _reject()
    return _decode(path.read_bytes(), path.name)


def check_catalog():
    found = set()
    for p in Path("jobs").glob("faceless-*.json"):
        job = load_job(p)
        if job["workflow_id"] in found:
            _reject()
        found.add(job["workflow_id"])
    if found != set(APPROVED):
        _reject()


def check_staged():
    """Read the index, so a different working copy cannot mask a staged edit."""
    def git(*args):
        return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)
    paths = git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT", "--", "jobs")
    for raw in filter(None, paths.split(b"\0")):
        p = Path(raw.decode("utf-8"))
        if p.suffix == ".json" and p.parts[:2] != ("jobs", "openmontage"):
            _decode(git("show", ":" + p.as_posix()), p.name)


def route(path):
    path = Path(path)
    if (path.is_absolute() or path.suffix != ".json" or ".." in path.parts
            or not path.parts or path.parts[0] != "jobs"
            or path.resolve() != Path.cwd() / path):
        _reject()
    job = load_job(path)
    mode = job.get("visual_mode", "proof")
    if mode not in ("proof", MODE):
        _reject()
    illustrated = job.get("story_type") == ILLUSTRATED
    capture = mode == MODE and not illustrated
    return f"{mode} {str(capture).lower()} {str(illustrated).lower()}"


def main(args):
    if args == ["--catalog"]:
        check_catalog()
    elif args == ["--staged"]:
        check_staged()
    elif len(args) == 2 and args[0] == "--route":
        print(route(args[1]))
        return
    elif args:
        for path in args:
            if check_job(load_job(path)) is None:
                _reject()
    else:
        _reject()
    print("AI With Nick preflight passed.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, subprocess.CalledProcessError):
        raise SystemExit("Preflight rejected. No job data printed.") from None
