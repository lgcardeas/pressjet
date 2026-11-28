"""Isolated HTML translation over a private Unix socket. Each connection gets a fresh process."""

import base64
import fcntl
import io
import json
import os
from pathlib import Path
import re
import resource
import signal
import socketserver
import stat
import struct
import subprocess
from urllib.parse import urljoin

from accessible import finish_tables
from fontTools.ttLib import TTFont
from print_html import css_diagnostics, document_tree, layout_html
from print_input import BASE, ProfileError
from native_rows import parse_print_html, render_rows

MIB = 1024 * 1024
MAX_FRAME = 4 * MIB
FIELDS = {
    "version",
    "html",
    "stylesheets",
    "images",
    "profile",
    "fontFamily",
    "omitImages",
    "engine",
}
PROFILES = {"standard": None, "pdf-ua-1": "pdf/ua-1", "pdf-a-2b": "pdf/a-2b"}


class BadRequest(ValueError):
    pass


class Limit(ValueError):
    pass


def catalog():
    """Only deployment-installed, approved static TrueType families can be selected."""
    families = set(filter(None, os.environ.get("PRESSJET_HTML_FONTS", "").split(",")))
    if not families:
        return families
    if len(families) > 32:
        raise ValueError("at most 32 catalog families are supported")
    faces = subprocess.check_output(
        ["fc-list", "--format=%{family}\t%{file}\n"], text=True, timeout=5
    )
    for name in families:
        if not re.fullmatch(r"[\w -]{1,64}", name, flags=re.ASCII):
            raise ValueError("invalid catalog family")
        files = [
            line.split("\t")[1]
            for line in faces.splitlines()
            if name in line.split("\t")[0].split(",")
        ]
        if not 1 <= len(files) <= 32:
            raise ValueError("expected 1 to 32 installed faces per catalog family")
        for filename in files:
            if Path(filename).stat().st_size > 16 * MIB:
                raise ValueError("catalog font exceeds size limit")
            with TTFont(filename, lazy=True) as face:
                if "glyf" not in face or "fvar" in face or face["OS/2"].fsType & 0x0302:
                    raise ValueError("font cannot be subset and embedded")
    return families


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise BadRequest()
        result[k] = v
    return result


