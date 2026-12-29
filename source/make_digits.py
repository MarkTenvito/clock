"""Make source/digits.woff2: the clock's tall, narrow digits.

    pip install fonttools brotli skia-pathops
    python3 source/make_digits.py "path/to/SofiaSansExtraCondensed[wght].ttf"

The source font is Sofia Sans Extra Condensed's variable font (SIL Open Font
License, see sofia-sans-LICENSE.txt), from
https://github.com/lettersoup/Sofia-Sans or Google Fonts.

The look follows the iPhone lock-screen clock (iOS 26): tall, narrow digits
with straight sides and an even, medium stroke. Sofia Sans Extra Condensed is
already narrow and straight-sided, so it only needs drawing 1.84 times taller.
Every digit sits in a cell of the same width so the time never jumps about.
The 1 is drawn here: a stroke as wide as the other digits' strokes, with a
short flag at the top and no foot (--one bar for a plain stroke). The stretch
is built into the font itself, so the page needs no CSS transforms (old
Android players) and the clock's script just writes plain digits.

The font's height (ascender) is exactly the height of the digits and it has no
descender, so a line of these digits with `line-height: normal` (or a
line-height equal to 1.2050em) is a box exactly as tall as the digits, with the
baseline at its bottom. Round digits (0, 3, 6, 8, 9) overshoot that box by a
few pixels above and below, as they do in any typeface.

History, 17 Dec 2026: Inter at weight 280 stretched 2.65 (a Helvetica Neue
Light treatment) was too long, too thin and looked pulled; Inter at weight
380/230 stretched 1.75 came next; then this, after the iPhone's clock.

After changing it, rebuild the page: python3 source/build.py
"""
import argparse
import pathlib

from fontTools import subset
from fontTools.pens.basePen import BasePen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer

here = pathlib.Path(__file__).resolve().parent

p = argparse.ArgumentParser()
p.add_argument('source', help="a variable font with a weight axis, e.g. SofiaSansExtraCondensed[wght].ttf")
p.add_argument('--out', default=str(here / 'digits.woff2'))
p.add_argument('--weight', type=float, default=545)    # the upright strokes
p.add_argument('--weight-y', type=float, default=300)  # the across strokes (tops and bottoms), before stretching
p.add_argument('--opsz', type=float, default=14)       # used if the font has an optical size axis
p.add_argument('--axis', action='append', default=[])  # other axes, e.g. --axis wdth=75
p.add_argument('--stretch', type=float, default=1.84)  # taller
p.add_argument('--width', type=float, default=1.0)     # narrower (below 1) or wider
p.add_argument('--cell', type=float, default=0.405)    # each digit's width, in em
p.add_argument('--bar', type=float, default=None)      # the 1's stroke, in em before narrowing (default: the 0's side stroke)
p.add_argument('--one', choices=['bar', 'flag', 'font'], default='flag')  # the 1: a plain stroke, a stroke with a flag (no foot), or the font's own
args = p.parse_args()


def instance(weight):
    """The font at one weight, with every glyph's points kept as they are, so two weights line up point for point."""
    source = TTFont(args.source)
    location = {'wght': weight}
    if 'opsz' in {a.axisTag for a in source['fvar'].axes}:
        location['opsz'] = args.opsz
    for setting in args.axis:
        tag, value = setting.split('=')
        location[tag] = float(value)
    return instancer.instantiateVariableFont(source, location)


# Stretching a font makes its across strokes thicker by the same factor, which
# looks pulled. So the upright strokes come from one weight (--weight) and the
# across strokes from a lighter one (--weight-y): every point takes its x from
# the first and its y from the second. Stretched, the two then match, and the
# digits look drawn tall rather than pulled.
font = instance(args.weight)
yfont = instance(args.weight_y) if args.weight_y != args.weight else font

upm = font['head'].unitsPerEm
cell = int(round(args.cell * upm))
glyphs = font.getGlyphSet()
yglyphs = yfont.getGlyphSet()
cmap = font.getBestCmap()
glyf = font['glyf']
hmtx = font['hmtx']

tabular = {}
if 'GSUB' in font:
    for record in font['GSUB'].table.FeatureList.FeatureRecord:
        if record.FeatureTag == 'tnum':
            for index in record.Feature.LookupListIndex:
                for table in font['GSUB'].table.LookupList.Lookup[index].SubTable:
                    tabular.update(getattr(table, 'mapping', {}) or {})


