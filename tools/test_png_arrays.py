#!/usr/bin/env python3
"""test_png_arrays.py: the PNG-backed arrays' build step and wiring, each check shown (docs/ASSETS.md).

    .venv/bin/python3 tools/test_png_arrays.py   (from the repository's root, after ./configure and a build of the
                                                 original ROM; the build's Python: PyYAML reads the configuration)

1. The original's bytes: for every records file with PNG-backed arrays (`TYPE NAME[] = NAME_PNG;   /* FILE */`),
   tools/png_arrays.py gives each array exactly the original ROM's bytes at the address symbol_addrs.txt gives it, and
   a second run writes the same text and leaves the header untouched (deterministic; rewritten only on a change).
2. The build's wiring (build.ninja): the header is built from the records file with each PNG as an input; no PNG of
   an array is an image object of its own; a records file a C file includes is no unit of its own.
3. Its stops, each on a copy in a temporary folder: a picture that is no palette image for a ci4 array, a TYPE it
   does not fill, a macro naming another array, a file with no PNG-backed array, bytes that are not a whole number
   of the TYPE, a PNG that is not there, a file name with no format, a picture that is not whole rows of an array
   of rows (TYPE NAME[][N]).
Exit 0 when every check holds and every fault stops it."""
import os
import re
import shutil
import struct
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asset_catalogue as ac  # noqa: E402
import asset_files  # noqa: E402
import png_arrays  # noqa: E402

LINE = png_arrays.LINE


def png(path, width, height, rows, palette=None):
    """a minimal PNG: a palette image (colour type 3, 8 bits) when palette is given, else RGB"""
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    ctype = 3 if palette else 2
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    body = chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, ctype, 0, 0, 0))
    if palette:
        body += chunk(b'PLTE', b''.join(bytes(c) for c in palette))
    body += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + body)


def stops(src, expect):
    """png_arrays.py on src: (stopped with a message holding expect, the message)"""
    out = os.path.join(os.path.dirname(src), 'out.h')
    try:
        png_arrays.main(src, out)
    except SystemExit as ex:
        return expect in str(ex), str(ex)
    return False, 'it did not stop'


