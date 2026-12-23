#!/usr/bin/env python3
"""Draw the profile card. Standard library only, so the Action installs nothing.

Reads data/*.json and writes assets/<piece>-wide-{dark,light}.svg and assets/<piece>-narrow.svg,
then README.md, which only places those images and links them.
Blue always means "this is a link".
"""
import json
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADVANCE = 0.6  # Commit Mono: every glyph is 0.6 em wide

THEMES = {
    "dark": {
        "bg": "#0d1117", "text": "#e6edf3", "muted": "#9198a1", "dots": "#2f3742",
        "key": "#e9a77c", "glint": "#ffffff", "link": "#8db1ff",
        "tone": {"a": "#5a3322", "b": "#87513a", "c": "#b0714c", "d": "#d08f66", "e": "#eab18a", "f": "#ffd9bd",
                 "u": "#39424f", "v": "#4d5868", "w": "#657286", "x": "#8592a8", "y": "#aab5c7", "z": "#dbe3ee",
                 "l": "#2f56c8", "m": "#5786f5", "n": "#a9c3ff"},
    },
    "light": {
        "bg": "#ffffff", "text": "#1f2328", "muted": "#59636e", "dots": "#d3d9e0",
        "key": "#a04a1c", "glint": "#a9c4ff", "link": "#1f4fd8",
        "tone": {"a": "#5e2a10", "b": "#7f3f1e", "c": "#9f5830", "d": "#ba7145", "e": "#cd8a5f", "f": "#dba382",
                 "u": "#10141a", "v": "#1c222b", "w": "#2f3744", "x": "#4c5767", "y": "#6f7b8e", "z": "#97a2b3",
                 "l": "#153a9e", "m": "#2a5bd7", "n": "#6e97f2"},
    },
}


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def text(x, y, value, size, cls="", fill=""):
    """textLength pins the width, so columns line up even in a fallback font."""
    attrs = f' class="{cls}"' if cls else ""
    attrs += f' fill="{fill}"' if fill else ""
    width = len(value) * size * ADVANCE
    return (f'<text x="{x:.2f}" y="{y:.2f}"{attrs} textLength="{width:.2f}">'
            f"{escape(value, quote=False)}</text>")


def leader(x, y, start, end, chars, size, fill):
    """Dots on every second cell of the row, so they line up from one row to the next."""
    if end - start < 3:
        raise SystemExit(f"A row is {3 - (end - start)} characters too long")
    cells = [c for c in range(start + 1, end - 1) if (chars - c) % 2]
    if not cells:
        return ""
    return text(x + cells[0] * size * ADVANCE, y, " ".join("." * len(cells)), size, "", fill)


def portrait(art, theme, x, y, width):
    colours = THEMES[theme]["tone"]
    cell = width / art["cols"]
    size = cell / ADVANCE
    line = cell / 0.56
    body, lens = [], []
    for r, (glyphs, tones) in enumerate(zip(art[theme], art["tones"])):
        runs = []
        for tone, colour in colours.items():
            cells = [c for c, t in enumerate(tones) if t == tone]
            if not cells:
                continue
            first, last = cells[0], cells[-1]
            row = "".join(glyphs[c] if tones[c] == tone else " " for c in range(first, last + 1))
            # Trim blanks that are real glyph choices, so textLength stays exact.
            lead = len(row) - len(row.lstrip())
            row = row.strip()
            if not row:
                continue
            at = (x + (first + lead) * cell, y + (r + 1) * line, row, size)
            runs.append(text(*at, fill=colour))
            if tone in "lmn":
                lens.append(text(*at))
        if runs:
            body.append(f'<g class="r" style="animation-delay:{r * 12}ms">{"".join(runs)}</g>')
    height = art["rows"] * line
    band = (f'<mask id="m"><rect class="g" x="{x - 70:.0f}" y="{y:.0f}" width="34" '
            f'height="{height:.0f}" fill="#fff"/></mask>')
    glow = f'<g mask="url(#m)" fill="{THEMES[theme]["glint"]}">{"".join(lens)}</g>'
    return f'{band}<g class="p" font-size="{size:.3f}">{"".join(body)}{glow}</g>', height


