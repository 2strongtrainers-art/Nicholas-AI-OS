# NK Action configuration

The shared [Hermes deployment runbook](HERMES_DEPLOYMENT.md) is the source for current deployment and acceptance evidence for ChatGPT and Muse. Historical v1.2.0 health alone does not prove runner uptime or a completed job.

Edit the existing NK GPT; preserve its saved bearer, sharing level, owner-specific instructions and unrelated integrations. Incorporate the current [GPT instructions](GPT_INSTRUCTIONS.md), then import the deployed schema from:

`https://nicholas-ai-switchboard.2strongtrainers.workers.dev/openapi.json`

Confirm these seven operations:

- `switchboardHealth`
- `switchboardModels`
- `switchboardAsk`
- `routeNicholasTool`
- `createHermesJob`
- `listHermesJobs`
- `getHermesJob`

Hermes uses the existing Cloudflare queue and authorized Linux runner. A MacBook is not required. Preserve the existing API key / Bearer authentication; a schema refresh does not require a credential rotation or a Keychain copy. Muse must use its separate scoped `MUSE_HERMES_KEY` in its own secure storage.

Verify one harmless `research_readonly` job on `openrouter/free`, retain its exact ID, and retrieve the completed result and worker logs. Then verify the independent Muse submission and both directions of cross-agent retrieval as specified in the runbook. A queued job, a synthetic credential test, or another assistant's report is not that acceptance. Do not call Ox/Qwen/Auto paid routes merely to test Hermes.

The existing Action-equipped GPT and ordinary ChatGPT app connections have distinct permissions. A Rube/Composio error does not establish that the Switchboard is down. Check the real Action response and live endpoint.
