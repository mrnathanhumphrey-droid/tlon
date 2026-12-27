#!/usr/bin/env python3
"""The family menu: one list, baked into every page of every Resolve property.

The list lives in family-menu.json (on this site: assets/family-menu.json). Each
property carries a byte-identical copy of that file and of this one, and bakes
the menu into its pages between two markers:

    <!-- AUTO:family-menu:start here=nba -->
    ...generated, never edited by hand...
    <!-- AUTO:family-menu:end -->

`here` is the key of the item for the property the page belongs to (nba, oracle,
deepdive, home ...). That item is lit in place, so nothing shifts from site to
site. Hrefs on the page's own host are written relative.

Usage, from a property's repo root:

    python3 tools/family_menu.py write --menu assets/family-menu.json --host resolveresearcher.com 'index.html' '*/index.html'
    python3 tools/family_menu.py check --menu assets/family-menu.json --host resolveresearcher.com 'index.html' '*/index.html'

`check` exits 1 and names every page whose menu differs from the list. Use it in
tests. Pure standard library on purpose: it is vendored into Python and
non-Python repos alike.

The other helpers (here_html, nav_html, tools_html, MENU_BTN) render the parts
of the bar that are the page's own, in the one shape bar3.css expects. A
property with its own page renderer (FastAPI, React) can follow the same markup
instead of calling them.
"""
from __future__ import annotations

import glob
import html
import json
import re
import sys
from pathlib import Path

START = re.compile(r'<!-- AUTO:family-menu:start(?: here=([\w-]*))? -->')
END = '<!-- AUTO:family-menu:end -->'
REGION = re.compile(r'([ \t]*)<!-- AUTO:family-menu:start(?: here=([\w-]*))? -->.*?<!-- AUTO:family-menu:end -->', re.S)

MENU_BTN = ('<button class="menu-btn" type="button" aria-haspopup="true" '
            'aria-expanded="false" aria-label="open the menu">&#9776;</button>')


def load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def local(href: str, host: str | None) -> str:
    """Write an href on the page's own host as a path."""
    if not host:
        return href
    for scheme in ("https://", "http://"):
        base = scheme + host
        if href == base or href == base + "/":
            return "/"
        if href.startswith(base + "/"):
            return href[len(base):]
    return href


def family_html(menu: dict, here: str | None = None, host: str | None = None,
                indent: str = "      ") -> str:
    """The marked region: the featured rows and every group, in list order."""
    i = indent
    out = [f"{i}<!-- AUTO:family-menu:start here={here or ''} -->"]
    for f in menu["featured"]:
        on = f["key"] == here
        cls = f'dp-feature dp-{f["key"]}' + (" on" if on else "")
        cur = ' aria-current="true"' if on else ""
        out.append(f'{i}<a class="{cls}" href="{_e(local(f["href"], host))}"{cur}>'
                   f'<span class="dot" aria-hidden="true">&#9679;</span>'
                   f'<span><b>{_e(f["label"])}</b><span>{_e(f["sub"])}</span></span></a>')
    for g in menu["groups"]:
        out.append(f'{i}<div class="dp-group" data-group="{_e(g["key"])}">')
        out.append(f'{i}<span class="dp-label">{_e(g["label"])}</span>')
        out.append(f'{i}<div class="dp-grid">')
        for it in g["items"]:
            classes = []
            if it.get("hub"):
                classes.append("hub")
            on = it["key"] == here
            if on:
                classes.append("on")
            attrs = f' class="{" ".join(classes)}"' if classes else ""
            if on:
                attrs += ' aria-current="true"'
            if it.get("modal"):
                attrs += f' data-modal="{_e(it["modal"])}"'
            out.append(f'{i}  <a{attrs} href="{_e(local(it["href"], host))}">{_e(it["label"])}</a>')
        out.append(f"{i}</div>")
        out.append(f"{i}</div>")
    out.append(f"{i}{END}")
    return "\n".join(out)


def _flat(links: list[dict]) -> list[dict]:
    """Plain links first, in order; then each link that holds more links, as a
    small heading over its children. Interleaved, the plain links after a
    group read as part of it (found on the sport sites: "advanced" under
    "teams")."""
    yield from (ln for ln in links if not ln.get("children"))
    for ln in links:
        if ln.get("children"):
            yield {"sub": ln["label"]}
            yield from ln["children"]


