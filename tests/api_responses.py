"""Postcode.eu API URLs and responses, recorded from the real API (see record_fixtures.py)."""

import copy
import json
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

API_URL = 'https://api.postcode.eu/'
SUPPORTED_COUNTRIES_URL = API_URL + 'international/v1/supported-countries'

_FIXTURES_DIR = Path(__file__).parent / 'fixtures'


def fixture(name: str) -> Any:
    """A recorded API response body. Returns a fresh copy, so tests can modify it."""
    return json.loads((_FIXTURES_DIR / f'{name}.json').read_text(encoding='utf-8'))


def dutch_address_url(postcode: str, house_number: int, addition: str | None = None) -> str:
    url = f'{API_URL}nl/v1/addresses/postcode/{postcode}/{house_number}'
    return url if addition is None else f'{url}/{quote(addition)}'


def validate_url(country_iso3: str) -> str:
    return f'{API_URL}international/v1/validate/{country_iso3.lower()}'


def dutch_address(**overrides: Any) -> dict[str, Any]:
    """Julianastraat 30, Haarlem, with optional changes."""
    return fixture('nl-2012ES-30') | overrides


SUPPORTED_COUNTRIES: list[dict[str, str]] = fixture('supported-countries')

SUPPORTED_COUNTRIES_BY_ISO3 = {country['iso3']: country['name'] for country in SUPPORTED_COUNTRIES}


def write_supported_countries_cache(cache_dir: Path, countries: dict[str, str], age: float = 0) -> Path:
    cache_file = cache_dir / 'supported-countries.json'
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps({'timestamp': time.time() - age, 'countries': countries}))
    return cache_file


def validate_match(grade: str = 'B', validation_level: str = 'Building', is_ambiguous: bool = False) -> dict[str, Any]:
    """The match for "leystraat 11, 2000 antwerpen" (Leysstraat 11), with the given status."""
    match = copy.deepcopy(fixture('validate-bel-leystraat-11')['matches'][0])
    match['status'] = {'grade': grade, 'validationLevel': validation_level, 'isAmbiguous': is_ambiguous}
    return match


def validate_response(*matches: dict[str, Any]) -> dict[str, Any]:
    return fixture('validate-bel-leystraat-11') | {'matches': list(matches)}


INVALID_CREDENTIALS: dict[str, Any] = fixture('error-invalid-credentials')
