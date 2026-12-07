"""Escaping and the few element builders the report needs (PRD 10.1). No template library, no script.

``num`` is the one way a value from a run reaches a page: it wraps it in an element that names its source.
``table`` reads those names back out of its own cells, so the visible Source cell cannot drift from them.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Sequence
from html import escape, unescape

# Colours as (name, value). A test computes each text colour's contrast against the background.
# ``line`` only draws table rules, never text.
PALETTE = {"background": "#ffffff", "text": "#1a1a1a", "muted": "#505050", "link": "#0b4f9c",
           "line": "#c8c8c8"}  # fmt: skip
STYLE = (
    ":root{" + "".join(f"--{name}:{value};" for name, value in PALETTE.items()) + "}"
    "body{background:var(--background);color:var(--text);font-family:system-ui,sans-serif;margin:0;"
    "padding:1em;line-height:1.5;font-variant-numeric:tabular-nums;overflow-wrap:break-word}"
    "a{color:var(--link)}"
    ":focus-visible{outline:3px solid var(--link);outline-offset:2px}"
    ".skip{position:absolute;left:-999em}.skip:focus{position:static}"
    "p,li{max-width:70ch}"
    "header{color:var(--muted);font-size:.85em}header p{margin:.25em 0}"
    "nav{border-bottom:1px solid var(--line);padding:.5em 0}nav a{margin-right:1em;display:inline-block}"
    ".score{font-size:1.5em;font-weight:600}"
    ".scroll{overflow-x:auto;margin:1em 0}"
    "table{border-collapse:collapse}"
    "caption{color:var(--muted);font-size:.9em;text-align:left}"
    "th,td{border-bottom:1px solid var(--line);padding:.25em .5em;text-align:left;vertical-align:top}"
    ".n{text-align:right}"
    "td:last-child{min-width:34ch}"
    'span[data-source^="run#sha256"]{overflow-wrap:anywhere}'
    ".ref{color:var(--muted);font-family:ui-monospace,monospace;font-size:.85em;margin-right:.5em;"
    "overflow-wrap:anywhere}"
)
_SOURCE = re.compile(r'data-source="([^"]*)"')
_TAG = re.compile(r"<[^>]+>")
_NUMBER = re.compile(r"[+-]?\d+(\.\d+)?%?")


def text(value: object) -> str:
    return escape(str(value), quote=True)


def num(value: object, source: str) -> str:
    return f'<span data-source="{text(source)}">{text(value)}</span>'


def link(href: str, inner: str) -> str:
    """``inner`` is already HTML."""
    return f'<a href="{text(href)}">{inner}</a>'


def tag(name: str, inner: str) -> str:
    return f"<{name}>{inner}</{name}>"


def table(
    caption: str,
    head: Sequence[str],
    rows: Iterable[Sequence[str]],
    extra: Iterable[Sequence[str]] | None = None,
) -> str:
    """Cells are HTML; the first cell of a row is its header. ``extra`` adds per-row references."""
    rows = list(rows)
    more = list(extra) if extra is not None else [()] * len(rows)
    numeric = [
        ' class="n"' if column and all(_NUMBER.fullmatch(_TAG.sub("", c)) for c in column) else ""
        for column in ([row[i] for row in rows] for i in range(len(head)))
    ]
    # The scroll box takes its name from the caption, so no number is repeated outside its sourced element.
    name = "t-" + hashlib.sha256(caption.encode("utf-8")).hexdigest()[:8]
    out = [f'<div class="scroll" role="group" tabindex="0" aria-labelledby="{name}">', "<table>"]
    out += [f'<caption id="{name}">{caption}</caption>', "<thead><tr>"]
    out += [
        f'<th scope="col"{n}>{text(h)}</th>' for h, n in zip((*head, "Source"), (*numeric, ""), strict=True)
    ]
    out.append("</tr></thead>\n<tbody>")
    for cells, added in zip(rows, more, strict=True):
        refs = dict.fromkeys([*(unescape(r) for c in cells for r in _SOURCE.findall(c)), *added])
        shown = " ".join(f'<span class="ref" data-source="{text(r)}">{text(r)}</span>' for r in refs)
        first, *rest = cells
        out.append(
            f'<tr><th scope="row"{numeric[0]}>{first}</th>'
            + "".join(f"<td{n}>{c}</td>" for c, n in zip(rest, numeric[1:], strict=True))
            + tag("td", shown or "none")
            + "</tr>"
        )
    out.append("</tbody></table></div>")
    return "\n".join(out)


def page(title: str, header: Sequence[str], nav: Sequence[str], main: Sequence[str]) -> str:
    """``title`` is HTML-safe text, already wrapped by the caller when it holds digits."""
    return "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            title,
            f"<style>{STYLE}</style>",
            "</head>",
            "<body>",
            '<a class="skip" href="#main">Skip to content</a>',
            "<header>",
            *header,
            "</header>",
            f'<nav aria-label="Report pages">{" ".join(nav)}</nav>',
            '<main id="main">',
            *main,
            "</main>",
            "</body>",
            "</html>",
            "",
        ]
    )
