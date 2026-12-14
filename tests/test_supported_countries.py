from pathlib import Path

import pytest
import responses
from api_responses import (
    SUPPORTED_COUNTRIES,
    SUPPORTED_COUNTRIES_BY_ISO3,
    SUPPORTED_COUNTRIES_URL,
    write_supported_countries_cache,
)
from mcp import Client

pytestmark = pytest.mark.anyio

ONE_DAY = 86400


async def get_supported_countries(client: Client) -> dict[str, str]:
    result = await client.call_tool('get_supported_countries', {})
    assert not result.is_error
    assert result.structured_content is not None
    return result.structured_content


async def is_supported_country(client: Client, country: str) -> bool:
    result = await client.call_tool('is_supported_country', {'country_iso3': country})
    assert not result.is_error
    assert result.structured_content is not None
    return result.structured_content['result']


async def test_countries_are_listed_by_iso3_code(client: Client, api: responses.RequestsMock):
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    countries = await get_supported_countries(client)

    assert len(countries) == len(SUPPORTED_COUNTRIES)
    assert countries['NOR'] == 'Norway'


@pytest.mark.parametrize(('country', 'supported'), [('NOR', True), ('nor', True), ('KAZ', False)])
async def test_country_support_is_checked_case_insensitively(
    client: Client, api: responses.RequestsMock, country: str, supported: bool
):
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    assert await is_supported_country(client, country) is supported


async def test_countries_are_cached_between_calls(client: Client, api: responses.RequestsMock):
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    await get_supported_countries(client)
    await is_supported_country(client, 'BEL')
    await get_supported_countries(client)

    assert len(api.calls) == 1


async def test_expired_cache_is_refreshed(client: Client, api: responses.RequestsMock, tmp_path: Path):
    write_supported_countries_cache(tmp_path / 'cache', {'XXX': 'Old country'}, age=ONE_DAY + 1)
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    assert await get_supported_countries(client) == SUPPORTED_COUNTRIES_BY_ISO3


@pytest.mark.parametrize(
    'content',
    [
        'not json',
        '',
        '[]',
        '{"timestamp": 1}',
        '{"timestamp": "today", "countries": {"NLD": "Netherlands"}}',
        '{"timestamp": 9999999999, "countries": ["NLD"]}',
    ],
)
async def test_unusable_cache_is_ignored(
    client: Client, api: responses.RequestsMock, tmp_path: Path, content: str
):
    cache_file = write_supported_countries_cache(tmp_path / 'cache', {})
    cache_file.write_text(content)
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    assert await get_supported_countries(client) == SUPPORTED_COUNTRIES_BY_ISO3


async def test_unwritable_cache_does_not_break_tool(client: Client, api: responses.RequestsMock, tmp_path: Path):
    (tmp_path / 'cache').write_text('a file where the cache directory should be')
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)

    assert await get_supported_countries(client) == SUPPORTED_COUNTRIES_BY_ISO3


@pytest.mark.parametrize(
    ('status', 'message'),
    [
        (401, 'Could not authenticate'),
        (429, 'Too many requests'),
        (503, 'not available'),
    ],
)
@pytest.mark.parametrize(
    ('tool', 'arguments'), [('get_supported_countries', {}), ('is_supported_country', {'country_iso3': 'NLD'})]
)
async def test_api_error_is_reported_with_its_message(
    client: Client, api: responses.RequestsMock, tool: str, arguments: dict[str, str], status: int, message: str
):
    api.get(SUPPORTED_COUNTRIES_URL, status=status, body='Error')

    result = await client.call_tool(tool, arguments)

    assert result.is_error
    assert message in str(result.content)
