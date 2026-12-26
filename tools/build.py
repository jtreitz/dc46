#!/usr/bin/env python3
"""Builds the other formats from dc46.bdf and dc46_square.bdf, for each of the two:

  dc46_gfx.h            for Adafruit GFX and TFT_eSPI
  dc46_u8g2.h           for u8g2
  dc46.ttf              for design tools and the web (needs fontTools: pip install fonttools)
  images/dc46.png       its picture in the README

    python3 tools/build.py
"""
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/jtreitz/dc46'
COPYRIGHT = 'Copyright (c) 2026 Johannes Treitz'
VERSION = '1.0'
FONTS = [('dc46', 'DC46'), ('dc46_square', 'DC46 Square')]     # the BDF's name, and the font's
HEIGHT = 6          # of every character, in pixels
LINE = 8            # from one line to the next
DEGREE = 0xB0


def path(*p):
    return os.path.join(ROOT, *p)


def read_bdf(name):
    """{code: (glyph name, advance, rows)}, the rows as strings of # and ."""
    glyphs, rows, bitmap = {}, [], False
    for line in open(name, encoding='ascii'):
        key, _, value = line.strip().partition(' ')
        if key == 'STARTCHAR':
            glyph = value
        elif key == 'ENCODING':
            code = int(value)
        elif key == 'DWIDTH':
            advance = int(value.split()[0])
        elif key == 'BBX':
            w, h, x, y = map(int, value.split())
            if (h, x, y) != (HEIGHT, 0, 0):
                raise ValueError('%s: every character is %d high, at 0 0' % (glyph, HEIGHT))
        elif key == 'BITMAP':
            rows, bitmap = [], True
        elif key == 'ENDCHAR':
            glyphs[code], bitmap = (glyph, advance, rows), False
        elif bitmap:
            bits = bin(int(key, 16))[2:].zfill(4 * len(key))
            rows.append(bits[:w].replace('1', '#').replace('0', '.'))
    return glyphs


def crop(rows):
    """What's lit, cropped: x and y of its top left corner, its width and height, its bits by row."""
    lit = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == '#'}
    if not lit:
        return 0, 0, 0, 0, ''
    xs, ys = [x for x, _ in lit], [y for _, y in lit]
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    return x0, y0, w, h, ''.join('1' if (x, y) in lit else '0' for y in range(y0, y0 + h) for x in range(x0, x0 + w))


def c_bytes(data):
    return ''.join('  ' + ' '.join('0x%02X,' % b for b in data[i:i + 12]) + '\n' for i in range(0, len(data), 12))


