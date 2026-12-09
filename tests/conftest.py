from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import responses
from mcp import Client

from postcode_eu_ai_tools import PostcodeEuTools
from postcode_eu_ai_tools.__main__ import create_server


@pytest.fixture
def anyio_backend() -> str:
    return 'asyncio'


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests away from the user's cache, config and credentials.

    The platformdirs functions are patched directly, because not every platform honours XDG variables.
    """
    monkeypatch.setattr('postcode_eu_ai_tools.tools.user_cache_dir', lambda *args, **kwargs: str(tmp_path / 'cache'))
    monkeypatch.setattr('postcode_eu_ai_tools.utils.user_config_dir', lambda *args, **kwargs: str(tmp_path / 'config'))
    monkeypatch.delenv('POSTCODE_EU_API_KEY', raising=False)
    monkeypatch.delenv('POSTCODE_EU_API_SECRET', raising=False)


@pytest.fixture
def api() -> Iterator[responses.RequestsMock]:
    """The Postcode.eu API. Requests to unregistered URLs fail with a connection error."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock


@pytest.fixture
async def client(api: responses.RequestsMock) -> AsyncIterator[Client]:
    """An MCP client connected in memory to the server."""
    server = create_server(PostcodeEuTools('key', 'secret'))
    async with Client(server, raise_exceptions=True, read_timeout_seconds=10) as connected:
        yield connected
