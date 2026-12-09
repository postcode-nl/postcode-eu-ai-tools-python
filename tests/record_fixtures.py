"""Record real Postcode.eu API responses as test fixtures.

Every run makes real API calls: only rerun when the fixtures need refreshing. Usage:

    POSTCODE_EU_API_KEY=... POSTCODE_EU_API_SECRET=... uv run python tests/record_fixtures.py

Only response bodies (and the status for errors) are saved, no request headers or credentials.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any

import requests
from postcode_eu_api_client import Client

FIXTURES_DIR = Path(__file__).parent / 'fixtures'


def save(name: str, data: Any) -> None:
    path = FIXTURES_DIR / f'{name}.json'
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Saved {path.relative_to(Path.cwd()) if path.is_relative_to(Path.cwd()) else path}')


def main() -> None:
    try:
        key, secret = os.environ['POSTCODE_EU_API_KEY'], os.environ['POSTCODE_EU_API_SECRET']
    except KeyError:
        sys.exit('Set POSTCODE_EU_API_KEY and POSTCODE_EU_API_SECRET.')

    client = Client(key, secret, 'postcode-eu-ai-tools/record-fixtures')
    api_url = os.environ.get('POSTCODE_EU_API_URL')
    if api_url:
        client._SERVER_URL = api_url.rstrip('/') + '/'
    FIXTURES_DIR.mkdir(exist_ok=True)

    save('supported-countries', client.international_get_supported_countries())

    # Dutch addresses: a valid address, an unknown house number addition, and a PO box.
    save('nl-2012ES-30', client.dutch_address_by_postcode('2012ES', 30))
    save('nl-2161AM-166b', client.dutch_address_by_postcode('2161AM', 166, 'b'))
    save('nl-1000AA-1', client.dutch_address_by_postcode('1000AA', 1))

    # International validation: two full addresses (one with a typo) and an incomplete one.
    save('validate-bel-leystraat-11', client.validate('BEL', '2000', 'antwerpen', 'leystraat', '11'))
    save('validate-nor-kirsten-flagstads-plass-1', client.validate('NOR', None, 'Oslo', 'Kirsten Flagstads plass', '1'))
    save('validate-bel-kerkstraat', client.validate('BEL', None, 'antwerpen', 'kerkstraat'))

    # Bad credentials, recorded without the client so the raw error response is kept.
    response = requests.get(
        client._SERVER_URL + 'nl/v1/addresses/postcode/2012ES/30', auth=('invalid', 'invalid'), timeout=10
    )
    save('error-invalid-credentials', {'status': response.status_code, 'body': response.text})


if __name__ == '__main__':
    main()
