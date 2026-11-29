"""Writes the lease set in every form a renderer receives.

    python3 bench/leases/build.py <out folder>

For each document (notice, addendum, lease10, lease20, lease50) it writes:

- `<name>.html`: the lease as ordinary print HTML and CSS, written for a browser. Gotenberg renders
  it for the reference, and the HTML route of Pressjet must accept it as it is.
- `<name>.port.json`: a node-for-node port of that HTML to the native format as it had to be
  written for Pressjet 0.1.0-beta.1. It ties every heading to its whole first paragraph with `wrap: false`, the only tool that
  version had, and is kept to show what that costs.
- `<name>.json`: the same lease written with the native format's own rules: block flow with
  collapsing margins, headings kept with the next lines, three-line orphans and widows, and the
  logical structure (headings, lists, a table with header cells) as roles.
- `<name>.standards.json`: the same, asking for PDF/A-2b and PDF/UA-1.
"""

import html as markup
import json
import pathlib
import sys

from content import DOCS


def esc(value):
    return markup.escape(str(value), quote=False)


CSS = """
@page{size:Letter;margin:0.8in 0.9in 0.9in;
  @bottom-left{content:"OH-2026-0417 \\00B7  Initials ______";font-family:Archivo,sans-serif;font-size:8pt;color:#444}
  @bottom-right{content:"Page " counter(page) " of " counter(pages);font-family:Archivo,sans-serif;font-size:8pt;color:#444}}
body{font-family:Archivo,sans-serif;font-size:10.5pt;line-height:1.45;color:#111;margin:0}
h1{font-size:18pt;text-align:center;margin:0 0 4pt}
.sub{text-align:center;color:#444;margin:0 0 14pt}
h2{font-size:11.5pt;margin:12pt 0 3pt;break-after:avoid}
p{margin:0 0 6pt;text-align:justify;orphans:3;widows:3}
ul{margin:0 0 6pt}
table{width:100%;border-collapse:collapse;margin:6pt 0}
thead{display:table-header-group}
td,th{border:0.5pt solid #999;padding:3pt 5pt;font-size:9.5pt;text-align:left}
tr{break-inside:avoid}
.kt{display:grid;grid-template-columns:1fr 1fr;gap:2pt 14pt;border:0.5pt solid #999;padding:6pt 8pt;margin-bottom:8pt;break-inside:avoid}
.sig{break-inside:avoid;border-top:0.5pt solid #999;padding-top:6pt;margin-top:14pt;display:grid;grid-template-columns:1fr 1fr;gap:4pt 16pt}
.line{height:34pt;border-bottom:0.75pt solid #333;position:relative}
.mk{position:absolute;left:0;bottom:2pt;font-size:1pt;color:#fff}
.att{break-before:page}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8pt;break-inside:avoid}
figure{margin:0;break-inside:avoid}
figure img{display:block;width:100%;height:auto}
figcaption{font-size:9pt;color:#444;margin-top:2pt}"""


def html(d):
    def table(head, rows):
        heads = "".join(f"<th>{h}</th>" for h in head)
        body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)

        return f"<table><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table>"

    def sig(s, kind):
        role = f"<br>{esc(s['role'])}" if kind == "sig" else ""
        label = "Signature and date" if kind == "sig" else "Signature"

        return (f'<div class="sig"><div><b>{esc(s["name"])}</b>{role}</div><div><div class="line">'
                f'<span class="mk">[[{kind}:{s["key"]}]]</span></div>{label}</div></div>')

    kt = "".join(f"<div><b>{a}:</b> {esc(b)}</div>" for a, b in d["keyTerms"])
    parts = []

    for c in d["clauses"]:
        parts.append(f"<h2>{c['n']}. {esc(c['title'])}</h2>" + "".join(f"<p>{esc(p)}</p>" for p in c["paras"]))

        if c["list"]:
            parts.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in c["list"]) + "</ul>")

    if d.get("schedule"):
        parts.append("<h2>Rent schedule</h2>" + table(["Month", "Due", "Amount"], d["schedule"]))

    parts.append("<h2>Signatures</h2>" + "".join(sig(s, "sig") for s in d["signers"]))

    if d.get("damage"):
        parts.append(f'<div class="att"><h1>Attachment B · Move-in damage list</h1><p class="sub">Condition report · '
                     f'{esc(d["property"])}</p>{table(["Item", "Estimated repair cost"], d["damage"])}'
                     + "".join(sig(s, "dmg") for s in d["signers"][:3]) + "</div>")

    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(d["title"])}</title>'
            f'<style>{CSS}</style></head><body><h1>{esc(d["title"])}</h1><p class="sub">{d["id"]} · version '
            f'{d["version"]}</p><div class="kt">{kt}</div>{"".join(parts)}</body></html>')


