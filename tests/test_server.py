import base64

import pytest
import responses
from mcp import Client

from postcode_eu_ai_tools import __version__

pytestmark = pytest.mark.anyio


async def test_server_identifies_itself_with_package_version_and_icon(client: Client):
    assert client.server_info is not None
    assert client.server_info.name == 'Postcode.eu address validation'
    assert client.server_info.version == __version__
    [icon] = client.server_info.icons or []
    prefix = 'data:image/svg+xml;base64,'
    assert icon.src.startswith(prefix)
    assert base64.b64decode(icon.src.removeprefix(prefix)).startswith(b'<?xml')


async def test_all_tools_are_listed(client: Client):
    result = await client.list_tools()

    assert {tool.name for tool in result.tools} == {
        'lookup_dutch_address',
        'get_supported_countries',
        'is_supported_country',
        'validate_address',
    }


@pytest.mark.parametrize('country', ['NLDX', 'NL', 'N1D', 'NLD\n'])
@pytest.mark.parametrize(
    ('tool', 'country_argument', 'other_arguments'),
    [('is_supported_country', 'country_iso3', {}), ('validate_address', 'country', {'street': 'Leysstraat'})],
)
async def test_country_code_must_be_three_letters(
    client: Client,
    api: responses.RequestsMock,
    tool: str,
    country_argument: str,
    other_arguments: dict[str, str],
    country: str,
):
    result = await client.call_tool(tool, other_arguments | {country_argument: country})

    assert result.is_error
    assert len(api.calls) == 0
