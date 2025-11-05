# Postcode.eu AI Tools

AI tools / MCP server for address validation via the Postcode.eu API. This package provides an MCP (Model Context Protocol) server using FastMCP, exposing tools for Dutch address lookup and international address validation. Can also be used as a library to integrate these tools as you see fit.

## Usage

### As a library

Install the package and its dependencies using uv to use it in your own projects:

```bash
uv add postcode-eu-ai-tools
```

### As an application

To run the MCP server directly, use the `uv tool` interface:

```bash
uvx postcode-eu-ai-tools
```

This starts the server on stdio transport. Connect via an MCP client (e.g., Claude Desktop or compatible tools) to use the address validation functions.

## Configuration

Provide your Postcode.eu API credentials via one of these methods:

1. **Environment Variables** (recommended):
   ```
   export POSTCODE_EU_API_KEY="your_api_key"
   export POSTCODE_EU_API_SECRET="your_api_secret"
   ```

2. Using a configuration file:
   ```bash
    uvx postcode-eu-ai-tools --save-credentials
    # You will then be asked for your API key and secret.
   ```

Register an account at [account.postcode.eu](https://account.postcode.eu) to get your credentials. You can test our service for free.

## Tools

The MCP server exposes these tools:

### lookup_dutch_address

Look up a Dutch address by postcode (e.g., "1234AB") and house number (e.g., "69" or "123A"). Returns the full address, and provides house number suggestions if the addition is invalid. Otherwise returns an error message describing why the address is invalid.

See https://developer.postcode.eu/documentation/nl/v1/Address/viewByPostcode

### validate_address

Validate and complete an international address. Returns the first match if valid (meaning it's a full address that closely corresponds to the input). Otherwise returns an error message describing why the address is invalid. Partial addresses are considered invalid.

See https://developer.postcode.eu/documentation/international/v1/Validate/validate

### get_supported_countries

List countries that are supported for address validation.

See https://developer.postcode.eu/documentation/international/v1/Autocomplete/getSupportedCountries

### is_supported_country

Check if a country is supported for address validation.

See https://developer.postcode.eu/documentation/international/v1/Autocomplete/getSupportedCountries

## Requirements

- Python 3.11+
- A Postcode.eu account. Register your account at [account.postcode.eu](https://account.postcode.eu). You can test our service for free.

## License

The code is available under the Simplified BSD License; see the included LICENSE file.
