import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from postcode_eu_ai_tools import utils
from postcode_eu_ai_tools.utils import get_api_credentials, save_api_credentials


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    return tmp_path / 'config' / 'config.toml'


@pytest.fixture
def save_credentials(monkeypatch: pytest.MonkeyPatch) -> Callable[[str, str], None]:
    """Run --save-credentials, answering the key and secret prompts."""
    def save(key: str, secret: str) -> None:
        answers = iter([key, secret])
        monkeypatch.setattr(utils, 'getpass', lambda prompt: next(answers))
        save_api_credentials()

    return save


def test_environment_credentials_take_precedence_over_config_file(
    monkeypatch: pytest.MonkeyPatch, save_credentials: Callable[[str, str], None]
):
    save_credentials('file key', 'file secret')
    monkeypatch.setenv('POSTCODE_EU_API_KEY', 'env key')
    monkeypatch.setenv('POSTCODE_EU_API_SECRET', 'env secret')

    assert get_api_credentials() == ('env key', 'env secret')


def test_config_file_is_used_without_complete_environment_credentials(
    monkeypatch: pytest.MonkeyPatch, save_credentials: Callable[[str, str], None]
):
    save_credentials('file key', 'file secret')
    monkeypatch.setenv('POSTCODE_EU_API_KEY', 'env key')

    assert get_api_credentials() == ('file key', 'file secret')


def test_missing_credentials_are_an_error():
    with pytest.raises(ValueError):
        get_api_credentials()


def test_invalid_config_file_is_reported(config_file: Path, capsys: pytest.CaptureFixture[str]):
    config_file.parent.mkdir(parents=True)
    config_file.write_text('api_key = "unterminated\n')

    with pytest.raises(ValueError):
        get_api_credentials()
    assert 'Invalid config.toml' in capsys.readouterr().err


@pytest.mark.parametrize(
    ('key', 'secret'),
    [
        ('key', 'secret'),
        ('quote " and backslash \\', "single ' quote"),
        ('del \x7f character', 'tab\tand newline\n inside'),
        ('emoji 😀', 'accents ëé'),
    ],
)
def test_saved_credentials_are_read_back_unchanged(save_credentials: Callable[[str, str], None], key: str, secret: str):
    save_credentials(key, secret)

    assert get_api_credentials() == (key, secret)


def test_surrounding_whitespace_is_removed_from_saved_credentials(save_credentials: Callable[[str, str], None]):
    save_credentials('  key\n', '\tsecret ')

    assert get_api_credentials() == ('key', 'secret')


@pytest.mark.skipif(sys.platform == 'win32', reason='POSIX file permissions')
@pytest.mark.parametrize('existing_file', [False, True])
def test_saved_credentials_are_readable_for_owner_only(
    config_file: Path, save_credentials: Callable[[str, str], None], existing_file: bool
):
    if existing_file:
        config_file.parent.mkdir(parents=True)
        config_file.write_text('old')
        config_file.chmod(0o644)

    save_credentials('key', 'secret')

    assert config_file.stat().st_mode & 0o777 == 0o600
