"""Picture-only bin labels for the rolling cart on Avery 5160 (1" x 2-5/8", 30 per sheet, 3 x 10).

    python3 tools/make_cart_labels.py              # Side A rows 1-2 (corner connectors)
    python3 tools/make_cart_labels.py A1 A2 B1     # any cart rows

Writes labels/cart-5160.html and (with Google Chrome installed) labels/cart-5160.pdf.
One label per part per bin, in bin order, built from data/parts.json: just the part's
picture at the right end of the sticker, no text (Gavin's choices). In a bin with
two parts, the second part's picture goes at the left end instead. A bin holding two
parts gets two labels; a part kept in two bins gets a label for each bin. Every label
uses the same scale (from images/sizes.json), so a 1x-wide connector looks smaller
than a 2x-wide one, as in the bin.
Print the PDF at 100% / "Actual size" — not "Fit to page".
"""
import html
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "labels" / "cart-5160.html"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Avery 5160 geometry, inches.
COLS, ROWS = 3, 10
LABEL_W, LABEL_H = 2.625, 1.0
LEFT, TOP = 0.1875, 0.5
PITCH_X, PITCH_Y = 2.75, 1.0

rows = sys.argv[1:] or ["A1", "A2"]
parts = json.loads((ROOT / "data/parts.json").read_text())
sizes = json.loads((ROOT / "images/sizes.json").read_text())
PAD_X, PAD_Y = 0.15, 0.1                 # inches

bins = defaultdict(list)
for p in parts:
    for loc in [p["location"], *p.get("extraLocations", [])]:
        m = re.fullmatch(r"([AB]\d)-(\d)", loc)
        if m and m.group(1) in rows:
            bins[loc].append(p)


def size(p):
    return sizes.get(p["image"]) or [100, 100]


def fit(p):
    """Largest scale (inches per image unit) at which this part's picture fits a label."""
    w, h = size(p)
    return min((LABEL_W - 2 * PAD_X) / w, (LABEL_H - 2 * PAD_Y) / h)


def label_html(bin_id, p, side, i, scale):
    col, row = i % COLS, (i // COLS) % ROWS
    w, h = size(p)
    return f"""
  <div class="label {side}" title="{bin_id}: {html.escape(p['name'])}" style="left:{LEFT + col * PITCH_X:.4f}in;top:{TOP + row * PITCH_Y:.4f}in">
    <img src="../{html.escape(p['image'])}" alt="{html.escape(p['name'])}" style="width:{w * scale:.3f}in;height:{h * scale:.3f}in"></div>"""


def bin_key(b):
    side_row, pos = b.split("-")
    return side_row[0], int(side_row[1:]), int(pos)


ordered = sorted(bins, key=bin_key)
labels = []
for b in ordered:
    shown = [p for p in bins[b] if p.get("image")]
    for n, p in enumerate(shown):
        labels.append((b, p, "left" if n % 2 else "right"))   # 2nd part of a shared bin: left
scale = min(fit(p) for _, p, _ in labels)            # one scale for every label
per_page = COLS * ROWS
pages = [labels[i:i + per_page] for i in range(0, len(labels), per_page)]
body = "".join(
    '<section class="page">' + "".join(label_html(b, p, side, i, scale) for i, (b, p, side) in enumerate(page)) + "</section>"
    for page in pages
)

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Cart bin labels (Avery 5160)</title>
<style>
  @page {{ size: letter; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; }}
  .page {{ position: relative; width: 8.5in; height: 11in; page-break-after: always; overflow: hidden; }}
  .label {{ position: absolute; width: {LABEL_W}in; height: {LABEL_H:.4f}in; display: flex; align-items: center;
           padding: {PAD_Y}in {PAD_X}in; }}
  .label.right {{ justify-content: flex-end; }}
  .label.left {{ justify-content: flex-start; }}
  .label img {{ flex: none; }}
  /* On screen only: show the label outlines to check alignment. */
  @media screen {{ body {{ background: #ddd; }} .page {{ background: #fff; margin: 0.25in auto; }}
                   .label {{ outline: 1px dashed #bbb; border-radius: 4px; }} }}
</style></head><body>{body}</body></html>
""")
print(f"Wrote {OUT.relative_to(ROOT)}: {len(labels)} labels for {len(ordered)} bins on {len(pages)} sheet(s)")

pdf = OUT.with_suffix(".pdf")
try:
    subprocess.run(["perl", "-e", "alarm 30; exec @ARGV", CHROME, "--headless=new", "--disable-gpu",
                    "--no-pdf-header-footer", f"--print-to-pdf={pdf}", OUT.as_uri()],
                   check=False, capture_output=True)
    print(f"Wrote {pdf.relative_to(ROOT)}" if pdf.exists() else "PDF not written; print the HTML from Chrome instead.")
except FileNotFoundError:
    print("Chrome not found; open the HTML in Chrome and print it (Margins: None, Scale: 100%).")