def main():
    results = []
    cfg = {t['name']: t for t in ac.read_config()}
    symaddrs = ac.read_symbol_addrs()
    rom = open(ac.BASEROM, 'rb').read()
    sources = []
    for root, dirs, files in asset_files.walk_listed('assets'):
        for f in sorted(files):
            if f.endswith('.inc.c'):
                p = os.path.join(root, f)
                if LINE.search(open(p, encoding='utf-8').read()):
                    sources.append(p)
    results.append(('records files with PNG-backed arrays', bool(sources), ', '.join(sources) or 'none'))
    ninja = re.sub(r'\$\n\s*', '', open('build.ninja', encoding='utf-8').read())     # ninja's wrapped lines joined
    for src in sorted(sources):
        stem = os.path.basename(src).split('.')[0]
        header = 'build/include/png/%s.h' % stem
        # 1. the original's bytes, and a second run
        text = open(header, encoding='utf-8').read()
        top = next(t for t in cfg.values() for s in t['subs'] if s[3] and s[3].split('/')[-1] == stem)
        defs = dict(re.findall(r'#define (\w+)_PNG \{ \\\n(.*?) \\\n\}', text, re.S))
        arrays = png_arrays.arrays(open(src, encoding='utf-8').read(), src)
        bad = []
        for typ, name, fname, rows in arrays:
            vals = [int(v, 16) for v in re.findall(r'0x([0-9A-F]+)', defs.get(name, ''))]
            k = png_arrays.ELEMENT[typ]
            data = b''.join(v.to_bytes(k, 'big') for v in vals)
            addr = symaddrs[name][0]
            off = top['start'] + addr - top['vram']
            if not data or data != rom[off:off + len(data)]:
                bad.append(name)
        results.append(('%s: %d arrays, each the original ROM\'s bytes' % (header, len(arrays)), not bad, bad))
        before = os.stat(header).st_mtime_ns
        png_arrays.main(src, header)
        results.append(('%s: a second run, the same text and the header untouched' % header,
                        open(header, encoding='utf-8').read() == text and os.stat(header).st_mtime_ns == before, ''))
        # 2. the wiring
        rule = re.search(r'^build %s: png_arrays %s \| (.*)$' % (re.escape(header), re.escape(src)), ninja, re.M)
        pngs = [os.path.join(os.path.dirname(src), f) for _, _, f, _ in arrays]
        results.append(('%s: built from the records file, its PNGs its inputs' % header,
                        bool(rule) and all(p in rule.group(1).split() for p in pngs), rule.group(0)[:80] if rule else ''))
        objs = [p for p in pngs if ('build/%s.o' % p) in ninja or ('build/%s.j' % p) in ninja]
        results.append(('%s: no array\'s PNG an image object' % src, not objs, objs[:3]))
        if open(src, encoding='utf-8').read().startswith('/* included by src/'):
            results.append(('%s: included, no unit of its own' % src, ('build/%s.o' % src) not in ninja, ''))
    # 3. the stops, on a copy
    src = next(s for s in sources if any(f.endswith('.ci4.png') for _, _, f, _ in
                                         png_arrays.arrays(open(s, encoding='utf-8').read(), s)))   # one with a ci4 array
    arrays = png_arrays.arrays(open(src, encoding='utf-8').read(), src)
    ci4 = next((n, f) for t, n, f, r in arrays if f.endswith('.ci4.png'))
    tmp = tempfile.mkdtemp(prefix='test_png_arrays_')
    try:
        def copy(text=None):
            d = tempfile.mkdtemp(dir=tmp)
            for _, _, f, _ in arrays:
                shutil.copy(os.path.join(os.path.dirname(src), f), d)
            p = os.path.join(d, os.path.basename(src))
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text if text is not None else open(src, encoding='utf-8').read())
            return p
        line = next(m.group(0) for m in LINE.finditer(open(src, encoding='utf-8').read()) if m.group(2) == ci4[0])
        p = copy()
        w, h = png_arrays.image_converter.load_png(os.path.join(os.path.dirname(src), ci4[1]))[:2]
        png(os.path.join(os.path.dirname(p), ci4[1]), w, h, [[0, 0, 0] * w for _ in range(h)])
        results.append(('a picture that is no palette image, for a ci4 array',) + stops(p, 'not a palette image'))
        one = lambda new: copy(open(src, encoding='utf-8').read().replace(line, new))
        results.append(('a TYPE it does not fill (s16)',) + stops(one(line.replace(line.split()[0], 's16', 1)),
                                                                  'is u8, u16, u32 or u64'))
        results.append(('a macro naming another array',) + stops(one(line.replace('%s_PNG' % ci4[0], 'gOther_PNG')),
                                                                 'is initialized with'))
        results.append(('a file with no PNG-backed array',) + stops(copy('/* nothing */\n'), 'no PNG-backed array'))
        p = copy('u16 gOdd[] = gOdd_PNG;   /* Odd.ci4.png */\n')
        png(os.path.join(os.path.dirname(p), 'Odd.ci4.png'), 2, 1, [[1, 2]], palette=[(0, 0, 0)] * 16)
        results.append(('bytes that are not a whole number of the TYPE (one byte, u16)',)
                       + stops(p, 'are not a whole number of u16'))
        p = copy()
        os.remove(os.path.join(os.path.dirname(p), ci4[1]))
        results.append(('a PNG that is not there',) + stops(p, ci4[1]))
        # rows: an array of N-element rows takes a picture of whole rows only
        p = copy('u8 gRows[][3] = gRows_PNG;   /* Rows.i8.png */\n')
        png(os.path.join(os.path.dirname(p), 'Rows.i8.png'), 2, 2, [[9, 9, 9] * 2 for _ in range(2)])
        results.append(('a picture that is not whole rows of an array of rows (4 bytes, rows of 3)',)
                       + stops(p, 'are not whole rows of 3 u8'))
        results.append(('a file name with no format',) + stops(one(line.replace(ci4[1], 'NoFormat.png')),
                                                             'no format in its name'))
    finally:
        shutil.rmtree(tmp)
    for name, ok, got in results:
        print('%-6s %s%s' % ('ok' if ok else 'FAIL', name, '' if ok else ' (%s)' % (got,)))
    bad = [r for r in results if not r[1]]
    print('%d checks, %d failed' % (len(results), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