def n(type, properties, *children):
    flat = []

    for child in children:
        flat.extend(child if isinstance(child, list) else [child])

    return {"type": type, "properties": properties, "children": flat}


def T(style, *kids):
    return n("text", {"style": style}, *kids)


def V(style, extra, *kids):
    return n("view", {"style": style, **extra}, *kids)


PORT = {
    "page": {"fontFamily": "Archivo", "fontSize": 10.5, "lineHeight": 1.45, "paddingTop": 58, "paddingBottom": 65,
             "paddingHorizontal": 65, "color": "#111"},
    "h1": {"fontSize": 18, "fontWeight": 700, "textAlign": "center", "marginBottom": 4},
    "sub": {"textAlign": "center", "color": "#444", "marginBottom": 14},
    "h2": {"fontSize": 11.5, "fontWeight": 700, "marginTop": 12, "marginBottom": 3},
    "p": {"marginBottom": 6, "textAlign": "justify"},
    "li": {"marginLeft": 18},
    "kt": {"flexDirection": "row", "flexWrap": "wrap", "borderWidth": 0.5, "borderColor": "#999", "padding": 6,
           "marginBottom": 8},
    "ktc": {"width": "50%"},
    "table": {"marginTop": 6, "marginBottom": 6},
    "tr": {"flexDirection": "row"},
    "td": {"flex": 1, "borderWidth": 0.5, "borderColor": "#999", "padding": 3, "fontSize": 9.5},
    "sig": {"flexDirection": "row", "borderTopWidth": 0.5, "borderTopColor": "#999", "paddingTop": 6, "marginTop": 14},
    "half": {"width": "50%"},
    "line": {"height": 34, "borderBottomWidth": 0.75, "borderBottomColor": "#333", "justifyContent": "flex-end"},
    "mk": {"fontSize": 1, "color": "#fff"},
}


def port(d):
    """The 0.1 port: every heading tied to its whole first paragraph with `wrap: false`."""
    s = PORT

    def cell(c, bold):
        return T({**s["td"], "fontWeight": 700} if bold else s["td"], c)

    def table(head, rows):
        return V(s["table"], {}, V(s["tr"], {"fixed": True, "wrap": False}, [cell(c, True) for c in head]),
                 [V(s["tr"], {"wrap": False}, [cell(c, False) for c in r]) for r in rows])

    def sig(g, kind):
        role = [T({}, g["role"])] if kind == "sig" else []
        label = "Signature and date" if kind == "sig" else "Signature"

        return V(s["sig"], {"wrap": False}, V(s["half"], {}, T({"fontWeight": 700}, g["name"]), role),
                 V(s["half"], {}, V(s["line"], {}, T(s["mk"], f"[[{kind}:{g['key']}]]")), T({}, label)))

    def keep(heading, first, rest):
        return V({}, {}, V({}, {"wrap": False}, heading, first), rest)

    foot = [
        n("text", {"fixed": True, "style": {"position": "absolute", "bottom": 30, "left": 65, "fontSize": 8,
                                            "color": "#444"}}, f"{d['id']} · Initials ______"),
        n("text", {"fixed": True, "pageNumberText": "Page {pageNumber} of {totalPages}",
                   "style": {"position": "absolute", "bottom": 30, "left": 65, "right": 65, "textAlign": "right",
                             "fontSize": 8, "color": "#444"}}),
    ]
    kt = V(s["kt"], {"wrap": False}, [T(s["ktc"], T({"fontWeight": 700}, a + ": "), b) for a, b in d["keyTerms"]])
    clauses = []

    for c in d["clauses"]:
        paras = [T(s["p"], p) for p in c["paras"]]
        items = [T(s["li"], f"• {x}") for x in c["list"] or []]
        clauses.append(keep(T(s["h2"], f"{c['n']}. {c['title']}"), paras[0], paras[1:] + items))

    sched = [keep(T(s["h2"], "Rent schedule"), table(["Month", "Due", "Amount"], d["schedule"]), [])] \
        if d.get("schedule") else []
    sigs = [sig(g, "sig") for g in d["signers"]]
    dmg = [V({}, {"break": True}, T(s["h1"], "Attachment B · Move-in damage list"),
             T(s["sub"], f"Condition report · {d['property']}"), table(["Item", "Estimated repair cost"], d["damage"]),
             [sig(g, "dmg") for g in d["signers"][:3]])] if d.get("damage") else []

    return n("document", {"title": d["title"]},
             n("page", {"size": "LETTER", "style": s["page"]}, foot, T(s["h1"], d["title"]),
               T(s["sub"], f"{d['id']} · version {d['version']}"), kt, clauses, sched,
               keep(T(s["h2"], "Signatures"), sigs[0], sigs[1:]), dmg))


