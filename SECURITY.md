# Security Policy

May AI executes desktop actions and handles voice/screen context, so security and privacy are core requirements from day one.

## Core Guarantees

1. **No Secrets in the Repository:** API keys are read from environment variables or local `.env` / OS credential storage at runtime and never committed to Git.
2. **Scrubbed Logs & Diagnostics:** Diagnostic commands (`may-ai doctor`) and error handlers report only whether a key is set, never its value, and scrub common token patterns before logging.
3. **Consent Before Capture or Action:** Desktop automation defaults to `dry-run` until explicitly switched to an active execution mode, and destructive actions (sending messages, deleting files, purchases, credential entry) require explicit confirmation.
4. **Password Protection:** Password inputs and credential-manager windows are excluded from screen capture and never read or logged.
5. **Instant Stop:** Pressing `Esc` twice within one second halts all queued actions and releases held input.

## Reporting a Vulnerability

If you discover a security issue, please do **not** open a public issue with exploit details. Contact the maintainer privately via GitHub security advisories.