def digit(ch):
    name = cmap[ord(ch)]
    return tabular.get(name, name)


def outline(glyphset, name):
    recording = DecomposingRecordingPen(glyphset)  # some digits are built from parts
    glyphset[name].draw(recording)
    return recording.value


class Lines(BasePen):
    """An outline as straight lines (curves cut into short pieces), for measuring."""
    def __init__(self, glyphset):
        BasePen.__init__(self, glyphset)
        self.segments = []
    def _moveTo(self, pt):
        self.start = self.last = pt
    def _lineTo(self, pt):
        self.segments.append((self.last, pt))
        self.last = pt
    def _qCurveToOne(self, p1, p2):
        p0 = self.last
        for i in range(1, 17):
            t = i / 16.0
            self._lineTo(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                          (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    def _curveToOne(self, p1, p2, p3):
        p0 = self.last
        for i in range(1, 17):
            t = i / 16.0
            a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
            self._lineTo((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    def _closePath(self):
        if self.last != self.start:
            self._lineTo(self.start)


def crossings(glyphset, name, y):
    pen = Lines(glyphset)
    glyphset[name].draw(pen)
    xs = []
    for (x0, y0), (x1, y1) in pen.segments:
        if (y0 <= y < y1) or (y1 <= y < y0):
            xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
    return sorted(xs)


# How tall the digits are: the top of the 7, which is flat.
figure = max(pt[1] for op, pts in outline(yglyphs, digit('7')) for pt in pts if pt is not None)
top = int(round(figure * args.stretch))


def redraw(target, source):
    """Draw `source` stretched, centred in the cell, into `target`."""
    advance = hmtx[source][0]
    steps = outline(glyphs, source)
    if yfont is not font:
        across = outline(yglyphs, source)
        assert [(op, len(pts)) for op, pts in steps] == [(op, len(pts)) for op, pts in across], source
        steps = [(op, tuple(None if a is None else (a[0], b[1]) for a, b in zip(pts, other)))
                 for (op, pts), (_, other) in zip(steps, across)]
    pen = TTGlyphPen(None)
    dx = cell / 2.0 - args.width * advance / 2.0
    drawing = TransformPen(pen, (args.width, 0, 0, args.stretch, dx, 0))
    for op, pts in steps:
        getattr(drawing, op)(*pts)
    store(target, pen.glyph())


def store(target, glyph):
    glyph.recalcBounds(glyf)
    glyf[target] = glyph
    hmtx[target] = (cell, getattr(glyph, 'xMin', 0))


# The 1's stroke: as wide as the side of the 0 at half height (measured
# before anything is redrawn).
xs = crossings(glyphs, digit('0'), figure / 2.0)
stem = args.bar * upm if args.bar is not None else xs[1] - xs[0]

for ch in '023456789':
    redraw(cmap[ord(ch)], digit(ch))
redraw(cmap[ord('-')], cmap[ord('-')])

if args.one == 'font':
    redraw(cmap[ord('1')], digit('1'))
else:
    # The 1: a vertical stroke from the baseline to the top of the digits, as
    # wide as the other digits' strokes. With --one flag it has a short flag
    # angled down to the left at the top, and no foot.
    s = stem * args.width
    flag, drop, cut = (1.3 * s, 1.1 * s, 0.75 * s) if args.one == 'flag' else (0, 0, 0)
    left = cell / 2.0 - (s - flag) / 2.0  # the ink, flag included, centred in the cell
    right = left + s
    points = [(left, 0)]
    if flag:
        points += [(left, top - drop - cut + drop), (left - flag, top - drop - cut), (left - flag, top - drop)]
    points += [(left, top), (right, top), (right, 0)]
    pen = TTGlyphPen(None)
    pen.moveTo(tuple(int(round(v)) for v in points[0]))
    for pt in points[1:]:
        pen.lineTo(tuple(int(round(v)) for v in pt))
    pen.closePath()
    store(cmap[ord('1')], pen.glyph())

removeOverlaps(font, [cmap[ord(c)] for c in '0123456789-'], removeHinting=True)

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
print('%s: %d bytes, digits %d units tall (%.4f em), cell %.3f em, stroke %d units' % (
    args.out, pathlib.Path(args.out).stat().st_size, top, top / float(upm), cell / float(upm), stem * args.width))
