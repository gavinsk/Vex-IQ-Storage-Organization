"""Picture-only bin labels for the rolling cart on Avery 5160 (1" x 2-5/8", 30 per sheet, 3 x 10).

    python3 tools/make_cart_labels.py                      # Side A rows 1-2 -> labels/cart-5160.pdf
    python3 tools/make_cart_labels.py A1 A2 B1             # any cart rows
    python3 tools/make_cart_labels.py --pairs A6-3:A7-5    # a range of bins, two parts per label

Writes labels/cart-5160.html (other selections: labels/cart-<bins>-5160.html) and, with
Google Chrome installed, the matching PDF.

Single mode (default): one label per part per bin, in bin order, built from data/parts.json: just the part's
picture at the right end of the sticker, no text (Gavin's choices). In a bin with
two parts, the second part's picture goes at the left end instead. A bin holding two
parts gets two labels; a part kept in two bins gets a label for each bin. Every label
uses the same scale (from images/sizes.json), so a 1x-wide connector looks smaller
than a 2x-wide one, as in the bin.

--pairs: each label is split in half with a light dashed cut line, one part per half,
filled in bin order (so one label can hold parts from two bins; Gavin cuts them
apart). Each picture is as large as its half allows (these bins' parts differ a lot
in size and are easy to tell apart by shape).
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
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Avery 5160 geometry, inches.
COLS, ROWS = 3, 10
LABEL_W, LABEL_H = 2.625, 1.0
LEFT, TOP = 0.1875, 0.5
PITCH_X, PITCH_Y = 2.75, 1.0

args = sys.argv[1:]
PAIRS = "--pairs" in args
picks = [a for a in args if a != "--pairs"] or ["A1", "A2"]
OUT = ROOT / "labels" / ("cart-5160.html" if not args else
                         f"cart-{'_'.join(a.replace(':', '-to-') for a in picks)}-5160.html")
parts = json.loads((ROOT / "data/parts.json").read_text())
sizes = json.loads((ROOT / "images/sizes.json").read_text())
PAD_X, PAD_Y = 0.15, 0.1                 # inches
MID_GAP = 0.1                            # pairs: space on each side of the cut line


def bin_key(b):
    side_row, pos = b.split("-")
    return side_row[0], int(side_row[1:]), int(pos)


def wanted(loc):
    """Is this cart bin selected by a row ("A1") or an inclusive range ("A6-3:A7-5")?"""
    if not re.fullmatch(r"[AB]\d-\d", loc):
        return False
    for pick in picks:
        if ":" in pick:
            lo, hi = pick.split(":")
            if bin_key(lo) <= bin_key(loc) <= bin_key(hi):
                return True
        elif loc.split("-")[0] == pick:
            return True
    return False


bins = defaultdict(list)
for p in parts:
    for loc in [p["location"], *p.get("extraLocations", [])]:
        if wanted(loc):
            bins[loc].append(p)


def size(p):
    return sizes.get(p["image"]) or [100, 100]


def fit(p, room_w=LABEL_W - 2 * PAD_X):
    """Largest scale (inches per image unit) at which this part's picture fits `room_w`."""
    w, h = size(p)
    return min(room_w / w, (LABEL_H - 2 * PAD_Y) / h)


def img(p, scale):
    w, h = size(p)
    return (f'<img src="../{html.escape(p["image"])}" alt="{html.escape(p["name"])}" '
            f'style="width:{w * scale:.3f}in;height:{h * scale:.3f}in">')


def pos(i):
    col, row = i % COLS, (i // COLS) % ROWS
    return f"left:{LEFT + col * PITCH_X:.4f}in;top:{TOP + row * PITCH_Y:.4f}in"


def label_html(label, i):
    if PAIRS:
        halves = "".join(f'<div class="half" title="{b}: {html.escape(p["name"])}">{img(p, fit(p, HALF_W))}</div>'
                         for b, p in label)
        return f'\n  <div class="label pair" style="{pos(i)}">{halves}</div>'
    b, p, side = label
    return f'\n  <div class="label {side}" title="{b}: {html.escape(p["name"])}" style="{pos(i)}">{img(p, scale)}</div>'


ordered = sorted(bins, key=bin_key)
shown = [(b, p) for b in ordered for p in bins[b] if p.get("image")]
HALF_W = LABEL_W / 2 - PAD_X - MID_GAP
if PAIRS:
    labels = [shown[i:i + 2] for i in range(0, len(shown), 2)]
else:
    labels, n = [], 0
    for k, (b, p) in enumerate(shown):
        n = n + 1 if k and shown[k - 1][0] == b else 0
        labels.append((b, p, "left" if n % 2 else "right"))   # 2nd part of a shared bin: left
    scale = min(fit(p) for _, p, _ in labels)                 # one scale for every label
per_page = COLS * ROWS
pages = [labels[i:i + per_page] for i in range(0, len(labels), per_page)]
body = "".join(
    '<section class="page">' + "".join(label_html(lab, i) for i, lab in enumerate(page)) + "</section>"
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
  .label.pair {{ padding: {PAD_Y}in 0; }}
  .half {{ flex: 1; height: 100%; display: flex; align-items: center; justify-content: center;
          padding: 0 {MID_GAP}in 0 {PAD_X}in; }}
  .half + .half {{ border-left: 0.5pt dashed #999; padding: 0 {PAD_X}in 0 {MID_GAP}in; }}
  /* On screen only: show the label outlines to check alignment. */
  @media screen {{ body {{ background: #ddd; }} .page {{ background: #fff; margin: 0.25in auto; }}
                   .label {{ outline: 1px dashed #bbb; border-radius: 4px; }} }}
</style></head><body>{body}</body></html>
""")
print(f"Wrote {OUT.relative_to(ROOT)}: {len(labels)} labels ({len(shown)} pictures) for {len(ordered)} bins "
      f"on {len(pages)} sheet(s)")

pdf = OUT.with_suffix(".pdf")
try:
    subprocess.run(["perl", "-e", "alarm 30; exec @ARGV", CHROME, "--headless=new", "--disable-gpu",
                    "--no-pdf-header-footer", f"--print-to-pdf={pdf}", OUT.as_uri()],
                   check=False, capture_output=True)
    print(f"Wrote {pdf.relative_to(ROOT)}" if pdf.exists() else "PDF not written; print the HTML from Chrome instead.")
except FileNotFoundError:
    print("Chrome not found; open the HTML in Chrome and print it (Margins: None, Scale: 100%).")
