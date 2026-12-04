"""Render Pinterest pins (1000x1500) for every list in scripts/pins.json.

Usage: python3 scripts/make_pins.py
Writes public/pins/<list>-<n>.png and public/pins/manifest.csv.
Needs: npm install (for local fonts) and Python Playwright with Chromium.
"""
import csv, html, json, re, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "pins"
SITE = "https://blackindieromance.com"
FONTS = ROOT / "node_modules" / "@fontsource"

PALETTES = {
    # bg, ink, accent, muted, rule
    "light":  ("#F8F5F5", "#26141B", "#7B1E3A", "#6E5862", "#E3D2D4"),
    "plum":   ("#26141B", "#F3E8EA", "#E9B8B2", "#C9B3BA", "#4A2E38"),
    "maroon": ("#7B1E3A", "#F8F5F5", "#E9B8B2", "#F0D9DC", "#9A3B57"),
    "list":   ("#F0E4E4", "#26141B", "#7B1E3A", "#6E5862", "#DDB8BC"),
}


def font_face(family, file, weight, style):
    return (f"@font-face{{font-family:'{family}';src:url('file://{FONTS / file}') format('woff2');"
            f"font-weight:{weight};font-style:{style}}}")


FACES = "".join([
    font_face("Fraunces", "fraunces/files/fraunces-latin-400-normal.woff2", 400, "normal"),
    font_face("Fraunces", "fraunces/files/fraunces-latin-400-italic.woff2", 400, "italic"),
    font_face("DM Sans", "dm-sans/files/dm-sans-latin-500-normal.woff2", 500, "normal"),
    font_face("DM Sans", "dm-sans/files/dm-sans-latin-700-normal.woff2", 700, "normal"),
])


def frontmatter(path):
    text = path.read_text()
    fm = re.match(r"^---\n(.*?)\n---", text, re.S).group(1)
    return fm


def list_books(slug):
    fm = frontmatter(ROOT / "src/content/lists" / f"{slug}.md")
    ids = re.findall(r"^\s+- \{ book: ([\w-]+) \}", fm, re.M)
    out = []
    for i in ids:
        bfm = frontmatter(ROOT / "src/content/books" / f"{i}.md")
        title = re.search(r'^title: "(.*)"', bfm, re.M).group(1)
        author = re.search(r'^author: "(.*)"', bfm, re.M).group(1)
        out.append((title, author))
    return out


def headline(p):
    e = html.escape
    parts = []
    if p["pre"]: parts.append(e(p["pre"]))
    parts.append(f"<em>{e(p['accent'])}</em>")
    if p["post"]: parts.append(e(p["post"]))
    return " ".join(parts)


def page(p, books):
    bg, ink, accent, muted, rule = PALETTES[p["style"]]
    is_list = p["style"] == "list"
    n = len(p["pre"] + p["accent"] + p["post"])
    size = 84 if is_list else (126 if n < 36 else 118 if n < 48 else 104)
    body = ""
    if is_list:
        rows = "".join(
            f"<li><span class='n'>{i + 1:02d}</span><span class='t'>{html.escape(t)}</span>"
            f"<span class='a'>{html.escape(a)}</span></li>" for i, (t, a) in enumerate(books))
        body = f"<ol class='books'>{rows}</ol>"
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>{FACES}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1000px;height:1500px}}
body{{background:{bg};color:{ink};font-family:'DM Sans',sans-serif;display:flex;flex-direction:column;
  align-items:center;justify-content:space-between;padding:96px 88px 84px;text-align:center;position:relative}}
.frame{{position:absolute;inset:36px;border:2px solid {rule};border-radius:6px;pointer-events:none}}
.eyebrow{{font-weight:700;font-size:22px;letter-spacing:.32em;text-transform:uppercase;color:{muted}}}
.mid{{display:flex;flex-direction:column;align-items:center;gap:44px;width:100%}}
h1{{font-family:'Fraunces',serif;font-weight:400;font-size:{size}px;line-height:1.04;letter-spacing:-.02em;max-width:820px}}
h1 em{{font-style:italic;color:{accent}}}
.rule{{width:120px;height:3px;background:{accent};border-radius:2px}}
.books{{list-style:none;width:100%;max-width:760px;display:flex;flex-direction:column;gap:0}}
.books li{{display:grid;grid-template-columns:64px 1fr;grid-template-rows:auto auto;column-gap:20px;text-align:left;
  padding:20px 0;border-top:2px solid {rule}}}
.books li:last-child{{border-bottom:2px solid {rule}}}
.n{{grid-row:1/3;font-family:'Fraunces',serif;font-style:italic;font-size:40px;color:{accent};line-height:1}}
.t{{font-family:'Fraunces',serif;font-size:34px;line-height:1.15}}
.a{{font-size:22px;color:{muted};font-weight:500;margin-top:4px}}
.foot{{display:flex;flex-direction:column;align-items:center;gap:10px}}
.logo{{font-family:'Fraunces',serif;font-size:40px;letter-spacing:-.01em}}
.logo em{{color:{accent}}}
.sub{{font-size:30px;font-weight:500;color:{muted};letter-spacing:.02em}}
.url{{font-size:22px;font-weight:500;color:{muted};letter-spacing:.04em}}
</style></head><body><div class='frame'></div>
<p class='eyebrow'>{'Book list' if is_list else 'Reading list'}</p>
<div class='mid'><h1>{headline(p)}</h1><div class='rule'></div>{body or f"<p class='sub'>{len(books)} picks · tropes &amp; series order</p>"}</div>
<div class='foot'><p class='logo'>Black Indie <em>Romance</em></p><p class='url'>blackindieromance.com</p></div>
</body></html>"""


def main():
    pins = json.loads((ROOT / "scripts/pins.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pg = browser.new_page(viewport={"width": 1000, "height": 1500})
        for slug, items in pins.items():
            if slug.startswith("_"):
                continue
            books = list_books(slug)
            for n, p in enumerate(items, 1):
                name = f"{slug}-{n}.png"
                tmp = OUT / "_render.html"
                tmp.write_text(page(p, books))
                pg.goto(tmp.as_uri(), wait_until="load")
                pg.evaluate("document.fonts.ready")
                assert pg.evaluate("document.fonts.check('400 40px Fraunces')"), "Fraunces did not load"
                pg.screenshot(path=str(OUT / name), full_page=False)
                rows.append({
                    "list": slug, "pin": n, "title": p["title"], "description": p["description"],
                    "board": p["board"], "image_url": f"{SITE}/pins/{name}", "link": f"{SITE}/lists/{slug}/",
                })
        browser.close()
    (OUT / "_render.html").unlink(missing_ok=True)
    with open(OUT / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} pins written to {OUT}")


if __name__ == "__main__":
    main()
