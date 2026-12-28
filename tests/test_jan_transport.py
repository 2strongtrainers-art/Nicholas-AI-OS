"""Real Bash/curl over ephemeral loopback. Jan, model replies and Mac APIs are synthetic."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest

ADAPTER = Path(__file__).resolve().parents[1] / "scripts/jan_local_qwen_mac.sh"
MODEL = "Qwen3.5-9B-Q4_K_M"
KEY = "synthetic-local-key-DO-NOT-LOG"
RUN = "abcdef12-3456-4789-8345-123456789abc"
TEXT = 'Summarize "this"\n$(touch injected) `touch injected` ; echo dangerous'
ANSWERS = ["LOCAL_QWEN_OK", "83", ",".join(map(str, range(1, 41))), "OK-abcdef12", TEXT]

# Feed the fixed embedded JXA program to Node. Request/response data stays in files.
JXA = """
const fs = require('node:fs'), vm = require('node:vm');
const program = fs.readFileSync(process.argv[4], 'utf8');
console.log(vm.runInNewContext(program + '\\nrun(args)', {
  args: process.argv.slice(5),
  ObjC: {import(){}, unwrap(x){return x;}},
  $: {NSString: {stringWithContentsOfFileEncodingError(p){return fs.readFileSync(p,'utf8');}}}
}));
"""


class Jan(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(data.encode())

    def do_GET(self):
        s = self.server
        if self.path != "/v1/models":
            return self.reply(404, "{}")
        if "Authorization" not in self.headers:
            return self.reply(403 if s.fault == "probe" else 401, KEY)
        if self.headers["Authorization"] != "Bearer " + KEY or s.fault == "key":
            return self.reply(403, KEY)
        s.listings += 1
        # Replace the listener or the selected model just before the real job.
        if s.listings == 6 and s.fault == "pid":
            (s.root / "pid").write_text("5678")
        model = "Qwen3.5-2B" if s.listings == 6 and s.fault == "model" else MODEL
        self.reply(200, json.dumps({"data": [{"id": model, "owned_by": "llama.cpp"}]}))

    def do_POST(self):
        s = self.server
        if self.path != "/v1/chat/completions" or self.headers.get("Authorization") != "Bearer " + KEY:
            return self.reply(403, KEY)
        s.posts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        n = len(s.posts) - 1
        answer = "84" if n == 1 and s.fault == "qa" else ANSWERS[n]
        def chunk(delta, stop=None):
            event = dict(id="mock", object="chat.completion.chunk", model=MODEL,
                         choices=[dict(index=0, delta=delta, finish_reason=stop)])
            return "data: " + json.dumps(event) + "\r\n\r\n"
        self.reply(200, chunk({"role": "assistant"}) + chunk({"content": answer})
                   + chunk({}, "stop") + "data: [DONE]\r\n\r\n", "text/event-stream")


class JanTransportTests(unittest.TestCase):
    def invoke(self, fault="", key=KEY, args=None):
        with tempfile.TemporaryDirectory() as folder, HTTPServer(("127.0.0.1", 0), Jan) as server:
            root = server.root = Path(folder)
            server.fault, server.posts, server.listings = fault, [], 0
            port = str(server.server_port)
            script = ADAPTER.read_text().replace("1337", port)
            (root / "pid").write_text("1234")
            (root / "shim.js").write_text(JXA)
            stubs = {
                "/usr/bin/uname": "echo Darwin",
                "/usr/bin/uuidgen": "echo " + RUN,
                "/bin/ps": "echo /Applications/Jan.app/Contents/MacOS/Jan-Desktop",
                "/usr/bin/codesign": "exit 0",
                "/usr/sbin/lsof": f'echo "p$(cat pid)"; echo n127.0.0.1:{port}',
                "/usr/bin/osascript": 'exec "$NODE" shim.js "$@"',
            }
            for path, command in stubs.items():
                target = root / Path(path).name
                target.write_text('#!/bin/bash\n[ -z "$JAN_LOCAL_API_KEY" ] || exit 1\n' + command + '\n')
                target.chmod(0o700)
                script = script.replace(path, '"$TMPDIR/' + target.name + '"')
            (root / "adapter").write_text(script)
            worker = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
            worker.start()
            try:
                result = subprocess.run(
                    ["/bin/bash", "adapter"] + (args or ["--swarm", "summarize", "example-1"]),
                    env={"TMPDIR": folder, "JAN_LOCAL_API_KEY": key, "NODE": shutil.which("node")},
                    cwd=root, input=TEXT, text=True, capture_output=True, timeout=30)
            finally:
                server.shutdown()
                worker.join()
            self.assertFalse((root / "injected").exists())
            self.assertFalse(list(root.glob("nick-qwen.*")))
            self.assertNotIn(key, result.stdout + result.stderr + json.dumps(server.posts))
            return result, server.posts

    def test_key_length_and_header_safety(self):
        for key in ("a" * 513, "test\nheader", "tab\there"):
            result, posts = self.invoke(key=key)
            self.assertIn("Invalid local API key", result.stderr)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(posts)
        result, posts = self.invoke(key="a" * 512)
        self.assertIn("403", result.stderr)  # valid syntax made it to the simulated server
        self.assertFalse(posts)

    def test_permission_boundaries_and_diagnostic(self):
        for args in (["--ask"], ["--swarm", "send", "id"], ["--swarm", "draft", "../id"],
                     ["--swarm", "draft", "id", "--url"], ["--smoke", "untrusted"]):
            result, posts = self.invoke(args=args)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(posts)
        result, posts = self.invoke(args=["--diagnose"])
        self.assertEqual(result.returncode, 0)
        self.assertIn("No model request", result.stdout)
        self.assertFalse(posts)

    def test_verified_same_process_job_is_only_a_draft(self):
        result, posts = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(posts), 5)
        for post in posts:
            self.assertEqual(post["model"], MODEL)
            self.assertIs(post["stream"], True)
            self.assertNotIn("tools", post)
        self.assertEqual(posts[-1]["messages"][1], {"role": "user", "content": TEXT})
        receipt, output = map(json.loads, result.stdout.splitlines())
        self.assertEqual(receipt["status"], "VERIFIED_SCOPE")
        self.assertEqual(receipt["run_id"], RUN)
        self.assertNotIn("touch injected", str(receipt))
        self.assertEqual(output, dict(task_id="example-1", operation="summarize", model=MODEL,
                                      run_id=RUN, status="DRAFT_REVIEW_REQUIRED", trusted=False, text=TEXT))

    def test_failures_never_dispatch_the_job(self):
        for fault, count, message in [("probe", 0, "403"), ("key", 0, "403"), ("qa", 4, "FAILED_QA"),
                                      ("pid", 4, "Jan restarted"), ("model", 4, "Jan model changed")]:
            with self.subTest(fault=fault):
                result, posts = self.invoke(fault)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(len(posts), count)
                self.assertNotIn("touch injected", str(posts))