def write_gfx(glyphs, file, font, name):
    """An Adafruit GFX font, 0x20 to 0x7F: its characters are one run of codes, so the degree sign
    is at 0x7F. A character the same as one before it (a small letter, its capital) shares its bits."""
    data, table, ident, stored = [], [], font.replace(' ', ''), {}
    for code in range(0x20, 0x80):
        source = DEGREE if code == 0x7F else code
        _, advance, rows = glyphs.get(source, glyphs[0x20])
        x, y, w, h, bits = crop(rows)
        bits += '0' * (-len(bits) % 8)
        if (w, h, bits) not in stored:
            stored[w, h, bits] = len(data)
            data += [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
        offset = stored[w, h, bits]
        label = 'degree' if code == 0x7F else chr(code) if source in glyphs else chr(code) + ' (none)'
        table.append('  { %4d, %d, %d, %d, %d, %2d }%s // 0x%02X %s' % (
            offset, w, h, advance, x, y - HEIGHT + 1 if w else 0, ' ' if code == 0x7F else ',', code,
            {' ': 'space', '\\': 'backslash'}.get(label, label)))
    with open(name, 'w') as f:
        f.write('// %s %s for Adafruit GFX and TFT_eSPI. %s\n// %s. MIT License, see LICENSE.\n' % (font, VERSION, URL, COPYRIGHT))
        f.write('// Made by tools/build.py from %s.bdf. Include it after the display library.\n' % file)
        f.write('// Small letters are drawn as capitals. The degree sign is "\\177".\n#pragma once\n\n')
        f.write('const uint8_t %sBitmaps[] PROGMEM = {\n' % ident)
        f.write(c_bytes(data))
        f.write('};\n\n// offset, width, height, advance, x, y\nconst GFXglyph %sGlyphs[] PROGMEM = {\n' % ident + '\n'.join(table) + '\n};\n\n')
        f.write('const GFXfont %s PROGMEM = {\n  (uint8_t *)%sBitmaps, (GFXglyph *)%sGlyphs, 0x20, 0x7F, %d };\n' % (ident, ident, ident, LINE))
    return len(data) + 7 * len(table)


def outlines(rows):
    """The lit pixels' outlines, clockwise round what's lit, neighbours joined into one shape."""
    lit = {(x, HEIGHT - 1 - y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == '#'}
    edges = {}
    for x, y in lit:
        for (dx, dy), a, b in (((-1, 0), (x, y), (x, y + 1)), ((0, 1), (x, y + 1), (x + 1, y + 1)),
                               ((1, 0), (x + 1, y + 1), (x + 1, y)), ((0, -1), (x + 1, y), (x, y))):
            if (x + dx, y + dy) not in lit:
                edges.setdefault(a, []).append(b)
    shapes = []
    while edges:
        start = min(edges)
        points, at, way = [], start, None
        while True:
            ends = edges[at]
            # where two pixels touch at a corner, turn right: each keeps its own outline
            right = way and (at[0] + way[1], at[1] - way[0])
            to = right if right in ends else ends[0]
            ends.remove(to)
            if not ends:
                del edges[at]
            step = (to[0] - at[0], to[1] - at[1])
            if step != way:
                points.append(at)
            at, way = to, step
            if at == start and (at not in edges or (at[0] + way[1], at[1] - way[0]) not in edges[at]):
                break
        # the start isn't a corner if the outline runs straight through it
        (ax, ay), (bx, by), (cx, cy) = points[-1], points[0], points[1]
        if (bx - ax) * (cy - by) == (by - ay) * (cx - bx):
            points.pop(0)
        shapes.append(points)
    return shapes


def write_ttf(glyphs, font, name):
    """A TrueType font, a pixel UNIT units: at 8 px (16, 24 ...) its pixels are the screen's."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    UNIT = 128
    shapes, metrics, cmap = {}, {}, {}

    def add(glyph, advance, rows):
        pen = TTGlyphPen(None)
        for points in outlines(rows):
            pen.moveTo(tuple(UNIT * v for v in points[0]))
            for p in points[1:]:
                pen.lineTo(tuple(UNIT * v for v in p))
            pen.closePath()
        shapes[glyph] = pen.glyph()
        shapes[glyph].recalcBounds(None)
        metrics[glyph] = (UNIT * advance, getattr(shapes[glyph], 'xMin', 0))

    add('.notdef', 5, ['####', '#..#', '#..#', '#..#', '#..#', '####'])
    for code, (glyph, advance, rows) in sorted(glyphs.items()):
        add(glyph, advance, rows)
        cmap[code] = glyph
    cmap[0xA0] = 'space'
    fb = FontBuilder(UNIT * LINE, isTTF=True)
    fb.setupGlyphOrder(list(shapes))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(shapes)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=7 * UNIT, descent=-UNIT)
    fb.setupNameTable({
        'copyright': COPYRIGHT, 'familyName': font, 'styleName': 'Regular', 'uniqueFontIdentifier': font + ' ' + VERSION,
        'fullName': font, 'psName': font.replace(' ', '') + '-Regular', 'version': 'Version ' + VERSION, 'vendorURL': URL,
        'licenseDescription': 'MIT License', 'licenseInfoURL': URL + '/blob/main/LICENSE'})
    fb.setupOS2(sTypoAscender=7 * UNIT, sTypoDescender=-UNIT, sTypoLineGap=0, usWinAscent=7 * UNIT, usWinDescent=UNIT,
                sCapHeight=HEIGHT * UNIT, sxHeight=HEIGHT * UNIT, fsType=0, fsSelection=0x40, achVendID='NONE')
    fb.setupPost()
    fb.font['head'].created = fb.font['head'].modified = 3850243200     # fixed, so a build repeats
    fb.font.recalcTimestamp = False
    fb.save(name)


def write_png(glyphs, name):
    """The characters, then a few lines as they'd be on a display 128 pixels wide, enlarged: each
    pixel a square, a thin gap between them."""
    K, DOT, M = 12, 11, 8
    sheet = ['ABCDEFGHIJKLM', 'NOPQRSTUVWXYZ', '0123456789', '!"#$%&\'()*+,', '-./:;<=>?@[\\]', '^_`{|}~\u00b0']
    text = [['THE QUICK BROWN FOX JUMPS', 'OVER THE LAZY DOG.'], ['PACK MY BOX WITH FIVE', 'DOZEN LIQUOR JUGS.'],
            ["GOOD MORNING! IT'S 07:45,", '-3\u00b0 AND SNOWING.']]
    lit = set()

    def write(s, x, y, pitch=None):
        for c in s:
            _, advance, rows = glyphs[ord(c)]
            lit.update((x + i, y + j) for j, row in enumerate(rows) for i, p in enumerate(row) if p == '#')
            x += pitch or advance
        return x

    y = M
    for s in sheet:
        write(s, M, y, 10)
        y += 12
    y += 4
    for lines in text:
        for s in lines:
            if write(s, M, y) - 1 > M + 128:
                raise ValueError('too wide: ' + s)
            y += LINE
        y += 4
    w, h = (128 + 2 * M) * K, (y - 4 - (LINE - HEIGHT) + M) * K
    raw = bytearray()
    for py in range(h):
        raw.append(0)
        for px in range(w):
            on = px % K < DOT and py % K < DOT and (px // K, py // K) in lit
            raw.append(1 if on else 0)

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    with open(name, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0))
                + chunk(b'PLTE', bytes([0, 0, 0, 248, 251, 255])) + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def write_u8g2(glyphs, file, font, name):
    """A u8g2 font: a header of 23 bytes, then for each character its code, its size in bytes and a
    stream of bits, the lowest first: its box and advance, then its pixels as runs of so many dark and
    so many lit, a 1 after a run repeating it."""
    W, H, X, Y, D = 3, 3, 2, 4, 4       # bits for the width, height, x, y (from the baseline) and advance

    def runs(bits, most0, most1):
        out, i = [], 0
        while i < len(bits):
            a = b = 0
            while i < len(bits) and bits[i] == '0' and a < most0:
                a, i = a + 1, i + 1
            while i < len(bits) and bits[i] == '1' and b < most1:
                b, i = b + 1, i + 1
            out.append((a, b))
        return out

    def encode(bits0, bits1):
        out = {}
        for code, (_, advance, rows) in sorted(glyphs.items()):
            x, y, w, h, bits = crop(rows)
            stream = ''

            def put(value, count):
                if not 0 <= value < 1 << count:
                    raise ValueError('too big: %d in %d bits' % (value, count))
                return ''.join(str(value >> i & 1) for i in range(count))
            stream += put(w, W) + put(h, H) + put(x + (1 << X - 1), X)
            stream += put((HEIGHT - y - h if w else 0) + (1 << Y - 1), Y) + put(advance + (1 << D - 1), D)
            last = None
            for run in runs(bits, (1 << bits0) - 1, (1 << bits1) - 1):
                if run == last:
                    stream += '1'
                else:
                    stream += ('0' if last else '') + put(run[0], bits0) + put(run[1], bits1)
                last = run
            stream += '0' if last else ''
            stream += '0' * (-len(stream) % 8)
            body = [int(stream[i:i + 8][::-1], 2) for i in range(0, len(stream), 8)]
            out[code] = [code, len(body) + 2] + body
        return out

    size, bits0, bits1 = min((sum(map(len, encode(a, b).values())), a, b) for a in range(2, 6) for b in range(2, 6))
    chars, at, body = encode(bits0, bits1), {}, []
    for code, data in chars.items():
        at[code] = len(body)
        body += data
    body += [0, 0]
    upper, lower, rest = at[ord('A')], at[min(c for c in at if c >= ord('a'))], len(body)
    head = [len(chars), 0, bits0, bits1, W, H, X, Y, D, 5, HEIGHT, 0, 0, HEIGHT, 0, HEIGHT, 0,
            upper >> 8, upper & 255, lower >> 8, lower & 255, rest >> 8, rest & 255]
    data = head + body + [0, 4, 255, 255, 0, 0]     # and no characters above 255
    with open(name, 'w') as f:
        f.write('// %s %s for u8g2. %s\n// %s. MIT License, see LICENSE.\n' % (font, VERSION, URL, COPYRIGHT))
        f.write('// Made by tools/build.py from %s.bdf. Include it after U8g2lib.h.\n' % file)
        f.write('// Small letters are drawn as capitals. For the degree sign use drawUTF8, or "\\260" with drawStr.\n#pragma once\n\n')
        f.write('const uint8_t %s_u8g2[%d] U8G2_FONT_SECTION("%s_u8g2") = {\n%s};\n' % (file, len(data), file, c_bytes(data)))
    return len(data)


def main():
    for file, font in FONTS:
        glyphs = read_bdf(path(file + '.bdf'))
        print('%s: %d characters' % (font, len(glyphs)))
        print('%s_gfx.h: %d bytes of flash' % (file, write_gfx(glyphs, file, font, path(file + '_gfx.h'))))
        print('%s_u8g2.h: %d bytes of flash' % (file, write_u8g2(glyphs, file, font, path(file + '_u8g2.h'))))
        write_png(glyphs, path('images', file + '.png'))
        print('images/%s.png' % file)
        try:
            write_ttf(glyphs, font, path(file + '.ttf'))
            print('%s.ttf' % file)
        except ImportError:
            print('%s.ttf left as it is: it needs fontTools (pip install fonttools)' % file)


if __name__ == '__main__':
    main()
