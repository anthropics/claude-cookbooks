# Porting example: E2B

Runs the **same** `hosting/Dockerfile` on [E2B](https://e2b.dev) by converting
it into an E2B sandbox template. You get a public HTTPS URL per sandbox, and
each sandbox is a Firecracker microVM.

## Prerequisites

```bash
pip install e2b
export E2B_API_KEY=...          # from https://e2b.dev/dashboard
export ANTHROPIC_API_KEY=...
```

## Deploy

```bash
cd claude_agent_sdk/
python hosting/e2b/e2b_app.py
```

This builds the Dockerfile remotely on E2B as the template `research-agent`
(build context = `claude_agent_sdk/`, same as local; rebuilds reuse cached
layers), starts a sandbox from it, runs `serve` inside, and prints a URL.

Two differences from the Docker image:

- **No ENTRYPOINT.** E2B runs a Dockerfile's `ENTRYPOINT` once at build time
  and snapshots the running process. The default entrypoint is the ephemeral
  `run_once` path, which exits without `$PROMPT` and fails the build, so
  `e2b_app.py` drops it and starts `serve` in each sandbox instead. That is
  also how `ANTHROPIC_API_KEY` reaches the server without being baked into the
  template.
- **Runs as root.** E2B runs commands as `user` by default; the image is built
  to run as root and keeps session state in `/data` at the filesystem root, so
  `serve` runs with `user="root"`, as it does under Docker.

## Talk to it

The deploy script prints a `url:` and a `token:` line; set `E2B_URL` and
`E2B_TOKEN` from them. The URL is public, so the server requires the bearer
token on the messages endpoint (only `/health` is open):

```bash
curl -N -X POST "$E2B_URL/sessions/demo-1/messages" \
  -H "Authorization: Bearer $E2B_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"What are the latest AI agent trends?"}'
```

A follow-up to the same `session_id` resumes the conversation:

```bash
curl -N -X POST "$E2B_URL/sessions/demo-1/messages" \
  -H "Authorization: Bearer $E2B_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Tell me more about the second one."}'
```

## Persistence

Session transcripts live on the sandbox's own disk under `/data`, so follow-up
turns to the same `session_id` resume while the sandbox is alive. For
transcripts that outlive the sandbox, use a
[`SessionStore`](https://code.claude.com/docs/en/agent-sdk/session-storage).

## Liveness

E2B kills the sandbox when the `timeout` passed to `Sandbox.create` (1 hour
here) expires; it does not probe `GET /health`. Point your own monitoring at
`/health` and recreate the sandbox when it stops answering.

## Teardown

```bash
python hosting/e2b/teardown.py
```

Kills this app's sandboxes and deletes the template, so nothing is left running.
