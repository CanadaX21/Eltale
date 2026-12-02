#!/usr/bin/env python3
"""The game's RAM layout from its one definition, tools/memory_layout.tsv (docs/MEMORY.md).

Each row of the definition is a RAM region:
  region    its name (ram_<region> is its start in the link)
  start     a fixed address, or "after <segment>": that segment's RAM end rounded up to 16 bytes
  size      a buffer's size in bytes, or "-" when its occupants give its extent
  bound     what the region must end at or below: a symbol, an address, another region (that region's start), or "-"
  occupants the yaml segments linked into it (globs allowed), which share it one at a time; "-" for a plain buffer
  symbols   the names the game's code uses for its start, or "-"
  managed   yes: this tool places the region (the linker script's addresses for "after" starts, the code's names, the
            link-time asserts); no: the build places it elsewhere (the yaml, the symbol files, configure.py) and this
            tool only checks the link against the definition
  live      the game modes in which the region holds what the game is using (boot, title, intro, field, town,
            encounter, boss, menu, ending, epilogue, credits; "always")
  loader    what fills it
  notes     what it is

The build reads the definition through this tool, so an address is stated once:
  memory_layout.py rewrite eltail.ld   (./configure) each occupant of a managed region that follows a segment linked at
                                       ALIGN(<segment>_VRAM_END, 16)
  memory_layout.py ld memory_layout.ld (ninja, before the link) the fragment, last on the link line: each managed
                                       region's start, the code's names for it, and the asserts (each occupant at its
                                       region's start; its loaded bytes and its RAM end at or below the bound); it stops
                                       when the linker script does not match the definition (./configure again)
  memory_layout.py check MAP [OK]      (ninja, after the link) every region, managed or not, against the link map: the
                                       occupants at its start, its extent within its bound, its names at its start, and
                                       no two regions live in the same mode overlapping (the Start menu counted live
                                       with the field's states); and no name inside a managed region fixed by a
                                       number in a link file, or by an offset from the start of a region that holds
                                       linked segments; writes OK when all hold
  memory_layout.py table               the regions as the link places them (MAP optional)
The yaml's vram stays the address each segment's records are extracted and named at in the original ROM; the link
address comes from here. In the original layout every start equals the yaml's vram, which the byte gate proves.
"""
import fnmatch
import re
import sys

DEF = 'tools/memory_layout.tsv'
YAML = 'eltail.jp.yaml'
COLUMNS = ['region', 'start', 'size', 'bound', 'occupants', 'symbols', 'managed', 'live', 'loader', 'notes']
MODES = {'always', 'game', 'boot', 'title', 'intro', 'field', 'town', 'encounter', 'boss', 'menu', 'ending', 'epilogue',
         'credits'}
GAME = MODES - {'always', 'game', 'boot'}          # `game`: every mode but boot (the Controller Pak manager's phase)
FIELD_STATES = {'field', 'town', 'encounter', 'boss'}   # the Start menu opens over these


def fail(msg):
    raise SystemExit('memory_layout.py: ' + msg)


def segments():
    """the yaml's top-level segment names in ROM order, with the vram each gives"""
    out, cur = [], None
    for line in open(YAML, encoding='utf-8'):
        m = re.match(r'^  - name:\s*(\w+)', line)
        if m:
            cur = [m.group(1), None]
            out.append(cur)
            continue
        m = re.match(r'^    vram:\s*(0x[0-9A-Fa-f]+)', line)
        if m and cur is not None and cur[1] is None:
            cur[1] = int(m.group(1), 16)
    return out


