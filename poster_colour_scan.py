#!/usr/bin/env python3
"""Exit 1 if a PDF still holds RGB or ICC-based colour: used by check_poster.sh on the CMYK
print file. Scans object dictionaries and every Flate content stream (not image data) for
/DeviceRGB, /CalRGB, /ICCBased and the rg/RG operators.   python3 poster_colour_scan.py FILE.pdf"""
import re
import sys
import zlib

d = open(sys.argv[1], "rb").read()
NAMES = (rb"/DeviceRGB", rb"/CalRGB", rb"/ICCBased")
found = {k.decode(): len(re.findall(k, d)) for k in NAMES}
found["rg/RG operators"] = 0
cmyk_ops = 0
for m in re.finditer(rb"stream\r?\n", d):
    try:
        s = zlib.decompress(d[m.end():d.find(b"endstream", m.end())])
    except zlib.error:
        continue
    if re.search(rb"/Subtype\s*/Image", d[max(0, m.start() - 600):m.start()]):
        continue
    for k in NAMES:
        found[k.decode()] += len(re.findall(k, s))
    found["rg/RG operators"] += len(re.findall(rb"(?<![\w/])(?:[\d.]+\s+){3}(?:rg|RG)\b", s))
    cmyk_ops += len(re.findall(rb"(?<![\w/])(?:[\d.]+\s+){4}[kK]\b", s))
bad = {k: v for k, v in found.items() if v}
print(f"{sys.argv[1]}: {cmyk_ops} CMYK colour operators; RGB/ICC: {bad or 'none'}")
sys.exit(1 if bad or not cmyk_ops else 0)
