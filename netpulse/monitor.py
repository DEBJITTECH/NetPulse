"""Network throughput, totals, interface discovery, and latency engine."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import socket
import threading
import time

import psutil

LOOPBACK_TOKENS = ("loopback", "pseudo-interface", "lo0")


def _is_loopback(name: str) -> bool:
    low = name.lower()
    return low == "lo" or any(tok in low for tok in LOOPBACK_TOKENS)


def format_speed(bytes_per_sec: float, unit: str = "bytes_auto") -> tuple[str, str]:
    """Return (number_text, unit_label) for a speed in bytes/sec."""
    val = max(0.0, bytes_per_sec)

    if unit == "Mbps":
        mbps = (val * 8.0) / 1_000_000.0
        return (f"{mbps:.1f}" if mbps >= 10 else f"{mbps:.2f}", "Mbps")

    if unit == "MBps":
        mbps = val / (1024.0 * 1024.0)
        return (f"{mbps:.1f}" if mbps >= 10 else f"{mbps:.2f}", "MB/s")

    if unit == "bits_auto":
        bits = val * 8.0
        if bits < 1_000:
            return (f"{bits:.0f}", "bps")
        if bits < 1_000_000:
            kb = bits / 1_000.0
            return (f"{kb:.0f}" if kb >= 100 else f"{kb:.1f}", "Kbps")
        if bits < 1_000_000_000:
            mb = bits / 1_000_000.0
            return (f"{mb:.1f}" if mb >= 10 else f"{mb:.2f}", "Mbps")
        gb = bits / 1_000_000_000.0
        return (f"{gb:.2f}", "Gbps")

    # Default: bytes_auto
    if val < 1024:
        return (f"{val:.0f}", "B/s")
    if val < 1024 * 1024:
        kb = val / 1024.0
        return (f"{kb:.0f}" if kb >= 100 else f"{kb:.1f}", "KB/s")
    if val < 1024 * 1024 * 1024:
        mb = val / (1024.0 * 1024.0)
        return (f"{mb:.1f}" if mb >= 10 else f"{mb:.2f}", "MB/s")
    gb = val / (1024.0 * 1024.0 * 1024.0)
    return (f"{gb:.2f}", "GB/s")


def format_bytes(total_bytes: float) -> str:
    """Format cumulative transferred bytes cleanly."""
    val = max(0.0, total_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{val:.0f} {unit}"
            return f"{val:.1f} {unit}" if val >= 10 else f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{val:.1f} TB"


@dataclass
class NetworkSnapshot:
    down_bps: float          # Bytes/sec download
    up_bps: float            # Bytes/sec upload
    peak_down_bps: float     # Session peak download (bytes/sec)
    peak_up_bps: float       # Session peak upload (bytes/sec)
    session_down: int        # Total bytes downloaded this session
    session_up: int          # Total bytes uploaded this session
    history_down: list[float]
    history_up: list[float]
    ping_ms: float | None    # None = offline/unavailable
    interface_label: str
    is_online: bool
    paused: bool


class NetworkMonitor:
    """Tracks live network throughput, totals, history, and latency."""

    PING_TARGETS = (("1.1.1.1", 53), ("8.8.8.8", 53))

    def __init__(self, interface: str = "ALL", history_len: int = 48) -> None:
        self.interface = interface
        self.paused = False
        self.history_len = history_len

        self.down_history: deque[float] = deque([0.0] * history_len, maxlen=history_len)
        self.up_history: deque[float] = deque([0.0] * history_len, maxlen=history_len)

        self._last_time: float | None = None
        self._last_recv: int = 0
        self._last_sent: int = 0
        self.down_bps: float = 0.0
        self.up_bps: float = 0.0
        self.peak_down_bps: float = 0.0
        self.peak_up_bps: float = 0.0
        self.session_down: int = 0
        self.session_up: int = 0

        self._ping_lock = threading.Lock()
        self._ping_ms: float | None = None
        self._ping_online: bool = True
        self._stop_event = threading.Event()
        self._ping_thread = threading.Thread(target=self._ping_loop, daemon=True)

        self._prime_counters()

    def start(self) -> None:
        if not self._ping_thread.is_alive():
            self._ping_thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def list_interfaces(self) -> list[str]:
        """Return active non-loopback network adapter names."""
        try:
            counters = psutil.net_io_counters(pernic=True)
            stats = psutil.net_if_stats()
        except Exception:
            return []
        names = []
        for name in counters:
            if _is_loopback(name):
                continue
            st = stats.get(name)
            if st and st.isup:
                names.append(name)
        if not names:
            names = [n for n in counters if not _is_loopback(n)]
        return sorted(names)

    def _read_totals(self) -> tuple[int, int]:
        try:
            per_nic = psutil.net_io_counters(pernic=True)
        except Exception:
            return 0, 0

        if self.interface != "ALL" and self.interface in per_nic:
            c = per_nic[self.interface]
            return int(c.bytes_recv), int(c.bytes_sent)

        recv = 0
        sent = 0
        for name, c in per_nic.items():
            if _is_loopback(name):
                continue
            recv += int(c.bytes_recv)
            sent += int(c.bytes_sent)
        return recv, sent

    def _prime_counters(self) -> None:
        self._last_recv, self._last_sent = self._read_totals()
        self._last_time = time.monotonic()

    def set_interface(self, interface: str) -> None:
        self.interface = interface
        self.down_history = deque([0.0] * self.history_len, maxlen=self.history_len)
        self.up_history = deque([0.0] * self.history_len, maxlen=self.history_len)
        self.down_bps = 0.0
        self.up_bps = 0.0
        self._prime_counters()

    def reset_session(self) -> None:
        self.session_down = 0
        self.session_up = 0
        self.peak_down_bps = 0.0
        self.peak_up_bps = 0.0
        self.down_history = deque([0.0] * self.history_len, maxlen=self.history_len)
        self.up_history = deque([0.0] * self.history_len, maxlen=self.history_len)
        self._prime_counters()

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        if not paused:
            self._prime_counters()

    def _ping_loop(self) -> None:
        """Periodically measure lightweight TCP handshake latency off the UI thread."""
        while not self._stop_event.is_set():
            measured: float | None = None
            for host, port in self.PING_TARGETS:
                t0 = time.perf_counter()
                try:
                    with socket.create_connection((host, port), timeout=1.5):
                        measured = (time.perf_counter() - t0) * 1000.0
                    break
                except OSError:
                    continue

            with self._ping_lock:
                self._ping_ms = measured
                self._ping_online = measured is not None

            # Wait 3 seconds between checks (interruptible)
            self._stop_event.wait(3.0)

    def _active_label(self) -> str:
        if self.interface != "ALL":
            return self.interface
        try:
            stats = psutil.net_if_stats()
            up_names = [n for n, s in stats.items() if s.isup and not _is_loopback(n)]
            if len(up_names) == 1:
                return up_names[0]
            if len(up_names) > 1:
                # Prefer Wi-Fi / Ethernet naming if present
                for preferred in ("wi-fi", "wifi", "wlan", "ethernet"):
                    for n in up_names:
                        if preferred in n.lower():
                            return f"{n} (+{len(up_names) - 1})"
                return f"All ({len(up_names)} active)"
        except Exception:
            pass
        return "All Adapters"

    def sample(self) -> NetworkSnapshot:
        """Sample current throughput and return a fresh NetworkSnapshot."""
        now = time.monotonic()
        if not self.paused and self._last_time is not None:
            dt = max(0.05, now - self._last_time)
            recv, sent = self._read_totals()
            d_recv = recv - self._last_recv
            d_sent = sent - self._last_sent

            # Guard against counter resets / adapter flaps
            if d_recv < 0:
                d_recv = 0
            if d_sent < 0:
                d_sent = 0

            self._last_recv = recv
            self._last_sent = sent
            self._last_time = now

            raw_down = d_recv / dt
            raw_up = d_sent / dt

            # Light smoothing keeps numbers crisp and responsive without jitter
            self.down_bps = raw_down if self.down_bps == 0 else (0.7 * raw_down + 0.3 * self.down_bps)
            self.up_bps = raw_up if self.up_bps == 0 else (0.7 * raw_up + 0.3 * self.up_bps)

            if raw_down > self.peak_down_bps:
                self.peak_down_bps = raw_down
            if raw_up > self.peak_up_bps:
                self.peak_up_bps = raw_up

            self.session_down += d_recv
            self.session_up += d_sent

            self.down_history.append(raw_down)
            self.up_history.append(raw_up)

        with self._ping_lock:
            ping_ms = self._ping_ms
            online = self._ping_online

        return NetworkSnapshot(
            down_bps=self.down_bps,
            up_bps=self.up_bps,
            peak_down_bps=self.peak_down_bps,
            peak_up_bps=self.peak_up_bps,
            session_down=self.session_down,
            session_up=self.session_up,
            history_down=list(self.down_history),
            history_up=list(self.up_history),
            ping_ms=ping_ms,
            interface_label=self._active_label(),
            is_online=online,
            paused=self.paused,
        )