def load():
    rows, names = [], set()
    with open(DEF, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'):
                continue
            cols = line.split('\t')
            if cols == COLUMNS:
                continue
            if len(cols) != len(COLUMNS):
                fail('%s line %d: %d columns, %d expected (%s)' % (DEF, n, len(cols), len(COLUMNS), ', '.join(COLUMNS)))
            r = dict(zip(COLUMNS, cols))
            r['line'] = n
            if not re.fullmatch(r'[a-z][a-z0-9_]*', r['region']) or r['region'] in names:
                fail('%s line %d: region name %r is not a new lower-case name' % (DEF, n, r['region']))
            names.add(r['region'])
            if r['managed'] not in ('yes', 'no'):
                fail('%s line %d: managed is %r, not yes or no' % (DEF, n, r['managed']))
            r['modes'] = set(r['live'].split(','))
            if not r['modes'] <= MODES:
                fail('%s line %d: unknown mode(s) %s' % (DEF, n, ', '.join(sorted(r['modes'] - MODES))))
            if 'game' in r['modes']:
                r['modes'] = (r['modes'] - {'game'}) | GAME
            rows.append(r)
    segs = segments()
    seg_names = [s[0] for s in segs]
    vram = dict(segs)
    for r in rows:
        occ = []
        for pat in r['occupants'].split():
            if pat == '-':
                continue
            hit = [s for s in seg_names if fnmatch.fnmatchcase(s, pat)]
            if not hit:
                fail('region %s: no segment of the yaml matches %r' % (r['region'], pat))
            occ += [s for s in hit if s not in occ]
        r['occ'] = occ
        names = [s for s in r['symbols'].split() if s != '-']
        r['checks'] = [s[6:] for s in names if s.startswith('check:')]      # defined elsewhere: only checked here
        r['syms'] = [s for s in names if not s.startswith('check:')]        # a managed region's: defined here
        m = re.fullmatch(r'rom (\w+)', r['size'])
        if m:
            if m.group(1) not in seg_names or r['managed'] == 'yes':
                fail('region %s: size "rom <segment>" needs a yaml segment, and only a region checked here' % r['region'])
            r['size_seg'], r['bytes'] = m.group(1), None
        else:
            r['bytes'] = int(r['size'], 0) if r['size'] != '-' else None
        if not occ and r['bytes'] is None and 'size_seg' not in r:
            fail('region %s: neither occupants nor a size' % r['region'])
        s = r['start']
        m = re.fullmatch(r'at (\w+)', s)
        if m:
            if r['managed'] == 'yes':
                fail('region %s: a managed region starts at an address or after a segment, not at a symbol' % r['region'])
            r['at'] = m.group(1)
        elif re.fullmatch(r'0x[0-9A-Fa-f]{8}', s):
            r['fixed'] = int(s, 16)
            for o in occ:
                if vram.get(o) != r['fixed']:
                    fail('region %s starts at %s but segment %s has yaml vram %s' % (
                        r['region'], s, o, hex(vram[o]) if vram.get(o) is not None else 'none'))
        else:
            m = re.fullmatch(r'after (\w+)', s)
            if not m or m.group(1) not in seg_names:
                fail('region %s: start %r is not an address, "after <segment>" or "at <symbol>"' % (r['region'], s))
            r['after'] = m.group(1)
            if occ and seg_names.index(r['after']) > min(seg_names.index(o) for o in occ):
                fail('region %s follows %s, which the linker script places after its occupants' % (r['region'], r['after']))
    by = {r['region']: r for r in rows}
    for r in rows:
        if r['bound'] in by and by[r['bound']]['managed'] != 'yes' and r['managed'] == 'yes':
            fail('region %s is bounded by %s, which is not managed here: name its symbol instead' % (r['region'], r['bound']))
    return rows


def start_expr(r):
    return '0x%08X' % r['fixed'] if 'fixed' in r else 'ALIGN(%s_VRAM_END, 16)' % r['after']


def bound_expr(r, by):
    b = r['bound']
    return 'ram_' + b if b in by else b


def section_pat(o):
    return re.compile(r'(\n\s*\.%s )(0x[0-9A-Fa-f]+|ALIGN\(\w+_VRAM_END, 16\)|\w+)( :)' % re.escape(o))


def cmd_rewrite(path):
    rows = load()
    ld = open(path, encoding='utf-8').read()
    changed = 0
    for r in rows:
        if r['managed'] != 'yes' or 'after' not in r:
            continue
        want = start_expr(r)
        for o in r['occ']:
            m = section_pat(o).search(ld)
            if not m:
                fail('%s: no section line for %s' % (path, o))
            if m.group(2) != want:
                ld = ld[:m.start()] + m.group(1) + want + m.group(3) + ld[m.end():]
                changed += 1
    if changed:
        open(path, 'w', encoding='utf-8').write(ld)
    print('memory_layout.py: %s: %d section address(es) set from %s' % (path, changed, DEF))


def cmd_ld(path, ldscript='eltail.ld'):
    rows = load()
    by = {r['region']: r for r in rows}
    ld = open(ldscript, encoding='utf-8').read()
    for r in rows:                      # the linker script must be the one ./configure made from this definition
        if r['managed'] != 'yes':
            continue
        for o in r['occ']:
            m = section_pat(o).search(ld)
            want = start_expr(r) if 'after' in r else None
            if not m or (want and m.group(2) != want) or (not want and m.group(2).upper() != ('0X%08X' % r['fixed'])):
                fail('%s does not link %s where %s says (%s): run ./configure' % (ldscript, o, DEF, start_expr(r)))
    out = ['/* Generated by tools/memory_layout.py from tools/memory_layout.tsv (docs/MEMORY.md): edit the definition, not',
           '   this file. Each managed region\'s start, the names the code uses for it, and the asserts that keep every',
           '   occupant at its region\'s start and below its bound. */', '']
    for r in rows:
        if r['managed'] != 'yes':
            continue
        reg, bound = r['region'], bound_expr(r, by)
        out.append('/* %s: %s */' % (reg, r['notes']))
        out.append('ram_%s = %s;' % (reg, start_expr(r)))
        for s in r['syms']:
            out.append('%s = ram_%s;' % (s, reg))
        if r['bytes'] is not None and bound != '-':
            out.append('ASSERT(ram_%s + 0x%X <= %s, "%s has no room for its 0x%X bytes below %s (tools/memory_layout.tsv)");'
                       % (reg, r['bytes'], bound, reg, r['bytes'], r['bound']))
        for o in r['occ']:
            out.append('ASSERT(%s_VRAM == ram_%s, "%s is not linked at the start of its region, %s (tools/memory_layout.tsv)");'
                       % (o, reg, o, reg))
            if bound != '-':
                out.append('ASSERT(%s_VRAM + (%s_ROM_END - %s_ROM_START) <= %s && %s_VRAM_END <= %s, '
                           '"%s has outgrown its region, %s: it would reach %s (tools/memory_layout.tsv)");'
                           % (o, o, o, bound, o, bound, o, reg, r['bound']))
        out.append('')
    open(path, 'w', encoding='utf-8').write('\n'.join(out))
    print('memory_layout.py: %s: %d managed region(s), %d occupant(s)' % (
        path, sum(r['managed'] == 'yes' for r in rows), sum(len(r['occ']) for r in rows if r['managed'] == 'yes')))


def read_map(path):
    sym = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'^\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(?:=|$)', line)
        if m:
            sym.setdefault(m.group(2), int(m.group(1), 16) & 0xFFFFFFFF)
    return sym


