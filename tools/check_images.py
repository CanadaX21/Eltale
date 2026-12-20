#!/usr/bin/env python3
"""check_images.py ELF OUT: the pictures against the commands that draw them, before the ROM is written (ninja runs it:
configure.py). A picture may change its size or its format only together with the display list, the record or the code that
loads it (docs/ASSETS.md, "A picture of another size"); the compiler sees no link between the two, and the game would draw
the rest of some other picture, or rows that slant.

It stops the build where a load does not fit the picture it loads:
  - it reads past the picture's end;
  - its rows have another width than the picture's;
  - it reads the bytes in another format or depth than the picture is stored in;
  - it loads a palette from a picture that is none, or a picture from a palette.
In the original ten loads, of eight pictures, are so. They are the game's own; tools/asset_constraints.tsv gives the reasons, and
they pass.
If you mean one of yours, `.venv/bin/python3 tools/asset_catalogue.py accept` adds it there.

Every load that tools/asset_catalogue.py can read is checked: the display lists', the records' that give a picture its size,
and the load macros of the game's C. What it cannot read it does not judge: a load whose address or size is worked out while
the game runs. Display lists kept as raw words (RawGfx), which nothing is known to draw, are left out.

It also notes, without stopping, where a picture that changed its size has rows that nothing loads."""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_catalogue as ac            # noqa: E402


def shape(a):
    return '%s (%s in the C) is %d x %d, %s %d-bit' % (a['file'], (a['names'] or [a['link_symbol']])[0], a['width'], a['height'], a['fmt'], a['bits'])


def user(r):
    """who loads it, as a place to go to"""
    f = ac.source_file(r['object'])
    if r['by'] == 'list':
        return 'the display list %s (%s)' % (r['symbol'], f)
    return '%s (%s)' % (r['symbol'], f)


def says(a, what, value, r):
    """a fault in words: the picture, the load, and what does not fit"""
    if what == 'reads-past-end':
        return '%s: %s loads 0x%X bytes more than it has' % (shape(a), user(r), int(value, 16))
    if what == 'row-width':
        n = int(value.split()[0])
        own = max(1, a['width'] * a['bits'] // 8)
        return '%s, %d bytes a row: %s loads it in rows of %d bytes' % (shape(a), own, user(r), n)
    if what == 'drawn-as':
        return '%s: %s loads it as %s' % (shape(a), user(r), value)
    if what == 'tlut-past-end':
        return '%s: %s loads 0x%X bytes of colours more than it has' % (shape(a), user(r), int(value, 16))
    if what == 'tlut-from-texture':
        return '%s: %s loads it as a palette' % (shape(a), user(r))
    return '%s, a palette: %s loads it as a picture' % (shape(a), user(r))


def faults(c, accepted):
    """([what stops the build], [what is only said]): `c` a Catalogue that has run and has its identities"""
    c.refs = [r for r in c.refs if not r.get('raw')]
    known = {(f[0], f[1], f[2]) for f in accepted}
    found = [k for k in c.find_constraints() if k not in known]
    by = collections.defaultdict(list)
    for r in c.refs:
        by[r['asset'].get('id')].append(r)
    bad, wrong, everything = [], set(), c.refs
    for key in sorted(found):
        for r in by[key[0]]:
            c.refs = [r]
            if key in c.find_constraints() and r['asset'].get('file'):
                bad.append(says(r['asset'], key[1], key[2], r))
                wrong.add(key[0])
    c.refs = everything
    notes = []
    for a in c.assets:
        if a['coverage'] == 'typed' and a['kind'] == 'texture' and a['size'] > a['orig_size'] and a['id'] not in wrong:
            ends = [r['offset'] + r['size'] for r in by[a['id']] if r['by'] == 'list']
            row = a['width'] * a['bits'] // 8
            if ends and row and max(ends) < a['size']:
                notes.append('%s: nothing loads its rows from %d on' % (shape(a), max(ends) // row))
    return bad, notes


def neighbours(c):
    """the original's loads that read past their picture's end, where what lies there is not the original's any more: they show a
    piece of it, as they always did"""
    c.find_constraints()
    out = []
    for a, r, past in c.past_reads:
        if a['size'] == a['orig_size'] and not r.get('raw'):
            at = a['orig_rom'] + a['orig_size']
            if c.elf.read(c.secidx[a['out']], a['vma'] + a['size'], past) != c.rom[at:at + past]:
                out.append('%s reads 0x%X bytes past the end of %s, as in the original, and what lies there has changed: it shows '
                           'there too' % (user(r), past, a['file']))
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    import record_catalogue
    c = ac.Catalogue(argv[0], os.path.splitext(argv[0])[0] + '.map').run()
    c.identify(ac.read_registry(), ac.read_mark())
    c.geometry = record_catalogue.records(c)['geometry']
    bad, notes = faults(c, ac.read_rows(ac.CONSTRAINTS, 5))
    for n in notes + neighbours(c):
        print('check_images: note: ' + n)
    for b in bad[:20]:
        print('FAIL check_images: ' + b)
    if bad:
        print('check_images: %d load(s) do not fit the picture they load. Change the picture and what loads it together '
              '(docs/ASSETS.md, "A picture of another size")%s' % (len(bad), ' (%d more)' % (len(bad) - 20) if len(bad) > 20 else ''))
        return 1
    with open(argv[1], 'w', encoding='utf-8') as f:
        f.write('OK: %d pictures and palettes, %d uses\n' % (len(c.assets), len(c.refs)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
