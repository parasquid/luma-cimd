# Run a lucky draw for checked-in Luma guests

An organizer opens a password-protected n8n form, enters a Luma event, and selects **Draw winner**. The workflow reads the latest check-ins from Luma, saves one winner in n8n, and shows their name on a full-screen trophy page. It never changes registrations in Luma.

Each guest gets one chance per draw, even if they have multiple tickets. A winner sits out the remaining draws for that event and can win at another event.

## Set up the workflow

This guide describes the 14-node workflow. The [README](../README.md#connect-n8n-cloud-to-luma) covers the OAuth credential and sample MCP requests.

- **Luma access.** Connect the two HTTP Request nodes to the same OAuth2 API credential. Sign in with an account that can list guests for the event. Looking up a public event alone does not establish that permission.
- **Organizer access.** Set the Form Trigger to Basic Auth and create a separate username and password in n8n. Anyone who can submit the form can start a draw using the connected Luma account.
- **Winner history.** Create a Data Table named `Luma Draw Winners` with two string columns, `event_id` and `user_id`. Select the same table in both Data Table nodes. Start with an empty table for a new installation.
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
