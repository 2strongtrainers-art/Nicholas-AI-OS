#!/bin/bash
# On-demand Mac-native Jan adapter: no Python, third-party runtime, or cloud.
set -euo pipefail
umask 077
export LC_ALL=C
HOST=127.0.0.1
PORT=1337
BASE="http://$HOST:$PORT/v1"
mode="${1:-}"
case "$mode" in
  --list-models|--smoke|--ask) ;;
  *) printf 'Usage: %s {--list-models|--smoke|--ask} [--model EXACT_ID]\n' "$0" >&2; exit 2;;
esac
requested=""
if [ "$#" -eq 3 ] && [ "$2" = '--model' ]; then requested="$3"
elif [ "$#" -ne 1 ]; then echo 'Invalid arguments.' >&2; exit 2; fi

die() { printf '%s\n' "$1" >&2; exit 2; }
[ "$(uname -s)" = Darwin ] || die 'This adapter requires macOS.'
[ -x /usr/bin/osascript ] && [ -x /usr/bin/curl ] || die 'macOS system tools unavailable.'
tmp="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/nick-qwen.XXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Permit repeated loopback listeners, but reject wildcard, LAN and missing IPv4.
listeners="$(/usr/sbin/lsof -nP -a -iTCP:1337 -sTCP:LISTEN -Fn 2>/dev/null | /usr/bin/sed -n 's/^n//p' || true)"
ipv4=0
while IFS= read -r address; do
  case "$address" in
    127.0.0.1:1337) ipv4=1 ;;
    '[::1]:1337') ;;
    *) die 'Jan port 1337 is not exclusively listening on loopback; inspect Local API Server settings.';;
  esac
done <<< "$listeners"
[ "$ipv4" = 1 ] || die 'Jan server is not listening on 127.0.0.1:1337.'
status="$(/usr/bin/curl -q --noproxy '*' --proto '=http' --connect-timeout 5 --max-time 10 -sS -o /dev/null -w '%{http_code}' "$BASE/models")" || die 'Jan API is not responding.'
case "$status" in 401|403) ;; *) die "Jan API did not reject an unauthenticated model-list request (HTTP $status); set a local key and restart."; esac
key="${JAN_LOCAL_API_KEY:-}"
unset JAN_LOCAL_API_KEY
if [ -z "$key" ]; then
  printf 'Local Jan API key (hidden): ' >&2
  IFS= read -r -s key </dev/tty || die 'Missing key.'
  printf '\n' >&2
fi
[[ "$key" =~ ^[[:graph:]]{1,512}$ ]] || die 'Invalid local API key.'
printf 'Authorization: Bearer %s\n' "$key" > "$tmp/auth"
unset key