def render(data, limits, families, html_limit, *, use_native_rows=True):
    pages, pixels, nodes, maximum = limits
    try:
        req = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise BadRequest() from exc
    if (
        not isinstance(req, dict)
        or req.keys() - FIELDS
        or type(req.get("version")) is not int
        or req["version"] != 1
    ):
        raise BadRequest()
    html = req.get("html")
    css = req.get("stylesheets", [])
    raw = req.get("images", {})
    omit = req.get("omitImages", [])
    profile = req.get("profile", "standard")
    font = req.get("fontFamily")
    if (
        not isinstance(html, str)
        or not isinstance(css, list)
        or not all(isinstance(x, str) for x in css)
        or not isinstance(raw, dict)
        or not all(isinstance(v, str) for v in raw.values())
        or not isinstance(omit, list)
        or not all(isinstance(url, str) for url in omit)
        or profile not in PROFILES
        or req.get("engine", "reference") != "reference"
        or ("fontFamily" in req and not isinstance(font, str))
    ):
        raise BadRequest()
    if len(raw) + len(omit) > 16 or len(css) > 8:
        raise Limit()
    if font is not None and font not in families:
        raise ProfileError("unknown font")
    try:
        images = {}
        for url, encoded in raw.items():
            for prefix in ("data:image/png;base64,", "data:image/jpeg;base64,"):
                if encoded.startswith(prefix):
                    encoded = encoded[len(prefix) :]
                    break
            images[url] = base64.b64decode(encoded, validate=True)
        source = html.encode("utf-8")
    except (ValueError, UnicodeError) as exc:
        raise BadRequest() from exc
    kwargs = dict(
        page_limit=min(pages, 2000),
        pixel_limit=pixels,
        node_limit=nodes,
        byte_limit=html_limit,
        opener_limit=min(nodes * 2, max(256, html_limit // 64)),
        cell_limit=min(nodes, max(1024, html_limit // 32)),
    )
    native = use_native_rows and profile == "standard" and font is None and not (css or raw or omit)
    doc, layout, assets, warnings = layout_html(
        source, css, images, omit, font=font,
        row_renderer=render_rows if native else None,
        print_parser=parse_print_html if native else None,
        **kwargs
    )
    if (
        profile == "standard"
        and font is None
        and "Decorative box shadows are omitted." not in warnings
    ):
        tree = document_tree(doc, layout, assets)
        result = json.dumps({"version": 1, "layout": tree}, ensure_ascii=False).encode()
        if len(result) > 8 * MIB:
            raise Limit()
        return 0, result
    # The semantic PDF writer retains the structure before the positioned-tree stage.
    if sum(1 for p in layout.pages for _ in p._page_box.descendants()) > nodes:
        raise Limit()
    if profile == "pdf-ua-1":
        root = doc.etree_element
        if (
            not (root.findtext("head/title") or "").strip()
            or not (root.get("lang") or "").strip()
            or any(
                "alt" not in e.attrib
                or (
                    e.get("alt") and urljoin(BASE, e.get("src", "")) in assets.omissions
                )
                for e in root.iter("img")
            )
        ):
            raise ProfileError("missing accessibility metadata")

    class BoundedOutput(io.BytesIO):
        def write(self, chunk):
            if self.tell() + len(chunk) > maximum:
                raise Limit()
            return super().write(chunk)

    output = BoundedOutput()
    decorative = {
        e.get("src") for e in doc.etree_element.iter("img") if e.get("alt") == ""
    }
    with css_diagnostics(assets.omissions, decorative):
        layout.write_pdf(
            output,
            pdf_variant=PROFILES[profile],
            finisher=finish_tables if profile == "pdf-ua-1" else None,
        )
    return 4, output.getvalue()


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        # Third-party diagnostics can include document text or resource names.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), 2)
        resource.setrlimit(resource.RLIMIT_AS, (512 * MIB, 512 * MIB))
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(5)
        self.wfile.write(b"\x02")
        header = self.rfile.read(28)
        if len(header) != 28:
            return
        ms, pages, pixels, nodes, maximum, heap_mb, size = struct.unpack("!7I", header)
        if size > MAX_FRAME or not min(ms, pages, pixels, nodes, maximum, heap_mb):
            self.wfile.write(b"\x03")
            return
        signal.setitimer(signal.ITIMER_REAL, min(ms, 300000) / 1000)
        cap = min(heap_mb, 512) * MIB
        resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        try:
            body = self.rfile.read(size)
            if len(body) != size:
                return
            code, result = render(
                body,
                (pages, pixels, nodes, maximum),
                self.server.families,
                self.server.html_limit,
                use_native_rows=self.server.use_native_rows,
            )
        except BadRequest:
            self.wfile.write(b"\x01")
        except (Limit, MemoryError):
            self.refuse(3, "a budget of the HTML service was exceeded")
        except ProfileError as error:
            limit = "budget" in str(error) or "too large" in str(error)
            self.refuse(3 if limit else 2, str(error))
        except (ValueError, OSError, RecursionError):
            self.refuse(2, "the print layout could not read the document")
        else:
            self.wfile.write(struct.pack("!BI", code, len(result)))
            self.wfile.write(result)


    def refuse(self, status, reason):
        """A refusal and why, so the caller can fix everything at once. Reasons name CSS
        places, elements, properties and fonts, never document text."""
        message = reason.encode("utf-8", errors="replace")[:4000]
        self.wfile.write(struct.pack("!BI", status, len(message)))
        self.wfile.write(message)


class Server(socketserver.ForkingMixIn, socketserver.UnixStreamServer):
    max_children = 2
    request_queue_size = 8

    def handle_error(self, request, client_address):
        # Tracebacks and input bytes must never reach container logs.
        pass


def stop(signum, frame):
    raise SystemExit(0)


def main():
    signal.signal(signal.SIGTERM, stop)
    path = Path("/run/pressjet-html/layout.sock")
    os.umask(0o077)
    # Hold the lock until exit so a second instance cannot unlink a live socket.
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        serve(path)


def serve(path):
    if path.exists():
        if not stat.S_ISSOCK(path.lstat().st_mode):
            raise RuntimeError("expected a socket")
        path.unlink()
    with Server(str(path), Handler) as server:
        native_rows = os.getenv("PRESSJET_HTML_NATIVE_ROWS", "1")
        if native_rows not in {"0", "1"}:
            raise ValueError("invalid PRESSJET_HTML_NATIVE_ROWS")
        server.use_native_rows = native_rows == "1"
        server.families = catalog()
        server.html_limit = int(os.getenv("PRESSJET_HTML_MAX_BYTES", "16384"))
        if not 16384 <= server.html_limit <= 4 * MIB:
            raise ValueError("invalid PRESSJET_HTML_MAX_BYTES")
        concurrency = int(os.getenv("PRESSJET_HTML_CONCURRENCY", "2"))
        if not 1 <= concurrency <= 64:
            raise ValueError("invalid PRESSJET_HTML_CONCURRENCY")
        server.max_children = concurrency
        server.serve_forever()


if __name__ == "__main__":
    main()
