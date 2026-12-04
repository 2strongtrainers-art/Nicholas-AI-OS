# Nicholas AI OS — portable development & bounded agent evaluation

Status: container build verified by CI; Codespaces acceptance must be checked separately. **Not a local Mac installation or persistent Hermes executor**. This complements rather than replaces `AGENTS.md`, `WORKFLOW_ROUTER.md`, and `docs/HERMES_PORTABLE_RECOVERY.md`.

## What this deploys

- `.devcontainer/devcontainer.json`: consistent VS Code Dev Containers / GitHub Codespaces environment.
- `.devcontainer/Dockerfile` + `.devcontainer/compose.yaml`: Node 22 and Python, an unprivileged development service, no automatic Docker socket, no production credentials, no externally exposed ports.
- `scripts/dev_agent_smoke.py`: non-networking, deterministic proposal-guard smoke test. No coding model or external agent actually executes in this smoke test.
- `scripts/model_cost_compare.py`: calculate cost and *observed* pass rates of multiple model candidates. Never calls any model API.
- `.github/workflows/dev-environment-ci.yml`: build the actual container in GitHub Actions and verify smoke tests; downloadable sanitized receipt.

## Use on iPhone without a Mac

1. Reuse an existing Nicholas-AI-OS Codespace from [Your Codespaces](https://github.com/codespaces). The owner already has two; do not create a third. Inspect repository status, untracked files, submodules and local commits before switching branches or stopping a duplicate. Stop rather than delete unused Codespaces unless deletion is explicitly approved.
2. Check available Codespaces minutes and spending limits first. This uses GitHub cloud compute; it is **not** free unlimited hosting or a 24/7 Hermes worker.
3. In VS Code's browser terminal run `python3 -m unittest discover -s tests -p test_dev_environment.py -v`.
4. Use `python3 scripts/dev_agent_smoke.py` to verify proposal isolation. Its `VERIFIED_SYNTHETIC` status is deliberately **not** an agent-execution proof.
5. Open the PRs and check artifacts in GitHub Actions. Never put customer/financial/health records into public repository files.

## Use on a working Mac

1. Install VS Code, Docker Desktop and the Microsoft Dev Containers extension using vendor installers and their terms; the files in this repo cannot install a desktop app onto an offline Mac.
2. Clone the repository; in VS Code open the folder and choose **Dev Containers: Reopen in Container**.
3. Confirm Python and Node versions in the terminal. The project does not auto-install Hermes, Ollama, Codex, paid subscriptions or models.
4. Use the existing project-specific test commands and keep production credentials outside the repository.

## A/B test American and Chinese hosted or local models safely

Run identical test cases with **separately authorized** providers and capture task ID, model, input/output tokens, price rates, attempts and actual QA acceptance. Store sensitive raw prompts/responses privately (never in GitHub's public repo). Use a local private JSON file:

```json
{
  "observations": [
    {"model":"candidate_A","input_tokens":1000000,"output_tokens":100000,"input_usd_per_million":1,"output_usd_per_million":2,"attempts":1,"accepted":true},
    {"model":"candidate_B","input_tokens":1000000,"output_tokens":100000,"input_usd_per_million":2,"output_usd_per_million":4,"attempts":1,"accepted":true}
  ]
}
```

Then run `python3 scripts/model_cost_compare.py /path/to/private-observations.json`. Rates are caller-supplied and must be checked against current provider pricing; this script does **not** claim vendor quality or download weights. Quality must come from task acceptance and test evidence.

## Hermes & GitHub integration boundaries

Keep `ALLOW_PAID_AI=false`, `ALLOW_APOLLO_CREDIT_SPEND=false` and `ALLOW_OUTBOUND_SEND=false` unless separately authorized. Continue to use the existing Switchboard and Hermes job source of truth. The existing swarm protocol in `.agents/skills/trivalley-chief-of-staff/references/swarm-access-protocol.md` records Phil/Muse as the actual executor; a task committed to `swarm/tasks/` does not mean Phil consumed it. Full agent end-to-end acceptance requires a real runner heartbeat, one claimed research-only job, an actual completed result, and an acknowledged recipient.

Neither the Dev Container nor GitHub Actions should be given Docker socket access or production secrets by default. Treat third-party agent code as untrusted; perform code review and use restricted read-only credentials.

## Codespaces workspace ownership

Codespaces provisions the workspace using `docker exec -u root ... chown -R node /workspaces` before opening the development session. Dropping every capability caused both December 3 Codespaces to fall back to recovery mode after a successful image build. `compose.yaml` now adds only `CHOWN` back for this provisioning operation. All other capabilities remain dropped; `no-new-privileges` remains enabled. The interactive `node` session must be non-root with zero effective capabilities. CI checks the ownership operation and these runtime restrictions rather than relying only on a container build.

The development image intentionally has no Docker daemon, host socket or nested-container privilege. Docker Compose builds are verified on the GitHub Actions host; an absent Docker command inside the protected development session is not evidence that the host build failed. Do not add host Docker access merely to make that command succeed.

## Verification levels

- **Source committed**: files readable at a Git SHA.
- **GitHub CI passed**: precise `docker compose` build, test, receipt and job run URL.
- **Codespace running**: only when current user Codespace is confirmed by actual session.
- **Hermes active**: only when an authorized live worker claims and completes a job.
- **Production deployed**: only when intended production receiver confirms the change.

Do not infer a higher level from a lower one.

References: [VS Code Dev Containers](https://code.visualstudio.com/docs/devcontainers/create-dev-container), [GitHub Codespaces](https://docs.github.com/en/codespaces/setting-up-your-project-for-codespaces/adding-a-dev-container-configuration/introduction-to-dev-containers), [Hermes off-Mac runbook](HERMES_PORTABLE_RECOVERY.md).
