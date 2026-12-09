# Luma CIMD

This repository publishes an independent OAuth Client ID Metadata Document (CIMD) for a local client that connects to Luma’s MCP server. It is not maintained by Luma.

## Why this exists

[Luma’s MCP server](https://help.luma.com/p/mcp) supports OAuth Client ID Metadata Documents rather than Dynamic Client Registration. It does not issue manual client IDs or secrets for MCP clients. A client that only supports Dynamic Client Registration therefore cannot start this sign-in flow.

This document gives the local client its own identity. The public HTTPS URL is the OAuth `client_id`, and Luma can fetch the JSON there to check the client name and the permitted redirect URI. The local client does not need to borrow another app’s identity or register with Luma in advance. See the [MCP client registration specification](https://modelcontextprotocol.io/specification/draft/basic/authorization/client-registration).

## Configuration

- **MCP server:** `https://mcp.luma.com`
- **Client ID:** `https://parasquid.github.io/luma-cimd/client.json`
- **Redirect URI:** `http://127.0.0.1:48762/callback`
- **OAuth flow:** Authorization Code with PKCE (`S256`), as a public client without a client secret

GitHub Pages serves only the static JSON from `docs/`. It does not handle login, receive the authorization code, or store tokens. The callback server runs locally, on the same device as the browser used for sign-in. The metadata alone does not connect an app to Luma.

## Local callback server

Run `python3 oauth_callback.py` on the device where you'll sign in (on Windows, use `py -3 oauth_callback.py` if needed). Python 3 is the only dependency. The script opens your regular browser and temporarily listens on `127.0.0.1:48762`. Review the access Luma displays before consenting. The listener checks OAuth state and issuer, exchanges the authorization code with Luma over HTTPS using PKCE, and stops. The command does not print or store the returned credentials.

For integration into a local client, call `oauth_callback.authorize()`. It returns Luma's token response to the caller in memory. The caller is responsible for protecting or storing those credentials. This repository does not implement an MCP bridge, token persistence, or refresh. Do not bind the listener to a public interface or commit credentials, account data, or private infrastructure details.
