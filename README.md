<div align="center">

# NetPulse

**Minimalist, modern floating Windows internet speed monitor widget with bold digits, live sparklines, and zero data collection.**

![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square)
![Privacy](https://img.shields.io/badge/privacy-zero%20data%20leak-22C55E?style=flat-square)
![Release](https://img.shields.io/github/v/release/DEBJITTECH/NetPulse?style=flat-square&color=00E5FF)

<br />

[**Download `NetPulse.exe` (Latest Release)**](https://github.com/DEBJITTECH/NetPulse/releases/latest) · [Security Policy](SECURITY.md) · [Privacy Policy](PRIVACY.md)

<br />

<img src="docs/netpulse-hero.svg" alt="NetPulse Widget Showcase — Minimal Card, Compact Pill, and Mini Vertical" width="100%" />

</div>

---

## Why NetPulse?

Most desktop speed monitors are either cluttered with tiny text, bloated with background services, or packed with telemetry. **NetPulse** is built to be the opposite:

- **Ultra-Minimal & Bold** — Automatically uses **`Segoe UI Variable Display`** with large bold digits, clean matte surfaces, and zero nested boxes.
- **Featherweight** — Pure Python with a single lightweight dependency (`psutil`). No Electron, no browser engine, no installer.
- **Zero Data Leak** — Reads only aggregate OS byte counters locally. No telemetry, no analytics, no packet sniffing, no cloud sync.
- **Native Windows Polish** — Per-Monitor DPI crispness, Windows 11 rounded corners via DWM, adjustable opacity, and always-on-top pinning.

---

## Widget Layouts

Switch layouts anytime by **double-clicking** the widget, clicking **`▣`**, or pressing **`Ctrl+M`**.

| Layout | Size | What It Shows | Best For |
| :--- | :--- | :--- | :--- |
| **Minimal Card** | `316 × 186` | Huge bold download/upload digits (`27 pt`), live dual-line sparkline, ping latency, session totals, active adapter | Second monitor or desktop corner |
| **Compact Pill** | `272 × 46` | Sleek inline readout (`↓` / `↑`) with live status dot | Floating just above the taskbar |
| **Mini Vertical** | `166 × 146` | Stacked bold digits (`19 pt`), ping status, compact sparkline strip | Narrow side edge of the screen |

---

## Built-In Themes

Cycle themes anytime with **`Ctrl+T`** or via **right-click → Theme**.

<img src="docs/netpulse-themes.svg" alt="NetPulse 4 Built-In Themes — Obsidian Dark, Emerald Dark, Slate Blue, Pure Light" width="100%" />

<br />

| Theme | Background | Download Accent | Upload Accent | Style |
| :--- | :---: | :---: | :---: | :--- |
| **Obsidian Dark** *(default)* | `#0A0A0C` | `#00E5FF` | `#FF4D8D` | High-contrast matte black |
| **Emerald Dark** | `#080F0C` | `#10B981` | `#F59E0B` | Deep forest slate |
| **Slate Blue** | `#08111F` | `#38BDF8` | `#FB7185` | Modern navy glass |
| **Pure Light** | `#FFFFFF` | `#2563EB` | `#E11D48` | Crisp daylight white |

---

## Architecture

NetPulse separates local monitoring, Windows visual effects, configuration, and UI rendering into four clean modules:

```mermaid
flowchart LR
    subgraph Local["Your Windows PC (100% Local & Private)"]
        OS["OS Network Counters<br/>(psutil.net_io_counters)"]
        CFG["Local Preferences<br/>(~/.netpulse/config.json)"]
        DWM["Windows DWM / DPI API<br/>(ctypes)"]

        subgraph App["NetPulse Process"]
            MON["NetworkMonitor<br/>(netpulse/monitor.py)"]
            CONF["Config & Themes<br/>(netpulse/config.py)"]
            WIN["Window Effects<br/>(netpulse/win_effects.py)"]
            UI["NetPulseApp Canvas UI<br/>(netpulse/ui.py)"]
        end

        OS -->|"Bytes Sent / Recv"| MON
        CONF <-->|"Atomic Read / Write"| CFG
        MON -->|"NetworkSnapshot"| UI
        CONF -->|"Theme & Layout"| UI
        WIN -->|"Rounded Corners & DPI"| DWM
        UI --> WIN
    end

    PING["Optional TCP Ping Check<br/>1.1.1.1:53 / 8.8.8.8:53<br/>(Zero payload · Disableable)"]
    MON -.->|"Optional handshake timing"| PING
```

### How Measurements Work

1. **Throughput (`↓` / `↑`)** — Samples OS interface byte counters on every tick (`0.5s`, `1.0s`, or `2.0s`), ignores loopback interfaces in `ALL` mode, guards against counter resets, and applies light smoothing (`0.7 × new + 0.3 × previous`) so digits stay responsive without jitter.
2. **Live Sparkline** — Keeps a 48-sample in-memory ring buffer plotted directly on the Tkinter canvas with automatic vertical headroom scaling.
3. **Optional Ping Latency** — A background daemon thread times a bare TCP handshake to `1.1.1.1:53` (fallback `8.8.8.8:53`) every 3 seconds with zero application payload sent. Turn off **Show live ping** in Settings or right-click → **Show Ping** for 100% offline operation.
4. **Session Totals** — Tracks total bytes transferred since launch purely in memory; reset anytime via **Reset Session**.

---

## Project Structure

```text
NetPulse/
├── app.py                  # Main entry point
├── launch_netpulse.vbs     # Silent Windows launcher (no console window)
├── launch_netpulse.bat     # Standard Windows batch launcher
├── requirements.txt        # Single dependency: psutil>=5.9.0
├── netpulse/
│   ├── __init__.py         # Package metadata
│   ├── config.py           # Persistent JSON config & 4 color themes
│   ├── monitor.py          # Throughput, totals, adapter filter & ping thread
│   ├── win_effects.py      # Win11/10 DWM rounded corners, DPI & work area
│   └── ui.py               # Minimalist bold Canvas UI, layouts & Settings dialog
├── docs/
│   ├── netpulse-hero.svg   # README showcase graphic (layouts & bold UI)
│   └── netpulse-themes.svg # README theme palette showcase
├── LICENSE                 # MIT License
├── SECURITY.md             # Security design & vulnerability reporting policy
└── PRIVACY.md              # Privacy & Zero Data Leak guarantee
```

---

## Quick Start

### Prerequisites
- Windows 10 or Windows 11
- Python 3.10+ (with built-in `tkinter`)

### 1. Clone the repository
```powershell
git clone https://github.com/DEBJITTECH/NetPulse.git
cd NetPulse
```

### 2. Install dependency
```powershell
pip install -r requirements.txt
```

### 3. Launch NetPulse
- **Silent launch (recommended, no black console window):** Double-click `launch_netpulse.vbs`
- **Batch launcher:** Double-click `launch_netpulse.bat`
- **Command line:**
  ```powershell
  python app.py
  ```

### Optional: Start Automatically with Windows
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Right-click `launch_netpulse.vbs` → **Create shortcut**.
3. Move the shortcut into the **Startup** folder.

---

## Controls & Shortcuts

| Action | How |
| :--- | :--- |
| **Move widget** | Drag anywhere on the widget (position saves automatically) |
| **Switch layout** | Double-click widget, click `▣`, or press `Ctrl+M` |
| **Cycle theme** | Press `Ctrl+T` or right-click → **Theme** |
| **Open Settings** | Click `⚙` or right-click → **Settings…** |
| **Pin / unpin on top** | Click `◆` or right-click → **Always on Top** |
| **Switch units** | Right-click → **Speed Units** (`Auto B/s`, `Auto bps`, `MB/s`, `Mbps`) |
| **Filter adapter** | Right-click → **Network Adapter** (`All` or specific Wi-Fi/Ethernet) |
| **Snap to corner** | Right-click → **Snap to Corner** |
| **Pause / resume** | Press `Ctrl+P` or right-click → **Pause** |
| **Reset session stats** | Right-click → **Reset Session** |
| **Quit** | Click `×`, press `Ctrl+Q`, or right-click → **Exit** |

---

## Security, Privacy & License

- **Security Policy:** [SECURITY.md](SECURITY.md)
- **Privacy & Zero Data Leak Policy:** [PRIVACY.md](PRIVACY.md)
- **License:** [MIT License](LICENSE)

User preferences are saved locally to `%USERPROFILE%\.netpulse\config.json` and never leave your computer. Delete that file anytime to restore defaults.
