import importlib.metadata

PACKAGE_NAME = 'postcode-eu-ai-tools'

try:
    __version__ = importlib.metadata.version(PACKAGE_NAME)
except importlib.metadata.PackageNotFoundError:
    # Fallback for development installs or when package isn't installed
    __version__ = 'unknown'
