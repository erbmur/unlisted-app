# Operations and legacy FDB migration

The migration procedure below is only for an existing Option B deployment with a matching preview. New users should follow the README. The legacy preview upgrade requires the v0.2.2 broker-desk folder alongside a source checkout named unlisted-0.4. Run bash unlisted-0.4/upgrade.sh first.

## Switch from FDB to inbox monitoring

Disable the old FDB workflows in n8n and any external scheduled commands. Pause FDB, check that no job is queued or running, and let outstanding mail operations finish.

    cd ~/docker-stacks/fdb
    bash option-b/control.sh pause
    bash option-b/control.sh status

Once idle, stop the old Compose project. Leave its data intact.

    docker compose down
    cd ..
    bash unlisted-0.4/migrate.sh apply

The script rejects a running FDB project, a remaining FDB enable flag, missing verified credentials, conflicting references, duplicate active requests for one broker, repeated queue entries or uncertain delivery. It assumes one original campaign and one preview that has never sent mail. It cannot detect independently scheduled copies elsewhere. Keep FDB down after switching.

Private backups in unlisted-cutover-* contain personal records and credentials. Protect these directories. The script stages the FDB state, preserves its request history, message IDs, flags, daily dispatch markers and read list, combines exclusions, keeps the larger attempt count per day and discards approvals. Preview-only edits to request history do not override FDB. It retains stored correspondence and looks for matching original request drafts. Older Gmail bodies absent from the files are not downloaded again. The worker starts with sending disabled. A heartbeat means the process started. Check Automation for Gmail listening and a successful sync before trusting the handover.

1. Confirm references, review flags, exclusions and today's remaining allowance. Use Sync inbox and reload execution history. Check the result against Gmail. Resolve any discrepancies before enabling sends.
2. Use Outbox to view queued messages or prepare actual drafts while sending is paused. Excluding a broker holds its messages and prevents future automatic mail to that broker until included again in Directory. This does not delete history. Review a generated reply to approve that exact version, revoke approval or reject it.
3. Automation → Schedule → Dry run shows eligible staged mail today and a separate forecast for tomorrow. The forecast assumes no changes to the queue and uses provisional references. It writes no drafts and makes no network calls to Gmail. A forecast is not a reservation.
4. Only enable sending if you want real Gmail submissions. Each London day has one dispatch and a configurable limit of 1–20 attempts, default five. Standard new letters and reminders can go automatically. Generated replies require approval. The scheduler prepares at the chosen time, sends 15 minutes later and checks again at 30 minutes if dispatch has not started. Missed windows do not trigger late catch-up. Avoid 01:00–01:59 on clock-change days.
5. Run now requires sending enabled and a nonempty staged batch. Review the recipients and confirm. It counts as today's dispatch. A fresh inbox check precedes sending. A changed batch or expired two-minute ticket cancels the manual dispatch. The normal schedule remains armed until paused. In-flight mail cannot be recalled.
6. The worker uses Gmail IMAP IDLE and an hourly reconciliation. Turning off the listener disables both background checks. Manual checks and pre-dispatch sync still work. Stop automation disarms sending and pauses background monitoring. Resume leaves sending off. The status panel polls every 15 seconds. Heartbeats can be stale for up to 100 seconds or appear offline during long jobs. Reload history after a job finishes.

No n8n trigger or AI model is needed to run the campaign. Repoint the Open WebUI connector to Unlisted's /mcp and use its read-only key after switching. Do not forward old automation credentials. Vikunja remains separate.

## Recovery

To disarm immediately from the broker-desk directory, remove control/enabled and control/run with rm -f. Check Gmail Sent and local histories for partial or uncertain submissions. No automatic retry or dashboard override clears uncertainty.

If the switch fails, inspect docker compose --profile mail ps and the printed backup path. The installer attempts to restore the web preview after a worker startup failure. Before returning to FDB always stop Unlisted with docker compose --profile mail down from broker-desk. Only return to the unchanged FDB state if no mail was sent or actions taken since cutover. Otherwise reconcile the latest records and counters first. Start the paused original from fdb with docker compose up -d and verify status before restoring any schedules. Never run both senders.

