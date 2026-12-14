from typing import Any

import pytest
import responses
from api_responses import INVALID_CREDENTIALS, dutch_address, dutch_address_url, fixture
from mcp import Client

pytestmark = pytest.mark.anyio


async def lookup(client: Client, postcode: str, house_number: str) -> dict[str, Any]:
    result = await client.call_tool(
        'lookup_dutch_address', {'postcode': postcode, 'house_number_and_addition': house_number}
    )
    assert not result.is_error
    assert result.structured_content is not None
    return result.structured_content


async def test_valid_address_is_returned_unchanged(client: Client, api: responses.RequestsMock):
    api.get(dutch_address_url('2012ES', 30), json=dutch_address())

    result = await lookup(client, '2012ES', '30')

    assert result == {'address': dutch_address(), 'status': 'valid', 'house_number_suggestions': None}


@pytest.mark.parametrize(
    ('house_number', 'number', 'addition'),
    [('123A', 123, 'A'), ('1 101', 1, '101'), ('67 III', 67, 'III'), ('3 B 12', 3, 'B 12')],
)
async def test_house_number_addition_is_looked_up_separately(
    client: Client, api: responses.RequestsMock, house_number: str, number: int, addition: str
):
    api.get(
        dutch_address_url('2012ES', number, addition),
        json=dutch_address(houseNumber=number, houseNumberAddition=addition, houseNumberAdditions=['', addition]),
    )

    result = await lookup(client, '2012ES', house_number)

    assert result['status'] == 'valid'


async def test_addition_is_matched_case_insensitively(client: Client, api: responses.RequestsMock):
    api.get(
        dutch_address_url('2012ES', 123, 'a'),
        json=dutch_address(houseNumber=123, houseNumberAddition='A', houseNumberAdditions=['A']),
    )

    result = await lookup(client, '2012ES', '123a')

    assert result['status'] == 'valid'


async def test_unknown_addition_returns_valid_house_numbers_as_suggestions(client: Client, api: responses.RequestsMock):
    api.get(dutch_address_url('2161AM', 166, 'b'), json=fixture('nl-2161AM-166b'))

    result = await lookup(client, '2161AM', '166b')

    assert result['status'] == 'houseNumberAdditionIncorrect'
    assert result['house_number_suggestions'] == ['166', '166 A']


async def test_missing_required_addition_returns_suggestions(client: Client, api: responses.RequestsMock):
    api.get(
        dutch_address_url('2161AM', 166),
        json=fixture('nl-2161AM-166b') | {'houseNumberAdditions': ['A', 'B']},
    )

    result = await lookup(client, '2161AM', '166')

    assert result['status'] == 'houseNumberAdditionIncorrect'
    assert result['house_number_suggestions'] == ['166 A', '166 B']


async def test_po_box_is_returned_as_valid_address(client: Client, api: responses.RequestsMock):
    api.get(dutch_address_url('1000AA', 1), json=fixture('nl-1000AA-1'))

    result = await lookup(client, '1000AA', '1')

    assert result['status'] == 'valid'
    assert result['address'] == fixture('nl-1000AA-1')


async def test_suggestions_for_many_additions_are_limited(client: Client, api: responses.RequestsMock):
    additions = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
    api.get(
        dutch_address_url('2012ES', 1, 'Z'),
        json=dutch_address(houseNumber=1, houseNumberAddition=None, houseNumberAdditions=additions),
    )

    result = await lookup(client, '2012ES', '1Z')

    assert result['house_number_suggestions'] == ['1 A', '1 B', '1 C', '1 D', '1 E']
    assert result['address']['houseNumberAdditions'] == ['A', 'B', 'C', 'D', 'E']


@pytest.mark.parametrize('house_number', ['abc', '0', '100000', ''])
async def test_invalid_house_number_is_rejected_without_api_request(
    client: Client, api: responses.RequestsMock, house_number: str
):
    result = await lookup(client, '2012ES', house_number)

    assert result == {'error': 'House number not valid'}
    assert len(api.calls) == 0


async def test_invalid_postcode_is_rejected_without_api_request(client: Client, api: responses.RequestsMock):
    result = await lookup(client, '20121ES', '30')

    assert 'invalid format' in result['error']
    assert len(api.calls) == 0


async def test_address_not_found_is_reported(client: Client, api: responses.RequestsMock):
    api.get(dutch_address_url('2012ES', 30), status=404, json={'exception': 'Not found', 'exceptionId': 'NotFound'})

    result = await lookup(client, '2012ES', '30')

    assert 'nothing could be found' in result['error']


async def test_api_failure_is_reported_as_tool_error(client: Client, api: responses.RequestsMock):
    api.get(dutch_address_url('2012ES', 30), status=INVALID_CREDENTIALS['status'], body=INVALID_CREDENTIALS['body'])

    result = await client.call_tool('lookup_dutch_address', {'postcode': '2012ES', 'house_number_and_addition': '30'})

    assert result.is_error
    assert 'Could not authenticate' in str(result.content)
