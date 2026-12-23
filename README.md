# Unlisted

![Unlisted · Self-hosted data removal requests](docs/banner.svg)

Track personal data removal requests from one private dashboard. Preview the letters, choose which brokers to contact, and review incoming replies before deciding what to do next.

[Latest release](https://github.com/erbmur/unlisted-app/releases/latest) · [Operations](docs/operations.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/dark.png">
  <img alt="Dashboard showing eight fictional removal requests, two reviews and the remaining daily allowance" src="docs/light.png">
</picture>

**Finding your way around Unlisted** · Open a request to see its conversation. Use **Actions** for verification, forms, outcomes and contact changes. **Notes & history** keeps your private record. **Outbox** separates the current queue, AI replies and tomorrow’s forecast. On a phone, use **Menu** to change pages. Switching tabs within a page keeps your edits until you save, refresh or leave the page.

Try it offline by downloading [Unlisted-Demo.html](https://github.com/erbmur/unlisted-app/releases/download/v0.24.1/Unlisted-Demo.html) and opening it in a browser. The demo uses fictional records and disables changes.

## What it does

- Browse a directory compiled from public registries and reviewed sources. Exclude individual brokers before contacting them.
- Generate jurisdiction-specific requests and reminders. Inspect the outbox and preview tomorrow’s queue.
- Monitor a dedicated Gmail inbox, track deadlines and identify replies that need human review.
- Schedule one batch per London day with a limit of 1–20 attempts. The default is five. Sending starts disabled.
- Optionally connect a trusted read-only MCP client. No AI model or external scheduler is required.

**Before sending** consider whether the recipient is likely to hold your data. A directory entry does not establish that a broker has a record about you. Sending a letter discloses the information you include and the sending address. Check suggested classifications against Gmail. An advertising opt-out alone does not establish erasure.

## Resolving link reviews in v0.24.1

When both original assessments agree but the full reply cannot be verified, **Review → Reprocess existing conversations** explains the failed check. For eligible decisions, **Review original and decide** shows the saved sender, subject and message. Read the complete reply before manually recording the outcome. **Keep open** leaves the request unchanged. The independent review checkbox only requests new model assessments.

## Link consensus in v0.24

With **Autonomous** processing, **Automatic** inbox analysis and a distinct **Independent verifier**, the scheduler can close a first reply after both configured models return the same high-confidence outcome and agree that the link is optional or informational. Python checks the original outcome and link wording, verifies both quotes against the current message and redacted excerpt, and rechecks sender alignment, thread, request reference and outstanding holds. One model can quote the final answer while the other quotes the action. Unknown wording, contradictory instructions, missing evidence and queued mail keep the case open. No links are opened and this decision sends no mail.

**Review → Reprocess existing conversations** also checks saved independent reviews locally, including v0.23 opinions from the same two configured models. Select the proposed outcome and choose **Apply selected outcomes**. Older opinions, user-initiated reviews and Assisted mode require confirmation. Normal housekeeping applies after closure. An agreement records what the broker reported for the supplied details.

## Optional links in v0.23

In Autonomous mode, Unlisted checks whether a link is part of an explicit final answer. A broker may report no records for the details searched and offer a separate search using a work address. A final answer may include an information link or a completed deletion may include an optional feedback survey. Only recognised wording in an authenticated first reply matching the request and thread qualifies. Required verification, incomplete evidence and outstanding holds keep the request open. Unlisted never opens links or provides extra identifiers.

Use **Review → Reprocess existing conversations** to preview eligible saved replies and select outcomes. The original decision remains in the history.

With Automatic inbox AI, Autonomous processing and an independent verifier configured, eligible new ambiguous link replies on the Inbox route send the redacted excerpt to both configured models. Their assessments of the link and supporting quotes appear in the conversation. The v0.24 consensus checks above determine whether an outcome can be applied.

## Reviewing saved replies in v0.22

**Accept label only** organises the inbox and leaves the request open. For a suggested or previously accepted final label on an unclear reply, compare the original sender and full reply with your request. **Accept and close** is a manual decision, including for edited analyses. Check the named outcome before confirming. Closure stops reminders and makes the request subject to your mailbox housekeeping rules. Use **Actions** for conflicting evidence or outstanding tasks.

**Review → Reprocess existing conversations** lists outstanding reviews, the Python result, available AI labels and reasons a message was skipped. Applying selected outcomes runs locally. **Reanalyse outstanding reviews** lets you select up to 20 eligible saved originals. **Request second opinion** opens the same check for one conversation. Configure different Inbox classification and Independent verifier models under AI routing. Selecting a verifier also enables the automatic policy below if Automatic and Autonomous are both on. Use Assisted mode for manual checks only.

Check the redacted excerpts and model destinations before running. Each model receives the same excerpt without previous opinions, edits or pasted text. Redaction may miss personal details. Local-only inbox restrictions apply and there is no fallback. Closing the dialogue stops subsequent requests in a batch after the current item. The latest independent result per request is stored separately in control/opinions.json, which may contain private quotes. A manually requested check never sends mail or closes a case. Open the request to confirm an agreed outcome. Conflicts, missing evidence or uncertain delivery require individual review.

## Evidence checks in v0.21

Python recognises an explicit statement that the broker holds none of your data, including the optional offer to search social handles after excluding the supplied IDs. It never supplies those handles. In **Review → Reprocess existing conversations**, eligible saved first replies can be previewed without using a model. Check the original before selecting an outcome. No-record reports apply to the details searched and can coexist with an exclusion list.

**Optional AI-assisted closure is off by default.** Enable Automatic inbox analysis and Autonomous reply processing, then open **Settings → AI routing**. Choose the primary inbox model and an **Independent verifier** with a different model ID, then save routing. Choose None to turn it off. Changing the default model or endpoint clears this choice. The verifier receives the same redacted excerpt without the first model’s opinion. Redaction may miss personal information. A local-only route prevents remote verification. There is no verifier fallback. Distinct model IDs cannot establish that two gateway aliases use different underlying models.

For new, authenticated, matching first replies that Python finds unclear, Python checks a complete supporting sentence against the unquoted original and redacted text. A high-confidence no-record finding can qualify with one model. Medium-confidence no-record findings and deletion reports require independent high-confidence agreement. Low confidence, unrecognised wording, conflicting evidence, other holds, queued correspondence or missing checks leave the request open. Model confidence is self-reported. Check the decision history. Existing mailbox housekeeping applies to closed requests. This feature gives no additional permission to send mail.

## Sender checks in v0.20

Autonomous mode can close a request as **No records held** or **Deletion reported** when an employee replies from the broker’s unique registered domain. **High** indicates the existing aligned authentication check passed. **Corroborated** means Gmail reported matching DKIM with DMARC absent or none, the original message ID, subject and reference matched, and a clear final answer passed the additional checks. **Unverified** leaves the sender for review. Authentication alone never guarantees closure.

The additional rule excludes shared or ambiguous domains, conflicting authentication, pending mail, previous holds and qualified answers. It grants no sending permissions. The decision history records the checks at arrival. Assisted mode leaves eligible replies for the saved preview. Older messages without a saved DKIM domain cannot qualify through this rule. Check the original in Gmail before trusting an individual reply.

## Follow-up and decision history

Autonomous mode can settle an authenticated final response immediately after a refusal, including when the previous reply draft was rejected. The sender domain, reference, request history and unquoted plain text must support the outcome. Other holds and pending mail block the change. A broker reporting no records is distinct from a deletion.

In Inbox or Review, choose **Reprocess existing conversations** to preview eligible saved replies. Nothing is selected by default. Check the original, select the outcomes to apply and confirm. This manual action works independently of processing mode. It uses saved evidence only, sends no mail and preserves history. Completed requests are subject to your existing housekeeping settings.

Open **Overview → Follow-up** for external steps, overdue requests, those due today through seven days ahead, and waiting requests without a recorded response or hold. These lists overlap. The tracker cannot see replies sent only to another mailbox. Verification and form hints use the latest saved message and may be wrong. Check the destination independently. Record completed steps under Actions or use Record form submission for an open form. A new message can flag a step again.

Expand an incoming message and **Why Unlisted took this action** to see its processing mode, sender check, thread match, reference and result at arrival. Earlier messages have no retrospective audit. Current flags and subsequent AI decisions are separate. Verify older messages in Gmail. AI rewrite instructions for refusals are editable before generation and still need separate approval.

Assisted and Autonomous recognise additional plain progress updates from authenticated senders. In Autonomous only, an explicit single-sentence deletion or no-record response without the reference can settle an open request when it has a recognised privacy subject, an exact In-Reply-To match, an authenticated unique registered domain, plain single-part text and no conflicting holds or queued mail. Existing housekeeping rules apply to these completed outcomes. Use Assisted to review final outcomes yourself. The app never opens verification links or submits forms.

## AI providers

AI is optional and off by default. Existing connections remain the default model. Routing and fallback are opt-in.

| Provider | Example base URL | Requirements |
| --- | --- | --- |
| Ollama · local | `http://spark:11434` | Installed local model on a trusted private server. Remote models and public addresses are rejected. |
| OpenAI compatible · Open WebUI | `https://webui.example.org/api` | Open WebUI API key and a chat model visible to that user. A compatible deployment may also expose `/api/v1`. |
| OpenAI compatible · other gateway | `https://gateway.example.org/v1` | Chat Completions and a model that can return JSON. Use the base path exposed by your gateway. |

For Open WebUI, use **Settings → Profile → API keys** if enabled by the administrator. If endpoint restrictions are enabled, allow the exact routes used, for example `/api/models` and `/api/chat/completions`. Select the exposed model ID, including any prefix. With a Sign in with ChatGPT adapter behind Open WebUI, keep that account connection in Open WebUI. Use only the gateway API key here.

Choose a trusted model without tools or untrusted filters. Even a local gateway can forward text to a remote provider. Prompts may be stored or billed. Use HTTPS for the dashboard and provider. HTTP is allowed for private networks and exposes keys and excerpts in transit. Saved OpenAI-compatible credentials are stored in plaintext in `control/ai-provider.json` (owner access only). Protect the control volume and host backups. Disable AI to remove the saved connection. Revoke keys at the issuing service when no longer needed.

1. Enter a base URL reachable from the web container and, for background analysis, the mail worker. Enter the API key without the Bearer prefix. Blank reuses a saved key only for the same base URL.
2. **Find models** calls GET `/models` relative to the base. If discovery is restricted, enter the exact model ID manually. **Test connection** and **Verify and enable** each make one non-streaming POST to `/chat/completions` with fictional text on compatible providers. Neither sends campaign data. Only the latter saves the connection. Start in Manual mode and review an excerpt before enabling background processing.
3. Open a request and expand **Review with AI**. If the original body is missing, find the reference in Gmail, paste only the reply and choose **Preview redacted text**. This sends the paste to your own Unlisted server for redaction, without recording a reply or contacting the provider. Edit the latest excerpt to remove anything sensitive. Redaction of profile details, quoted text, email addresses, links and numbers is best effort. Input is limited to 4,000 characters.
4. Select **Analyse excerpt**. The request contains the reviewed text, a system prompt, optional style instructions and model settings. The result is advisory. Check the original sender, request and message before relying on it.
5. Edit any suggested reply and choose **Save local draft** to keep a private draft with the request. This replaces any earlier local draft. It is included in campaign backups. Copy the text into Gmail manually if appropriate. Check existing scheduled replies separately to avoid duplicates.


### AI routing

1. Keep the existing default or enable one provider. Use the provider form to find another model, enter a nickname and choose **Save as additional model**. You can save multiple models on the same server. Up to 20 additional connections are supported.
2. In **Settings → AI routing**, test a named model, select a primary and optional fallback in each row, and **Save routing**. Replace a model in every row before removing it. Updating the default affects all rows using Default.
3. Start with manual analysis. Review the task and destinations on a conversation before submitting the excerpt. Choose **Drafting responses** to request draft assistance directly. Rewrites use the separate rewriting row. Original requests, reminders and rules-based templates do not require AI.

Before routing is saved, v0.16 behaviour continues. For background analysis with saved routes, Python checks the redacted excerpt for legal wording, refusals and receipt phrases, in that order. Other ambiguous mail uses Inbox classification. Keyword selection can be wrong. Normal verified receipts may be processed without a model. Saved routing also makes new refusal replies eligible for background analysis when Assisted or Automatic is enabled. Manual task selection overrides the suggested task.

Matching analysis and drafting routes share one model call. If the routes differ and a reply is useful, a second call can share the same excerpt with the drafting model. **Local only** restricts the selected task to native Ollama, including its fallback, and skips separate drafting unless drafting is also local only. Select Local only on all relevant rows to keep all those tasks local. OpenAI-compatible gateways may forward requests. Unlisted cannot verify what a private server does upstream.

An explicitly configured fallback gets one attempt after a network failure, timeout, HTTP 408, 429 or 5xx. There is no retry for authentication failure or invalid model output. An upstream gateway must expose a limit as an error status for this to work. The first provider may already have processed the request on timeout. Routing never changes sending permissions.

**Model usage** shows successful and failed calls and fallback attempts by task and model. It counts campaign calls, not tokens, cost or remaining subscription quota. Counters in control/ai-usage.json contain no prompts or replies. Up to 200 recent task/model combinations are retained. Disabling AI removes all saved connections and routes, but preserves usage and analysis history.

### Editing a reply

In **Outbox**, expand a broker response and choose **Edit reply**. The recipient is fixed.
Opening an approved draft requires revoking approval first, even if you later cancel.
Keep the request reference in the subject. **Restore original** resets the editor.
**Save draft** retains previous wording in the private conversation history and backups.
Review the saved text before approving it for a future dispatch. Initial requests and scheduled reminders keep their standard templates.

When Python queues a refusal reply, Unlisted checks for location restrictions and legal retention.
Older drafts stay unchanged until you choose **Suggested response → Use suggested response** and save.
These suggestions do not determine legal rights or close the request.

**Rewrite with AI** is optional. Review the redacted excerpt of up to five recent messages and the draft.
Only the displayed excerpt and your instructions are submitted to the configured model with the rewrite prompt.
Check for personal details before generating and review the result before using it. Rewriting never approves mail.

### Outgoing reply permissions

**Automation → AI replies** defaults to Draft only. Saving permissions cancels all queued AI replies. The existing sending switch and daily limit still apply. Restoring a snapshot resets permissions to Draft only.

- **Approval required** shows eligible suggestions in **Outbox → AI reply approvals**. Review the exact recipient, subject and text. Choose **Edit reply** to change the subject and wording. Approve one or select up to 20. Review model text for personal data or commitments before approving. Cancel in Outbox before dispatch.
- **Automatic** adds a single pre-authorised clarification about erasure when a broker only mentions advertising opt-out. It requires Automatic inbox analysis, Autonomous campaign processing, an authenticated new first reply and a high-confidence inbox suggestion matching the displayed sentence exactly. All other eligible text needs review. The model cannot choose a recipient or trigger dispatch.
- Replies use the registered address from the sent request and default to the original subject with Re: added. The request reference, sender, thread and aligned authentication must match. Missing evidence, alternate addresses, conflicting queued mail and uncertain delivery block sending. A new matched reply or changed approval invalidates the draft. Earlier drafts with no analysis ID must be saved again. One AI reply per broker and recipient per campaign. There is no additional daily run. The minimum delay (60 minutes by default) determines the earliest eligible dispatch. See Activity and the request conversation for submitted messages.

### Intelligent inbox

Existing connections start in **Manual**. Choose an inbox mode in **Settings → AI provider**. Save with **Verify and enable**.

- **Manual** sends only excerpts you review and submit. Open any older request to analyse its latest reply again. Paste the body again if it was never stored.
- **Assisted** lets the mail worker send the newest ambiguous matched reply per request to the configured provider after sync, without preview. The worker needs network access to that provider. Choose **Accept label only** or **Dismiss** in the conversation.
- **Automatic** also applies acknowledgement and progress labels when the model reports high confidence and proposes no reply. Optional final outcome checks use their own rules above. Other labels require review. Confidence is a model estimate and can be wrong.

Background modes apply to new mail only. Saving AI settings cancels pending work. Stop automation to suspend background analysis. Pausing sending alone leaves it running. A call already sent cannot be recalled. Refresh Inbox to filter suggested, applied or failed analyses. Retry failures manually. Optional analysis notifications send a count via the configured notification service.

The newest interpretation per request, including suggested text and results from pasted excerpts, is stored in control/analysis.json. It can include private details. Protect this folder and full backups. New replies hide older interpretations. Disabling AI removes the connection and keeps saved results. Reanalysis replaces a result. Unlisted does not give the model permission to access SMTP, submit forms, confirm deletion, release holds, close reviews, change deadlines or call tools. Accepting a label alone leaves the tracker unchanged. The separate Autonomous policy can record verified receipts and eligible evidence-backed outcomes. Private notes and AI results stay out of MCP. The offline demo uses a fixed example.


## Analytics and updates

Choose **Analytics** to compare first sends, first matched replies and broker-reported deletions over 7, 30 or 90 days or the full campaign. Dates use the tracker's UTC calendar. Counts use one event of each type per request. Acknowledgements count as replies. Delivery reports, unconfirmed matches and unreadable mail do not. A missing log date contributes no timing sample. Time to first reply measures calendar days from first submission to processing the first matched reply, including same-day replies as zero.

Rates use distinct contacted broker records. A broker contacted repeatedly can appear in multiple outcomes. A report of no record is separate from a deletion. The forecast estimates remaining first contacts by email at the configured limit, starting at the next full preparation day in London. It excludes skipped brokers, aliases, apps, unavailable or ineligible addresses and held drafts. Pauses, reminders, renewed requests and delivery failures can extend this estimate. It cannot predict when brokers will finish processing requests.

Select a calendar date to open tracked deadlines and inspect the requests. **Export CSV** downloads all requests directly in the browser. The file contains broker names, references, dates, states and review flags. Store it privately.

Under **Settings → System & backups → Software updates**, choose **Check now** or enable daily checks. Both use the public GitHub latest-release endpoint. GitHub receives a normal web request from the server, without campaign details or tokens. Automatic checks default to off and run once per London day while the mail worker and master automation are active. An available release appears on the dashboard. No updates install automatically.

## Notifications

In Settings → Notifications, choose one trusted HTTP or HTTPS destination and save. The default is off. Use an HTTPS dashboard or SSH tunnel when entering secrets. Refresh Settings about 30 seconds after testing. The test contacts only the saved service. It never submits a removal request.

- Gotify takes the server base URL and application token. Unlisted appends `/message`.
- ntfy takes a full topic URL and optional bearer token. Choose an access-controlled topic.
- JSON webhooks take a complete endpoint (for example an n8n production webhook) and optional bearer token. Each POST includes `title`, `message`, `event` and `counts`. Events are `test`, `daily`, `review`, `bounce`, `uncertain`, `mail` `listener` and `analysis`.

The mail worker checks every 20 seconds. Pause all automation to suspend notifications. Pausing outbound email alone leaves notifications active. New reviews and failures are grouped. Daily totals cover yesterday in Europe/London, starting the morning after setup. Submissions include follow-ups. Reply counting begins at upgrade and excludes unverified matches, unreadable mail and delivery reports. Deletion reports reflect broker replies, without independent verification.

Non-2xx responses fail, including redirects. Failed alerts retry after 15 minutes, tests do not. There is one pending entry per event type. Newer alerts can replace older ones and interrupted deliveries can repeat. Saving preferences resets pending alerts and starts a fresh baseline. Only the latest attempt appears in Settings. The destination and token live in a restricted plaintext file in control/notifications.json. Protect full backups. Choosing Off deletes the saved destination. The signed-in dashboard shows the complete saved URL, including webhook paths and query parameters. Keep it out of screenshots. The separate token stays hidden and is reused only for the same provider and URL. HTTP sends the token and alert in clear text. Prefer HTTPS.

## Reply processing

Select a campaign mode in **Automation → Reply processing**. This setting is separate from the model provider and outbound sending.

- **Manual** leaves incoming replies for review. Delivery failures continue to be tracked.
- **Assisted** (default) recognises authenticated routine receipts, processing notices and out-of-office messages. A broker may replace your subject with its own ticket number. Without a matching thread or reference, a routine acknowledgement also needs a recognised ticket and receipt phrase, the registered sender domain and only one open request for that domain. Truncated messages remain for review.
- **Autonomous** additionally settles clear verified Python outcomes. With **AI provider → Automatic**, a high-confidence acknowledgement or progress label on a new ambiguous first reply can record receipt only after independent authentication and request matching. Pasted, edited and historical labels are excluded. Final decisions require separate evidence checks as described above. Sending permissions remain separate.

**Acknowledged · Waiting** means the request is open. **Reminder held** signals a review hold even after clearing the review. For previously verified v0.10 receipts, check **Previously acknowledged** before restoring eligible reminders. Only explicitly selected recovery restores these older holds in bulk. Check the original email first. Existing daily caps and sending settings apply. **Automation activity** lists recent decisions. Clearing a review never records a deletion.

## Sender checks and outcomes

Open **Review** and select a request. **Sender and outcome** compares the latest saved reply with the broker directory and the outgoing message. It runs the original Python classifier locally, even for a sender marked as a stranger. A reference or matching subject alone cannot verify the sender. Older replies lack saved authentication and threading evidence. Check the full message in Gmail and verify the sender independently.

- **Trust this reply and reprocess** applies the displayed Python outcome once. **Trust domain and reprocess** also remembers the exact sender domain for this broker. Use **Forget domain** in the request to remove approval. Neither choice changes the destination of outgoing mail.
- **Record outcome manually** is available for sent, open requests, including older cases without saved text. Record deletion only when explicitly reported by the broker. **No records held** is a separate closed outcome. Both set aside outstanding mail for this request. Waiting preserves deadlines and holds. Explicitly verifying a single acknowledgement can remove a matching receipt hold. Ignoring hides the current review without settling the request.
- For new plain-text alternate-domain replies, automatic handling requires a unique matching request reference in the subject, an exact sent Message-ID in In-Reply-To, the broker's website or rights-page domain (ignoring www) or a domain you approved, plus Gmail DMARC and corresponding DKIM or SPF pass evidence for the sender domain. This uses the first Authentication-Results header from Gmail and relies on Gmail's inbound checks. Only clear, complete receipt, no-record and deletion outcomes on eligible waiting requests can pass. Other replies stay available for review. The original tracker continues handling ordinary registered contacts.
- Sender checks run independently of the model provider. Background AI is reserved for ambiguous new messages. A local review decision never sends mail or calls the model.

## Steps completed outside Unlisted

Open a waiting request and use **Steps you completed** even if no incoming message is saved. Choose **Email verified** after the broker confirms successful verification, or **Form submitted** after submitting a removal form. You can record both. Enter just the optional broker request ID. Never paste verification links or codes. **Undo record** removes only your local entry.

The timestamp is when you recorded the step. These entries are stored privately with the campaign and its backups, outside AI prompts, tracker history, outgoing mail and MCP. They do not change deadlines, reminders, holds, or request status. **Acknowledgement received** is for a broker receipt. If the tracker has already moved a request to the form stage, use the existing **Record form submission** action for that workflow.

## Inbox and reviews

**Inbox** groups matched replies by request. Search by broker, reference, latest sender or latest subject. The badge counts conversations with unread messages. **Mark read** and **Mark unread** apply to the whole local thread and leave Gmail untouched. Existing saved messages start unread. The worker keeps up to ten incoming excerpts per request, each up to 16,000 characters. Attachments and remote images stay out of the dashboard.

**Review** also includes requests with no stored email. Filter by the suggested next step, then open a request to compare incoming and outgoing correspondence, review a queued draft or record a completed form. An unconfirmed match is not proof of a broker response. Use **Review cleared** to find reviews you have dismissed. Closing a review does not confirm erasure or remove a sending hold. New replies can reopen it.

Notes are stored in the local campaign and its backups. They are excluded from letters, activity summaries and MCP tools. If the conversation changes while you are reading, refresh before taking action. No mailbox rescan or data migration is needed when upgrading from v0.4.0. Previously processed messages with no stored body remain in Gmail only.

## Install on Linux

Use an x86-64 Linux host with rootful Docker, Compose v2, Bash, curl and OpenSSL. The web service binds to loopback port 8790. Use an empty deployment folder separate from your source checkout. Existing installations should follow the upgrade instructions below.

```bash
mkdir unlisted-service && cd unlisted-service
release=https://github.com/erbmur/unlisted-app/releases/download/v0.24.1
curl -fsSLO "$release/compose.registry.yaml"
curl -fsSLO "$release/install.sh"
less install.sh
sudo bash install.sh init
sudo grep '^DASH_PASSWORD=' .env
```

Keep the password private. Open [the dashboard](http://127.0.0.1:8790) on the host. For a remote host, forward port 8790 from your own computer with `ssh -N -L 8790:127.0.0.1:8790 user@host`. Keep that connection open.

1. Sign in as **admin**. Change the initial password in **Settings → Profile & Gmail → Account**.
2. Save your profile. Choose a jurisdiction, a dedicated Gmail sender and a different address for matching your records.
3. Under **Gmail**, enter an app password for that dedicated mailbox and select **Test and save**. The connection test sends no messages.
4. Select **Refresh directory** in Settings → System & backups. Check **Directory** for recipients to exclude and **Automation → Schedule → Dry run** for a preview.
5. From the deployment folder run `sudo bash install.sh activate`. This starts inbox monitoring. Check for a successful sync in **Automation**.

Use **Outbox → Prepare without sending** to stage letters. Inspect each one. **Enable sending** arms scheduled delivery of eligible standard letters, reminders and eligible responses under your reply policy. **Run now** uses the daily dispatch after confirmation. A fresh sync precedes delivery. Pause sending whenever you need to review the queue.

## Upgrade or roll back

Back up your deployment first, pause sending and let current jobs finish. Keep the same directory, Compose project name, .env, private, control and data folders. **Do not run init or activate again.**

If switching from a v0.3.0 source build, download the new compose.registry.yaml asset into your existing deployment folder. Use `docker compose -f compose.registry.yaml --profile mail` in place of `docker compose --profile mail` below. Keep using that file for future operations. Check your port binding and any local customisations first.

Set UNLISTED_VERSION in the deployment .env to the desired compatible tag, for example 0.24.1. Run as your Docker administrator.

```bash
docker compose --profile mail pull
docker compose --profile mail up -d --no-build --wait
docker compose --profile mail ps
```

Check the inbox, request history and allowance before resuming. To roll back, pin the prior compatible image and repeat the commands. Reconcile Gmail Sent before restoring historical campaign data. See [operations](docs/operations.md) for recovery, password reset, MCP access and legacy FDB migration.

## Privacy and limits

This is a single-admin tool. It stores readable correspondence and Gmail credentials on your host. Secure the host and backups, use a private connection and never publish campaign folders. Gmail handles email and external registries receive directory refresh requests. Monitoring covers the inbox. Check spam and other folders manually. Templates and reply classifications can be wrong. Review sensitive requests yourself.

## Credits and licence

Unlisted is an independent project built on [gary23w/f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers/tree/68d0d3afb1e8aed4a98a1af8d9a4e92a3d47ed11). The upstream project provides the registry, letter templates, tracking and mail processing. Unlisted adds the dashboard, access controls, scheduler, review workflow, Docker packaging and read-only MCP tools.

[Unlisted MIT licence](LICENSE) · [Upstream MIT licence](docs/UPSTREAM-LICENSE) · [Upstream policy](https://github.com/gary23w/f-ck_data_brokers/blob/68d0d3afb1e8aed4a98a1af8d9a4e92a3d47ed11/policy.md)

## Mailbox housekeeping

Inbox opens on Active, including the Action required subset. Completed and All remain searchable. Later matched replies on completed requests raise a review hold. Closing that review retains the outcome and restarts the grace period. A new subject with no matching reference may still need checking in Gmail.

In Automation → Housekeeping, expand the candidate preview before opting in. Each save restarts the grace period (default 24 hours). After successful syncs, including manual syncs, the worker checks up to eight eligible messages at a time. Sending can stay off. Stop automation or turn off the listener to suspend housekeeping. Restore disables housekeeping.

Only incoming messages for deletion reported or no record qualify. Unlisted checks the saved message hash or, for older mail, the processed Message-ID list, unique request reference in the subject, sender, subject and complete text. It skips unresolved reviews, uncertain delivery, pending mail, starred mail and ambiguous matches. Gmail All Mail must be visible to IMAP. The preview is a local estimate, not a Gmail search.

Before archiving, the worker writes and checks a full original including attachments under data/originals, named by SHA-256. Treat these files as private, potentially untrusted mail. Include this directory in encrypted backups. JSON snapshots alone do not contain originals. Copies remain until removed separately. The dashboard retains up to ten saved messages per request and only those saved entries qualify.

Optional Bin retention defaults to off. When enabled, only individual messages archived by this installation can move to Gmail Bin after the configured days (default 90). Gmail may permanently expire them. Unlisted never empties the Bin. Restoring a campaign cannot reverse Gmail changes. Check Activity for results.

## Changing a privacy contact

Open a request and expand **Contact management**, or use **Directory** to edit a broker.
Verify any suggested email independently. Python extracts a single candidate from the latest saved reply.
The optional model can flag a redirect but cannot supply or approve an address.

- **Save address** sets a local override for pending and future mail. It survives a directory refresh.
- **Save and requeue** approves the original sent letter and reference for a new destination. Check Outbox. Normal dispatch limits and holds apply. Another incoming message cancels this approval.
- **Restore registry address** removes the override and revokes a pending redelivery approval.

A previous delivery record is required for redelivery. An active follow-up, uncertain delivery,
excluded broker or unrelated hold can block it. Saving a contact never calls Gmail.
