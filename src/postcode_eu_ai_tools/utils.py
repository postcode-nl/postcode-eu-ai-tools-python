import json
import os
import sys
import tomllib
from getpass import getpass

from platformdirs import user_config_dir

from ._version import PACKAGE_NAME


def get_config_file() -> str:
    config_dir = user_config_dir(PACKAGE_NAME, appauthor='Postcode.eu')
    return os.path.join(config_dir, 'config.toml')


def get_api_credentials() -> tuple[str, str]:
    api_key = os.getenv('POSTCODE_EU_API_KEY') or None
    api_secret = os.getenv('POSTCODE_EU_API_SECRET') or None
    if api_key and api_secret:
        return api_key, api_secret

    config_file = get_config_file()
    if os.path.exists(config_file):
        try:
            with open(config_file, 'rb') as f:
                config = tomllib.load(f)
            api_key = config.get('api_key')
            api_secret = config.get('api_secret')
        except tomllib.TOMLDecodeError as e:
            print(f'Invalid config.toml: {e}', file=sys.stderr)

        if api_key and api_secret:
            return api_key, api_secret

    raise ValueError('No credentials found.')


def _toml_string(value: str) -> str:
    # A JSON string literal is a valid TOML basic string (same escapes), except that TOML also forbids a literal
    # DEL character. Keep ensure_ascii=False: with True, JSON escapes non-BMP characters as surrogate pairs,
    # which TOML rejects.
    return json.dumps(value, ensure_ascii=False).replace('\x7f', '\\u007f')


def save_api_credentials() -> None:
    api_key = getpass('Postcode.eu API key: ').strip()
    api_secret = getpass('Postcode.eu API secret: ').strip()

    config_file = get_config_file()
    os.makedirs(os.path.dirname(config_file), exist_ok=True)

    # The file holds a secret, so make it readable for the current user only. This works on POSIX; on Windows
    # the mode bits are ignored and the file relies on the user profile's ACL (AppData is private by default).
    fd = os.open(config_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        os.chmod(config_file, 0o600)  # Also restrict a file created by an older version.
        _ = f.write(f'api_key = {_toml_string(api_key)}\n')
        _ = f.write(f'api_secret = {_toml_string(api_secret)}\n')

    print(f'Credentials stored in {config_file}')
