# Privacy & Zero Data Leak Policy

**NetPulse collects, stores, transmits, and sells zero personal data.**

This document explains exactly what NetPulse touches on your computer and guarantees no data leaks.

## What NetPulse Does NOT Do

- ❌ **No telemetry or analytics**
- ❌ **No tracking cookies, device IDs, or fingerprinting**
- ❌ **No packet sniffing or deep packet inspection (DPI)**
- ❌ **No logging of websites, URLs, IP addresses, or apps**
- ❌ **No cloud sync or remote servers**
- ❌ **No ads or third-party SDKs**

## Local Data Accessed

1. **Aggregate OS Network Counters**
   - Uses `psutil.net_io_counters(pernic=True)` to read total bytes sent and received per network adapter.
   - All speed calculations, peak values, and sparkline history exist **only in memory** and are discarded when you close the app.

2. **Local Preferences (`~/.netpulse/config.json`)**
   - Stores only UI preferences: widget layout mode, theme, unit format, opacity, always-on-top flag, refresh interval, selected adapter name, ping toggle, and window `(x, y)` coordinates.
   - Contains **no personal information, credentials, tokens, or browsing history**.
   - Delete `~/.netpulse/config.json` at any time to reset all saved preferences.

## Optional Network Activity (Ping Indicator)

- When **Show live ping** is enabled (default), NetPulse measures round-trip TCP handshake time to `1.1.1.1:53` (fallback `8.8.8.8:53`) every 3 seconds.
- **No application data, DNS query, username, or file content is sent.** The socket closes immediately after the connection completes.
- To make NetPulse **100% offline with zero outbound connections**, uncheck **Show live ping** in Settings or right-click → **Show Ping**.

## Verification

The entire codebase is small, readable open-source Python licensed under the [MIT License](LICENSE). You can inspect every line of code in the `netpulse/` directory yourself.