def info(profile, stats, theme, x, y, width, size, line):
    t = THEMES[theme]
    chars = int(width / (size * ADVANCE))
    out = []

    def rule(label, y):
        rest = chars - len(label) - 1
        out.append(text(x, y, label, size, "b", t["text"]))
        out.append(text(x + (len(label) + 1) * size * ADVANCE, y, "\u2500" * rest, size, "", t["dots"]))

    def row(key, value, y):
        step = size * ADVANCE
        out.append(text(x, y, key, size, "", t["key"]))
        out.append(leader(x, y, len(key), chars - len(value), chars, size, t["dots"]))
        out.append(text(x + (chars - len(value)) * step, y, value, size, "", t["text"]))

    y += 8
    out.append(f'<g font-size="27">{text(x, y, profile["name"], 27, "b", t["text"])}</g>')
    y += line * 1.15
    out.append(text(x, y, profile["line"], size, "", t["muted"]))
    groups = profile["groups"] + [{
        "title": stats["title"],
        "rows": [["Contributions", f'{stats["contributions"]:,}'],
                 ["Active days", f'{stats["active_days"]:,}'],
                 ["Longest streak", f'{stats["longest_streak"]} days']],
    }]
    for g in groups:
        y += line * 0.62
        if g.get("title"):
            y += line
            rule(g["title"], y)
        for key, value in g["rows"]:
            y += line
            row(key, value, y)
    return "".join(out), y


def card(shape, theme, profile, stats, art, fonts):
    t = THEMES[theme]
    if shape == "wide":
        w, size, line = 880, 13, 21.4
        face, face_h = portrait(art, theme, 14, 10, 398)
        words, end = info(profile, stats, theme, 444, 30, 422, size, line)
        h = max(face_h + 24, end + 18)
    else:
        w, size, line = 400, 13, 21
        face, face_h = portrait(art, theme, 34, 6, 332)
        words, end = info(profile, stats, theme, 13, face_h + 44, 374.5, size, line)
        h = end + 18
    travel = 520 if shape == "wide" else 440
    css = (
        font_face(fonts, "400") + font_face(fonts, "700") + BASE_CSS
        + ".r{animation:r .35s ease-out backwards}@keyframes r{from{opacity:.35}}"
        f".g{{animation:g 7s 2.4s ease-in-out infinite}}@keyframes g{{0%{{transform:skewX(-18deg) translateX(0)}}"
        f"32%,100%{{transform:skewX(-18deg) translateX({travel}px)}}}}"
        "@media (prefers-reduced-motion:reduce){.r,.g{animation:none}}"
    )
    return svg(w, h, f'{profile["name"]}. {profile["line"]}', css, f'{face}<g font-size="{size}">{words}</g>', t)


BASE_CSS = ("text{font-family:C,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}"
            ".p text,.b{font-weight:700}")


def font_face(fonts, weight):
    return (f'@font-face{{font-family:C;font-weight:{weight};'
            f'src:url(data:font/woff2;base64,{fonts[weight]}) format("woff2")}}')


def svg(w, h, label, css, body, t):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}" '
            f'role="img" aria-label="{escape(label)}"><style>{css}</style>'
            f'<rect width="100%" height="100%" fill="{t["bg"]}"/>{body}</svg>\n')


def frame(shape):
    """Canvas width, left edge and characters per row for the full-width pieces."""
    return (880, 14, 109) if shape == "wide" else (400, 13, 48)


def heading(label, shape, t, fonts):
    w, x, chars = frame(shape)
    step = 13 * ADVANCE
    body = (text(x, 30, label, 13, "b", t["text"])
            + text(x + (len(label) + 1) * step, 30, "\u2500" * (chars - len(label) - 1), 13, "", t["dots"]))
    return svg(w, 40, label, font_face(fonts, "400") + font_face(fonts, "700") + BASE_CSS,
               f'<g font-size="13">{body}</g>', t)


