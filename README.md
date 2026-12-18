# Luma CIMD

This independent project publishes OAuth Client ID Metadata Documents (CIMDs) for two clients that connect to [Luma’s MCP server](https://help.luma.com/p/mcp). Choose the [n8n Cloud workflow example](#connect-n8n-cloud-to-luma) or the [local Python client](#local-python-client). Luma does not maintain this project.

## Why this exists

[Luma’s MCP server](https://help.luma.com/p/mcp) supports OAuth Client ID Metadata Documents. It does not support Dynamic Client Registration or issue manual client IDs or secrets for MCP clients. A client that only supports Dynamic Client Registration therefore cannot start this sign-in flow.

Each client has its own metadata document. Its public HTTPS URL is the OAuth `client_id`, and Luma can fetch the JSON there to check the client name and the permitted redirect URI. The local client does not need to borrow another app’s identity or register with Luma in advance. See the [MCP client registration specification](https://modelcontextprotocol.io/specification/draft/basic/authorization/client-registration).

## Connect n8n Cloud to Luma

Build a two-node workflow that turns a Luma event link into an event ID. You need an n8n Cloud workspace and a Luma account. n8n handles the OAuth callback and stores the credentials. No Python script is required.

### Can I reuse this client ID?

If your n8n Cloud credential shows `https://oauth.n8n.cloud/oauth2/callback` as its **OAuth Redirect URL**, you should be able to use the [published n8n CIMD](https://parasquid.github.io/luma-cimd/n8n-client.json) directly. **You don’t need to host your own copy for that callback.**

The [public client ID](https://www.rfc-editor.org/rfc/rfc6749#section-2.2) identifies the application. Signing in authorizes access to [your own Luma account](https://help.luma.com/p/mcp). Using the same client ID in another workspace doesn’t give it access to your tokens or guest lists. Create a credential in your own workspace and sign in to Luma there.

The sign-in flow has been tested in one n8n Cloud workspace. Reuse across separate workspaces is expected from the shared callback and public client configuration, but hasn’t been tested end to end in a second workspace.

### 1. Create the credential

Connect **Manual Trigger** to an [HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) node. In the HTTP Request node, choose **Generic Credential Type** under **Authentication**, select **OAuth2 API**, and create a credential.

| Credential field | Value |
| --- | --- |
| Use Dynamic Client Registration | Off, if shown |
| Grant Type | `PKCE` |
| Authorization URL | `https://luma.com/oauth/consent` |
| Access Token URL | `https://api.luma.com/oauth/token` |
| Client ID | `https://parasquid.github.io/luma-cimd/n8n-client.json` |
| Client Secret and Scope | Leave both blank |
| Auth URI Query Parameters | `credential_type=personal&resource=https%3A%2F%2Fmcp.luma.com` |
| Authentication | `Body` |

Check that **OAuth Redirect URL** matches `https://oauth.n8n.cloud/oauth2/callback` exactly. Click **Connect my account**, review the permissions in Luma, approve access, and save the credential.

If Luma shows a **404** during sign-in, compare the redirect URL with `redirect_uris` in the [published n8n metadata](https://parasquid.github.io/luma-cimd/n8n-client.json). A workspace-specific callback or the local Python client ID can cause this error. If your instance uses a different callback, publish your own copy of [the JSON](docs/n8n-client.json) with that exact redirect URI and set `client_id` to the new document’s public HTTPS URL. Use that same URL as the Client ID in n8n.

### 2. Look up an event

Configure the HTTP Request node with the credential you just connected.

| Setting | Value |
| --- | --- |
| Method | `POST` |
| URL | `https://mcp.luma.com` |
| Send Headers | On, with `Accept` set to `application/json, text/event-stream` |
| Send Body | On, with **Body Content Type** set to **JSON** and **Specify Body** set to **Using JSON** |
| Options → Response | **Response Format** set to **Text**, output field `data` |

Replace the example link in the JSON body with a Luma event you can access.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "lookup_entity",
    "arguments": {
      "slug": "https://luma.com/your-event"
    }
  }
}
```

Select **Execute step**. The output field `data` contains either a JSON response or an event stream. For an event stream, read the JSON after `data:`. Parse the JSON string in `result.content[0].text` and look for `entity.type` equal to `event` and an `entity.event.id` starting with `evt-`. This lookup only reads event information.

### 3. Extend it into a lucky draw

See the [full n8n lucky draw workflow](docs/n8n-lucky-draw.md) for a diagram and a walkthrough of all 14 nodes, from the password-protected event form to the winner page. It also covers setup, repeat draws, and what to check if the result page fails to load.

For an event you manage, call `list_guests` with the event ID. Keep the same request settings and replace the body’s `params` object with the following, substituting the ID from the lookup.

```json
{
  "name": "list_guests",
  "arguments": {
    "event_id": "evt-REPLACE_ME",
    "limit": 50
  }
}
```

While `has_more` is true, pass `next_cursor` as `arguments.cursor` on the next request. Collect all pages before drawing so guests on later pages have the same chance of winning.

Keep guests with a guest or ticket `checked_in_at` timestamp, deduplicate by `user_id`, and exclude previous winners for this event. Pick one remaining guest at random. Save the pair `event_id` and `user_id` in an n8n Data Table before displaying the winner. This lets a guest win again at a different event. Run one draw at a time and keep guest data out of shared execution logs.

### 4. Generate an event feedback report

The [n8n feedback report guide](docs/n8n-feedback-report.md) shows how to turn a Luma event URL into a password-protected report with the average rating, a star-by-star breakdown, and written comments. You can reuse the lucky draw’s credentials or run the report on its own.

[Download the feedback workflow JSON](https://raw.githubusercontent.com/parasquid/luma-cimd/main/workflows/n8n-feedback-report.json)

## Local Python client

- **MCP server:** `https://mcp.luma.com`
- **Client ID:** `https://parasquid.github.io/luma-cimd/client.json`
- **Redirect URI:** `http://127.0.0.1:48762/callback`
- **OAuth flow:** Authorization Code with PKCE (`S256`), as a public client without a client secret

GitHub Pages serves only the static JSON from `docs/`. It does not handle login, receive the authorization code, or store tokens. The callback server runs locally, on the same device as the browser used for sign-in. The metadata alone does not connect an app to Luma.

### Local callback server

Run `python3 oauth_callback.py` on the device where you'll sign in (on Windows, use `py -3 oauth_callback.py` if needed). Python 3 is the only dependency. The script opens your regular browser and temporarily listens on `127.0.0.1:48762`. Review the access Luma displays before consenting. The listener checks OAuth state and issuer, exchanges the authorization code with Luma over HTTPS using PKCE, and stops. The command does not print or store the returned credentials.

For integration into a local client, call `oauth_callback.authorize()`. It returns Luma's token response to the caller in memory. The caller is responsible for protecting or storing those credentials. This repository does not implement an MCP bridge, token persistence, or refresh. Do not bind the listener to a public interface or commit credentials, account data, or private infrastructure details.
