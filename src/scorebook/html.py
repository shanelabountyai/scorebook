"""Escaping and the few element builders the report needs (PRD 10.1). No template library, no script.

``num`` is the one way a value from a run reaches a page: it wraps it in an element that names its source.
``table`` reads those names back out of its own cells, so the visible Source cell cannot drift from them.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from html import escape, unescape

# Colours as (name, value). A test computes each text colour's contrast against the background.
PALETTE = {"background": "#ffffff", "text": "#1a1a1a", "muted": "#505050", "link": "#0b4f9c",
           "line": "#767676"}  # fmt: skip
STYLE = (
    f"body{{background:{PALETTE['background']};color:{PALETTE['text']};font-family:system-ui,sans-serif;"
    "margin:2em;line-height:1.5}"
    f"a{{color:{PALETTE['link']}}}"
    "table{border-collapse:collapse;margin:1em 0}"
    f"th,td{{border:1px solid {PALETTE['line']};padding:.25em .5em;text-align:left;vertical-align:top}}"
    f".ref{{color:{PALETTE['muted']};font-family:ui-monospace,monospace;font-size:.85em;margin-right:.5em;"
    "overflow-wrap:anywhere}"
)
_SOURCE = re.compile(r'data-source="([^"]*)"')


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
    out = ["<table>", f"<caption>{caption}</caption>", "<thead><tr>"]
    out += [f'<th scope="col">{text(h)}</th>' for h in (*head, "Source")]
    out.append("</tr></thead>\n<tbody>")
    for cells, added in zip(rows, more, strict=True):
        refs = dict.fromkeys([*(unescape(r) for c in cells for r in _SOURCE.findall(c)), *added])
        shown = " ".join(f'<span class="ref" data-source="{text(r)}">{text(r)}</span>' for r in refs)
        first, *rest = cells
        out.append(
            f'<tr><th scope="row">{first}</th>'
            + "".join(tag("td", c) for c in rest)
            + tag("td", shown or "none")
            + "</tr>"
        )
    out.append("</tbody></table>")
    return "\n".join(out)


def page(title: str, body: Sequence[str]) -> str:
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
            *body,
            "</body>",
            "</html>",
            "",
        ]
    )
