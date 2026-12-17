"""Make source/digits.woff2: the clock's tall, slender digits.

    pip install fonttools brotli skia-pathops
    python3 source/make_digits.py path/to/Inter[opsz,wght].ttf

The source font is Inter's variable font (SIL Open Font License, see
inter-LICENSE.txt), from https://github.com/rsms/inter or Google Fonts.

The treatment: a light, Helvetica Neue Light-like weight, stretched to 2.65
times its height and made a little narrower, with every digit in a cell of the
same width so the time never jumps about. The 1 is a single vertical stroke,
as wide as the other digits' strokes. The stretch is built into the font
itself, so the page needs no CSS transforms (old Android players) and the
clock's script just writes plain digits.

The font's height (ascender) is exactly the height of the digits and it has no
descender, so a line of these digits with `line-height: normal` (or a
line-height equal to 1.928em) is a box exactly as tall as the digits, with the
baseline at its bottom. Round digits (0, 3, 6, 8, 9) overshoot that box by a
few pixels above and below, as they do in any typeface.

After changing it, rebuild the page: python3 source/build.py
"""
import argparse
import pathlib

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

here = pathlib.Path(__file__).resolve().parent

p = argparse.ArgumentParser()
p.add_argument('source', help="Inter's variable font, Inter[opsz,wght].ttf")
p.add_argument('--out', default=str(here / 'digits.woff2'))
p.add_argument('--weight', type=float, default=280)   # Inter 280 has Helvetica Neue Light's stroke
p.add_argument('--opsz', type=float, default=14)
p.add_argument('--stretch', type=float, default=2.65)  # taller
p.add_argument('--width', type=float, default=0.916)   # narrower
p.add_argument('--cell', type=float, default=0.518)    # each digit's width, in em
p.add_argument('--bar', type=float, default=0.062)     # the 1's stroke, in em before narrowing
args = p.parse_args()

font = TTFont(args.source)
axes = {a.axisTag for a in font['fvar'].axes}
location = {'wght': args.weight}
if 'opsz' in axes:
    location['opsz'] = args.opsz
font = instancer.instantiateVariableFont(font, location, overlap=instancer.OverlapMode.REMOVE)

upm = font['head'].unitsPerEm
cap = font['OS/2'].sCapHeight
top = int(round(cap * args.stretch))
cell = int(round(args.cell * upm))
glyphs = font.getGlyphSet()
cmap = font.getBestCmap()
glyf = font['glyf']
hmtx = font['hmtx']


def redraw(target, source):
    """Draw `source` stretched and narrowed, centred in the cell, into `target`."""
    advance = hmtx[source][0]
    pen = TTGlyphPen(None)
    dx = cell / 2.0 - args.width * advance / 2.0
    outline = DecomposingRecordingPen(glyphs)  # some digits are built from parts
    glyphs[source].draw(outline)
    outline.replay(TransformPen(pen, (args.width, 0, 0, args.stretch, dx, 0)))
    store(target, pen.glyph())


def store(target, glyph):
    glyph.recalcBounds(glyf)
    glyf[target] = glyph
    hmtx[target] = (cell, getattr(glyph, 'xMin', 0))


tabular = {}
for record in font['GSUB'].table.FeatureList.FeatureRecord:
    if record.FeatureTag == 'tnum':
        for index in record.Feature.LookupListIndex:
            for table in font['GSUB'].table.LookupList.Lookup[index].SubTable:
                tabular.update(getattr(table, 'mapping', {}) or {})

for ch in '023456789':
    name = cmap[ord(ch)]
    redraw(name, tabular.get(name, name))
redraw(cmap[ord('-')], cmap[ord('-')])

# The 1: one plain vertical stroke from the baseline to the top of the digits.
half = args.bar * args.width * upm / 2.0
left, right = int(round(cell / 2.0 - half)), int(round(cell / 2.0 + half))
pen = TTGlyphPen(None)
pen.moveTo((left, 0))
pen.lineTo((left, top))
pen.lineTo((right, top))
pen.lineTo((right, 0))
pen.closePath()
store(cmap[ord('1')], pen.glyph())

options = subset.Options()
options.flavor = 'woff2'
options.layout_features = []
options.hinting = False
options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
options.notdef_outline = False
subsetter = subset.Subsetter(options)
subsetter.populate(unicodes=[ord(c) for c in '0123456789-'])
subsetter.subset(font)

# The digits' height is the font's height: no descender, no line gap.
hhea, os2 = font['hhea'], font['OS/2']
hhea.ascent, hhea.descent, hhea.lineGap = top, 0, 0
os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = top, 0, 0
os2.usWinAscent, os2.usWinDescent = top, 0
os2.fsSelection |= 1 << 7  # USE_TYPO_METRICS: every browser uses the same numbers
os2.sCapHeight = top

names = font['name']
for record in list(names.names):
    if record.nameID in (1, 4, 16, 21):
        names.setName('Clock Digits', record.nameID, record.platformID, record.platEncID, record.langID)
    elif record.nameID == 6:
        names.setName('ClockDigits', record.nameID, record.platformID, record.platEncID, record.langID)
    elif record.nameID == 3:
        names.setName('ClockDigits-%d' % args.weight, record.nameID, record.platformID, record.platEncID, record.langID)
    elif record.nameID == 0:
        names.setName(record.toUnicode() + ' Modified for the clock: digits only, stretched.',
                      record.nameID, record.platformID, record.platEncID, record.langID)
if 'STAT' in font:
    del font['STAT']

font.flavor = 'woff2'
font.save(args.out)
print('%s: %d bytes, digits %d units tall (%.3f em), cell %.3f em, the 1 %d units wide' % (
    args.out, pathlib.Path(args.out).stat().st_size, top, top / float(upm), cell / float(upm), right - left))
