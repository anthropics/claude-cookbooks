"""Deploy the research agent to E2B as a sandbox template.

This reuses ``hosting/Dockerfile`` (the same image tier 1 runs locally): E2B
converts it into a sandbox template, and each deploy starts a sandbox from that
template running ``serve``.

Run from ``claude_agent_sdk/``::

    python hosting/e2b/e2b_app.py

Prereqs: ``pip install e2b`` and ``E2B_API_KEY`` plus ``ANTHROPIC_API_KEY`` in
the environment.
"""

from __future__ import annotations

import os
import secrets
import time
import urllib.request
from pathlib import Path

from e2b import Sandbox, Template, default_build_logger

TEMPLATE_NAME = os.environ.get("E2B_TEMPLATE", "research-agent")
APP_NAME = "research-agent-hosting"

# Build context must be claude_agent_sdk/ (the grandparent of this file) so the
# template can COPY research_agent/ and utils/ alongside hosting/.
BUILD_CONTEXT = Path(__file__).resolve().parents[2]
DOCKERFILE = BUILD_CONTEXT / "hosting" / "Dockerfile"
DOCKERIGNORE = BUILD_CONTEXT / "hosting" / "Dockerfile.dockerignore"


def build() -> None:
    # E2B runs a Dockerfile's ENTRYPOINT once at build time and snapshots the
    # result. Here that would be the ephemeral run_once path, which exits
    # without $PROMPT and fails the build, and the API key is passed per
    # sandbox anyway. So drop it; deploy() starts `serve` in each sandbox.
    dockerfile = "\n".join(
        line for line in DOCKERFILE.read_text().splitlines() if not line.startswith("ENTRYPOINT")
    )
    ignore = [
        line
        for line in DOCKERIGNORE.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    template = Template(
        file_context_path=BUILD_CONTEXT, file_ignore_patterns=ignore
    ).from_dockerfile(dockerfile)
    # Cached layers make rebuilds fast when nothing changed.
    Template.build(
        template,
        TEMPLATE_NAME,
        cpu_count=2,
        memory_mb=2048,
        on_build_logs=default_build_logger(),
    )


def deploy() -> None:
    # Sandbox ports are reachable on a public HTTPS URL. server.py refuses
    # requests without this token when AGENT_AUTH_TOKEN is set, the same
    # minimal stand-in for a gateway that the Modal tier uses.
    auth_token = secrets.token_urlsafe(32)

    sandbox = Sandbox.create(
        TEMPLATE_NAME,
        envs={
            "ANTHROPIC_API_KEY": os.environ["ANTHROPIC_API_KEY"],
            "AGENT_AUTH_TOKEN": auth_token,
        },
        metadata={"app": APP_NAME},
        timeout=60 * 60,  # E2B kills the sandbox after this; the server never self-terminates
    )
    # The image runs as root under Docker (CLAUDE_CONFIG_DIR=/data is root-owned),
    # so run the server as root too. cwd must match the Dockerfile WORKDIR.
    sandbox.commands.run("./hosting/entrypoint.sh serve", background=True, cwd="/app", user="root")
    url = f"https://{sandbox.get_host(8000)}"

    for _ in range(60):
        try:
            # The URL is always https://, built from the sandbox host above.
            with urllib.request.urlopen(f"{url}/health", timeout=5) as resp:  # noqa: S310
                if resp.status == 200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        sandbox.kill()
        raise RuntimeError(f"server did not answer {url}/health")

    print(f"sandbox: {sandbox.sandbox_id}")
    print(f"url:     {url}")
    print(f"token:   {auth_token}")
    print()
    print("⚠️  The URL is public. The token is the only thing gating it; don't share both.")
    print()
    print("Try it:")
    print(
        f"  curl -N -X POST {url}/sessions/demo-1/messages \\\n"
        f"    -H 'Authorization: Bearer {auth_token}' \\\n"
        "    -H 'Content-Type: application/json' \\\n"
        '    -d \'{"prompt":"What are the latest AI agent trends?"}\''
    )


if __name__ == "__main__":
    os.environ["ANTHROPIC_API_KEY"]  # fail before the build, not after it
    build()
    deploy()
