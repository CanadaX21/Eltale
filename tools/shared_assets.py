#!/usr/bin/env python3
"""shared_assets.py: which maps use each record of the shared world blocks, read from the project's own typed sources.

    python3 tools/shared_assets.py . OUT.tsv        (after ./configure: it reads the generated files in assets/)

The shared blocks (gameplay_common, interiors_common, field_shared, region_0 to region_5) and segment 1 are built from
typed sources: each record is a symbol of its block in symbol_addrs.txt. Who uses a record:
  - a map, when one of its generated files (assets/map_NN/) names it;
  - main's code, when a C file under src/ names it (main:FILE: the code reads it, e.g. DrawMapObjects reads
    gMapObjectAnims, DrawMapTranslucent the scrolling textures, for whichever map is loaded);
  - a sky, when gSkyRecords' row (src/world/map_tables.c) names one of segment 1's lists;
  - and whatever uses a record of the block uses what that record's own initializer names (a list names the textures
    and vertex runs it draws; in a unit of records, each record's initializer names the records it points to), so a
    map uses everything its records lead to, and nothing a neighbouring record in the same file leads to.
Writes one row per record: block, name, offset in the block, size (when symbol_addrs.txt states it), who uses it, and
the records of the block whose initializers name it. A record nothing uses says so; an address the code builds as a
number, not a name, would not show (the project has none into these blocks). Standard library only."""
import collections
import itertools
import os
import re
import sys

import asset_files

ROOT, OUT = sys.argv[1], sys.argv[2]
BLOCKS = ['gameplay_common', 'interiors_common', 'field_shared'] + ['region_%d' % i for i in range(6)] + ['segment1_gfx']
syms = collections.OrderedDict()           # name -> (block, address, size or None)
for l in open(os.path.join(ROOT, 'symbol_addrs.txt'), encoding='utf-8'):
    m = re.match(r'\s*(\w+)\s*=\s*0x([0-9A-Fa-f]+);.*\bsegment:(\w+)', l)
    # the block's own records state a size or are lists (type:Gfx); a name of another segment declared in the
    # block's scope (defined elsewhere: gSkyTexture, gGameplayCommonTex_063B0 in field_shared) states neither
    if m and m.group(3) in BLOCKS and (re.search(r'\bsize:', l) or 'type:Gfx' in l):
        z = re.search(r'\bsize:0x([0-9A-Fa-f]+)', l)
        syms.setdefault(m.group(1), (m.group(3), int(m.group(2), 16), int(z.group(1), 16) if z else None))
y = open(os.path.join(ROOT, 'eltail.jp.yaml'), encoding='utf-8').read()
base = {}
for b in BLOCKS:
    m = re.search(r'^  - name: %s\b.*\n(?:    .*\n)*?    vram: (0x[0-9A-Fa-f]+)' % b, y, re.M)
    base[b] = int(m.group(1), 16)
names = set(syms)
WORD = re.compile(r'\b(g[A-Z]\w+|D_1[0-9A-F]{6})\b')
DEF = re.compile(r'^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\[[^\]\n]*\]\s*=\s*\{', re.M)


def read(path):
    try:
        return re.sub(r'/\*.*?\*/', ' ', open(path, encoding='utf-8', errors='replace').read(), flags=re.S)
    except OSError:
        return ''


direct = collections.defaultdict(set)      # record -> the maps / skies / main files naming it
edges = collections.defaultdict(set)       # record -> the block records its own initializer names
for d, group in itertools.groupby(sorted(asset_files.read(ROOT), key=lambda f: f.segment), lambda f: f.segment):
    for f in sorted(x.path for x in group):
        if not f.endswith('.inc.c'):
            continue
        text = read(os.path.join(ROOT, 'assets', f))
        if re.fullmatch(r'map_\d\d', d):
            for n in set(WORD.findall(text)) & names:
                direct[n].add(d)
        elif d in BLOCKS:
            defs = list(DEF.finditer(text))
            for i, m in enumerate(defs):        # each record's initializer, to the next record's definition
                body = text[m.end():defs[i + 1].start() if i + 1 < len(defs) else len(text)]
                if m.group(1) in names:
                    edges[m.group(1)] |= (set(WORD.findall(body)) & names) - {m.group(1)}
for dp, _, fs in os.walk(os.path.join(ROOT, 'src')):
    for f in fs:
        if f.endswith('.c'):
            for n in set(WORD.findall(read(os.path.join(dp, f)))) & names:
                direct[n].add('main:' + f)
sky = read(os.path.join(ROOT, 'src', 'world', 'map_tables.c'))
for m in re.finditer(r'\{\s*(sky_\d)_ROM_START,\s*(\w+)\s*\}', sky):
    if m.group(2) in names:
        direct[m.group(2)].add(m.group(1))
users = {n: set(direct[n]) for n in names}
changed = True
while changed:                               # a record's users use what its initializer names
    changed = False
    for a in names:
        for b in edges[a]:
            if not users[a] <= users[b]:
                users[b] |= users[a]
                changed = True
named_by = collections.defaultdict(set)
for a in names:
    for b in edges[a]:
        named_by[b].add(a)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('block\tname\toffset\tsize\tused by\tnamed by the block\'s records\n')
    for n, (b, a, z) in sorted(syms.items(), key=lambda kv: (BLOCKS.index(kv[1][0]), kv[1][1])):
        f.write('%s\t%s\t0x%05X\t%s\t%s\t%s\n' % (b, n, a - base[b], '0x%X' % z if z else '',
                                                ' '.join(sorted(users[n])) or '(none: no map, sky or main code names it)',
                                                ' '.join(sorted(named_by[n]))))
counts = collections.Counter(syms[n][0] for n in names)
unused = collections.Counter(syms[n][0] for n in names if not users[n])
print('shared_assets: %d records in %d blocks; %d used by nothing found (%s)' % (
    len(names), len(counts), sum(unused.values()), ', '.join('%s %d' % kv for kv in sorted(unused.items())) or 'none'))