def native(d, standards=False):
    """The lease with the format's own pagination rules and structure, styled as the print CSS.
    With `standards`, the document also asks for PDF/A-2b and PDF/UA-1."""
    s = {**PORT, "page": {**PORT["page"], "display": "block", "orphans": 3, "widows": 3},
         "table": {"marginVertical": 6}, "ul": {"marginBottom": 6}}

    def cell(c, bold):
        style = {**s["td"], "fontWeight": 700} if bold else s["td"]

        return n("text", {"style": style, "role": "headerCell" if bold else "cell"}, c)

    def table(head, rows):
        return V(s["table"], {"role": "table"},
                 V(s["tr"], {"fixed": True, "wrap": False, "role": "row"}, [cell(c, True) for c in head]),
                 [V(s["tr"], {"wrap": False, "role": "row"}, [cell(c, False) for c in r]) for r in rows])

    def sig(g, kind):
        role = [T({}, g["role"])] if kind == "sig" else []
        label = "Signature and date" if kind == "sig" else "Signature"
        # The line is named, so the report and the PDF say where to place the signature box.
        line = V(s["line"], {"id": f"{kind}:{g['key']}"})

        return V(s["sig"], {"wrap": False, "role": "section"},
                 V(s["half"], {}, T({"fontWeight": 700}, g["name"]), role),
                 V(s["half"], {}, line, T({}, label)))

    def heading(title, level=2, style=None):
        return n("text", {"style": style or s["h2"], "keepWithNext": True, "role": "heading", "level": level}, title)

    def bullets(items):
        # CSS puts a list's marker outside a 40px (30 pt) indent.
        item = lambda text: V({"flexDirection": "row"}, {"role": "listItem"},
                              n("text", {"style": {"width": 30, "paddingRight": 8, "textAlign": "right"},
                                         "role": "label"}, "•"),
                              n("text", {"style": {"flex": 1}, "role": "listBody"}, text))
        return V(s["ul"], {"role": "list"}, [item(x) for x in items])

    foot = port(d)["children"][0]["children"][:2]
    kt = V(s["kt"], {"wrap": False}, [T(s["ktc"], T({"fontWeight": 700}, a + ": "), b) for a, b in d["keyTerms"]])
    body = []

    for c in d["clauses"]:
        body.append(heading(f"{c['n']}. {c['title']}"))
        body.extend(T(s["p"], p) for p in c["paras"])
        if c["list"]:
            body.append(bullets(c["list"]))

    if d.get("schedule"):
        body += [heading("Rent schedule"), table(["Month", "Due", "Amount"], d["schedule"])]

    body += [heading("Signatures"), *[sig(g, "sig") for g in d["signers"]]]

    if d.get("damage"):
        body.append(V({}, {"break": True}, heading("Attachment B · Move-in damage list", 1, s["h1"]),
                      T(s["sub"], f"Condition report · {d['property']}"),
                      table(["Item", "Estimated repair cost"], d["damage"]),
                      [sig(g, "dmg") for g in d["signers"][:3]]))

    properties = {"title": d["title"], "lang": "en"}

    if standards:
        properties.update(conformance=["pdf-a-2b", "pdf-ua-1"], created="2026-11-01T09:00:00Z")

    return n("document", properties,
             n("page", {"size": "LETTER", "style": s["page"]}, foot, heading(d["title"], 1, s["h1"]),
               T(s["sub"], f"{d['id']} · version {d['version']}"), kt, body))


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)

    for name, d in DOCS.items():
        (out / f"{name}.html").write_text(html(d), encoding="utf-8")
        (out / f"{name}.json").write_text(json.dumps({"version": 1, "layout": native(d)}, ensure_ascii=False),
                                          encoding="utf-8")
        (out / f"{name}.standards.json").write_text(
            json.dumps({"version": 1, "layout": native(d, True)}, ensure_ascii=False), encoding="utf-8")
        (out / f"{name}.port.json").write_text(json.dumps({"version": 1, "layout": port(d)}, ensure_ascii=False),
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
