import io
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import call, patch

from scripts import deploy_switchboard_hosted as deploy

CURRENT = "12345678-1234-1234-1234-123456789abc"
CANDIDATE = "23456789-1234-1234-1234-123456789abc"
UNPUBLISHED = "34567890-1234-1234-1234-123456789abc"
SHA = "a" * 40
ENV = {
    "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": SHA,
    "CLOUDFLARE_ACCOUNT_ID": "a" * 32, "CLOUDFLARE_API_TOKEN": "test-only",
}
CURRENT_BINDINGS = [
    {"name": "SWITCHBOARD_API_KEY", "type": "secret_text"},
    {"name": "OPENROUTER_API_KEY", "type": "secret_text"},
    {"name": "ALLOW_PAID_AI", "type": "plain_text", "text": "false"},
    {"name": "OX_MODEL", "type": "plain_text", "text": "z-ai/owner-pin"},
    {"name": "HERMES_JOBS", "type": "kv_namespace", "namespace_id": "c" * 32},
]
STAGED_BINDINGS = CURRENT_BINDINGS + [
    {"name": "QWEN_MODEL", "type": "plain_text", "text": "qwen/qwen3.8-2.4t-a95b"},
]


def version(version_id, bindings, tag=None):
    return {"id": version_id, "resources": {"bindings": bindings}, "annotations": {"workers/tag": tag}}


