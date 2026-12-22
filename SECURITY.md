# Security and privacy

Report security issues privately using GitHub's **Report a vulnerability** button if enabled. Otherwise contact the maintainer via a contact method on their GitHub profile or open a public issue requesting a private reporting channel without disclosing details. Never post credentials, live screenshots, email contents or campaign files.

Please include the affected version, impact and a minimal reproduction with invented data. Fixes target the current release. There is no guaranteed response time.

## Operating assumptions

Unlisted is a single-admin service for a trusted host. Keep the dashboard on loopback or behind a private HTTPS endpoint. Configure SECURE_COOKIE=1 on HTTPS-only deployments. Avoid sharing a hostname with other apps. Protect the Docker socket, .env, data, control, private and all backups. The provider API key, Gmail app password and campaign records reside on disk in readable form for the service account. Anyone with Docker administrator access can read them.

Use a dedicated Gmail account. A broker sees the sender address and the identifying details in each letter. Review recipients and templates before enabling delivery. Treat broker replies, links and directory entries as untrusted. Check the original correspondence before submitting forms or identification. A read-only MCP client can access broker names, references and history. Only connect clients you trust.

If credentials leak, pause sending, stop the worker, revoke the affected app password at Google, rotate exposed keys and change the admin password. Check Gmail Sent before resuming a restored campaign.
