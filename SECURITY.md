# Security

## Intended deployment

Viet Voice is a **local, single-user application**. It has no login, user isolation, or access-control layer. Keep the server bound to `127.0.0.1`; do not expose it directly to the Internet or an untrusted network. Only run one server per data directory.

Dataset preparation accepts local file paths and is intended for the machine owner. Anyone who can access the running app may be able to trigger work or access generated content. A public repository does not make the local API safe to host publicly.

Model files are downloaded from upstream providers on first use. Review model licenses and dependency changes. Personal text, audio, consent records, model caches, and checkpoints should stay out of Git and public issue attachments.

## Reporting a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/DinhVietKhoi/viet-voice/security/advisories/new) if enabled. If it is unavailable, open an issue requesting a private reporting channel **without disclosing exploit details or personal data**.

Include the affected revision, environment, expected impact, and minimal reproduction once a private channel is available. Do not test against someone else's running instance.

There is no guaranteed response time. Security fixes target the latest version on `main`; older revisions do not have a separate maintenance commitment.