def here_html(label: str, links: list[dict], indent: str = "      ",
              dupe: str | None = None) -> str:
    """Phone only: the page's own links, first in the menu. A link that holds
    more links (teams ▾) becomes a small heading over its children. `dupe`
    names a family group these links repeat (on resolveresearcher.com, "site"),
    which then hides on a phone so nothing is listed twice."""
    i = indent
    d = f' data-dupe="{_e(dupe)}"' if dupe else ""
    out = [f'{i}<div class="dp-here"{d}>', f'{i}  <span class="dp-label">{_e(label)}</span>',
           f'{i}  <div class="dp-grid">']
    for ln in _flat(links):
        if "sub" in ln:
            out.append(f'{i}    <span class="dp-sub">{_e(ln["sub"])}</span>')
            continue
        on = ' class="on" aria-current="page"' if ln.get("on") else ""
        out.append(f'{i}    <a{on} href="{_e(ln["href"])}">{_e(ln["label"])}</a>')
    out += [f"{i}  </div>", f"{i}</div>"]
    return "\n".join(out)


def nav_html(label: str, links: list[dict], indent: str = "  ") -> str:
    """Desktop: the page's own links beside the name."""
    i = indent
    out = [f'{i}<nav class="bar-nav" aria-label="{_e(label)}">']
    for ln in links:
        if ln.get("children"):
            lit = any(c.get("on") for c in ln["children"])
            out.append(f'{i}  <div class="dd">')
            out.append(f'{i}    <button class="dd-btn{" on" if lit else ""}" type="button" '
                       f'aria-haspopup="true" aria-expanded="false">{_e(ln["label"])}</button>')
            out.append(f'{i}    <div class="dd-menu" hidden>')
            for c in ln["children"]:
                on = ' class="on" aria-current="page"' if c.get("on") else ""
                out.append(f'{i}      <a{on} href="{_e(c["href"])}">{_e(c["label"])}</a>')
            out.append(f"{i}    </div>")
            out.append(f"{i}  </div>")
        else:
            on = ' class="on" aria-current="page"' if ln.get("on") else ""
            out.append(f'{i}  <a{on} href="{_e(ln["href"])}">{_e(ln["label"])}</a>')
    out.append(f"{i}</nav>")
    return "\n".join(out)


def tools_html(menu: dict, host: str | None = None, login_href: str | None = None,
               indent: str = "  ", modal: str | None = None) -> str:
    """The right corner: the one sign-in control. theme.js adds the light
    switch to its left, and swaps "log in" for "account" once signed in.
    `modal` (e.g. "login") makes it open the shared log-in pop-up, which a
    property on another host needs; `login_href` can carry a ?next= back."""
    href = login_href or local(menu["login"]["href"], host)
    pop = f' data-modal="{_e(modal)}"' if modal else ""
    return (f'{indent}<div class="bar-tools">\n'
            f'{indent}  <a class="bar-cta"{pop} href="{_e(href)}"><i class="ph ph-user-circle" aria-hidden="true"></i><span class="lbl">{_e(menu["login"]["label"])}</span></a>\n'
            f'{indent}</div>')


def bake(src: str, menu: dict, host: str | None) -> str:
    """Re-render every marked region in a page, keeping each one's `here`."""
    def sub(m: re.Match) -> str:
        return family_html(menu, here=m.group(2) or None, host=host, indent=m.group(1))
    return REGION.sub(sub, src)


def _files(patterns: list[str]) -> list[Path]:
    seen: dict[str, Path] = {}
    for pat in patterns:
        for p in glob.glob(pat, recursive=True):
            seen.setdefault(p, Path(p))
    return [seen[k] for k in sorted(seen)]


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"write", "check"}:
        print(__doc__)
        return 2
    mode, rest = argv[0], argv[1:]
    menu_path, host, pats = None, None, []
    it = iter(rest)
    for a in it:
        if a == "--menu":
            menu_path = next(it)
        elif a == "--host":
            host = next(it)
        else:
            pats.append(a)
    menu = load(menu_path or "assets/family-menu.json")
    stale, n = [], 0
    for p in _files(pats):
        src = p.read_text(encoding="utf-8")
        if not START.search(src):
            continue
        n += 1
        out = bake(src, menu, host)
        if out != src:
            stale.append(str(p))
            if mode == "write":
                p.write_text(out, encoding="utf-8")
    if mode == "check":
        if stale:
            print(f"{len(stale)} of {n} pages carry a menu that differs from the list:")
            for s in stale:
                print("  " + s)
            return 1
        print(f"all {n} pages carry the family menu as listed")
        return 0
    print(f"rewrote {len(stale)} of {n} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
