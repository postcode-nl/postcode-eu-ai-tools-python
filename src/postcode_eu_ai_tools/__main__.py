import argparse
import base64
import functools
import sys
from collections.abc import Awaitable, Callable
from importlib.resources import files
from typing import Any

from mcp.server.mcpserver import Icon, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.tools import Tool
from postcode_eu_api_client import PostcodeEuException

from postcode_eu_ai_tools import PostcodeEuTools, __version__
from postcode_eu_ai_tools.utils import get_api_credentials, save_api_credentials


def tool_from_api_method(method: Callable[..., Awaitable[Any]]) -> Tool:
    """Create a tool that reports API errors to the client.

    The MCP SDK hides the message of unexpected exceptions from the client, but API errors (authentication,
    rate limiting, connection problems) are useful to report, so raise those as a ToolError.
    """
    @functools.wraps(method)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await method(*args, **kwargs)
        except PostcodeEuException as e:
            raise ToolError(str(e)) from e

    return Tool.from_function(wrapper)


def get_icon() -> Icon:
    svg = files('postcode_eu_ai_tools').joinpath('icon.svg').read_bytes()
    return Icon(
        src='data:image/svg+xml;base64,' + base64.b64encode(svg).decode('ascii'),
        mime_type='image/svg+xml',
        sizes=['any'],
    )


def main():
    parser = argparse.ArgumentParser()
    _ = parser.add_argument(
        '--save-credentials',
        action='store_true',
        help='Prompt for and save API credentials to config file.'
    )
    _ = parser.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    args = parser.parse_args()
    if args.save_credentials:
        save_api_credentials()
        sys.exit()

    try:
        credentials = get_api_credentials()
    except ValueError:
        # Use stderr: in STDIO transport, stdout is reserved for protocol messages.
        print(
            'Please add your API credentials using one of these methods:\n'
            + '1) Set POSTCODE_EU_API_KEY and POSTCODE_EU_API_SECRET environment vars (recommended).\n'
            + '2) Store credentials in a config file using the --save-credentials option.',
            file=sys.stderr,
        )
        sys.exit(1)

    create_server(PostcodeEuTools(*credentials)).run(transport='stdio')


def create_server(postcode_eu_tools: PostcodeEuTools) -> MCPServer:
    return MCPServer(
        name='Postcode.eu address validation',
        version=__version__,
        instructions=(
            'Tools for address validation:\n'
            '- For Dutch addresses with postcode and house number, use lookup_dutch_address.\n'
            '- For other countries or incomplete Dutch addresses, use validate_address.\n'
            '- get_supported_countries lists countries that are supported for address validation.\n'
            '- is_supported_country checks if a single country is supported (returns boolean); '
            'not required before validate_address, as it handles unsupported countries with an error.\n'
            'Do not make repeated tool calls with the same arguments.\n'
            'Report errors to the user and ask for more address information if appropriate.'
        ),
        tools=[
            tool_from_api_method(postcode_eu_tools.lookup_dutch_address),
            tool_from_api_method(postcode_eu_tools.get_supported_countries),
            tool_from_api_method(postcode_eu_tools.is_supported_country),
            tool_from_api_method(postcode_eu_tools.validate_address),
        ],
        icons=[get_icon()],
    )


if __name__ == '__main__':
    main()
