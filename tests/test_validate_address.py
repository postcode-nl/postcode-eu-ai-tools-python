from pathlib import Path
from typing import Any

import pytest
import requests
import responses
from api_responses import (
    INVALID_CREDENTIALS,
    SUPPORTED_COUNTRIES,
    SUPPORTED_COUNTRIES_BY_ISO3,
    SUPPORTED_COUNTRIES_URL,
    fixture,
    validate_match,
    validate_response,
    validate_url,
    write_supported_countries_cache,
)
from mcp import Client
from responses import matchers

pytestmark = pytest.mark.anyio

ADDRESS = {'country': 'BEL', 'postcode': '2000', 'locality': 'antwerpen', 'street': 'leystraat', 'building': '11'}


@pytest.fixture(autouse=True)
def supported_countries_cached(tmp_path: Path) -> None:
    write_supported_countries_cache(tmp_path / 'cache', SUPPORTED_COUNTRIES_BY_ISO3)


async def validate(client: Client, **address: str) -> dict[str, Any]:
    result = await client.call_tool('validate_address', address)
    assert not result.is_error
    assert result.structured_content is not None
    return result.structured_content


async def test_full_address_match_is_returned(client: Client, api: responses.RequestsMock):
    api.get(
        validate_url('BEL'),
        match=[matchers.query_param_matcher(
            {'postcode': '2000', 'locality': 'antwerpen', 'street': 'leystraat', 'building': '11'}
        )],
        json=fixture('validate-bel-leystraat-11'),
    )

    result = await validate(client, **ADDRESS)

    assert result == fixture('validate-bel-leystraat-11')['matches'][0]
    assert result['address']['street'] == 'Leysstraat'


async def test_full_address_match_is_returned_for_any_supported_country(client: Client, api: responses.RequestsMock):
    api.get(validate_url('NOR'), json=fixture('validate-nor-kirsten-flagstads-plass-1'))

    result = await validate(client, country='NOR', locality='Oslo', street='Kirsten Flagstads plass', building='1')

    assert result == fixture('validate-nor-kirsten-flagstads-plass-1')['matches'][0]


async def test_match_with_unknown_building_name_is_accepted(client: Client, api: responses.RequestsMock):
    match = validate_match(grade='A', validation_level='BuildingPartial')
    api.get(validate_url('BEL'), json=validate_response(match))

    result = await validate(client, **ADDRESS)

    assert result == match


async def test_address_without_building_is_rejected(client: Client, api: responses.RequestsMock):
    api.get(validate_url('BEL'), json=fixture('validate-bel-kerkstraat'))

    result = await validate(client, country='BEL', locality='antwerpen', street='kerkstraat')

    assert result == {'error': 'Not a full address, provide more address parts'}


@pytest.mark.parametrize(
    ('match', 'error'),
    [
        (validate_match(is_ambiguous=True), 'The address is ambiguous'),
        (validate_match(grade='C'), 'The address has low grade'),
        (validate_match(grade='F'), 'The address has low grade'),
        (validate_match(validation_level='Street'), 'Not a full address, provide more address parts'),
        (validate_match(validation_level='None'), 'Not a full address, provide more address parts'),
    ],
)
async def test_uncertain_or_partial_match_is_rejected(
    client: Client, api: responses.RequestsMock, match: dict[str, Any], error: str
):
    api.get(validate_url('BEL'), json=validate_response(match))

    result = await validate(client, **ADDRESS)

    assert result == {'error': error}


async def test_no_match_is_reported(client: Client, api: responses.RequestsMock):
    api.get(validate_url('BEL'), json=validate_response())

    result = await validate(client, **ADDRESS)

    assert result == {'error': 'No match found'}


async def test_unsupported_country_is_rejected_without_validation_request(client: Client, api: responses.RequestsMock):
    result = await validate(client, **(ADDRESS | {'country': 'KAZ'}))

    assert result == {'error': 'Country not supported'}
    assert len(api.calls) == 0


async def test_country_code_is_case_insensitive(client: Client, api: responses.RequestsMock):
    api.get(validate_url('BEL'), json=validate_response(validate_match()))

    result = await validate(client, **(ADDRESS | {'country': 'bel'}))

    assert result == validate_match()


async def test_api_failure_is_reported_as_tool_error(client: Client, api: responses.RequestsMock):
    api.get(validate_url('BEL'), status=INVALID_CREDENTIALS['status'], body=INVALID_CREDENTIALS['body'])

    result = await client.call_tool('validate_address', ADDRESS)

    assert result.is_error
    assert 'Could not authenticate' in str(result.content)


async def test_unreachable_api_is_reported_as_tool_error_when_countries_are_not_cached(
    client: Client, api: responses.RequestsMock, tmp_path: Path
):
    (tmp_path / 'cache' / 'supported-countries.json').unlink()
    api.get(SUPPORTED_COUNTRIES_URL, body=requests.ConnectionError('API unreachable'))

    result = await client.call_tool('validate_address', ADDRESS)

    assert result.is_error
    assert 'Connection error' in str(result.content)
    assert [call.request.url for call in api.calls] == [SUPPORTED_COUNTRIES_URL]


async def test_supported_countries_are_fetched_when_not_cached(
    client: Client, api: responses.RequestsMock, tmp_path: Path
):
    (tmp_path / 'cache' / 'supported-countries.json').unlink()
    api.get(SUPPORTED_COUNTRIES_URL, json=SUPPORTED_COUNTRIES)
    api.get(validate_url('BEL'), json=validate_response(validate_match()))

    result = await validate(client, **ADDRESS)

    assert result == validate_match()
