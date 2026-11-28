"""Single-worker HTTP adapter for the local synthetic invoice benchmark."""

from http.server import BaseHTTPRequestHandler, HTTPServer

from weasyprint import HTML


def deny_fetch(url, *args, **kwargs):
    raise ValueError("Benchmark invoices use embedded text only")


class Render(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if self.path != "/render" or not 0 < size <= 8 * 1024 * 1024:
            self.send_error(400)
            return
        html = self.rfile.read(size).decode("utf-8")
        pdf = HTML(string=html, url_fetcher=deny_fetch).write_pdf()
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(pdf)))
        self.end_headers()
        self.wfile.write(pdf)


HTTPServer(("", 8080), Render).serve_forever()
