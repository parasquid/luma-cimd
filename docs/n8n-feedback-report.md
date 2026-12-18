# Luma event feedback report for n8n

Paste the URL of a Luma event you manage into a password-protected form and select **Create feedback report**. The result shows the event name, average rating out of five, number of ratings, a breakdown by star count, and written comments with their individual ratings.

[Download the workflow JSON](https://raw.githubusercontent.com/parasquid/luma-cimd/main/workflows/n8n-feedback-report.json) · [View the export](../workflows/n8n-feedback-report.json) · [Copy the JSON](#copy-the-workflow-json)

## Set up the report

1. Open a new workflow in n8n and choose **⋯ → Import JSON**. Select the downloaded file. If your editor calls this **Import from File**, use that option instead.
2. In **Feedback report form**, select a Basic Auth credential for the organizers who should be able to read feedback.
3. Select the same [Luma OAuth2 API credential](../README.md#1-create-the-credential) in **Luma lookup entity**, **Luma get event feedback summary**, and **Luma list event feedback**. The connected Luma account needs permission to manage the event.
4. Publish the workflow and open the form’s **Production URL**. Sign in and enter a full HTTPS link such as `https://luma.com/your-event` or `https://lu.ma/your-event`.

If you already use the [lucky draw](n8n-lucky-draw.md), you can reuse both credentials. This workflow has its own form URL, reads feedback on demand, and never accesses the winner table. You can run it independently of the draw.

## Read the results

A star rating counts even when the guest leaves no comment. For example, six five-star ratings and two four-star ratings give an average of 4.75, displayed as **4.8 / 5**. If four of those guests left comments, the report shows eight ratings and four comments.

The report omits guest profile fields. Comments appear as written and may contain identifying details. Share the form login only with trusted organizers, since they can request reports for events the connected account manages. The export disables saving successful, failed, and manual execution data and execution progress.

## How the nine nodes work

```mermaid
flowchart TD
    A[Feedback report form] --> B[Prepare event lookup]
    B --> C[Luma lookup entity]
    C --> D[Resolve feedback event]
    D --> E[Luma get event feedback summary]
    E --> F[Normalize feedback summary]
    F --> G[Luma list event feedback]
    G --> H[Render feedback report]
    H --> I[Show feedback report]
```

| Node | What it does |
| --- | --- |
| Feedback report form | Collects one required event URL behind Basic Auth. |
| Prepare event lookup | Validates the Luma HTTPS link and strips query parameters and fragments. |
| Luma lookup entity | Calls `lookup_entity` with the cleaned link. |
| Resolve feedback event | Rejects calendars and unknown links, then extracts the event ID and name. |
| Luma get event feedback summary | Calls `get_event_feedback_summary` for the response count, average, and star counts. |
| Normalize feedback summary | Checks the response and prepares the five rating categories, including empty ones. |
| Luma list event feedback | Calls `list_event_feedback` for up to 50 written responses per request and follows the cursor until the final page. |
| Render feedback report | Checks pagination, escapes the event name and comment text for HTML, and builds a responsive report. |
| Show feedback report | Displays the report in the browser using the Form Ending node. |

## Troubleshooting

- **Event lookup fails.** Paste the full event URL. A bare slug, an event ID, or a calendar link won’t work in this form.
- **Lookup succeeds but feedback fails.** Check that all three HTTP Request nodes use the connected account and that it manages this event.
- **There are ratings but no comments.** Guests can leave a star rating alone. Run the form again to include new feedback.

## Copy the workflow JSON

Expand the block, copy the JSON, and paste it into an empty n8n canvas. Connect your credentials before publishing.

<details>
<summary>Show all nine nodes and their connections</summary>

```json
{
  "name": "Luma Event Feedback Report",
  "active": false,
  "nodes": [
    {
      "id": "7c772098-3bcd-4d4e-9df8-c4dd2a10fe4c",
      "name": "Feedback report form",
      "webhookId": "9c668210-e787-470e-bd51-e5795e0ffdcf",
      "notesInFlow": true,
      "notes": "Start a protected report request with one Luma event URL.",
      "type": "n8n-nodes-base.formTrigger",
      "typeVersion": 2.4,
      "position": [
        0,
        0
      ],
      "parameters": {
        "authentication": "basicAuth",
        "formTitle": "Luma Event Feedback Report",
        "formDescription": "Enter a Luma event URL to create a private summary of ratings and written feedback.",
        "formFields": {
          "values": [
            {
              "fieldName": "luma_event_url",
              "fieldLabel": "Luma event URL",
              "requiredField": true
            }
          ]
        },
        "responseMode": "lastNode",
        "options": {
          "buttonLabel": "Create feedback report"
        }
      }
    },
    {
      "id": "aacc2c9d-8898-40f8-a570-2468c07da6f3",
      "name": "Prepare event lookup",
      "notesInFlow": true,
      "notes": "Validate the HTTPS Luma event URL and remove query tracking.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        208,
        0
      ],
      "parameters": {
        "mode": "runOnceForAllItems",
        "language": "javaScript",
        "jsCode": "const input = $input.first()?.json ?? {};\nconst raw = typeof input.luma_event_url === 'string' ? input.luma_event_url.trim() : '';\nconst match = raw.match(/^https:\\/\\/(?:www\\.)?(?:luma\\.com|lu\\.ma)\\/([^\\s?#]+)(?:[?#].*)?$/i);\nif (!match) throw new Error('Enter a full HTTPS Luma event URL.');\nconst lookup_slug = raw.split(/[?#]/, 1)[0].replace(/\\/+$/, '');\nif (!lookup_slug || !match[1]) throw new Error('Enter a Luma event URL with an event path.');\nreturn [{ json: { lookup_slug } }];"
      }
    },
    {
      "id": "967f4762-5803-4667-b565-e1c3002c45d7",
      "name": "Luma lookup entity",
      "notesInFlow": true,
      "notes": "Resolve the submitted Luma URL through the existing Luma OAuth credential.",
      "type": "n8n-nodes-base.httpRequest",
      "typeVersion": 4.5,
      "retryOnFail": false,
      "position": [
        416,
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
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 'feedback-lookup', method: 'tools/call', params: { name: 'lookup_entity', arguments: { slug: $json.lookup_slug } } }) }}",
        "options": {
          "response": {
            "response": {
              "responseFormat": "text",
              "fullResponse": true
            }
          }
        }
      }
    },
    {
      "id": "5804aa50-db74-4e71-a767-f19ad37d067f",
      "name": "Resolve feedback event",
      "notesInFlow": true,
      "notes": "Require an event entity and use its canonical ID and name.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        0,
        240
      ],
      "parameters": {
        "mode": "runOnceForAllItems",
        "language": "javaScript",
        "jsCode": "function parseMcpPayload(raw) {\n  if (raw && typeof raw === 'object') {\n    if (Object.prototype.hasOwnProperty.call(raw, 'body')) raw = raw.body;\n    else if (Object.prototype.hasOwnProperty.call(raw, 'data')) raw = raw.data;\n  }\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty Luma response.');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:'))\n          .map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        if (!data || data === '[DONE]') return null;\n        const decoded = JSON.parse(data);\n        return Array.isArray(decoded) ? decoded : decoded;\n      }).filter(Boolean).flat();\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('Luma returned an MCP error.');\n    const content = message?.result?.content ?? message?.content;\n    const part = Array.isArray(content) ? content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    let payload;\n    if (part) payload = JSON.parse(part.text);\n    else if (message?.structuredContent) payload = message.structuredContent;\n    else if (message && (message.entity || message.entries || message.num_responses !== undefined)) payload = message;\n    if (payload !== undefined) return payload;\n  }\n  throw new Error('Luma response did not contain a tool result.');\n}\nconst payload = parseMcpPayload($input.first()?.json ?? {});\nconst entity = payload?.entity;\nif (entity?.type !== 'event' || !entity?.event) throw new Error('The Luma link did not resolve to an event.');\nconst event_id = entity.event.id;\nconst event_name = entity.event.name;\nif (typeof event_id !== 'string' || !/^evt-[A-Za-z0-9]+$/.test(event_id)) throw new Error('Luma returned an invalid event ID.');\nif (typeof event_name !== 'string' || !event_name.trim()) throw new Error('Luma returned no event name.');\nreturn [{ json: { event_id, event_name: event_name.trim() } }];"
      }
    },
    {
      "id": "ac4dc276-bbae-4469-8e51-be5043756861",
      "name": "Luma get event feedback summary",
      "notesInFlow": true,
      "notes": "Fetch the event response count, average rating, and rating histogram.",
      "type": "n8n-nodes-base.httpRequest",
      "typeVersion": 4.5,
      "retryOnFail": false,
      "position": [
        208,
        240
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
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 'feedback-summary', method: 'tools/call', params: { name: 'get_event_feedback_summary', arguments: { event_id: $('Resolve feedback event').first().json.event_id } } }) }}",
        "options": {
          "response": {
            "response": {
              "responseFormat": "text",
              "fullResponse": true
            }
          }
        }
      }
    },
    {
      "id": "4f8ce763-816b-40ea-b11e-554643ba72be",
      "name": "Normalize feedback summary",
      "notesInFlow": true,
      "notes": "Normalize the average and one-to-five-star response counts.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        416,
        240
      ],
      "parameters": {
        "mode": "runOnceForAllItems",
        "language": "javaScript",
        "jsCode": "function parseMcpPayload(raw) {\n  if (raw && typeof raw === 'object') {\n    if (Object.prototype.hasOwnProperty.call(raw, 'body')) raw = raw.body;\n    else if (Object.prototype.hasOwnProperty.call(raw, 'data')) raw = raw.data;\n  }\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty Luma response.');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:'))\n          .map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        if (!data || data === '[DONE]') return null;\n        const decoded = JSON.parse(data);\n        return Array.isArray(decoded) ? decoded : decoded;\n      }).filter(Boolean).flat();\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('Luma returned an MCP error.');\n    const content = message?.result?.content ?? message?.content;\n    const part = Array.isArray(content) ? content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    let payload;\n    if (part) payload = JSON.parse(part.text);\n    else if (message?.structuredContent) payload = message.structuredContent;\n    else if (message && (message.entity || message.entries || message.num_responses !== undefined)) payload = message;\n    if (payload !== undefined) return payload;\n  }\n  throw new Error('Luma response did not contain a tool result.');\n}\nconst payload = parseMcpPayload($input.first()?.json ?? {});\nconst count = Number(payload?.num_responses);\nif (!Number.isInteger(count) || count < 0) throw new Error('Luma returned an invalid response count.');\nlet average = Number(payload?.average_rating);\nif (count === 0) average = 0;\nif (!Number.isFinite(average) || average < 0 || average > 5) throw new Error('Luma returned an invalid average rating.');\nif (!Array.isArray(payload?.rating_counts)) throw new Error('Luma returned invalid rating counts.');\nconst counts = new Map([1, 2, 3, 4, 5].map((rating) => [rating, 0]));\nfor (const row of payload.rating_counts) {\n  const rating = Number(row?.rating);\n  const value = Number(row?.count);\n  if (!Number.isInteger(rating) || rating < 1 || rating > 5 || !Number.isInteger(value) || value < 0) {\n    throw new Error('Luma returned an invalid rating histogram.');\n  }\n  counts.set(rating, counts.get(rating) + value);\n}\nreturn [{ json: {\n  num_responses: count,\n  average_rating: average,\n  rating_counts: [1, 2, 3, 4, 5].map((rating) => ({ rating, count: counts.get(rating) })),\n} }];"
      }
    },
    {
      "id": "ded1af6a-5529-45b6-beda-1d0bce521b97",
      "name": "Luma list event feedback",
      "notesInFlow": true,
      "notes": "Fetch every feedback page using the returned cursor. Guest fields are not rendered.",
      "type": "n8n-nodes-base.httpRequest",
      "typeVersion": 4.5,
      "retryOnFail": false,
      "position": [
        0,
        496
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
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 'feedback-list', method: 'tools/call' }) }}",
        "options": {
          "response": {
            "response": {
              "responseFormat": "text",
              "fullResponse": true
            }
          },
          "pagination": {
            "pagination": {
              "parameters": {
                "parameters": [
                  {
                    "type": "body",
                    "name": "params",
                    "value": "={{ (() => {\n  const event_id = $('Resolve feedback event').first().json.event_id;\n  if ($pageCount === 0) return { name: 'list_event_feedback', arguments: { event_id, limit: 50 } };\n  const raw = $response.body;\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty MCP page');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        return data && data !== '[DONE]' ? JSON.parse(data) : null;\n      }).filter(Boolean);\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('MCP error');\n    const part = Array.isArray(message?.result?.content) ? message.result.content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    const page = part ? JSON.parse(part.text) : (message?.entries ? message : message?.structuredContent);\n    if (!page) continue;\n    if (!Array.isArray(page.entries) || typeof page.has_more !== 'boolean') throw new Error('Invalid list_event_feedback page');\n    if (page.has_more && (typeof page.next_cursor !== 'string' || !page.next_cursor.trim())) throw new Error('Missing next_cursor');\n    return { name: 'list_event_feedback', arguments: page.has_more ? { event_id, limit: 50, cursor: page.next_cursor } : { event_id, limit: 50 } };\n  }\n  throw new Error('Missing list_event_feedback result');\n})() }}"
                  }
                ]
              },
              "paginationCompleteWhen": "other",
              "completeExpression": "={{ (() => {\n  const raw = $response.body;\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty MCP page');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:')).map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        return data && data !== '[DONE]' ? JSON.parse(data) : null;\n      }).filter(Boolean);\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('MCP error');\n    const part = Array.isArray(message?.result?.content) ? message.result.content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    const page = part ? JSON.parse(part.text) : (message?.entries ? message : message?.structuredContent);\n    if (!page) continue;\n    if (!Array.isArray(page.entries) || typeof page.has_more !== 'boolean') throw new Error('Invalid list_event_feedback page');\n    if (page.has_more && (typeof page.next_cursor !== 'string' || !page.next_cursor.trim())) throw new Error('Missing next_cursor');\n    return !page.has_more;\n  }\n  throw new Error('Missing list_event_feedback result');\n})() }}",
              "limitPagesFetched": true,
              "maxRequests": 1000
            }
          }
        }
      }
    },
    {
      "id": "44db83a7-fa6a-44d3-86c2-02fb5d341594",
      "name": "Render feedback report",
      "notesInFlow": true,
      "notes": "Render all pages as escaped comments and rating totals without guest metadata.",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [
        208,
        496
      ],
      "parameters": {
        "mode": "runOnceForAllItems",
        "language": "javaScript",
        "jsCode": "function parseMcpPayload(raw) {\n  if (raw && typeof raw === 'object') {\n    if (Object.prototype.hasOwnProperty.call(raw, 'body')) raw = raw.body;\n    else if (Object.prototype.hasOwnProperty.call(raw, 'data')) raw = raw.data;\n  }\n  let messages;\n  if (typeof raw !== 'string') messages = Array.isArray(raw) ? raw : [raw];\n  else {\n    const text = raw.trim();\n    if (!text) throw new Error('Empty Luma response.');\n    if (text.startsWith('{') || text.startsWith('[')) messages = [JSON.parse(text)];\n    else {\n      messages = text.split(/\\r?\\n\\r?\\n/).map((block) => {\n        const data = block.split(/\\r?\\n/).filter((line) => line.startsWith('data:'))\n          .map((line) => line.slice(5).replace(/^ /, '')).join('\\n');\n        if (!data || data === '[DONE]') return null;\n        const decoded = JSON.parse(data);\n        return Array.isArray(decoded) ? decoded : decoded;\n      }).filter(Boolean).flat();\n    }\n  }\n  for (const message of messages) {\n    if (message?.error || message?.result?.isError) throw new Error('Luma returned an MCP error.');\n    const content = message?.result?.content ?? message?.content;\n    const part = Array.isArray(content) ? content.find((item) => item?.type === 'text' && typeof item.text === 'string') : null;\n    let payload;\n    if (part) payload = JSON.parse(part.text);\n    else if (message?.structuredContent) payload = message.structuredContent;\n    else if (message && (message.entity || message.entries || message.num_responses !== undefined)) payload = message;\n    if (payload !== undefined) return payload;\n  }\n  throw new Error('Luma response did not contain a tool result.');\n}\nconst event = $('Resolve feedback event').first()?.json;\nconst summary = $('Normalize feedback summary').first()?.json;\nif (!event || !summary) throw new Error('Missing event or rating summary.');\nconst pages = $input.all();\nif (!pages.length) throw new Error('Luma returned no feedback page.');\nconst entries = [];\nfor (let index = 0; index < pages.length; index++) {\n  const page = parseMcpPayload(pages[index]?.json ?? {});\n  if (!Array.isArray(page?.entries) || typeof page.has_more !== 'boolean') throw new Error('Luma returned an invalid feedback page.');\n  if (page.has_more && (typeof page.next_cursor !== 'string' || !page.next_cursor.trim())) throw new Error('Luma omitted the next feedback cursor.');\n  if (index < pages.length - 1 && !page.has_more) throw new Error('Feedback pagination continued after the final page.');\n  if (index === pages.length - 1 && page.has_more) throw new Error('Feedback pagination stopped before all pages were loaded.');\n  entries.push(...page.entries);\n}\nconst comments = [];\nfor (const entry of entries) {\n  const feedback = entry?.feedback;\n  if (!feedback || typeof feedback !== 'object') continue;\n  const rating = Number(feedback.rating);\n  if (!Number.isInteger(rating) || rating < 1 || rating > 5) throw new Error('Luma returned an invalid feedback rating.');\n  const comment = typeof feedback.comment === 'string' ? feedback.comment.trim() : '';\n  if (comment) comments.push({ rating, comment });\n}\nconst escapeHtml = (value) => String(value).replace(/[&<>\"']/g, (char) => ({\n  '&': '&amp;', '<': '&lt;', '>': '&gt;', '\"': '&quot;', \"'\": '&#39;',\n})[char]);\nconst responseCount = Number(summary.num_responses) || 0;\nconst average = Number(summary.average_rating) || 0;\nconst ratingCounts = Array.isArray(summary.rating_counts) ? summary.rating_counts : [];\nconst countFor = (rating) => Math.max(0, Number(ratingCounts.find((row) => Number(row.rating) === rating)?.count) || 0);\nconst maxCount = Math.max(0, ...[1, 2, 3, 4, 5].map(countFor));\nconst histogram = [5, 4, 3, 2, 1].map((rating) => {\n  const count = countFor(rating);\n  const width = maxCount ? Math.round((count / maxCount) * 100) : 0;\n  return `<div class=\"rating-row\"><span class=\"rating-label\">${rating} <span aria-hidden=\"true\">★</span></span><span class=\"bar-track\"><span class=\"bar-fill\" style=\"width:${width}%\"></span></span><span class=\"rating-count\">${count}</span></div>`;\n}).join('');\nconst commentCards = comments.map(({ rating, comment }) => {\n  const stars = '★'.repeat(rating) + '☆'.repeat(5 - rating);\n  return `<article class=\"comment-card\"><div class=\"comment-stars\" role=\"img\" aria-label=\"${rating} out of 5 stars\">${stars}</div><p>${escapeHtml(comment)}</p></article>`;\n}).join('');\nconst eventName = escapeHtml(event.event_name);\nconst averageText = responseCount ? average.toFixed(1) : '—';\nconst responseLabel = responseCount === 1 ? '1 response' : `${responseCount} responses`;\nconst commentLabel = comments.length === 1 ? '1 written comment' : `${comments.length} written comments`;\nconst summaryState = responseCount ? responseLabel : 'No ratings yet';\nconst commentState = comments.length ? `${commentLabel} from this event` : 'No written comments yet';\nconst html = `<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>${eventName} · Feedback report</title>\n<style>\n:root{color-scheme:light;--ink:#182b2b;--muted:#627879;--teal:#136b68;--teal-soft:#e8f3f0;--gold:#d69e3d;--line:#e4eae7;--paper:#fff;--page:#f2f5f2}\n*{box-sizing:border-box}html{min-height:100%;background:var(--page)}body{margin:0;padding:clamp(18px,4vw,48px);font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif;color:var(--ink);background:var(--page)}.report{width:min(920px,100%);margin:0 auto}.eyebrow{margin:0 0 10px;color:var(--teal);font-size:.75rem;font-weight:800;letter-spacing:.16em;text-transform:uppercase}header{margin:0 0 28px}h1{margin:0;color:#173b3a;font-family:Georgia,\"Times New Roman\",serif;font-size:clamp(2rem,6vw,3.7rem);line-height:1.08;overflow-wrap:anywhere}header .intro{margin:12px 0 0;color:var(--muted);font-size:1rem;line-height:1.55}.overview{display:grid;grid-template-columns:minmax(210px,.85fr) minmax(0,1.3fr);gap:18px;margin:0 0 34px}.panel{border:1px solid var(--line);border-radius:22px;background:var(--paper);box-shadow:0 12px 32px rgba(19,54,50,.055)}.average-panel{display:flex;flex-direction:column;justify-content:center;min-height:210px;padding:clamp(22px,4vw,34px);background:linear-gradient(145deg,#eaf5f0,#f8fbf8)}.average-label{color:var(--muted);font-size:.86rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase}.average{margin:10px 0 2px;color:var(--teal);font-family:Georgia,\"Times New Roman\",serif;font-size:clamp(3.6rem,10vw,5rem);font-weight:700;line-height:1}.average small{font-family:inherit;color:#66817e;font-size:.36em;font-weight:500}.response-count{margin:12px 0 0;color:var(--muted);font-size:.96rem}.histogram{padding:24px clamp(20px,3vw,30px)}h2{margin:0;color:#173b3a;font-family:Georgia,\"Times New Roman\",serif;font-size:1.55rem;line-height:1.2}.histogram h2{margin-bottom:20px}.rating-row{display:grid;grid-template-columns:58px minmax(0,1fr) 30px;align-items:center;gap:12px;margin:11px 0;color:var(--muted);font-size:.9rem}.rating-label{color:#456463;font-weight:700}.rating-label span{color:var(--gold)}.bar-track{height:9px;overflow:hidden;border-radius:99px;background:#edf1ed}.bar-fill{display:block;height:100%;border-radius:inherit;background:linear-gradient(90deg,#1b7a72,#64a696)}.rating-count{text-align:right;font-variant-numeric:tabular-nums}.comments-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px;margin:0 0 14px}.comments-subtitle{margin:0;color:var(--muted);font-size:.9rem}.comment-list{display:grid;gap:12px}.comment-card{padding:20px 22px;border:1px solid var(--line);border-radius:18px;background:var(--paper)}.comment-stars{margin:0 0 9px;color:var(--gold);font-size:1.05rem;letter-spacing:.12em}.comment-card p{margin:0;color:#314849;font-size:1rem;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}.empty{padding:24px;border:1px dashed #cbd8d3;border-radius:16px;color:var(--muted);background:#f8faf8;line-height:1.55}footer{margin:28px 0 0;color:#81908c;font-size:.78rem;text-align:center}\n@media(max-width:640px){body{padding:18px 14px}.overview{grid-template-columns:1fr;gap:12px}.average-panel{min-height:0;padding:22px}.histogram{padding:20px}.comment-card{padding:18px}.rating-row{grid-template-columns:52px minmax(0,1fr) 26px;gap:9px}}\n</style></head><body><main class=\"report\"><header><p class=\"eyebrow\">Event feedback</p><h1>${eventName}</h1><p class=\"intro\">A private summary of attendee ratings and written feedback.</p></header>\n<section class=\"overview\" aria-label=\"Rating overview\"><div class=\"panel average-panel\"><span class=\"average-label\">Average rating</span><div class=\"average\">${averageText}<small> / 5</small></div><p class=\"response-count\">${summaryState}</p></div><div class=\"panel histogram\"><h2>Rating breakdown</h2>${histogram}</div></section>\n<section aria-labelledby=\"comments-title\"><div class=\"comments-head\"><h2 id=\"comments-title\">Written feedback</h2><p class=\"comments-subtitle\">${commentState}</p></div><div class=\"comment-list\">${commentCards || '<p class=\"empty\">No written comments yet. The next report will include comments when attendees submit them.</p>'}</div></section>\n<footer>Private organizer report · Guest details are not shown</footer></main></body></html>`;\nreturn [{ json: { html } }];"
      }
    },
    {
      "id": "81f34df8-61eb-482f-93c8-db08a8cf4cc6",
      "name": "Show feedback report",
      "notesInFlow": true,
      "notes": "Return the anonymous ratings and comments report in the protected form response.",
      "type": "n8n-nodes-base.form",
      "typeVersion": 2.4,
      "position": [
        416,
        496
      ],
      "parameters": {
        "operation": "completion",
        "respondWith": "showText",
        "responseText": "={{ $json.html }}"
      },
      "webhookId": "bc7e2708-2fd5-4cd0-8f7b-8b2d171470f8"
    }
  ],
  "connections": {
    "Feedback report form": {
      "main": [
        [
          {
            "node": "Prepare event lookup",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Prepare event lookup": {
      "main": [
        [
          {
            "node": "Luma lookup entity",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Luma lookup entity": {
      "main": [
        [
          {
            "node": "Resolve feedback event",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Resolve feedback event": {
      "main": [
        [
          {
            "node": "Luma get event feedback summary",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Luma get event feedback summary": {
      "main": [
        [
          {
            "node": "Normalize feedback summary",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Normalize feedback summary": {
      "main": [
        [
          {
            "node": "Luma list event feedback",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Luma list event feedback": {
      "main": [
        [
          {
            "node": "Render feedback report",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Render feedback report": {
      "main": [
        [
          {
            "node": "Show feedback report",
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