If the web upgrade fails, the installer attempts to restore the prior code. Keep the old local image until you have verified the upgrade. For manual recovery stop the project, restore app, README.md and compose.yaml from the printed code backup and run docker compose up -d --no-build --no-deps web. Keep private, control and data intact.

## Change the dashboard password

Sign in as admin. In Settings → Profile & Gmail expand Account · Change password. Enter your current password and the new password twice. Use 15–256 characters. All dashboard sessions expire when the change succeeds. This does not touch Gmail, MCP keys or campaign data. No restart is required.

On first startup only, the web service derives a salted scrypt verifier from the existing DASH_PASSWORD. Keep the generated .env value in place for Compose. After a change it is not a valid login and editing it will not reset the password. Back up the private directory securely. The password is not included in campaign snapshots. Rolling back to pre-0.2.2 code reactivates the previous .env-based login.

If locked out, run these commands on your Docker host. The local reset uses a hidden prompt and requires control of Docker. It also invalidates active sessions.

    cd ~/docker-stacks/broker-desk
    docker compose exec web python account.py reset

If the web service cannot start because the verifier file is missing, use docker compose run --rm --no-deps web python account.py reset followed by docker compose up -d web.

## Sign in

On your first sign-in use admin and the existing DASH_PASSWORD value. Start from ~/docker-stacks/broker-desk after upgrade. Read the password privately with grep '^DASH_PASSWORD=' .env. Browser sessions last eight hours and end on logout or server restart. For access from a shared or untrusted network use a private HTTPS hostname behind your reverse proxy, isolate the backend and set SECURE_COOKIE=1 in .env for HTTPS-only deployments. Apply .env changes with docker compose up -d --force-recreate web. Plain HTTP exposes login details and cookies to network observers. Cookies for an IP are shared across ports. Use a dedicated hostname before entering personal credentials.

For a private test use SSH from your workstation. For the existing LAN binding use ssh -N -L 8790:192.0.2.10:8790 root@192.0.2.10 then open http://127.0.0.1:8790 in a private browser window. For a fresh loopback-only install use 127.0.0.1 instead of the destination LAN IP in the forwarding rule. Gmail and token rotation should be used over TLS or a trusted tunnel.

## Using the dashboard

Overview shows clickable metrics and a distribution of request states. Each row appears in one chart segment, with manual review taking priority. Directory exclusions prevent future automatic email but do not recall prior mail. Review → Close review removes an alert from the list without changing the broker's statement or approving mail. New responses can reopen it. Find a closed review in Requests to reopen it. Record form submission only after actually submitting the external form. This updates local tracking. A browser opt-out is not proof of erasure.

Matching saved draft copies are imported by reference and sender. These are local drafts, not proof of the exact message Gmail delivered. Historical incoming mail bodies cannot be recovered from a status log. New matched messages processed by the standalone worker retain up to ten text extracts per request, truncated to 16,000 characters each. Attachments are excluded. HTML is presented as text. Requests and associated emails can include personal data. Protect the host, local snapshots and external backups.

Settings includes contact details, Gmail verification, registry refresh, campaign snapshots, read-only key rotation and worker jobs. Saving a profile or refreshing the directory can regenerate drafts. Restoring a snapshot saves the prior records and preserves the highest attempt count by date. Snapshots contain campaign JSON only, not .env, key files, schedules, .eml files or external mailbox data. Restore is locked while live. Never activate a restored or stale record set without reconciling Gmail Sent.

GET /health checks web availability only. GET /report and the server-side /mcp endpoint use Authorization Bearer VIEW_KEY from .env until rotated. Rotation replaces that key with private/view-key. Update your Open WebUI connector after rotation. The five tools remain read-only. Original n8n /tick and /sync endpoints are absent. No Vikunja access is included.

Open Unlisted-Demo.html for an offline demo with fictional records. It uses the same frontend with mutations disabled. Regenerate using python3 demo.py. The image build runs app/test_b.py with temporary storage, simulated mail and HTTP tests. This package was tested with mocked Docker lifecycle and ownership operations, simulated DOM interactions and the pinned Python modules. Live browser layout, Docker networking and Gmail delivery require host validation.