def work(item, shape, t, fonts):
    w, x, chars = frame(shape)
    step, y, out = 13 * ADVANCE, 22, []
    result = item["result"]
    out.append(text(x, y, item["title"], 13, "b", t["link"]))
    if shape == "wide":
        out.append(leader(x, y, len(item["title"]), chars - len(result), chars, 13, t["dots"]))
        out.append(text(x + (chars - len(result)) * step, y, result, 13, "", t["key"]))
    else:
        y += 21
        out.append(text(x, y, result, 13, "", t["key"]))
    for line in textwrap.wrap(item["note"], chars):
        y += 21
        out.append(text(x, y, line, 13, "", t["muted"]))
    return svg(w, y + 14, f'{item["title"]}. {result}. {item["note"]}',
               font_face(fonts, "400") + font_face(fonts, "700") + BASE_CSS, f'<g font-size="13">{"".join(out)}</g>', t)


def contact(key, value, shape, t, fonts):
    w, x, chars = frame(shape)
    h = 28 if shape == "wide" else 34
    y = h / 2 + 4.5
    body = (text(x, y, key, 13, "", t["key"])
            + leader(x, y, len(key), chars - len(value), chars, 13, t["dots"])
            + text(x + (chars - len(value)) * 13 * ADVANCE, y, value, 13, "", t["link"]))
    return svg(w, h, f"{key}: {value}", font_face(fonts, "400") + BASE_CSS, f'<g font-size="13">{body}</g>', t)


def pieces(shape, theme, data):
    profile, stats, art, fonts, links = data
    t = THEMES[theme]
    out = {"card": card(shape, theme, profile, stats, art, fonts),
           "head-work": heading("Selected work", shape, t, fonts),
           "head-contact": heading("Get in touch", shape, t, fonts)}
    out.update({i["id"]: work(i, shape, t, fonts) for i in links["work"]})
    out.update({c["id"]: contact(c["label"], c["value"], shape, t, fonts) for c in links["contact"]})
    return out


def self_theming(dark, light):
    """One file that follows the viewer's dark or light setting.

    When a viewer pins a GitHub theme, GitHub rewrites every <source> that mentions
    prefers-color-scheme and drops its max-width, so phone files cannot be split by
    theme in the README. The switch lives inside the SVG instead.
    """
    head, dark_body = dark.split("</style>", 1)
    light_body = light.split("</style>", 1)[1]
    light_body = light_body.replace('id="m"', 'id="n"').replace("url(#m)", "url(#n)")
    css = ".light{display:none}@media (prefers-color-scheme:light){.light{display:inline}.dark{display:none}}"
    end = "</svg>\n"
    return (f'{head}{css}</style><g class="dark">{dark_body.removesuffix(end)}</g>'
            f'<g class="light">{light_body.removesuffix(end)}</g>{end}')


def picture(name, alt, url=""):
    """Phone file first, with no colour scheme named: see self_theming."""
    path = f"./assets/{name}"
    markup = (f'<picture><source media="(max-width: 600px)" srcset="{path}-narrow.svg">'
              f'<source media="(prefers-color-scheme: dark)" srcset="{path}-wide-dark.svg">'
              f'<img src="{path}-wide-light.svg" width="100%" alt="{escape(alt)}"></picture>')
    return f'<a href="{escape(url)}">{markup}</a>' if url else markup


def readme(links):
    blocks = [
        [picture("card", links["card"]["alt"], links["card"]["url"])],
        [picture("head-work", "Selected work")]
        + [picture(w["id"], f'{w["title"]}. {w["result"]}. {w["note"]}', w["url"]) for w in links["work"]],
        [picture("head-contact", "Get in touch")]
        + [picture(c["id"], f'{c["label"]}: {c["value"]}', c["url"]) for c in links["contact"]],
    ]
    return "\n".join("<p>\n" + "\n".join(b) + "\n</p>\n" for b in blocks)


def main():
    data = [load(n) for n in ("profile", "stats", "portrait", "fonts", "links")]
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    out = {f"{name}-wide-{theme}": svg_ for theme in THEMES for name, svg_ in pieces("wide", theme, data).items()}
    dark, light = (pieces("narrow", theme, data) for theme in ("dark", "light"))
    out.update({f"{name}-narrow": self_theming(dark[name], light[name]) for name in dark})
    for name, markup in out.items():
        (assets / f"{name}.svg").write_text(markup, encoding="utf-8")
    (ROOT / "README.md").write_text(readme(data[4]), encoding="utf-8")
    print(f"{len(out)} files written to assets/, plus README.md")


if __name__ == "__main__":
    main()
