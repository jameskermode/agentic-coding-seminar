#!/usr/bin/env bash
# Compile the A0 poster and check what compilation alone does not: one page of the exact A0
# size, embedded fonts, image resolution at placed size, and the minimum type sizes.
#   ./check_poster.sh [preview.png]     (preview: the whole sheet at 40 dpi)
set -u
cd "$(dirname "$0")"
SRC=agentic-science-poster.typ
PDF=agentic-science-poster.pdf
fail=0
bad() { echo "FAIL: $*"; fail=1; }

[ -f "$SRC" ] || { echo "FAIL: $SRC missing"; exit 1; }
typst compile "$SRC" "$PDF" || { echo "FAIL: typst compile"; exit 1; }

pages=$(pdfinfo "$PDF" | awk '/^Pages:/{print $2}')
[ "$pages" = 1 ] || bad "pages = $pages, want 1 (content overflowed the sheet)"

# A0 portrait: 841 x 1189 mm = 2383.9 x 3370.4 pt
pdfinfo "$PDF" | awk '/^Page size:/{ if ($3<2382.9||$3>2384.9||$5<3369.4||$5>3371.4) exit 1 }' \
  || bad "page size is not A0 portrait: $(pdfinfo "$PDF" | grep 'Page size')"

pdffonts "$PDF" | awk 'NR>2 && $(NF-4)!="yes"{print; f=1} END{exit f}' >/dev/null \
  || bad "a font is not embedded: $(pdffonts "$PDF" | awk 'NR>2 && $(NF-4)!="yes"')"

# Raster images: 150 dpi at placed size, 100 dpi for the application photographs (plan amendment A:
# the only sources are small). The application strip is the only place images are that coarse, so a
# figure elsewhere under 150 dpi still fails on PHOTO_COUNT.
PHOTO_COUNT=$(grep -c 'figures/poster-app-.*\.\(jpg\|jpeg\|png\)' "$SRC")
low=$(pdfimages -list "$PDF" | awk 'NR>2 && $3=="image" && ($13<150||$14<150){print $13}')
nlow=$(printf '%s\n' "$low" | grep -c .)
[ "$nlow" -le "$PHOTO_COUNT" ] || bad "$nlow raster images under 150 dpi, only $PHOTO_COUNT photographs allowed"
for p in $low; do [ "$p" -ge 100 ] || bad "an image is at $p dpi (floor 100)"; done

# Type sizes: every size in the source is a named constant; the constants respect the floors.
strays=$(grep -nE 'size: *[0-9.]+pt' "$SRC" | grep -vE '^[0-9]+:#let [a-z-]+-size = ')
[ -z "$strays" ] || bad "literal point sizes outside the constants: $strays"
min() { grep -E "^#let $1 = " "$SRC" | sed -E 's/.*= *([0-9.]+)pt.*/\1/'; }
b=$(min body-size); c=$(min caption-size)
awk -v b="$b" -v c="$c" 'BEGIN{exit !(b>=28 && c>=20)}' || bad "body-size=$b (floor 28), caption-size=$c (floor 20)"
smallest=$(grep -E '^#let [a-z-]+-size = ' "$SRC" | sed -E 's/.*= *([0-9.]+)pt.*/\1/' | sort -n | head -1)
awk -v s="$smallest" 'BEGIN{exit !(s>=20)}' || bad "a size constant is $smallest pt (floor 20)"

[ $# -ge 1 ] && pdftoppm -r 40 -png -singlefile "$PDF" "${1%.png}"
[ $fail = 0 ] && echo "poster OK: 1 page, A0, fonts embedded, $nlow photographs at 100-150 dpi, body ${b}pt, caption ${c}pt"
exit $fail
