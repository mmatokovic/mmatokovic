"""Serve the built site locally with its Netlify response headers."""
from fnmatch import fnmatch
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


def load_headers(path):
    rules = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            rules.append((line, {}))
        else:
            name, value = line.strip().split(":", 1)
            rules[-1][1][name] = value.strip()
    return rules


RULES = load_headers(Path("public/_headers"))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="public", **kwargs)

    def end_headers(self):
        path = urlsplit(self.path).path
        headers = {}
        for pattern, values in RULES:
            if fnmatch(path, pattern):
                headers.update(values)
        for name, value in headers.items():
            self.send_header(name, value)
        super().end_headers()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8080), Handler) as server:
        print("Serving HTTP on 127.0.0.1:8080", flush=True)
        server.serve_forever()