# Use the built-in JXA runtime for JSON, never eval or process user text as code.
cat > "$tmp/json.js" <<'JXA'
ObjC.import("Foundation");
function read(path) {
    var value = ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(
        path, $.NSUTF8StringEncoding, null));
    if (typeof value !== "string") throw Error("Read failed.");
    return value;
}
function parse(path) { return JSON.parse(read(path)); }
function candidate(s) {
    return typeof s === "string" && s.length <= 200 &&
        /(?:^|[/._-])qwen3[._-]5[-_ ]9b(?:$|[/._-])/i.test(s) &&
        !/[\x00-\x1f\x7f]/.test(s);
}
function count(n) { return typeof n === "number" && isFinite(n) && n >= 0 && Math.floor(n) === n ? n : null; }
function run(a) {
    var action = a[0], v, m, c, result, checks, i;
    if (action === "models" || action === "select") {
        v = parse(a[1]);
        if (!v || !Array.isArray(v.data)) throw Error("Invalid models.");
        m = [];
        v.data.forEach(function(row) {
            if (row && candidate(row.id) && m.indexOf(row.id) === -1) m.push(row.id);
        });
        m.sort();
        if (action === "models") return JSON.stringify(m, null, 2);
        if (a[2]) {
            if (m.indexOf(a[2]) === -1) throw Error("Requested model not listed.");
            return a[2];
        }
        if (m.length !== 1) throw Error("Missing or ambiguous model.");
        return m[0];
    }
    if (action === "request") {
        var prompt = read(a[2]);
        if (!candidate(a[1]) || !prompt.trim() || prompt.length > 12000) throw Error("Invalid model or prompt.");
        return JSON.stringify({model:a[1], messages:[
            {role:"system",content:"You are a local text-only draft assistant for Nicholas AI OS. Use only supplied text. Do not claim external actions. Mark unknowns. No tools are available. Return a draft for human review."},
            {role:"user",content:prompt}],stream:false,max_tokens:512,temperature:0.2});
    }
    if (action === "answer" || action === "check") {
        v = parse(a[1]);
        if (!v || v.model !== a[2] || !candidate(a[2]) || !Array.isArray(v.choices) || !v.choices.length) throw Error("Model identity or response mismatch.");
        c = v.choices[0];
        if (!c || c.finish_reason !== "stop" || !c.message || (c.message.tool_calls && (!Array.isArray(c.message.tool_calls) || c.message.tool_calls.length)) ||
            c.message.function_call || typeof c.message.content !== "string" || !c.message.content.trim()) throw Error("Incomplete or tool response.");
        result = c.message.content.trim();
        if (action === "answer") return result;
        var name = a[3], elapsed = Number(a[4]), expected;
        if (name === "marker") expected = "LOCAL_QWEN_OK";
        else if (name === "arithmetic") expected = "83";
        else if (name === "format") {
            var nums = []; for (i=1;i<=40;i++) nums.push(String(i));
            expected = nums.join(",");
            result = result.replace(/\s+/g, "");
        } else throw Error("Unknown test case.");
        var usage = v.usage || {};
        return JSON.stringify({task:name,accepted:result===expected,elapsed_seconds:elapsed,
            input_tokens:count(usage.prompt_tokens),output_tokens:count(usage.completion_tokens)});
    }
    if (action === "receipt" || action === "verdict") {
        if (action === "verdict") {
            v = parse(a[1]);
            return v.status === "VERIFIED_SCOPE" ? "PASS" : "FAIL";
        }
        checks = read(a[1]).trim().split("\n").map(function(line){return JSON.parse(line);});
        if (checks.length !== 3 || checks.map(function(x){return x.task;}).join(",") !== "marker,arithmetic,format") throw Error("Invalid receipt cases.");
        return JSON.stringify({status:checks.every(function(x){return x.accepted===true;}) ? "VERIFIED_SCOPE" : "FAILED_QA",
            observed_at_utc:new Date().toISOString(),scope:"Three synthetic text-only requests to loopback; independent receiver acknowledgment pending",
            model:a[2],endpoint:"http://127.0.0.1:1337/v1",checks:checks,provider_api_cost_usd:"0 (local Jan only)",
            paid_provider_calls:0,outbound_actions:0,tool_execution:false,production_deployment:false,
            receiver_acknowledgment:"unobserved",adapter:"macOS native"},null,2);
    }
    throw Error("Invalid action.");
}
JXA
jxa() {
  /usr/bin/osascript -l JavaScript "$tmp/json.js" "$@" 2>/dev/null || die 'Jan response or JSON conversion failed; verify the 9B model ID and reasoning settings.'
}
call() {
  local route="$1" http
  case "$route" in
    models)
      http="$(/usr/bin/curl -q --noproxy '*' --proto '=http' --connect-timeout 5 --max-time 120 --max-filesize 1048576 -sS --header "@$tmp/auth" -o "$tmp/response" -w '%{http_code}' "$BASE/models")" || die 'Jan model listing failed.'
      ;;
    chat/completions)
      http="$(/usr/bin/curl -q --noproxy '*' --proto '=http' --connect-timeout 5 --max-time 120 --max-filesize 1048576 -sS --header "@$tmp/auth" -H 'Content-Type: application/json' --data-binary "@$tmp/request" -o "$tmp/response" -w '%{http_code}' "$BASE/chat/completions")" || die 'Jan completion failed.'
      ;;
    *) die 'Endpoint not allowed.';;
  esac
  case "$http" in 2[0-9][0-9]) ;; *) die "Jan HTTP status $http; no fallback.";; esac
}
call models
if [ "$mode" = --list-models ]; then jxa models "$tmp/response"; exit 0; fi
model="$(jxa select "$tmp/response" "$requested")"
if [ "$mode" = --ask ]; then
  /bin/dd bs=1 count=48001 of="$tmp/prompt" 2>/dev/null
  [ "$(wc -c < "$tmp/prompt" | tr -d ' ')" -le 48000 ] || die 'Prompt byte limit exceeded.'
  jxa request "$model" "$tmp/prompt" > "$tmp/request"
  call chat/completions
  jxa answer "$tmp/response" "$model"
  exit 0
fi
: > "$tmp/checks"
run_case() {
  local name="$1" question="$2" start
  printf '%s' "$question" > "$tmp/prompt"
  jxa request "$model" "$tmp/prompt" > "$tmp/request"
  start=$SECONDS
  call chat/completions
  jxa check "$tmp/response" "$model" "$name" "$((SECONDS-start))" >> "$tmp/checks"
}
run_case marker 'Return exactly LOCAL_QWEN_OK and nothing else.'
run_case arithmetic 'Return only the integer answer: 37 + 58 - 12.'
run_case format 'Return exactly the comma-separated integers from 1 to 40 with no other text.'
jxa receipt "$tmp/checks" "$model" > "$tmp/receipt"
cat "$tmp/receipt"
[ "$(jxa verdict "$tmp/receipt")" = PASS ]
