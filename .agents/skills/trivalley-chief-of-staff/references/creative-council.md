# Creative Council V2 — Chief of Staff production standard

This is a reusable pre-production and independent QA contract under the existing Chief, not another coordinator or an autonomous model runtime. Use for new substantial social/video work and adapt the existing carousel standard for static design. Preserve existing renderer routes, private source storage, permissions and spending switches. Ordinary short edits may use a lightweight three-angle preview; do not convene every specialist for every job.

## Council assignments
- Chief (1): brief, budget, concept decision, acceptance and owner handoff.
- Research (2): audience question, recent primary sources, reference techniques (no copying), claim ledger and contrary evidence.
- Knowledge (3): find approved assets and prior decisions in authorized private sources; save approved/rejected technique notes there.
- Design (12): mobile-first composition, brand profiles, varied visual language, typography and safe-zone check.
- Producer (15): three distinct narrative/visual approaches, spoken and visual copy separately, shot list, edit decisions, sound plan; reuse approved footage first.
- Engineer (18): adapt selected shot list to existing OpenMontage / Remotion or GitHub evidence/FFmpeg route. No new renderer acquisition by default.
- Reviewer (19): inspect source evidence independently, challenge the concept before rendering, then inspect the actual final export (including playback, readable frames and audio). Record exact version/hash, timestamped observations, unresolved objections and every criterion. Cannot release or self-certify production.
- Release (20): verify authorized delivery and receipt; no auto-publication. Optional 14: propose retention experiment only when authorized metrics exist.

## Sequence and stop rules
1. Retrieve existing work, identify audience/goal/format, budget and rights. Confirm factual scope; unsupported claims are excluded.
2. Research transferable creative techniques. Develop three genuinely different hooks, narrative structures and visual strategies. Prefer evidence-led reveal, question-led walkthrough and challenge/checklist where appropriate, not three rewrites of one script. Reference techniques, not copied expression.
3. Chief selects with reasons after reviewer challenge. Produce a short storyboard with shot purpose, asset source, rights, edit, claim IDs, audio/caption plan and CTA. Compare low-cost previews; limit revisions to two and declare unused/missing evidence.
4. Validate private JSON packet using the command below. A passing structure means eligible for preview, not approved quality. Adapt selected plan to the current verified renderer. Do not render or buy media merely because a packet passes.
5. Review the actual exported asset independently. For video check decoded output, safe zones at phone size, audio listening, captions, factual claims, rights, privacy, and playback. Report physical-device review separately from emulation. Score with timestamped observations; reject hard failures regardless of score.
6. Validate review against exact local asset SHA-256. Below 95 = revision required; 95+ = eligible for owner review only. Owner approval is not social publication authorization. Save private receipt and lessons in existing protected records.

The 100-point rubric is originality 15, hook 15, story 15, visuals 15, editing 10, audio 10, evidence 10, technical 5, CTA 5. For a non-video asset use the existing format-specific standard, not invented audio grades; this first executable rubric is designed for video. No score predicts reach. Distinct text is a minimal mechanical check, not proof of originality.

## Local commands (Python 3.10+)
From the repo root, keep all job inputs and actual media outside this public checkout:

    python3 -m chief_of_staff.creative_council /private/job.json
    python3 -m chief_of_staff.creative_council /private/job.json --artifact /private/final.mp4 --review /private/review.json
    python3 -m unittest discover -s tests -p test_creative_council.py -v

The synthetic packet/review builders in tests/test_creative_council.py document required fields. Populate with independently sourced real observations, never copy synthetic approval scores. The offline validator checks shape, limits, policy and file identity; it cannot authenticate the reviewer or verify the truth of claims/audio listening by itself. A host must supply those capabilities and real acceptance. The module makes no external calls, queues no media, and cannot publish. Preserve the existing Mac-worker or GitHub route; verify current runtime before actual production.

## References
- Meta / Instagram business creative guidance: https://www.facebook.com/business/ads/instagram-ad
- TikTok Creative Center: https://ads.tiktok.com/business/creativecenter/
- Existing production stack: https://www.remotion.dev/docs/ and https://ffmpeg.org/documentation.html
- Chief / Council, Workflow Router and AGENTS.md remain authoritative for role, routing and permission decisions.
