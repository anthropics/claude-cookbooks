"""Kill this app's sandboxes and delete the template.

Run when you're done with the cookbook so you aren't billed for idle resources::

    python hosting/e2b/teardown.py
"""

from __future__ import annotations

import os

from e2b import Sandbox, SandboxQuery, Template

# Inlined (not imported from e2b_app) to keep teardown free of build code.
TEMPLATE_NAME = os.environ.get("E2B_TEMPLATE", "research-agent")
APP_NAME = "research-agent-hosting"


def main() -> None:
    paginator = Sandbox.list(query=SandboxQuery(metadata={"app": APP_NAME}))
    while paginator.has_next:
        for info in paginator.next_items():
            print(f"killing sandbox {info.sandbox_id}")
            Sandbox.kill(info.sandbox_id)

    if Template.delete(TEMPLATE_NAME):
        print(f"deleted template {TEMPLATE_NAME}")


if __name__ == "__main__":
    main()
