import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

# Browsers cache model files per address, port included. A fixed port lets the next launch reuse them;
# a random one downloaded the model again every time and left the previous copy behind.
DEFAULT_PORT = 28765


class PlaygroundHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # The address is the same after an upgrade, so make the browser check for newer page files.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


class PlaygroundServer(ThreadingHTTPServer):
    # On Windows, address reuse would let a second launcher share a port that is already in use.
    allow_reuse_address = os.name != "nt"


def port_number(value):
    port = int(value)
    if not 1024 <= port <= 65535:
        raise argparse.ArgumentTypeError("choose a port from 1024 to 65535")
    return port


def open_server(handler, port):
    """Serve on the given port, or on any free port if it is taken."""
    try:
        return PlaygroundServer(("127.0.0.1", port), handler)
    except OSError:
        print(f"Port {port} is in use, so this session uses another one and downloads models again.", flush=True)
        return PlaygroundServer(("127.0.0.1", 0), handler)


def main():
    parser = argparse.ArgumentParser(description="Serve the MedSparse playground on localhost.")
    parser.add_argument("--no-browser", action="store_true", help="Print the URL without opening a browser.")
    parser.add_argument("--port", type=port_number, default=DEFAULT_PORT, metavar="PORT",
                        help="Port to serve on (default: %(default)s). Keep it the same to reuse downloaded models.")
    args = parser.parse_args()
    web_root = Path(__file__).resolve().parent / "web"
    handler = partial(PlaygroundHandler, directory=str(web_root))
    with open_server(handler, args.port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
