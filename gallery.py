"""Build the ShellDex contact sheet and the app's searchable Markdown index.

Run python3 gallery.py ../GhostShell-OSS /path/to/downloads after verify.py.
Requires Node.js with the app's pinned desktop dependencies. The optional
second path lets the sheet use the original stills from downloaded packs.
"""
import base64
import json
import re
import subprocess
import zipfile
import sys
from html import escape
from pathlib import Path

here = Path(__file__).resolve().parent
app = Path(sys.argv[1]).resolve()
downloads = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
renderer = app / "apps/desktop"
if not (renderer / "package.json").exists():
    renderer = app / "desktop_electron"
review = json.loads((here / "review.json").read_text(encoding="utf8"))
catalog = {x["slug"]: x for x in json.loads((here / "registry.json").read_text(encoding="utf8"))["shells"]}
assert set(catalog) == {x["slug"] for x in review if x["source"] == "download"}
bundled = {p.name for p in (app / "assets/characters").iterdir() if p.is_dir()}
# Show a bundled shell with an HD upgrade once, alongside the downloads.
builtins = bundled - catalog.keys()
assert builtins == {x["slug"] for x in review if x["slug"] not in catalog and x["source"] != "planned"}
dex = "https://github.com/Set0ri/Shelldex"
groups = ["Built in", "Community"]
colors = ["#54dfbd", "#c2a6ff"]
palettes = [
    ["#d5f4ec", "#b8e8e3", "#cce8f6", "#ccf0df"],
    ["#e1d9ff", "#efdaf4", "#cddafb", "#f4dfea"],
]


def group(row):
    if row["slug"] in builtins:
        return 0
    return 1


def picture(row):
    slug = row["slug"]
    assert re.fullmatch("[a-z0-9_]+", slug)
    if slug in builtins:
        return f"assets/characters/{slug}/idle.png"
    return f"assets/store_previews/{slug}/preview.png"


def order(row):
    first = ["ghostshell", "ghostshell_ghost", "orbi_navy", "orbi_pink"]
    return (group(row), first.index(row["slug"]) if row["slug"] in first else len(first), row["name"].casefold())


rows = sorted((r for r in review if r["source"] != "planned"), key=order)
assert len(rows) == len(catalog) + len(builtins) == len({r["slug"] for r in rows})


def label(name):
    if " · " in name:
        return name.split(" · ", 1)
    if len(name) <= 14:
        return [name]
    words = name.split()
    cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def portrait(row):
    slug = row["slug"]
    if slug in builtins:
        return (app / picture(row)).read_bytes()
    portrait = here / "previews" / (slug + ".png")
    if portrait.exists():
        return portrait.read_bytes()
    directory = downloads if "/releases/download/" in catalog[slug]["downloadUrl"] else here / "zips"
    if not directory or not (directory / (slug + ".zip")).exists():
        return (app / picture(row)).read_bytes()
    # Use only the first frame of this edition, just like the in-app store.
    with zipfile.ZipFile(directory / (slug + ".zip")) as pack:
        idle = pack.read("idle.gif")
    cmd = """require('sharp')(require('node:fs').readFileSync(0), {pages:1})
      .resize(232,232,{fit:'contain',background:'#0000',withoutEnlargement:true})
      .png().toBuffer().then(data => process.stdout.write(data))"""
    return subprocess.run(["node", "-e", cmd], cwd=renderer, input=idle,
                          stdout=subprocess.PIPE, check=True).stdout


