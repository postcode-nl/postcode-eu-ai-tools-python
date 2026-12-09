"""The installed command, run as a separate process."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from postcode_eu_ai_tools import __version__

COMMAND = [sys.executable, '-m', 'postcode_eu_ai_tools']
# Fail instead of hanging when the process or the protocol gets stuck.
TIMEOUT = 30


def environment(tmp_path: Path, **variables: str) -> dict[str, str]:
    credentials = ('POSTCODE_EU_API_KEY', 'POSTCODE_EU_API_SECRET')
    env = {name: value for name, value in os.environ.items() if name not in credentials}
    # Keep the process away from the user's config and cache (honoured on Linux, which CI runs on).
    env |= {'XDG_CONFIG_HOME': str(tmp_path / 'config'), 'XDG_CACHE_HOME': str(tmp_path / 'cache')}
    return env | variables


def test_version_option_prints_package_version(tmp_path: Path):
    result = subprocess.run(
        [*COMMAND, '--version'],
        check=False,
        timeout=TIMEOUT,
        env=environment(tmp_path),
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip().endswith(__version__)


def test_missing_credentials_exit_with_error_and_nothing_on_stdout(tmp_path: Path):
    result = subprocess.run(
        COMMAND,
        check=False,
        timeout=TIMEOUT,
        env=environment(tmp_path),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout == ''
    assert 'POSTCODE_EU_API_KEY' in result.stderr


@pytest.mark.anyio
async def test_server_starts_over_stdio_and_lists_tools(tmp_path: Path):
    server = StdioServerParameters(
        command=COMMAND[0],
        args=COMMAND[1:],
        env=environment(tmp_path, POSTCODE_EU_API_KEY='key', POSTCODE_EU_API_SECRET='secret'),
    )

    async with Client(server, read_timeout_seconds=TIMEOUT) as client:
        server_info = client.server_info
        result = await client.list_tools()

    assert server_info is not None
    assert server_info.version == __version__
    assert len(result.tools) == 4
