# NetPulse

Minimalist, modern floating Windows internet speed monitor widget with bold digits, live sparklines, and **zero data collection**.

![License](https://img.shields.io/badge/license-MIT-blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![Privacy](https://img.shields.io/badge/privacy-zero%20data%20leak-22C55E)

## Features

- **Minimalist Bold UI** — Uses `Segoe UI Variable Display` with large bold digits, clean matte framing, and zero clutter.
- **3 Switchable Layouts** (`Ctrl+M` or double-click):
  - **Minimal Card** — Bold download/upload speeds, live dual-line sparkline, ping latency, session totals, and active adapter.
  - **Compact Pill** — Sleek floating bar for the taskbar edge or top corner.
  - **Mini Vertical** — Narrow stacked readout with mini sparkline strip.
- **4 Modern Themes** (`Ctrl+T`): *Obsidian Dark*, *Emerald Dark*, *Slate Blue*, and *Pure Light*.
- **Native Windows Polish** — Per-Monitor DPI crispness, Windows 11 rounded corners via DWM, opacity slider, and always-on-top pinning.
- **Privacy First** — No telemetry, no analytics, no packet inspection, no cloud sync. See [PRIVACY.md](PRIVACY.md) and [SECURITY.md](SECURITY.md).

## Quick Start

### 1. Clone the repository
```powershell
git clone https://github.com/<your-username>/NetPulse.git
cd NetPulse
```

### 2. Install dependency
```powershell
pip install -r requirements.txt
```

### 3. Run
- **Silent launch (no console window):** Double-click `launch_netpulse.vbs`
- **Batch launcher:** Double-click `launch_netpulse.bat`
- **Command line:**
  ```powershell
  python app.py
  ```

## Controls & Shortcuts

- **Drag** anywhere on the widget to move it (position is saved automatically).
- **Double-click** to cycle widget layouts.
- **Right-click** for themes, speed units (`Auto B/s`, `Auto bps`, `MB/s`, `Mbps`), adapter filter, snap-to-corner, opacity, refresh rate, pause/resume, and session reset.
- **`⚙`** button opens the Settings popup.
- **`Ctrl+M`** — Cycle layout
- **`Ctrl+T`** — Cycle theme
- **`Ctrl+P`** — Pause / resume monitoring
- **`Ctrl+Q`** — Quit NetPulse

## Security, Privacy & License

- **Security Policy:** [SECURITY.md](SECURITY.md)
- **Privacy & Zero Data Leak Policy:** [PRIVACY.md](PRIVACY.md)
- **License:** [MIT License](LICENSE)

Preferences are saved locally to `%USERPROFILE%\.netpulse\config.json` and never leave your device.
