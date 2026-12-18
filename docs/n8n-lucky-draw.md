# Run a lucky draw for checked-in Luma guests

An organizer opens a password-protected n8n form, enters a Luma event, and selects **Draw winner**. The workflow reads the latest check-ins from Luma, saves one winner in n8n, and shows their name on a full-screen trophy page. It never changes registrations in Luma.

Each guest gets one chance per draw, even if they have multiple tickets. A winner sits out the remaining draws for that event and can win at another event.

[View the workflow diagram](#follow-the-nodes) · [Copy the workflow JSON](#copy-the-workflow-json)

## Set up the workflow

[Download the workflow JSON](https://raw.githubusercontent.com/parasquid/luma-cimd/main/workflows/n8n-lucky-draw.json) and save it as `n8n-lucky-draw.json`. Open a new workflow in n8n, select **⋯ → Import from File**, and choose the saved file. You can also use **Import from URL** with the raw download link.

The [export](../workflows/n8n-lucky-draw.json) contains the 14 nodes, their notes, and the connections. Configure the following resources in your workspace before publishing. The [README](../README.md#connect-n8n-cloud-to-luma) covers the OAuth credential and sample MCP requests.

- **Luma access.** Connect the two HTTP Request nodes to the same OAuth2 API credential. Sign in with an account that can list guests for the event. Looking up a public event alone does not establish that permission.
- **Organizer access.** Set the Form Trigger to Basic Auth and create a separate username and password in n8n. Anyone who can submit the form can start a draw using the connected Luma account.
- **Winner history.** Create a Data Table named `Luma Draw Winners` with two string columns, `event_id` and `user_id`. In **Get prior winner rows** and **Save winner**, replace `REPLACE_WITH_DATA_TABLE_ID` by selecting that same table. Start with an empty table for a new installation.
- **Guest privacy.** The example disables saving successful, failed, and manual execution data and execution progress. Guest responses can contain contact details and registration answers. Keep them out of public logs and screenshots.

## Run a draw

1. Publish the workflow and open the Form Trigger’s **Production URL**. Sign in with the organizer credentials.
2. Enter an HTTPS Luma link such as `https://luma.com/your-event`, the slug `your-event`, or a Luma ID starting with `evt-`.
3. Select **Draw winner** once. Wait for the result before starting another draw. Overlapping submissions can read the same history and select the same guest.
4. For the next prize, open the form again and submit the same event. The workflow reloads guest check-ins and excludes the winners already saved for that event.

**Each submission is a real draw**, including a submission from the editor’s test form when it uses the same table. To check connectivity without recording a winner, run only the [event lookup example](../README.md#2-look-up-an-event).

## Follow the nodes

```mermaid
flowchart TD
    A[Draw event form] --> B[Prepare Luma event lookup]
    B --> C[Lookup Luma event] --> D[Resolve canonical event]
    D --> E[Get prior winner rows] --> F[Prepare first page request]
    F --> G[List Luma guests] --> H[Choose next winner]
    H --> I{Eligible winner?}
    I -->|Yes| J[Save winner] --> K[Display saved winner] --> L[Show winner result]
    I -->|No| M[No eligible winner] --> N[Show empty result]
```

### Resolve the event

| Node | What it does |
| --- | --- |
| Draw event form | A Form Trigger collects one required text field named `event`. |
| Prepare Luma event lookup | Code trims the input, validates the link or slug, and turns a raw ID into a permanent Luma event link. |
| Lookup Luma event | An HTTP Request calls `lookup_entity` with the input as `slug`. |
| Resolve canonical event | Code reads the JSON or server-sent event response, rejects calendars and unknown links, and extracts `entity.event.id`. Different links for the same event now share one winner history. |

### Build the pool and pick a guest

| Node | What it does |
| --- | --- |
| Get prior winner rows | Reads every row matching the resolved `event_id`. Enable **Always Output Data** so a first draw continues when there are no rows. |
| Prepare first page request | Code emits one request item with the event ID, regardless of how many past winners the table returned. This prevents a separate guest search for each previous winner. |
| List Luma guests | Calls `list_guests` with up to 50 guests per page. The first request omits the cursor. While `has_more` is true, the next request passes `next_cursor` as `params.arguments.cursor`. |
| Choose next winner | Code checks that pagination finished, combines all pages, and keeps guests with a nonempty `user_id` and a check-in timestamp on the guest or any ticket. It removes prior winners and duplicate user IDs, then uses `Math.floor(Math.random() * candidates.length)` to pick one person when the pool is nonempty. |
| Eligible winner? | An IF node sends a selected winner to the save step. An empty pool takes the other branch. |

For example, if Sam checks in with two tickets and Jo registers without checking in, Sam gets one entry and Jo gets none. If Sam wins, submitting a short link for the same event still excludes Sam.

### Save and show the result

| Node | What it does |
| --- | --- |
| Save winner | Inserts the event ID and user ID into the table before announcing the winner. |
| Display saved winner | Code verifies both IDs in the saved row, escapes the display name for HTML, and builds the winner page. The stylesheet travels inside the HTML and the trophy has explicit dimensions so it stays bounded if styling is lost. |
| Show winner result | A Form Ending node set to **Show Text** renders `{{ $json.completion_html }}` with the winner’s name and trophy. |
| No eligible winner | Code prepares a message when nobody qualifies. This branch writes no row. |
| Show empty result | A second Form Ending node shows the message to the organizer. |

## If something goes wrong

- **No eligible guests remain.** Check whether anyone has checked in and whether all checked-in guests have already won. Registration alone does not qualify.
- **The draw stops with an error.** Check the event, Luma permissions, and pagination. A missing cursor or incomplete final page stops the draw to avoid picking from only part of the guest list.
- **The result page did not load.** Check the winner table before submitting again. The winner may already have been saved, and a new submission starts another draw.

## Copy the workflow JSON

Expand the block and use GitHub’s copy button to paste the workflow into an empty n8n canvas. The [standalone JSON file](../workflows/n8n-lucky-draw.json) is also available for import.

<details>
<summary>Show all 14 nodes and their connections</summary>

```json
{
  "name": "Luma Manual Sequential Draw",
  "active": false,
  "nodes": [
    {
      "id": "34193e91-9367-41cd-98d5-c8aa39ff2dcc",
      "name": "Draw event form",
      "webhookId": "217d6511-059b-487e-81e3-4b5d44688a23",
      "notesInFlow": true,
      "notes": "Enter a Luma event. Finish each draw before starting another.",
      "type": "n8n-nodes-base.formTrigger",
      "typeVersion": 2.4,
      "position": [
        0,
        0
      ],
      "parameters": {
        "authentication": "basicAuth",
        "formTitle": "Draw a Luma winner",
        "formDescription": "Enter a Luma event URL, slug, or event ID, then submit to draw one checked-in guest.",
        "formFields": {
          "values": [
            {
              "fieldName": "event",
              "fieldLabel": "Luma event URL, slug, or event ID",
              "requiredField": true
            }
          ]
        },
        "responseMode": "lastNode",
        "options": {
          "buttonLabel": "Draw winner"
        }
      }
    },
    {
      "id": "58340e7b-da0b-496e-a48f-3243fb130ab1",
      "name": "Get prior winner rows",
      "notesInFlow": true,
      "notes": "Load past winners for this event only.",
      "type": "n8n-nodes-base.dataTable",
      "typeVersion": 1.1,
      "alwaysOutputData": true,
      "position": [
        112,
        272
      ],
      "parameters": {
        "operation": "get",
        "dataTableId": {
          "__rl": true,
          "value": "REPLACE_WITH_DATA_TABLE_ID",
          "mode": "list",
          "cachedResultName": "Luma Draw Winners"
        },
        "matchType": "allConditions",
        "filters": {
          "conditions": [
            {
              "keyName": "event_id",
              "keyValue": "={{ $('Resolve canonical event').first().json.event_id }}"
            }
          ]
        },
        "returnAll": true
      }
    },
    {
      "id": "0628a602-2105-449d-9910-5082f6c7c9b2",
      "name": "Prepare first page request",
      "notesInFlow": true,
      "notes": "Start one guest search, even if there are no past winners.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        304,
        272
      ],
      "parameters": {
        "jsCode": "return [{ json: { event_id: $('Resolve canonical event').first().json.event_id } }];"
      }
    },
    {
      "id": "285f9f55-01bf-47e9-8bca-de7f2b189717",
      "name": "List Luma guests",
      "notesInFlow": true,
      "notes": "Fetch every page of guests and their check-in times.",
      "type": "n8n-nodes-base.httpRequest",
      "typeVersion": 4.5,
      "retryOnFail": false,
      "position": [
        512,
        272
      ],
      "parameters": {
        "method": "POST",
        "url": "https://mcp.luma.com",
        "authentication": "genericCredentialType",
        "genericAuthType": "oAuth2Api",
        "sendHeaders": true,
        "headerParameters": {
          "parameters": [
            {
              "name": "Accept",
              "value": "application/json, text/event-stream"
            },
            {
              "name": "Content-Type",
              "value": "application/json"
            }
          ]
        },
        "sendBody": true,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'list_guests', arguments: { event_id: $json.event_id, limit: 50 } } }) }}",
        "options": {
          "response": {
            "response": {
              "responseFormat": "text"
            }
          },
          "pagination": {
            "pagination": {
              "parameters": {
                "parameters": [
                  {
                    "type": "body",
                    "name": "params",
                    "value": "={{ (() => {\n  const event_id = $('Resolve canonical event').first().json.event_id;\n  if ($pageCount === 0) return { name: 'list_guests', arguments: { event_id, limit: 50 } };\n  const raw = $response.body;\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty MCP page');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        return data && data !== '[DONE]' ? JSON.parse(data) : null;\n      }).filter(Boolean);\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('MCP error');\n    const part = Array.isArray(message?.result?.content) ? message.result.content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    const page = part ? JSON.parse(part.text) : (message?.entries ? message : message?.structuredContent);\n    if (!page) continue;\n    if (!Array.isArray(page.entries) || typeof page.has_more !== 'boolean') throw new Error('Invalid list_guests page');\n    if (page.has_more && (typeof page.next_cursor !== 'string' || !page.next_cursor.trim())) throw new Error('Missing next_cursor');\n    return { name: 'list_guests', arguments: page.has_more ? { event_id, limit: 50, cursor: page.next_cursor } : { event_id, limit: 50 } };\n  }\n  throw new Error('Missing list_guests result');\n})() }}"
                  }
                ]
              },
              "paginationCompleteWhen": "other",
              "completeExpression": "={{ (() => {\n  const raw = $response.body;\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty MCP page');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        return data && data !== '[DONE]' ? JSON.parse(data) : null;\n      }).filter(Boolean);\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('MCP error');\n    const part = Array.isArray(message?.result?.content) ? message.result.content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    const page = part ? JSON.parse(part.text) : (message?.entries ? message : message?.structuredContent);\n    if (!page) continue;\n    if (!Array.isArray(page.entries) || typeof page.has_more !== 'boolean') throw new Error('Invalid list_guests page');\n    if (page.has_more && (typeof page.next_cursor !== 'string' || !page.next_cursor.trim())) throw new Error('Missing next_cursor');\n    return !page.has_more;\n  }\n  throw new Error('Missing list_guests result');\n})() }}",
              "limitPagesFetched": true,
              "maxRequests": 1000
            }
          }
        }
      }
    },
    {
      "id": "8e601702-2186-404f-9412-8fa3b0fddba5",
      "name": "Choose next winner",
      "notesInFlow": true,
      "notes": "Count each checked-in guest once. Skip past winners and pick at random.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        112,
        560
      ],
      "parameters": {
        "jsCode": "const EVENT_ID = $('Resolve canonical event').first().json.event_id;\n\nfunction parseWireValue(raw) {\n  if (typeof raw !== 'string') return Array.isArray(raw) ? raw : [raw];\n  const text = raw.trim();\n  if (!text) throw new Error('Empty MCP response; refusing to draw.');\n  if (text.startsWith('{') || text.startsWith('[')) return [JSON.parse(text)];\n  const messages = [];\n  for (const block of text.split(/\\r?\\n\\r?\\n/)) {\n    const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n    if (data && data !== '[DONE]') messages.push(JSON.parse(data));\n  }\n  if (!messages.length) throw new Error('No JSON data event in MCP SSE response.');\n  return messages;\n}\n\nfunction unwrapToolResult(raw) {\n  for (const message of parseWireValue(raw)) {\n    if (!message || typeof message !== 'object') continue;\n    if (message.error) throw new Error('MCP returned an error; refusing to draw.');\n    if (message.result?.isError) throw new Error('MCP tool reported an error; refusing to draw.');\n    const content = message.result?.content;\n    const textBlock = Array.isArray(content) ? content.find((part) => part?.type === 'text' && typeof part.text === 'string') : undefined;\n    let payload;\n    if (textBlock) payload = JSON.parse(textBlock.text);\n    else if (message.entries !== undefined) payload = message;\n    else if (message.structuredContent?.entries !== undefined) payload = message.structuredContent;\n    if (!payload) continue;\n    if (!Array.isArray(payload.entries)) throw new Error('MCP list_guests result has no entries array.');\n    if (typeof payload.has_more !== 'boolean') throw new Error('MCP list_guests result has no boolean has_more flag.');\n    if (payload.next_cursor !== undefined && payload.next_cursor !== null && typeof payload.next_cursor !== 'string') throw new Error('MCP next_cursor must be a string or null.');\n    if (payload.has_more && (typeof payload.next_cursor !== 'string' || !payload.next_cursor.trim())) throw new Error('MCP says more pages exist but provides no next_cursor.');\n    return payload;\n  }\n  throw new Error('MCP response did not contain list_guests content.');\n}\n\nconst inputPages = $input.all();\nif (!inputPages.length) throw new Error('MCP returned no pages; refusing to draw.');\nconst pages = inputPages.map((item) => unwrapToolResult(item.json?.data ?? item.json?.body ?? item.json));\nconst seenCursors = new Set();\nfor (let index = 0; index < pages.length; index += 1) {\n  const page = pages[index];\n  if (page.has_more) {\n    if (index === pages.length - 1) throw new Error('Pagination ended before all guests were fetched; refusing to draw.');\n    if (seenCursors.has(page.next_cursor)) throw new Error('Repeated pagination cursor; refusing to draw.');\n    seenCursors.add(page.next_cursor);\n  } else if (index !== pages.length - 1) {\n    throw new Error('MCP returned pages after has_more=false; refusing to draw.');\n  }\n}\n\nconst winners = new Set();\nfor (const item of $('Get prior winner rows').all()) {\n  const row = item.json ?? {};\n  if (row.event_id === undefined && row.user_id === undefined) continue;\n  if (String(row.event_id ?? '') !== EVENT_ID || !String(row.user_id ?? '').trim()) throw new Error('Winner table contains an invalid row; refusing to draw.');\n  winners.add(String(row.user_id));\n}\n\nconst eligible = new Map();\nfor (const page of pages) {\n  for (const entry of page.entries) {\n    if (!entry || typeof entry !== 'object') throw new Error('MCP returned a malformed guest entry.');\n    const userId = String(entry.user_id ?? '').trim();\n    if (!userId) continue;\n    const checkedTicket = Array.isArray(entry.event_tickets) ? entry.event_tickets.find((ticket) => ticket && ticket.checked_in_at) : undefined;\n    const checkedInAt = entry.checked_in_at || checkedTicket?.checked_in_at || null;\n    if (!checkedInAt || winners.has(userId) || eligible.has(userId)) continue;\n    eligible.set(userId, {\n      user_id: userId,\n      user_name: entry.user_name || entry.name || 'Name unavailable',\n      name: entry.name || entry.user_name || 'Name unavailable',\n      checked_in_at: checkedInAt,\n    });\n  }\n}\n\nif (!eligible.size) return [{ json: { status: 'empty', event_id: EVENT_ID, message: 'No checked-in guests remain eligible for this event.' } }];\nconst candidates = Array.from(eligible.values());\nconst winner = candidates[Math.floor(Math.random() * candidates.length)];\nreturn [{ json: { status: 'winner', event_id: EVENT_ID, ...winner } }];"
      }
    },
    {
      "id": "3387e535-3697-4924-824f-655248f7af8e",
      "name": "Eligible winner?",
      "notesInFlow": true,
      "notes": "Was a winner selected?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2.2,
      "position": [
        304,
        560
      ],
      "parameters": {
        "conditions": {
          "options": {
            "caseSensitive": true,
            "leftValue": "",
            "typeValidation": "strict",
            "version": 2
          },
          "conditions": [
            {
              "id": "has-winner",
              "leftValue": "={{ $json.status }}",
              "rightValue": "winner",
              "operator": {
                "type": "string",
                "operation": "equals"
              }
            }
          ],
          "combinator": "and"
        },
        "options": {}
      }
    },
    {
      "id": "e04a14a0-409e-43f8-8825-f9da86f3adcd",
      "name": "Save winner",
      "notesInFlow": true,
      "notes": "Save the event and guest IDs to prevent repeat wins.",
      "type": "n8n-nodes-base.dataTable",
      "typeVersion": 1.1,
      "position": [
        528,
        544
      ],
      "parameters": {
        "dataTableId": {
          "__rl": true,
          "value": "REPLACE_WITH_DATA_TABLE_ID",
          "mode": "list",
          "cachedResultName": "Luma Draw Winners"
        },
        "columns": {
          "mappingMode": "defineBelow",
          "value": {
            "event_id": "={{ $json.event_id }}",
            "user_id": "={{ $json.user_id }}"
          },
          "matchingColumns": [],
          "schema": [
            {
              "id": "event_id",
              "displayName": "event_id",
              "required": false,
              "defaultMatch": false,
              "display": true,
              "type": "string",
              "canBeUsedToMatch": true
            },
            {
              "id": "user_id",
              "displayName": "user_id",
              "required": false,
              "defaultMatch": false,
              "display": true,
              "type": "string",
              "canBeUsedToMatch": true
            }
          ],
          "attemptToConvertTypes": false,
          "convertFieldsToString": false
        },
        "options": {}
      }
    },
    {
      "id": "507f3623-2b25-4f4a-a949-746a38d8d5a4",
      "name": "Display saved winner",
      "notesInFlow": true,
      "notes": "Verify the saved winner and escape their name for display.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        720,
        544
      ],
      "parameters": {
        "jsCode": "const saved = $input.first().json;\nconst winner = $('Choose next winner').first().json;\nif (String(saved.event_id) !== winner.event_id || String(saved.user_id) !== winner.user_id) {\n  throw new Error('Saved winner does not match selected winner; refusing to display.');\n}\nconst escapeHtml = (value) => String(value ?? '').replace(/[&<>\"']/g, (character) => ({\n  '&': '&amp;', '<': '&lt;', '>': '&gt;', '\"': '&quot;', \"'\": '&#39;',\n})[character]);\nconst displayName = winner.name || winner.user_name || 'Name unavailable';\nconst safeName = escapeHtml(displayName);\nconst trophy = '<svg class=\"winner-trophy\" width=\"220\" height=\"211\" viewBox=\"0 0 240 230\" role=\"presentation\" aria-hidden=\"true\" focusable=\"false\"><defs><linearGradient id=\"trophyGold\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"1\"><stop offset=\"0\" stop-color=\"#fff4bf\"/><stop offset=\".35\" stop-color=\"#f6d879\"/><stop offset=\".72\" stop-color=\"#d99a32\"/><stop offset=\"1\" stop-color=\"#fff0ae\"/></linearGradient><radialGradient id=\"trophyHalo\"><stop offset=\"0\" stop-color=\"#f5cc65\" stop-opacity=\".28\"/><stop offset=\"1\" stop-color=\"#f5cc65\" stop-opacity=\"0\"/></radialGradient></defs><circle cx=\"120\" cy=\"104\" r=\"105\" fill=\"url(#trophyHalo)\"/><path d=\"M65 51H39v28c0 27 17 43 46 45M175 51h26v28c0 27-17 43-46 45\" fill=\"none\" stroke=\"url(#trophyGold)\" stroke-width=\"11\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M65 35h110v55c0 43-23 69-55 69S65 133 65 90V35Z\" fill=\"url(#trophyGold)\"/><path d=\"M83 49h17v62c0 16 5 29 14 39-20-7-31-27-31-57V49Z\" fill=\"#fff8d9\" opacity=\".42\"/><path d=\"m120 58 8 16 18 3-13 12 3 18-16-8-16 8 3-18-13-12 18-3 8-16Z\" fill=\"#fff8dc\"/><path d=\"M109 158h22v26h-22z\" fill=\"url(#trophyGold)\"/><path d=\"M89 181h62v12H89z\" rx=\"6\" fill=\"url(#trophyGold)\"/><path d=\"M76 197h88v14H76z\" rx=\"7\" fill=\"url(#trophyGold)\"/><circle cx=\"47\" cy=\"41\" r=\"3\" fill=\"#fff4c4\"/><circle cx=\"193\" cy=\"37\" r=\"2.5\" fill=\"#fff4c4\"/><path d=\"m190 116 4 8 9 1-7 6 2 9-8-4-8 4 2-9-7-6 9-1 4-8Z\" fill=\"#fff4c4\" opacity=\".88\"/></svg>';\nconst winnerStyles = \"html, body { min-height: 100%; margin: 0 !important; background: #090c22 !important; }\\nbody { width: 100%; overflow-x: hidden; color: #fbf7ed; font-family: Georgia, 'Times New Roman', serif; }\\n.container { box-sizing: border-box !important; width: 100% !important; max-width: none !important; min-height: 100vh; margin: 0 !important; padding: 0 !important; border: 0 !important; border-radius: 0 !important; background: transparent !important; box-shadow: none !important; }\\n.winner-screen { position: relative; isolation: isolate; display: flex; align-items: center; justify-content: center; box-sizing: border-box; width: 100%; min-height: 100vh; min-height: 100svh; overflow: hidden; padding: clamp(24px, 5vh, 64px) clamp(20px, 6vw, 88px); color: #fbf7ed; text-align: center; background: radial-gradient(ellipse at 50% 32%, rgba(59, 60, 122, .48), transparent 50%), radial-gradient(ellipse at 15% 88%, rgba(63, 33, 108, .28), transparent 43%), linear-gradient(145deg, #090c22 4%, #111533 58%, #17102e 100%); }\\n.winner-screen::before { position: absolute; z-index: 0; inset: 0; background-image: radial-gradient(circle, rgba(255, 239, 189, .72) 0 1px, transparent 1.6px), radial-gradient(circle, rgba(174, 174, 255, .46) 0 1px, transparent 1.7px); background-position: 0 0, 31px 27px; background-size: 83px 83px, 119px 119px; content: ''; opacity: .32; pointer-events: none; }\\n.winner-confetti { position: absolute; z-index: 1; inset: 0; overflow: hidden; pointer-events: none; }\\n.confetti, .star { position: absolute; display: block; line-height: 1; text-shadow: 0 0 18px currentColor; }\\n.confetti { color: #eac667; font-family: Georgia, serif; font-size: clamp(14px, 2vw, 27px); opacity: .82; }\\n.star { color: #fff1bd; font-size: clamp(15px, 2vw, 26px); opacity: .78; }\\n.confetti-a { top: 12%; left: 12%; transform: rotate(-18deg); }.confetti-b { top: 23%; left: 27%; color: #c6bdff; font-size: 13px; transform: rotate(14deg); }.confetti-c { top: 17%; right: 17%; color: #fff2cb; }.confetti-d { top: 43%; right: 8%; color: #d5a3ed; transform: rotate(11deg); }.confetti-e { top: 68%; right: 18%; color: #fff4ce; font-size: 25px; }.confetti-f { top: 81%; right: 31%; color: #d8b7ff; font-size: 13px; transform: rotate(-12deg); }.confetti-g { top: 73%; left: 18%; color: #f5d987; }.confetti-h { top: 34%; left: 8%; color: #d1c6ff; }.confetti-i { top: 28%; right: 31%; color: #fff3cf; font-size: 20px; }.confetti-j { top: 58%; left: 11%; color: #d5a3ed; font-size: 13px; }.confetti-k { top: 88%; left: 37%; color: #fff1bd; }.confetti-l { top: 10%; right: 38%; color: #c4c2ff; font-size: 17px; }\\n.star-a { top: 30%; left: 20%; }.star-b { top: 51%; right: 15%; color: #ddbe73; }.star-c { top: 82%; left: 28%; color: #c4b8ff; }.star-d { top: 19%; right: 9%; color: #ddbe73; font-size: 16px; }\\n.winner-content { position: relative; z-index: 2; display: flex; flex-direction: column; align-items: center; width: min(100%, 1080px); margin: auto; }\\n.winner-trophy { display: block; width: clamp(148px, 19vw, 220px); height: auto; margin: 0 auto clamp(2px, 1vh, 12px); filter: drop-shadow(0 18px 35px rgba(234, 186, 77, .22)); }\\n.winner-label { display: inline-flex; align-items: center; justify-content: center; margin: 0 0 clamp(14px, 2.3vh, 24px); padding: 8px 15px 7px; border: 1px solid rgba(238, 207, 132, .4); border-radius: 999px; color: #f0d98f; background: rgba(227, 195, 116, .08); font-family: Arial, sans-serif; font-size: .68rem; font-weight: 600; letter-spacing: .27em; line-height: 1; }\\n.winner-congratulations { margin: 0 0 .32em; color: #fbf7ed; font-family: Georgia, 'Times New Roman', serif; font-size: clamp(1.3rem, 2.7vw, 2.15rem); font-weight: 400; letter-spacing: .015em; line-height: 1.2; }\\n.winner-name { box-sizing: border-box; width: 100%; max-width: min(100%, 18ch); margin: 0; color: #fffdf8; font-family: Georgia, 'Times New Roman', serif; font-size: clamp(2.15rem, 7.5vw, 6.25rem); font-weight: 600; letter-spacing: -.045em; line-height: 1.06; overflow-wrap: anywhere; text-wrap: balance; text-shadow: 0 5px 34px rgba(6, 8, 22, .42); }\\n.winner-divider { display: flex; align-items: center; justify-content: center; gap: 13px; width: min(180px, 38vw); margin: clamp(20px, 3vh, 30px) auto 0; color: #e7c66b; }\\n.winner-divider span { display: block; width: 100%; height: 1px; background: linear-gradient(90deg, transparent, rgba(231, 198, 107, .72)); }.winner-divider span:last-child { transform: scaleX(-1); }.winner-divider b { font-size: 13px; font-weight: 400; }\\n@media (max-width: 600px) { .winner-screen { padding: 24px 20px; }.winner-trophy { width: clamp(132px, 43vw, 174px); margin-bottom: 3px; }.winner-label { margin-bottom: 14px; }.winner-congratulations { font-size: clamp(1.2rem, 5vw, 1.55rem); }.winner-name { max-width: min(100%, 13ch); font-size: clamp(2.05rem, 9.5vw, 3.7rem); line-height: 1.08; }.confetti-a { left: 6%; }.confetti-d { right: 5%; }.confetti-h { left: 4%; }.star-b { right: 7%; } }\\n@media (max-height: 660px) and (min-width: 601px) { .winner-screen { padding-top: 20px; padding-bottom: 20px; }.winner-trophy { width: 145px; margin-bottom: 0; }.winner-label { margin-bottom: 10px; }.winner-congratulations { font-size: 1.45rem; }.winner-divider { margin-top: 14px; } }\\n@media (prefers-reduced-motion: reduce) { .winner-screen *, .winner-screen *::before, .winner-screen *::after { animation: none !important; transition: none !important; } }\";\nconst completionHtml = '<style>' + winnerStyles + '</style><main class=\"winner-screen\" aria-label=\"Winner announcement\">' +\n  '<div class=\"winner-confetti\" aria-hidden=\"true\">' +\n    '<span class=\"confetti confetti-a\">✦</span><span class=\"confetti confetti-b\">◆</span><span class=\"confetti confetti-c\">✧</span><span class=\"confetti confetti-d\">✦</span><span class=\"confetti confetti-e\">•</span><span class=\"confetti confetti-f\">◆</span><span class=\"confetti confetti-g\">✧</span><span class=\"confetti confetti-h\">✦</span><span class=\"confetti confetti-i\">•</span><span class=\"confetti confetti-j\">◆</span><span class=\"confetti confetti-k\">✧</span><span class=\"confetti confetti-l\">✦</span>' +\n    '<span class=\"star star-a\">✧</span><span class=\"star star-b\">✦</span><span class=\"star star-c\">✧</span><span class=\"star star-d\">✦</span>' +\n  '</div>' +\n  '<section class=\"winner-content\">' + trophy +\n    '<p class=\"winner-label\">WINNER</p>' +\n    '<h1 class=\"winner-congratulations\">Congratulations!</h1>' +\n    '<p class=\"winner-name\">' + safeName + '</p>' +\n    '<div class=\"winner-divider\" aria-hidden=\"true\"><span></span><b>✦</b><span></span></div>' +\n  '</section>' +\n'</main>';\nreturn [{ json: {\n  status: 'winner_saved', event_id: String(saved.event_id), user_id: String(saved.user_id),\n  user_name: winner.user_name, name: displayName, checked_in_at: winner.checked_in_at, saved: true,\n  completion_html: completionHtml,\n} }];"
      }
    },
    {
      "id": "1dc990ce-86f0-46f1-89e8-cdcb36ce8d35",
      "name": "No eligible winner",
      "notesInFlow": true,
      "notes": "Prepare the no-winner message without saving a result.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        528,
        736
      ],
      "parameters": {
        "jsCode": "const event_id = $('Resolve canonical event').first().json.event_id;\nconst escapeHtml = (value) => String(value ?? '').replace(/[&<>\"']/g, (character) => ({\n  '&': '&amp;', '<': '&lt;', '>': '&gt;', '\"': '&quot;', \"'\": '&#39;',\n})[character]);\nreturn [{ json: {\n  status: 'empty', event_id,\n  message: 'No checked-in guests remain eligible for this event. No winner was saved.',\n  completion_html: '<h1>No winner</h1><p>No checked-in guests remain eligible for this event.</p><p>Event: ' + escapeHtml(event_id) + '</p>',\n} }];"
      }
    },
    {
      "id": "4497679a-294a-4674-adf0-2c69ae34de5e",
      "name": "Prepare Luma event lookup",
      "notesInFlow": true,
      "notes": "Check the link or slug and turn event IDs into Luma links.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        224,
        0
      ],
      "parameters": {
        "jsCode": "const value = $input.first()?.json?.event;\nif (typeof value !== 'string' || !value.trim()) throw new Error('Enter a Luma event URL, slug, or event ID.');\nconst input = value.trim();\nlet slug;\nif (/^evt-[A-Za-z0-9-]+$/.test(input)) {\n  slug = 'https://luma.com/event/' + input;\n} else if (/^https:\\/\\/(?:(?:www\\.)?luma\\.com|lu\\.ma)(?:\\/[\\s\\S]*)?$/i.test(input)) {\n  slug = input;\n} else if (/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(input)) {\n  slug = input;\n} else {\n  throw new Error('Enter a Luma event URL, slug, or event ID.');\n}\nreturn [{ json: { slug } }];"
      }
    },
    {
      "id": "0bd58b50-9340-457e-b87d-ea28056a77f4",
      "name": "Lookup Luma event",
      "notesInFlow": true,
      "notes": "Ask Luma which event or calendar this link identifies.",
      "type": "n8n-nodes-base.httpRequest",
      "typeVersion": 4.5,
      "retryOnFail": false,
      "position": [
        448,
        0
      ],
      "parameters": {
        "method": "POST",
        "url": "https://mcp.luma.com",
        "authentication": "genericCredentialType",
        "genericAuthType": "oAuth2Api",
        "sendHeaders": true,
        "headerParameters": {
          "parameters": [
            {
              "name": "Accept",
              "value": "application/json, text/event-stream"
            },
            {
              "name": "Content-Type",
              "value": "application/json"
            }
          ]
        },
        "sendBody": true,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'lookup_entity', arguments: { slug: $json.slug } } }) }}",
        "options": {
          "response": {
            "response": {
              "responseFormat": "text"
            }
          }
        }
      }
    },
    {
      "id": "6daef598-9096-48a1-a58a-7e967202bc2a",
      "name": "Resolve canonical event",
      "notesInFlow": true,
      "notes": "Reject calendars and unknown links. Use one ID per event.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        656,
        0
      ],
      "parameters": {
        "jsCode": "function parseWireValue(raw) {\n  if (typeof raw !== 'string') return Array.isArray(raw) ? raw : [raw];\n  const text = raw.trim();\n  if (!text) throw new Error('Empty lookup_entity response; refusing to draw.');\n  if (text.startsWith('{') || text.startsWith('[')) return [JSON.parse(text)];\n  const messages = [];\n  for (const block of text.split(/\\r?\\n\\r?\\n/)) {\n    const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n    if (data && data !== '[DONE]') messages.push(JSON.parse(data));\n  }\n  if (!messages.length) throw new Error('No JSON data event in lookup_entity response.');\n  return messages;\n}\nconst source = $input.first()?.json ?? {};\nconst raw = source.data ?? source.body ?? source;\nfor (const message of parseWireValue(raw)) {\n  if (!message || typeof message !== 'object') continue;\n  if (message.error || message.result?.isError) throw new Error('Luma lookup failed; refusing to draw.');\n  const content = message.result?.content ?? message.content;\n  const textBlock = Array.isArray(content) ? content.find((part) => part?.type === 'text' && typeof part.text === 'string') : undefined;\n  const payload = textBlock ? JSON.parse(textBlock.text) : (message.structuredContent ?? message.result?.structuredContent ?? message);\n  const entity = payload?.entity;\n  if (entity?.type !== 'event') throw new Error('Input did not resolve to a Luma event.');\n  const eventId = String(entity.event?.id ?? '').trim();\n  if (!/^evt-[A-Za-z0-9-]+$/.test(eventId)) throw new Error('Luma event lookup returned no valid event ID.');\n  return [{ json: { event_id: eventId } }];\n}\nthrow new Error('Luma lookup returned no event entity.');"
      }
    },
    {
      "id": "2eba81f8-dcd0-4efe-ae28-fbcb2845f184",
      "name": "Show winner result",
      "webhookId": "ce56b987-d3d3-41f4-917e-3eb9e807209b",
      "notesInFlow": true,
      "notes": "Show the winner’s name and trophy.",
      "type": "n8n-nodes-base.form",
      "typeVersion": 2.4,
      "position": [
        928,
        544
      ],
      "parameters": {
        "operation": "completion",
        "respondWith": "showText",
        "responseText": "={{ $json.completion_html }}"
      }
    },
    {
      "id": "514be5e6-8fb7-4765-a7e3-93f61f90fbf1",
      "name": "Show empty result",
      "webhookId": "f4c184d1-ea5b-48bc-8c6f-e3020382aef3",
      "notesInFlow": true,
      "notes": "Tell the organizer no eligible guests remain.",
      "type": "n8n-nodes-base.form",
      "typeVersion": 2.4,
      "position": [
        720,
        736
      ],
      "parameters": {
        "operation": "completion",
        "respondWith": "showText",
        "responseText": "={{ $json.completion_html }}"
      }
    }
  ],
  "connections": {
    "Draw event form": {
      "main": [
        [
          {
            "node": "Prepare Luma event lookup",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Prepare Luma event lookup": {
      "main": [
        [
          {
            "node": "Lookup Luma event",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Lookup Luma event": {
      "main": [
        [
          {
            "node": "Resolve canonical event",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Resolve canonical event": {
      "main": [
        [
          {
            "node": "Get prior winner rows",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Get prior winner rows": {
      "main": [
        [
          {
            "node": "Prepare first page request",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Prepare first page request": {
      "main": [
        [
          {
            "node": "List Luma guests",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "List Luma guests": {
      "main": [
        [
          {
            "node": "Choose next winner",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Choose next winner": {
      "main": [
        [
          {
            "node": "Eligible winner?",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Eligible winner?": {
      "main": [
        [
          {
            "node": "Save winner",
            "type": "main",
            "index": 0
          }
        ],
        [
          {
            "node": "No eligible winner",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Save winner": {
      "main": [
        [
          {
            "node": "Display saved winner",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Display saved winner": {
      "main": [
        [
          {
            "node": "Show winner result",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "No eligible winner": {
      "main": [
        [
          {
            "node": "Show empty result",
            "type": "main",
            "index": 0
          }
        ]
      ]
    }
  },
  "settings": {
    "saveExecutionProgress": false,
    "saveManualExecutions": false,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "executionOrder": "v1",
    "binaryMode": "separate"
  }
}
```

</details>