def placed(rows, sym):
    """each region's start and extent in the link: (start, end, the largest occupant or None)"""
    by = {r['region']: r for r in rows}
    out = {}
    for r in rows:
        if 'at' in r:
            if r['at'] not in sym:
                fail('region %s starts at %s, which is not in the link map' % (r['region'], r['at']))
            start = sym[r['at']]
        elif 'fixed' in r and not (r['managed'] == 'yes' and 'ram_' + r['region'] in sym):
            start = r['fixed']
        elif 'ram_' + r['region'] in sym:
            start = sym['ram_' + r['region']]
        else:
            start = (sym[r['after'] + '_VRAM_END'] + 15) & ~15
        size = r['bytes'] or 0
        if 'size_seg' in r:
            size = sym[r['size_seg'] + '_ROM_END'] - sym[r['size_seg'] + '_ROM_START']
        end, big = start + size, None
        for o in r['occ']:
            e = max(sym[o + '_VRAM'] + sym[o + '_ROM_END'] - sym[o + '_ROM_START'], sym[o + '_VRAM_END'])
            if e > end:
                end, big = e, o
        out[r['region']] = (start, end, big)
    return out, by


def bound_value(r, by, where, sym):
    b = r['bound']
    if b == '-':
        return None
    if b in by:
        return where[b][0]
    if re.fullmatch(r'0x[0-9A-Fa-f]+', b):
        return int(b, 16)
    if b not in sym:
        fail('region %s: bound %s is not in the link map' % (r['region'], b))
    return sym[b]


