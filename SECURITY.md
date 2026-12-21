# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| `1.x`   | Yes       |

## Security Design Principles

NetPulse is intentionally minimal, transparent, and local-first:

- **No elevated privileges required** — Runs as a standard desktop user process.
- **No external binaries or installers** — Pure Python using `tkinter`, `psutil`, and Windows DWM APIs via `ctypes`.
- **No telemetry, analytics, or update phone-home** — No third-party tracking SDKs, no remote logging, and no automatic downloads.
- **No credential or packet access** — Reads only aggregate interface byte counters (`psutil.net_io_counters`), never packet payloads, URLs, DNS queries, or credentials.
- **Minimal network surface** — The optional ping indicator performs only a lightweight TCP handshake timing check to `1.1.1.1:53` or `8.8.8.8:53` with zero payload sent. You can disable it anytime via **Settings → Show live ping** (or right-click → **Show Ping**).
- **Safe local persistence** — Configuration is written atomically using a temporary file replacement to `~/.netpulse/config.json`.

## Reporting a Vulnerability

If you discover a security vulnerability in NetPulse, please do **not** open a public issue with exploit details.

Instead, report it privately via **GitHub Security Advisories** (**Security → Report a vulnerability** on this repository), including:

1. A clear description of the issue and its potential impact.
2. Steps to reproduce or a minimal proof of concept.
3. Your OS and Python version.

We aim to acknowledge reports within **48 hours** and provide a fix or mitigation plan as quickly as possible.

## Disclosure Policy

Once a fix is released, we will publish a brief advisory crediting the reporter (if desired) and recommending users update to the patched version.