class HostedDeploymentTests(unittest.TestCase):
    def test_recovery_payload_inherits_every_existing_binding_from_exact_active_version(self):
        existing = deploy.bindings(version(CURRENT, CURRENT_BINDINGS))
        config = deploy.deployment_config(json.loads((deploy.SERVICE / "wrangler.jsonc").read_text()), existing)
        payload = deploy.active_binding_payload(config, existing, existing, CURRENT, SHA, b"export default {}")
        for binding in payload["bindings"]:
            if binding["name"] in existing:
                self.assertEqual(binding, {"name": binding["name"], "type": "inherit", "version_id": CURRENT})
        self.assertNotIn("latest", json.dumps(payload))
        self.assertEqual(payload["annotations"]["workers/tag"], SHA)
        self.assertEqual(payload["bindings"][-1], {"name": "QWEN_MODEL", "type": "plain_text", "text": "qwen/qwen3.8-2.4t-a95b"})

    def test_pinned_upload_stages_only_the_existing_worker_and_rejects_redirects(self):
        with (
            patch.dict(os.environ, ENV, clear=True),
            patch.object(deploy.urllib.request, "build_opener") as opener,
        ):
            opener.return_value.open.return_value.__enter__.return_value = io.BytesIO(
                json.dumps({"success": True, "result": {"id": CANDIDATE}}).encode())
            self.assertEqual(deploy.upload_active_binding_version({"bindings": []}), CANDIDATE)
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.cloudflare.com/client/v4/accounts/" + "a" * 32 + "/workers/workers/nicholas-ai-switchboard/versions?deploy=false")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-only")
        self.assertNotIn(b"test-only", request.data)
        self.assertEqual(opener.return_value.open.call_args.kwargs, {"timeout": 90})
        self.assertIsInstance(opener.call_args.args[0], deploy.NoRedirect)
        self.assertIsNone(deploy.NoRedirect().redirect_request(None, None, 302, "", {}, "https://other.example/"))

    def test_upload_errors_never_echo_provider_bodies_or_credentials(self):
        error = deploy.urllib.error.HTTPError("https://api.cloudflare.com/", 403, "private-provider-message", {}, io.BytesIO(b"secret-value"))
        with patch.dict(os.environ, ENV, clear=True), patch.object(deploy.urllib.request, "build_opener") as opener:
            opener.return_value.open.side_effect = error
            with self.assertRaisesRegex(RuntimeError, "HTTP 403") as caught:
                deploy.upload_active_binding_version({})
        self.assertNotIn("private-provider-message", str(caught.exception))
        self.assertNotIn("secret-value", str(caught.exception))
        self.assertNotIn("test-only", str(caught.exception))

    def test_recovery_requires_paired_exact_version_ids_before_provider_calls(self):
        for additions in [
            {"SWITCHBOARD_ACTIVE_VERSION_ID": CURRENT},
            {"SWITCHBOARD_ACTIVE_VERSION_ID": "latest", "SWITCHBOARD_REVIEWED_LATEST_ID": UNPUBLISHED},
        ]:
            with patch.dict(os.environ, {**ENV, **additions}, clear=True), patch.object(deploy, "wrangler") as provider:
                with self.assertRaises(ValueError):
                    deploy.main()
                provider.assert_not_called()

    def test_recovery_pins_active_credentials_and_retains_verified_rollback(self):
        for fail_verification in (False, True):
            with self.subTest(fail_verification=fail_verification):
                live, latest = CURRENT, UNPUBLISHED
                def wrangler(*args, output_path=None):
                    nonlocal live
                    if args[:2] == ("deployments", "status"):
                        return json.dumps({"id": live, "versions": [{"version_id": live, "percentage": 100}]})
                    if args[:2] == ("versions", "view"):
                        return json.dumps(version(CURRENT, CURRENT_BINDINGS) if args[2] == CURRENT else version(CANDIDATE, STAGED_BINDINGS, SHA))
                    if args[:2] == ("versions", "list"):
                        return json.dumps([{"id": latest}])
                    if args[:2] == ("versions", "deploy"):
                        live = args[2].split("@")[0]
                        return ""
                    self.fail("Recovery must not invoke latest-inheriting Wrangler upload")
                def upload(payload):
                    nonlocal latest
                    self.assertTrue(all(binding["version_id"] == CURRENT for binding in payload["bindings"] if binding["type"] == "inherit"))
                    latest = CANDIDATE
                    return CANDIDATE
                env = {**ENV, "SWITCHBOARD_ACTIVE_VERSION_ID": CURRENT, "SWITCHBOARD_REVIEWED_LATEST_ID": UNPUBLISHED}
                with (
                    patch.dict(os.environ, env, clear=True),
                    patch.object(deploy, "wrangler", side_effect=wrangler),
                    patch.object(deploy, "build_bundle", return_value=b"export default {}"),
                    patch.object(deploy, "upload_active_binding_version", side_effect=upload) as stage,
                    patch.object(deploy, "verify_live", side_effect=RuntimeError("Live verification failed") if fail_verification else None),
                ):
                    if fail_verification:
                        with self.assertRaisesRegex(RuntimeError, "Live verification failed"):
                            deploy.main()
                    else:
                        deploy.main()
                stage.assert_called_once()
                self.assertEqual(live, CURRENT if fail_verification else CANDIDATE)

    def test_recovery_stops_before_upload_if_active_or_reviewed_latest_changes(self):
        for active, latest in [(CANDIDATE, UNPUBLISHED), (CURRENT, CANDIDATE)]:
            env = {**ENV, "SWITCHBOARD_ACTIVE_VERSION_ID": CURRENT, "SWITCHBOARD_REVIEWED_LATEST_ID": UNPUBLISHED}
            with (
                patch.dict(os.environ, env, clear=True),
                patch.object(deploy, "active_version", return_value=("deployment", active)),
                patch.object(deploy, "get_version", return_value=version(active, CURRENT_BINDINGS)),
                patch.object(deploy, "wrangler", return_value=json.dumps([{"id": latest}])),
                patch.object(deploy, "upload_active_binding_version") as upload,
            ):
                with self.assertRaisesRegex(RuntimeError, "changed"):
                    deploy.main()
                upload.assert_not_called()

    def test_preflight_only_reads_active_version_and_never_mutates_production(self):
        responses = [
            json.dumps({"id": "deployment", "versions": [{"version_id": CURRENT, "percentage": 100}]}),
            json.dumps(version(CURRENT, CURRENT_BINDINGS)),
            json.dumps([{"id": CURRENT}]),
            json.dumps({"id": "deployment", "versions": [{"version_id": CURRENT, "percentage": 100}]}),
        ]
        with (
            patch.dict(os.environ, {**ENV, "SWITCHBOARD_PREFLIGHT_ONLY": "true"}, clear=True),
            patch.object(deploy, "wrangler", side_effect=responses) as provider,
            patch.object(deploy, "verify_live") as smoke,
            patch("builtins.print") as output,
        ):
            deploy.main()
        self.assertEqual(provider.call_args_list, [
            call("deployments", "status", "--json"),
            call("versions", "view", CURRENT, "--json"),
            call("versions", "list", "--json"),
            call("deployments", "status", "--json"),
        ])
        smoke.assert_called_once_with(True)
        receipt = json.loads(output.call_args.args[0].split(" ", 1)[1])
        self.assertEqual(receipt["hermes_namespace_id"], "c" * 32)
        self.assertFalse(receipt["production_mutated"])
        self.assertTrue(receipt["latest_is_active"])
        self.assertTrue(receipt["latest_bindings_match_active"])
        self.assertNotIn("test-only", output.call_args.args[0])

    def test_preflight_rejects_an_active_deployment_change(self):
        responses = [
            json.dumps({"id": "deployment", "versions": [{"version_id": CURRENT, "percentage": 100}]}),
            json.dumps(version(CURRENT, CURRENT_BINDINGS)),
            json.dumps([{"id": CURRENT}]),
            json.dumps({"id": "other", "versions": [{"version_id": CANDIDATE, "percentage": 100}]}),
        ]
        with (
            patch.dict(os.environ, {**ENV, "SWITCHBOARD_PREFLIGHT_ONLY": "true"}, clear=True),
            patch.object(deploy, "wrangler", side_effect=responses) as provider,
            patch.object(deploy, "verify_live"),
        ):
            with self.assertRaisesRegex(RuntimeError, "changed during preflight"):
                deploy.main()
        self.assertEqual(provider.call_count, 4)

    def test_preflight_inspects_an_unpublished_version_without_promoting_it(self):
        staged = version(CANDIDATE, CURRENT_BINDINGS, SHA)
        staged["metadata"] = {"created_on": "2026-12-04T20:00:00Z"}
        responses = [
            json.dumps({"id": "deployment", "versions": [{"version_id": CURRENT, "percentage": 100}]}),
            json.dumps(version(CURRENT, CURRENT_BINDINGS)),
            json.dumps([{"id": CURRENT}, {"id": CANDIDATE}]),
            json.dumps(staged),
            json.dumps({"id": "deployment", "versions": [{"version_id": CURRENT, "percentage": 100}]}),
        ]
        with (
            patch.dict(os.environ, {**ENV, "SWITCHBOARD_PREFLIGHT_ONLY": "true"}, clear=True),
            patch.object(deploy, "wrangler", side_effect=responses) as provider,
            patch.object(deploy, "verify_live"),
            patch("builtins.print") as output,
        ):
            deploy.main()
        receipt = json.loads(output.call_args.args[0].split(" ", 1)[1])
        self.assertFalse(receipt["latest_is_active"])
        self.assertEqual(receipt["latest_version"], CANDIDATE)
        self.assertEqual(receipt["latest_tag_sha"], SHA)
        self.assertTrue(receipt["latest_bindings_match_active"])
        self.assertTrue(all(call.args[:2] in {
            ("versions", "list"), ("versions", "view"), ("deployments", "status")
        } for call in provider.call_args_list))

    def test_requires_trusted_main_and_connection_before_any_provider_call(self):
        for env in [{}, {**ENV, "GITHUB_REF": "refs/heads/test"}, {**ENV, "CLOUDFLARE_API_TOKEN": ""}]:
            with patch.dict(os.environ, env, clear=True), patch.object(deploy, "wrangler") as provider:
                with self.assertRaises(RuntimeError):
                    deploy.main()
                provider.assert_not_called()

    def test_uploads_verified_bindings_and_recovers_a_failed_promotion(self):
        for failure in (None, "verification", "before promotion", "after promotion"):
            with self.subTest(failure=failure):
                live = CURRENT
                changes = []

                def wrangler(*args, output_path=None):
                    nonlocal live
                    if args[:2] == ("deployments", "status"):
                        return json.dumps({"id": live, "versions": [{"version_id": live, "percentage": 100}]})
                    if args[:2] == ("versions", "view"):
                        if args[2] == CURRENT:
                            return json.dumps(version(CURRENT, CURRENT_BINDINGS))
                        return json.dumps(version(CANDIDATE, STAGED_BINDINGS, SHA))
                    if args[:2] == ("versions", "list"):
                        return json.dumps([{"id": "older"}, {"id": CURRENT}])
                    if args[:2] == ("versions", "upload"):
                        config = json.loads(Path(args[args.index("--config") + 1]).read_text())
                        self.assertEqual(config["vars"], {"QWEN_MODEL": "qwen/qwen3.8-2.4t-a95b"})
                        self.assertEqual(config["kv_namespaces"], [{"binding": "HERMES_JOBS", "id": "c" * 32}])
                        self.assertIn("--keep-vars", args)
                        output_path.write_text(json.dumps({"type": "version-upload", "version_id": CANDIDATE}) + "\n")
                    elif args[:2] == ("versions", "deploy"):
                        changes.append(args[:2])
                        if args[2] == f"{CANDIDATE}@100%" and failure == "before promotion":
                            raise RuntimeError("Promotion rejected")
                        live = args[2].split("@")[0]
                        if live == CANDIDATE and failure == "after promotion":
                            raise subprocess.TimeoutExpired("wrangler versions deploy", 150)
                        return ""
                    else:
                        self.fail(f"Unexpected command {args[:2]}")
                    changes.append(args[:2])

                outcome = RuntimeError("Live verification failed") if failure == "verification" else None
                with (
                    patch.dict(os.environ, ENV, clear=True),
                    patch.object(deploy, "wrangler", side_effect=wrangler),
                    patch.object(deploy, "verify_live", side_effect=outcome) as smoke,
                ):
                    if failure == "verification":
                        with self.assertRaisesRegex(RuntimeError, "Live verification failed"):
                            deploy.main()
                    elif failure == "before promotion":
                        with self.assertRaisesRegex(RuntimeError, "Promotion rejected"):
                            deploy.main()
                    elif failure == "after promotion":
                        with self.assertRaises(subprocess.TimeoutExpired):
                            deploy.main()
                    else:
                        deploy.main()
                if failure in {"before promotion", "after promotion"}:
                    smoke.assert_not_called()
                else:
                    smoke.assert_called_once_with(True)
                expected = [("versions", "upload"), ("versions", "deploy")]
                if failure in {"verification", "after promotion"}:
                    expected.append(("versions", "deploy"))
                self.assertEqual(changes, expected)
                self.assertEqual(live, CURRENT if failure else CANDIDATE)

    def test_rollback_leaves_a_different_active_version_in_place(self):
        with (
            patch.object(deploy, "active_version", return_value=("another-deployment", "other-version")),
            patch.object(deploy, "wrangler") as provider,
        ):
            deploy.restore_previous_if_active(CANDIDATE, CURRENT)
        provider.assert_not_called()

    def test_rollback_requires_cloudflare_to_confirm_previous_version(self):
        with (
            patch.object(deploy, "active_version", return_value=("deployment", CANDIDATE)),
            patch.object(deploy, "wrangler", side_effect=RuntimeError("Rollback failed")),
        ):
            with self.assertRaisesRegex(RuntimeError, "Could not verify rollback"):
                deploy.restore_previous_if_active(CANDIDATE, CURRENT)

    def test_live_verification_checks_schema_and_auth_without_inference(self):
        properties = {
            "model": {"enum": ["ox", "qwen", "auto", "free", "qwen-flash"]},
            "max_tokens": {"default": 1500},
        }
        ask = {
            "operationId": "switchboardAsk",
            "requestBody": {"content": {"application/json": {"schema": {"properties": properties}}}},
        }
        health = json.dumps({"ok": True, "service": "nicholas-ai-switchboard", "atlas": True,
                             "tool_routing": True, "hermes_jobs": False})
        schema = json.dumps({"paths": {"/ask": {"post": ask}}})
        with patch.object(deploy, "public_get", side_effect=[(200, health), (200, schema), (401, "")]) as get:
            deploy.verify_live(False)
        self.assertEqual(get.call_args_list, [call("/health"), call("/openapi.json"), call("/models")])

    def test_restores_only_the_explicit_hermes_namespace(self):
        queue = CURRENT_BINDINGS[-1]
        existing = deploy.bindings(version(CURRENT, CURRENT_BINDINGS[:-1]))
        restored = deploy.restore_hermes_binding(existing, queue["namespace_id"])
        self.assertEqual(restored, {**existing, "HERMES_JOBS": queue})
        self.assertEqual(deploy.restore_hermes_binding(restored, queue["namespace_id"]), restored)
        for invalid in ("x" * 32, "d" * 32):
            with self.assertRaises(ValueError):
                deploy.restore_hermes_binding(restored, invalid)

    def test_staged_candidate_that_changes_the_spending_guard_cannot_deploy(self):
        changed = [row for row in STAGED_BINDINGS if row["name"] != "ALLOW_PAID_AI"]
        responses = [
            json.dumps({"id": CURRENT, "versions": [{"version_id": CURRENT, "percentage": 100}]}),
            json.dumps(version(CURRENT, CURRENT_BINDINGS)),
            json.dumps([{"id": CURRENT}, {"id": CANDIDATE, "annotations": {"workers/tag": SHA}}]),
            json.dumps(version(CANDIDATE, changed, SHA)),
        ]
        with (
            patch.dict(os.environ, ENV, clear=True),
            patch.object(deploy, "wrangler", side_effect=responses) as provider,
            patch.object(deploy, "verify_live") as smoke,
        ):
            with self.assertRaisesRegex(RuntimeError, "No traffic was moved"):
                deploy.main()
        self.assertEqual(provider.call_count, 4)
        smoke.assert_not_called()

    def test_unknown_binding_and_missing_secret_fail_closed(self):
        for rows in [
            CURRENT_BINDINGS + [{"name": "STORE", "type": "r2_bucket"}],
            CURRENT_BINDINGS[1:],
        ]:
            with self.assertRaises(ValueError):
                deploy.bindings(version(CURRENT, rows))