def cmd_check(mappath, okpath=None):
    rows = load()
    sym = read_map(mappath)
    where, by = placed(rows, sym)
    problems = []
    for r in rows:
        start, end, big = where[r['region']]
        for o in r['occ']:
            if sym[o + '_VRAM'] != start:
                problems.append('%s: %s is linked at 0x%08X, not at the region\'s start 0x%08X' % (r['region'], o, sym[o + '_VRAM'], start))
        for s in r['syms'] + r['checks']:
            if s not in sym:
                problems.append('%s: its name %s is not in the link map' % (r['region'], s))
            elif sym[s] != start:
                problems.append('%s: %s is 0x%08X, not the region\'s start 0x%08X' % (r['region'], s, sym[s], start))
        b = bound_value(r, by, where, sym)
        if b is not None and end > b:
            problems.append('%s: ends at 0x%08X (%s), past its bound %s 0x%08X' % (r['region'], end, big or 'its size', r['bound'], b))
    live = [(r, where[r['region']]) for r in rows]
    pairs = 0

    def over(m):
        """the modes a region is live with: the Start menu opens over the field, so a region live in menu is live with
        every region live in field, town, encounter or boss (the Map page's file beside a monster set, a boss file)"""
        return m | FIELD_STATES if 'menu' in m else m

    for i, (a, (s1, e1, _)) in enumerate(live):
        for b, (s2, e2, _) in live[i + 1:]:
            common = (over(a['modes']) & over(b['modes'])) or \
                (('always' in a['modes'] or 'always' in b['modes']) and {'always'})
            if not common:
                continue
            pairs += 1
            if s1 < e2 and s2 < e1:
                problems.append('%s (0x%08X-0x%08X) and %s (0x%08X-0x%08X) overlap, and both are live in %s' % (
                    a['region'], s1, e1, b['region'], s2, e2, ', '.join(sorted(common))))
    # a name whose last assignment in the link files is a plain number inside a managed region: it would
    # not follow a change of layout. A link file's assignment overrides an object's own symbol of the same name; the
    # map lists the assignments in the order the link reads them, so the last one is the name's value (the names
    # undefined_syms.jp.txt gives by name win over splat's numbers for them in undefined_syms_auto.txt, which comes
    # first on the link line). The definition's own region starts (ram_<region>) are numbers by design.
    last = {}
    for line in open(mappath, encoding='utf-8', errors='replace'):
        m = re.match(r'^\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*=\s*(.*?)\s*$', line)
        if m:
            last[m.group(2)] = (int(m.group(1), 16) & 0xFFFFFFFF, m.group(3))
    movable = [(r['region'], where[r['region']][0], where[r['region']][1]) for r in rows if r['managed'] == 'yes']
    # (the re-check) a region's start plus an offset pins a name the same way when the region holds linked segments,
    # whose insides can change: the name stays at the offset while its record moves. A plain buffer's start plus an
    # offset is right (D_803AC660 = gInventoryPalette + 0x200)
    starts = {}
    for r in rows:
        if r['occ']:
            for n in ['ram_' + r['region']] + r['syms'] + r['checks'] + [o + '_VRAM' for o in r['occ']]:
                starts[n] = r['region']
    for name, (v, expr) in sorted(last.items()):
        m = re.fullmatch(r'\(?\s*([A-Za-z_]\w*)\s*[+-]\s*(0x[0-9a-fA-F]+|[0-9]+)\s*\)?', expr)
        if not m or m.group(1) not in starts or name in starts:
            continue
        regs = [reg for reg, s, e in movable if s <= v < e]
        if regs:
            problems.append('%s is given as %s, an offset from the start of region %s, whose segments can change inside: '
                            'it would not follow what holds it (give it by the record that holds it)' % (
                                name, expr, starts[m.group(1)]))
    for name, (v, expr) in sorted(last.items()):
        if name.startswith('ram_') or not re.fullmatch(r'\(?\s*(0x[0-9a-fA-F]+|[0-9]+)\s*\)?', expr):
            continue
        regs = [reg for reg, s, e in movable if s <= v < e]
        if regs:
            problems.append('%s is fixed at 0x%08X, inside %s, by a number in a link file: it would not follow a '
                            'change of layout (give it by name, or let its record define it)' % (
                                name, v, ' and '.join('region ' + r for r in regs)))
    for p in problems:
        print('memory_layout.py: FAIL ' + p)
    print('memory_layout.py: %d regions checked against %s, %d pairs live together; %s' % (
        len(rows), mappath, pairs, '%d problem(s)' % len(problems) if problems else 'OK'))
    if problems:
        raise SystemExit(1)
    if okpath:
        open(okpath, 'w').write('ok\n')


def cmd_table(mappath=None):
    rows = load()
    where = placed(rows, read_map(mappath))[0] if mappath else {}
    for r in rows:
        w = where.get(r['region'])
        extent = '0x%08X-0x%08X' % w[:2] if w else '-'
        print('\t'.join([r['region'], r['start'], extent, r['bound'], ' '.join(r['occ']) or '-', ' '.join(r['syms']) or '-',
                         r['managed'], r['live'], r['loader']]))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['rewrite'] and len(a) == 2:
        cmd_rewrite(a[1])
    elif a[:1] == ['ld'] and len(a) in (2, 3):
        cmd_ld(*a[1:])
    elif a[:1] == ['check'] and len(a) in (2, 3):
        cmd_check(*a[1:])
    elif a[:1] == ['table'] and len(a) in (1, 2):
        cmd_table(*a[1:])
    else:
        fail('usage: memory_layout.py rewrite LDSCRIPT | ld OUT [LDSCRIPT] | check MAP [OK] | table [MAP]')
