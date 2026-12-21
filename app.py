"""Entry point for the NetPulse desktop internet speed monitor widget."""

from netpulse.ui import NetPulseApp


def main() -> None:
    app = NetPulseApp()
    app.run()


if __name__ == "__main__":
    main()
