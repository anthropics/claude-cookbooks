"""Memory-store slugs must use their remote POSIX paths on every host."""

from pathlib import PurePosixPath, PureWindowsPath
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from managed_agents import memory_distill_utils as memory


@pytest.fixture(params=[PurePosixPath, PureWindowsPath], ids=["posix", "windows"])
def host_path_flavor(request, monkeypatch):
    monkeypatch.setattr(memory, "Path", request.param)


@pytest.mark.usefixtures("host_path_flavor")
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/tidewick/overview.md", {"overview", "tidewick-overview"}),
        ("tidewick/overview.md", {"overview", "tidewick-overview"}),
        ("/overview.md", {"overview"}),
    ],
)
def test_memory_slugs_are_independent_of_host_path_flavor(path, expected):
    assert memory.slugs_for(path) == expected


def test_rooted_memory_slug_on_native_host():
    assert memory.slugs_for("/tidewick/overview.md") == {"overview", "tidewick-overview"}


@pytest.mark.usefixtures("host_path_flavor")
@pytest.mark.parametrize(
    ("target_slug", "target_exists"),
    [
        ("tidewick-overview", True),
        ("overview", True),
        ("missing", False),
        ("old", False),
    ],
)
def test_find_stubs_resolves_memory_slugs(target_slug, target_exists):
    stub = SimpleNamespace(
        id="old",
        path="/old.md",
        content_size_bytes=40,
        content=f"MOVED TO [[{target_slug}]]",
    )
    target = SimpleNamespace(id="target", path="/tidewick/overview.md", content_size_bytes=400)
    retrieve = Mock(return_value=stub)
    client = SimpleNamespace(
        beta=SimpleNamespace(
            memory_stores=SimpleNamespace(memories=SimpleNamespace(retrieve=retrieve))
        )
    )

    found = memory.find_stubs(client, "store-fixture", memories=[stub, target], only={"old"})

    assert found == [(stub, target_slug, target_exists)]
    retrieve.assert_called_once_with("old", memory_store_id="store-fixture", view="full")
