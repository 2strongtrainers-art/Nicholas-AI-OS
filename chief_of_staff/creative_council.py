"""Offline creative Council contract. No provider, publish or network calls.

A passing receipt is structural validation of supplied reviews, not proof that
an agent ran independently or that a film is excellent. Keep packets private.
"""
import argparse
import hashlib
import json
from pathlib import Path

WEIGHTS = {
    "originality": 15, "hook": 15, "story": 15, "visuals": 15,
    "editing": 10, "audio": 10, "evidence": 10, "technical": 5, "cta": 5,
}
ROLES = (1, 2, 3, 12, 15, 18, 19, 20)
BLOCKERS = ("facts", "rights", "privacy", "readability", "technical")
THRESHOLD = 95

def require(ok, message):
    if not ok:
        raise ValueError(message)

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def distinct_text(value):
    return " ".join(value.casefold().split())

def preflight(packet):
    require(packet.get("schema") == "creative-council-v2", "Unknown schema")
    require(nonempty(packet.get("job_id")), "Job identity required")
    for key in ("paid_media_allowed", "automatic_publish"):
        require(packet.get(key) is False, key + " must be false")
    for key in ("audience", "objective", "brand", "route"):
        require(nonempty(packet.get(key)), key + " required")
    require(packet["route"] in ("fast_reel", "full_production", "informational", "evidence_reel_v1", "static_design", "document"), "Unknown route")
    budget = packet.get("budget", {})
    require(type(budget.get("max_revisions")) is int and 0 <= budget["max_revisions"] <= 2, "Revision budget")
    require(type(budget.get("max_tool_calls")) is int and 0 < budget["max_tool_calls"] <= 30, "Tool budget")
    require(type(packet.get("revision")) is int and 0 <= packet["revision"] <= budget["max_revisions"], "Revision exceeded")
    claims = packet.get("claims")
    require(isinstance(claims, list), "Claim ledger required")
    ids = set()
    for claim in claims:
        require(all(nonempty(claim.get(k)) for k in ("id", "claim", "source", "observed_at", "scope")), "Incomplete claim evidence")
        require(claim["id"] not in ids and claim.get("status") == "supported", "Duplicate or unsupported claim")
        ids.add(claim["id"])
    concepts = packet.get("concepts", [])
    require(isinstance(concepts, list) and len(concepts) == 3, "Three alternative concepts required")
    for field in ("id", "hook", "narrative", "visual_strategy"):
        require(all(nonempty(c.get(field)) for c in concepts), "Missing " + field)
        require(len({distinct_text(c[field]) for c in concepts}) == 3, "Non-distinct " + field)
    for c in concepts:
        require(nonempty(c.get("audio_direction")) and nonempty(c.get("payoff")), "Audio and payoff required")
        require(isinstance(c.get("claim_ids"), list) and set(c["claim_ids"]) <= ids, "Unknown claim reference")
    selected = packet.get("selected")
    require(selected in {c["id"] for c in concepts}, "Selected concept missing")
    require(packet.get("chief_role") == 1 and nonempty(packet.get("selection_reason")), "Chief decision required")
    review = packet.get("concept_review", {})
    require(review.get("role") == 19 and review.get("concept_id") == selected and review.get("verdict") == "pass", "Independent concept review missing")
    require(nonempty(review.get("reviewer_ref")) and nonempty(review.get("objections_and_resolution")), "Review trace required")
    shots = packet.get("shots")
    require(isinstance(shots, list) and len(shots) > 0, "Shot list required")
    for shot in shots:
        require(all(nonempty(shot.get(k)) for k in ("purpose", "visual", "source", "rights", "edit")), "Incomplete shot")
        require(shot["rights"] in ("owner_authorized", "licensed", "original", "public_domain"), "Asset rights unresolved")
        require(isinstance(shot.get("claim_ids"), list) and set(shot["claim_ids"]) <= ids, "Unknown shot claim")
    return {"job_id": packet["job_id"], "status": "eligible_for_preview", "scope": "supplied contract only", "automatic_publish": False}

def final_review(packet, artifact, review):
    preflight(packet)
    path = Path(artifact)
    require(path.is_file() and path.stat().st_size > 0, "Actual artifact required")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(block)
    digest = hasher.hexdigest()
    require(review.get("job_id") == packet["job_id"] and review.get("concept_id") == packet["selected"], "Review job mismatch")
    require(review.get("artifact_sha256") == digest, "Review artifact mismatch")
    require(review.get("role") == 19 and nonempty(review.get("reviewer_ref")), "Independent reviewer receipt required")
    require(nonempty(review.get("producer_ref")) and review["producer_ref"] != review["reviewer_ref"], "Producer cannot review own work")
    require(review.get("actual_artifact_inspected") is True and nonempty(review.get("inspection_notes")), "Actual inspection receipt required")
    checks = review.get("checks", {})
    require(all(checks.get(k) == "pass" for k in BLOCKERS), "Unresolved mandatory check")
    if packet["route"] not in ("static_design", "document"):
        require(checks.get("audio_review") == "pass" and checks.get("mobile_review") == "pass", "Audio/mobile review missing")
    scores = review.get("scores", {})
    require(set(scores) == set(WEIGHTS), "All rubric categories required")
    total = 0
    for key, maximum in WEIGHTS.items():
        item = scores[key]
        value = item.get("score")
        require(type(value) is int and 0 <= value <= maximum and nonempty(item.get("observation")), "Invalid score: " + key)
        total += value
    return {"job_id": packet["job_id"], "artifact_sha256": digest, "score": total,
            "status": "owner_review_required" if total >= THRESHOLD else "revision_required",
            "automatic_publish": False, "scope": "supplied review and local file identity; no independent quality guarantee"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    try:
        packet = json.loads(args.packet.read_text())
        require(bool(args.artifact) == bool(args.review), "Artifact and review must be provided together")
        receipt = final_review(packet, args.artifact, json.loads(args.review.read_text())) if args.review else preflight(packet)
        print(json.dumps(receipt, indent=2))
        return 2 if receipt["status"] == "revision_required" else 0
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        # Never echo private packet data or filesystem paths in a failure receipt.
        print(json.dumps({"status": "blocked", "error_type": type(exc).__name__, "automatic_publish": False}))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
