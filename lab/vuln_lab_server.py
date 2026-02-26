from __future__ import annotations

import html
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

DB_PATH = os.path.join(os.path.dirname(__file__), "lab.db")
HOST = "127.0.0.1"
PORT = 8080


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, password TEXT)"
    )
    cur.execute("DELETE FROM users")
    cur.executemany(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        [("admin", "admin123"), ("guest", "guest123")],
    )
    conn.commit()
    conn.close()


def page(title: str, body: str) -> bytes:
    content = f"""<!doctype html>
<html>
  <head><meta charset='utf-8'><title>{html.escape(title)}</title></head>
  <body>
    <h1>{html.escape(title)}</h1>
    <p><strong>Local training target only.</strong></p>
    <ul>
      <li><a href='/'>Home</a></li>
      <li><a href='/search?q=admin'>Vuln SQL search</a></li>
      <li><a href='/echo?msg=hello'>Vuln reflected echo</a></li>
      <li><a href='/health'>Health</a></li>
    </ul>
    <hr />
    {body}
  </body>
</html>
"""
    return content.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Server", "VulnLab/0.1")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            self._send(200, page("VulnLab", "<p>Use this app only for authorized local training.</p>"))
            return

        if path == "/health":
            self._send(200, page("Health", "<pre>ok</pre>"))
            return

        if path == "/echo":
            # Intentionally vulnerable reflected output for local XSS training.
            raw_msg = qs.get("msg", [""])[0]
            body = f"<p>Echo:</p><div>{raw_msg}</div>"
            self._send(200, page("Echo", body))
            return

        if path == "/search":
            term = qs.get("q", [""])[0]
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            # Intentionally vulnerable query for SQLi training in local lab.
            query = f"SELECT id, username FROM users WHERE username = '{term}'"
            try:
                rows = list(cur.execute(query))
                details = "<br/>".join([f"id={r[0]} username={html.escape(r[1])}" for r in rows])
                body = (
                    f"<p>Query:</p><pre>{html.escape(query)}</pre>"
                    f"<p>Results:</p><div>{details or 'No rows'}</div>"
                )
                self._send(200, page("Search", body))
            except sqlite3.Error as exc:
                self._send(500, page("Search Error", f"<pre>{html.escape(str(exc))}</pre>"))
            finally:
                conn.close()
            return

        self._send(404, page("Not Found", "<p>Unknown route</p>"))


if __name__ == "__main__":
    init_db()
    server = HTTPServer((HOST, PORT), Handler)
    print(f"VulnLab listening at http://{HOST}:{PORT}")
    server.serve_forever()