def sheet():
    cols = 9
    height = 158 + 194 * ((len(rows) + cols - 1) // cols)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1744" height="{height}" viewBox="0 0 1744 {height}">',
             '<title>ShellDex • Illustrated companion index</title>',
             '<desc>Portraits of every available edition, grouped by install type.</desc>',
             '<rect width="100%" height="100%" rx="36" fill="#11182b"/>',
             '<g font-family="Inter,Arial,sans-serif" fill="#fbfbff">',
             '<path d="M42 91V65a33 33 0 0 1 66 0v26q0 13-11 6l-8-6-9 7q-5 4-10 0l-9-7-8 6q-11 7-11-6" fill="#54dfbd"/>',
             '<path d="M65 61v9m20-9v9" stroke="#11182b" stroke-linecap="round" stroke-width="7"/>',
             '<text x="134" y="86" font-size="58" font-weight="750" letter-spacing="-2">ShellDex</text>',
             f'<text x="405" y="83" fill="#b3bed5" font-size="27">{len(rows)} companions</text>']
    for g, x in enumerate((1120, 1380)):
        count = sum(group(r) == g for r in rows)
        parts.extend([f'<circle cx="{x}" cy="72" r="10" fill="{colors[g]}"/>',
                      f'<text x="{x+24}" y="81" font-weight="600" font-size="26">{count} {groups[g]}</text>'])
    for i, row in enumerate(rows):
        g = group(row)
        x, y = 32 + i % cols * 188, 130 + i // cols * 194
        data = base64.b64encode(portrait(row)).decode("ascii")
        parts.extend([f'<g transform="translate({x} {y})" text-anchor="middle">',
                      f'<title>{escape(row["name"])}</title>',
                      f'<rect width="176" height="182" rx="19" fill="{palettes[g][(i+i//cols)%4]}"/>',
                      f'<text x="19" y="21" fill="#38445e" font-size="13" font-weight="700">{i+1:02}</text>',
                      '<ellipse cx="88" cy="121" rx="40" ry="5" fill="#162646" opacity=".12"/>',
                      f'<image x="30" y="7" width="116" height="116" xlink:href="data:image/png;base64,{data}"/>'])
        lines = label(row["name"])
        for j, text in enumerate(lines):
            size = min(20 if not j else 17, 284 // len(text))
            baseline = 159 if len(lines) == 1 else 147 + j * 21
            parts.append(f'<text x="88" y="{baseline}" font-size="{size}" font-weight="{700 if not j else 500}" fill="#182039">{escape(text)}</text>')
        parts.append('</g>')
    svg = "\n".join(parts + ['</g></svg>', '']).encode()
    cmd = """require('sharp')(require('node:fs').readFileSync(0))
      .png({compressionLevel:9}).toFile(process.argv[1])"""
    subprocess.run(["node", "-e", cmd, str(here / "shelldex.png")],
                   cwd=renderer, input=svg, check=True)


def index():
    output = ["# Shell index", "",
              f"[Get more shells in ShellDex]({dex}#readme) · [Install and build](install-companions.md) · [Back to the app](../README.md)", "",
              "Find an edition by name with **Ctrl+F** or **⌘F**. Select its portrait to see the matching ShellDex entry and download size. On desktop, open **Shelldex → Browse packs**, choose a shell and select **Install**.", "",
              " · ".join(f"[{name}](#{name.lower().replace(' ', '-')})" for name in groups), ""]
    for g, name in enumerate(groups):
        output.extend(["## " + name, ""])
        cards = []
        for i, row in enumerate(rows, 1):
            if group(row) != g:
                continue
            slug = row["slug"]
            title = escape(row["name"])
            link = dex + "#shell-" + slug
            ref = catalog.get(slug, {}).get("previewRef")
            src = f"https://raw.githubusercontent.com/Set0ri/Shelldex/{ref}/previews/{slug}.png" if ref else "../" + picture(row)
            card = f'<a href="{link}"><img src="{src}" alt="{title}" width="80"><br><strong>{title}</strong></a>'
            size = "Included" if g == 0 else f'{catalog[slug]["sizeBytes"]/1_000_000:.1f} MB'
            if slug in bundled and g != 0:
                size = "Included · HD " + size
            cards.append(f'<td align="center" width="25%">{card}<br><sub>{i:02} · {size}</sub></td>')
        output.append("<table>")
        for start in range(0, len(cards), 4):
            output.extend(["<tr>", *cards[start:start+4], "</tr>"])
        output.extend(["</table>", ""])
    output.extend([f"[Review status and planned shells]({dex}#readme) · [Artwork terms]({dex}#credits-and-terms)", ""])
    (app / "docs/shells.md").write_text("\n".join(output), encoding="utf8")


def anchors():
    path = here / "README.md"
    text = path.read_text(encoding="utf8")
    text = re.sub(r'<a id="shell-[a-z0-9_]+"></a>', '', text)
    text = re.sub(r"^\| [0-9]+ · ", "| ", text, flags=re.M)
    for number, row in enumerate(rows, 1):
        slug = row["slug"]
        needle = f'| `{slug}` |'
        assert text.count(needle) == 1, slug
        start = text.rindex("\n| ", 0, text.index(needle)) + 3
        text = text[:start] + f"{number:02} · " + text[start:]
        text = text.replace(needle, f'| <a id="shell-{slug}"></a>`{slug}` |')
    path.write_text(text, encoding="utf8")


sheet()
index()
anchors()
print("Indexed", len(rows), "portraits and linked IDs.")
