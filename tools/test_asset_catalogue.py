#!/usr/bin/env python3
"""test_asset_catalogue.py: each check of the asset catalogue shown to catch its fault (docs/CATALOGUE.md).

    .venv/bin/python3 tools/test_asset_catalogue.py   (from the repository's root, after a build of the original ROM;
                                                      the build's Python: PyYAML reads the splat configuration)

It reads the build once (tools/asset_catalogue.py) and requires the unchanged build to have no problem. Then it injects
one fault at a time into what a check reads, in memory (no file changes), and requires the problem that names it.
Every check the catalogue makes has a fault here:
  - definitions the loads contradict: a texture typed in the wrong format or too short, a width that gives another row
    (a tile load; a texture only block loads reach, its width and height swapped, or typed half as wide with its row
    under 8 bytes), a palette too short for its load, a TLUT loaded from a texture and a texture loaded from a palette,
    code loads whose literal arguments disagree (the row, the format, a tile or a block read past the end, a TLUT past
    the palette's end or from a texture), the bytes an accepted read past an asset's end draws changed;
  - a palette re-typed as a texture (its identity no longer joins);
  - the registry's rules: a row whose id is not an identity, an asset without an identity, an identity given twice, a
    row deleted, rows renumbered, the last row removed, no highest-identity line, the highest identity lowered, two
    rows' assets swapped (uncommitted, and committed without a catalogue run), a committed row gone, a retired identity
    given back, provenance the original ROM does not hold, an identity whose asset is gone, two identities for one
    asset, a piece redefined, a row of an unknown kind, a located asset loaded past the extent its identity was given;
    and the choice of the version a registry is held to;
  - the accepted constraints' rules: one no longer found, a count that differs, one not accepted;
  - the not-known-drawn rows (tools/asset_undrawn.tsv): one naming no asset, one with no reason;
  - the reading of the build: a picture of another size than the bytes built, a piece that runs past the next, the
    linker map and the ELF disagreeing, an image piece no object holds, an object the linker script names but nothing
    built, a load reaching an object no piece places, a declared name at another address than the original layout
    puts it, a colour-indexed piece whose palette field is in no piece;
  - and two regressions: a list that loads a texture's palette after its tile size and before the draw names that
    palette (it once read "inherited"); a code word naming a fixed address in a family linked at a nominal address
    names no located asset (gInventoryPalette, at the day palettes' link address, once gave them two references).
Exit 0 when every fault is caught and the regressions hold."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_catalogue as ac  # noqa: E402

IS20 = 0xAC78C8         # monster set 0's first I4 texture: list loads, all I4
TILE = 0xAC7948         # its second: a tile load
CODE_TEX = 0xDAEC30     # the title menu's prompt icons: code loads with literal arguments, and no list load (the
                        # HUD sheet, 0xD74CC0, until the HUD's lists were typed: D_803AA998 loads it)
DAY = 0xD86170          # the maps' first day palette (sky_palettes), linked at gInventoryPalette's address
KEEP = object()


def check_unheld(refs, assets):
    """the unchanged build's `unheld` spans: material 33's view starts in 0x108 bytes no asset holds (the
    0x100-byte piece and the end-command word after it); menu kind 2's 16 x 16 view in three spans, 0x30 bytes in
    all; every view has some; none lies inside an asset"""
    held = sorted((int(a['build']['rom'], 16), int(a['build']['rom'], 16) + int(a['build']['size'], 16)) for a in assets)
    bad = []
    for r in refs:
        for u in r.get('unheld') or []:
            s, e = int(u['rom'], 16), int(u['rom'], 16) + int(u['size'], 16)
            if any(hs < e and s < he for hs, he in held):
                bad.append('%s: an unheld span 0x%X-0x%X overlaps an asset' % (r['in']['symbol'], s, e))
        if r['asset'] is None and not r.get('unheld'):
            bad.append('%s[%s]: a view with no unheld span' % (r['in']['symbol'], r.get('entry')))
    views = dict(((r['in']['symbol'], r.get('entry')), r) for r in refs if r['asset'] is None)
    m33 = [(u['rom'], u['size']) for u in views[('gProjModelDefs', 33)]['unheld']]
    if m33 != [('0xD5EB70', '0x108')]:
        bad.append('material 33\'s view: unheld %s, expected 0x108 bytes at 0xD5EB70' % m33)
    k2 = [(u['rom'], u['size']) for u in views[('gMenuDigitTextures', 2)]['unheld']]
    if k2 != [('0x62E80', '0x20'), ('0x62F30', '0x8'), ('0x62F78', '0x8')]:
        bad.append('menu kind 2\'s view: unheld %s' % k2)
    return bad


def main():
    c = ac.Catalogue().run()
    registry, mark = ac.read_registry(), ac.read_mark()
    accepted = ac.read_rows(ac.CONSTRAINTS, 5)
    committed = ([dict(r) for r in registry], mark)

    def run(reg=None, mk=KEEP, com=KEEP, acc=None, before_identify=None, before_constraints=None):
        c.problems = []
        u1 = before_identify() if before_identify else None
        try:
            c.identify(registry if reg is None else reg, mark if mk is KEEP else mk, committed if com is KEEP else com)
            u2 = before_constraints() if before_constraints else None
            try:
                c.check_constraints(accepted if acc is None else acc)
            finally:
                if u2:
                    u2()
        finally:
            if u1:
                u1()
        return list(c.problems)

    # the records' geometry, read before the constraints as asset_catalogue.main reads it: a table entry drawn at
    # a size is checked as a load is
    c.identify(registry, mark, committed)
    import record_catalogue
    c.geometry = record_catalogue.records(c)['geometry']
    base = run()
    results = []

    def case(name, expect, got):
        results.append((name, any(expect in p for p in got), expect, got))

    def change(a, **kw):
        def do():
            old = {k: a[k] for k in kw}
            a.update(kw)
            return lambda: a.update(old)
        return do

    def at(rom, kind):
        return next(a for a in c.assets if a['orig_rom'] == rom and a['kind'] == kind)
    tex, tile, code_tex = at(IS20, 'texture'), at(TILE, 'texture'), at(CODE_TEX, 'texture')
    lists = [r for r in c.refs if r['by'] == 'list']
    pal = next(r['asset'] for r in lists if r['load'] == 'tlut' and r['asset']['coverage'] == 'typed'
               and r['asset']['kind'] == 'palette')
    blocks = {}
    for r in lists:
        if r['load'] != 'tlut' and r['asset']['coverage'] == 'typed':
            blocks.setdefault(r['asset']['orig_rom'], []).append(r['load'])
    square = next(a for a in c.assets if a['coverage'] == 'typed' and a['kind'] == 'texture' and
                  set(blocks.get(a['orig_rom'], ['tile'])) == {'block'} and a['width'] != a['height'])
    # definitions the loads contradict
    case('an I4 texture typed CI4', 'drawn-as I4', run(before_constraints=change(tex, fmt='CI')))
    case('a texture typed 8 bytes too short', 'reads-past-end 0x8', run(before_constraints=change(tex, size=tex['size'] - 8)))
    case('a width that gives another row (a tile load)', 'row-width',
         run(before_constraints=change(tile, width=tile['width'] * 2)))
    case('a texture only block loads reach, its width and height swapped (%s)' % square['piece'], 'row-width',
         run(before_constraints=change(square, width=square['height'], height=square['width'])))
    case('a palette too short for its load', 'tlut-past-end', run(before_constraints=change(pal, size=pal['size'] - 2)))
    case('a TLUT loaded from a texture', 'tlut-from-texture', run(before_constraints=change(pal, kind='texture')))
    case('a texture loaded from a palette', 'texture-from-palette', run(before_constraints=change(tex, kind='palette')))
    case('a code load whose literal arguments disagree (the prompt icons\' row)', 'row-width',
         run(before_constraints=change(code_tex, width=code_tex['width'] * 2)))
    # the code path's other checks: the prompt icons have only their code loads, so a finding comes from them
    assert not any(r['asset'] is code_tex for r in lists), 'the prompt icons have a list load now: pick another code-only texture'
    case('a code load drawing another format than the definition (the prompt icons)', 'drawn-as CI8',
         run(before_constraints=change(code_tex, fmt='I')))
    case('a code load reading past its texture\'s end (the prompt icons typed short)', 'reads-past-end',
         run(before_constraints=change(code_tex, size=0x600)))
    code_pal = next(r['asset'] for r in c.refs if r['by'] == 'code' and isinstance(r.get('loads'), list) and
                    any(p['tlut'] and p.get('count') for p in r['loads']) and r['asset']['coverage'] == 'typed' and
                    not any(x['asset'] is r['asset'] for x in lists))
    case('a code TLUT load past its palette\'s end (%s)' % code_pal['piece'], 'tlut-past-end',
         run(before_constraints=change(code_pal, size=code_pal['size'] - 2)))
    case('a code TLUT load from a texture (%s typed as one)' % code_pal['piece'], 'tlut-from-texture',
         run(before_constraints=change(code_pal, kind='texture')))
    code_block = next(r['asset'] for r in c.refs if r['by'] == 'code' and isinstance(r.get('loads'), list) and
                      any(not p['tlut'] and p.get('kind') == 'block' and p.get('width') and p.get('height') and
                          p.get('bits') for p in r['loads']) and r['asset']['coverage'] == 'typed' and
                      not any(x['asset'] is r['asset'] for x in lists))
    case('a code block load reading past its texture\'s end (%s typed short)' % code_block['piece'], 'reads-past-end',
         run(before_constraints=change(code_block, size=code_block['size'] // 2)))
    narrow = next(a for a in c.assets if a['coverage'] == 'typed' and a['kind'] == 'texture' and
                  set(blocks.get(a['orig_rom'], ['tile'])) == {'block'} and a['width'] * a['bits'] == 64)
    case('a texture only block loads reach, typed half as wide and twice as tall (%s: its row then under 8 bytes)' %
         narrow['piece'], 'row-width',
         run(before_constraints=change(narrow, width=narrow['width'] // 2, height=narrow['height'] * 2)))
    past = c.past_reads[0][0]

    def after_end_changed():
        old = c.rom
        b = bytearray(old)
        b[past['orig_rom'] + past['orig_size']] ^= 0xFF
        c.rom = bytes(b)
        return lambda: setattr(c, 'rom', old)
    case('the bytes an accepted read past an asset\'s end draws, changed', 'no longer the original ROM',
         run(before_constraints=after_end_changed))
    case('a palette re-typed as a texture', 'no identity', run(before_identify=change(pal, kind='texture')))
    # the registry's rules
    row = next(r for r in registry if r['rom'] == IS20 and r['kind'] == 'texture')
    nxt = len(registry) + 1
    rom = c.rom
    case('an asset without an identity', 'no identity', run(reg=[r for r in registry if r is not row]))
    case('an identity given twice', 'is given twice', run(reg=registry + [dict(row)], mk=nxt))
    case('a row deleted', 'must run from asset-00001', run(reg=registry[:100] + registry[101:]))
    case('the rows renumbered', 'must run from asset-00001',
         run(reg=[dict(r, id=ac.ID_FORMAT % (i + 2)) for i, r in enumerate(registry)], mk=nxt))
    case('the last row removed', 'rows were removed', run(reg=registry[:-1]))
    swapped = [dict(r) for r in registry]
    for f in ('kind', 'rom', 'size', 'sha1'):
        swapped[100][f], swapped[200][f] = registry[200][f], registry[100][f]
    case('two rows\' assets swapped', 'differs from the committed row', run(reg=swapped))
    case('a committed row gone (and the highest identity lowered with it)', 'gone from this one',
         run(reg=registry[:-1], mk=mark - 1))
    retired = ([dict(r, status='retired') if r is row else dict(r) for r in registry], mark)
    case('a retired identity given back', 'never given back', run(com=retired))
    case('provenance the original ROM does not hold', 'does not hold the bytes',
         run(reg=[dict(r, sha1='0' * 40) if r is row else r for r in registry]))
    case('an identity whose asset is gone', 'no asset of the build joins it',
         run(reg=registry + [dict(row, id=ac.ID_FORMAT % nxt, rom=0x40, size=0x10, sha1=ac.sha1(rom[0x40:0x50]))],
             mk=nxt))
    case('two identities for one asset', 'join the same asset', run(reg=registry + [dict(row, id=ac.ID_FORMAT % nxt)],
                                                                    mk=nxt))
    case('a typed piece redefined (its size)', 'the registry gives',
         run(reg=[dict(r, size=r['size'] - 2, sha1=ac.sha1(rom[r['rom']:r['rom'] + r['size'] - 2])) if r is row else r
                  for r in registry]))
    case('a row of an unknown kind', "kind 'image'", run(reg=[dict(r, kind='image') if r is row else r for r in registry]))
    case('a row whose id is not an identity', 'is not an identity',
         run(reg=[dict(r, id='asset-1') if r is row else r for r in registry]))
    case('no highest-identity line', 'no "highest identity given" line', run(mk=None))
    case('the highest identity given lowered below the earlier version\'s', 'went down from',
         run(com=([dict(r) for r in registry], mark + 1)))
    located_keys = {(a['orig_rom'], a['kind']) for a in c.assets if a['coverage'] != 'typed' and a['reach'] > 2}
    lrow = next(r for r in registry if (r['rom'], r['kind']) in located_keys)
    case('a located asset loaded past the extent its identity was given', 'a load now reaches',
         run(reg=[dict(r, size=r['size'] - 2, sha1=ac.sha1(rom[r['rom']:r['rom'] + r['size'] - 2])) if r is lrow else r
                  for r in registry]))
    # the version a registry is held to, then the fault it catches: a swap committed without a catalogue run
    sel = [ac.registry_baseline('W', 'H', 'B')[0], ac.registry_baseline('H', 'H', 'B')[0],
           ac.registry_baseline('H', 'H', None)[0], ac.registry_baseline('W', None, 'B')[0]]
    case('the version a registry is held to: the last commit\'s while a change is uncommitted, the one before the '
         'commit once it is committed', 'as designed', ['as designed'] if sel == ['H', 'B', None, None] else [str(sel)])
    held = ac.registry_baseline('the swap, committed', 'the swap, committed',
                                open(ac.REGISTRY, encoding='utf-8').read())[0]
    case('two rows\' assets swapped in a commit made without a catalogue run', 'differs from the committed row',
         run(reg=swapped, com=ac.parse_registry(held)))
    # the accepted constraints' rules
    first = accepted[0]
    case('an accepted constraint no longer found', 'is no longer found',
         run(acc=accepted + [[row['id'], 'drawn-as', 'I8', '1', '']]))
    case('an accepted count that differs', '%s use(s), %d accepted' % (first[3], int(first[3]) + 1),
         run(acc=[[f[0], f[1], f[2], str(int(f[3]) + 1), f[4]] if f is first else f for f in accepted]))
    case('a constraint not accepted', 'is not accepted', run(acc=accepted[1:]))
    # the assets nothing is known to draw: each row names an asset and says why
    c.problems = []
    c.check_undrawn(ac.read_rows(ac.UNDRAWN, 2))
    results.append(('the not-known-drawn rows each name an asset', not c.problems, 'no problem', list(c.problems)))
    c.problems = []
    c.check_undrawn(ac.read_rows(ac.UNDRAWN, 2) + [['gNoSuchAsset', 'a test row']])
    case('a not-known-drawn row that names no asset', 'names no asset', list(c.problems))
    c.problems = []
    c.check_undrawn(ac.read_rows(ac.UNDRAWN, 2)[:1] + [[ac.read_rows(ac.UNDRAWN, 2)[1][0], '']])
    case('a not-known-drawn row with no reason', 'no reason given', list(c.problems))
    c.problems = []

    # the reading of the build: the typed assets read again with one input changed
    def read_again(mutate):
        saved = (c.problems, c.assets, c.by_object, c.inner)
        c.problems, c.assets, c.by_object, c.inner = [], [], {}, ac.collections.defaultdict(list)
        undo = mutate()
        try:
            c.read_typed()
            return list(c.problems)
        finally:
            undo()
            c.problems, c.assets, c.by_object, c.inner = saved
    image = tex['object']

    def png_bigger():
        old = ac.png_size
        ac.png_size = lambda p: (lambda w, h: (w, h * 2) if p == tex['file'] else (w, h))(*old(p))
        return lambda: setattr(ac, 'png_size', old)

    def piece_longer():
        top = next(t for t in c.cfg if t['name'] == tex['segment'])
        i = next(i for i, s in enumerate(top['subs']) if s[0] == tex['orig_rom'])
        old = top['subs'][i]
        s, e, typ, name, args = old
        top['subs'][i] = (s, e, typ, name, [args[0], args[1] * 64] + list(args[2:]))
        return lambda: top['subs'].__setitem__(i, old)

    def map_moved():
        old = c.outs[tex['out']]
        c.outs[tex['out']] = (old[0], old[1], old[2] + 0x10)
        return lambda: c.outs.__setitem__(tex['out'], old)

    def object_gone():
        old = c.place.pop(image)
        return lambda: c.place.__setitem__(image, old)
    case('a picture of another size than the bytes built', 'the build holds', read_again(png_bigger))
    # a unit's PNG-backed arrays (tools/splat_ext/anim.py's `images`): typed assets inside their unit's object
    arr = next(a for a in c.assets if a['type'] == 'pngarray' and a['kind'] == 'texture')
    arr_top = next(t for t in c.cfg if t['name'] == arr['segment'])
    arr_sub = next(i for i, s in enumerate(arr_top['subs']) if s[4] and isinstance(s[4][0], dict))

    def array_bigger():
        old = ac.png_size
        ac.png_size = lambda p: (lambda w, h: (w, h * 2) if p == arr['file'] else (w, h))(*old(p))
        return lambda: setattr(ac, 'png_size', old)

    def array_renamed():
        old = arr_top['subs'][arr_sub]
        s, e, typ, name, args = old
        rows = [[('gNoSuchArray' if r[0] == arr['names'][0] else r[0])] + list(r[1:]) for r in args[0]['images']]
        arr_top['subs'][arr_sub] = (s, e, typ, name, [dict(args[0], images=rows)] + list(args[1:]))
        return lambda: arr_top['subs'].__setitem__(arr_sub, old)

    def array_elsewhere():
        n = arr['names'][0]
        old = c.symaddrs[n]
        c.symaddrs[n] = (old[0] - 0x100000,) + tuple(old[1:])
        return lambda: c.symaddrs.__setitem__(n, old)
    case('a PNG-backed array whose picture is of another size than the room the build gives it (%s)' % arr['piece'],
         'the build holds', read_again(array_bigger))
    case('a PNG-backed array no symbol names', 'no symbol of the build or symbol_addrs.txt names it',
         read_again(array_renamed))
    case('a PNG-backed array whose original bytes lie outside its records unit', 'outside its records unit',
         read_again(array_elsewhere))
    case('a piece that runs past the next', 'runs past the next piece', read_again(piece_longer))
    case('the linker map and the ELF disagreeing', 'disagree on its load address', read_again(map_moved))
    case('an image piece no linked object holds', 'no linked object holds it', read_again(object_gone))
    saved = c.problems
    c.problems = []
    c.locate('texture', ('build/no_such_piece.o', '.data'), 0, 'list')
    case('a load reaching an object no piece places', 'no piece of the configuration places', c.problems)
    c.problems = []
    c.built('build/src/no_such_unit.c.o')
    case('an object the linker script names, not built', 'it is not built', c.problems)
    c.problems = saved

    def declared_elsewhere():
        la = next(a for a in c.located.values() if a.get('join') == 'symbol' and a['holder_offset'] and a['names'])
        n = la['names'][0]
        old = c.symaddrs[n]
        c.symaddrs[n] = (old[0] + 0x10,) + tuple(old[1:])
        kept, located = c.problems, dict(c.located)
        c.problems = []
        try:
            c.locate(la['kind'], la['holder'], la['holder_offset'], 'list')
            return list(c.problems)
        finally:
            c.symaddrs[n] = old
            c.located.clear()
            c.located.update(located)
            c.problems = kept
    case('a declared name at another address than the original layout puts it (its holder unchanged)',
         'symbol_addrs.txt gives it', declared_elsewhere())

    def palette_nowhere():
        a = next(x for x in c.assets if x['coverage'] == 'typed' and x.get('pal_field') is not None)
        old = a['pal_field']
        a['pal_field'] = 0x7FFFFFF0
        kept = c.problems
        c.problems = []
        try:
            c.default_palettes()
            return list(c.problems)
        finally:
            a['pal_field'] = old
            c.problems = kept
    case('a colour-indexed piece whose palette field is in no piece', 'is in no piece the build links',
         palette_nowhere())
    # the regressions. Map 29's geometry loads the palette after the texture's tile size, before the triangles
    regressions = []
    reg_refs = [r for r in lists if r['symbol'] == 'gMap29Geo00DL' and r['load'] != 'tlut' and r.get('palette')]
    ok = bool(reg_refs) and all(r['palette'][0] == 'loaded' and r['palette'][1].get('ref') and
                                r['palette'][1]['ref']['asset'] is r['asset'].get('default_palette') for r in reg_refs)
    regressions.append(('a palette loaded after the texture\'s tile size and before the draw (gMap29Geo00DL)', ok,
                        'its own palette', [str(r.get('palette')) for r in reg_refs]))
    # gInventoryPalette is a fixed address, at the day palettes' link address: what code names there is the buffer
    day = [r for r in c.refs if r['asset']['orig_rom'] == DAY and r['asset']['kind'] == 'palette' and
           r['by'] in ('code', 'table')]
    regressions.append(('a code word naming a fixed address in a family linked at a nominal address '
                        '(gInventoryPalette) names no located asset', not day, 'no reference',
                        ['%d reference(s)' % len(day)]))
    # a unit's PNG-backed arrays: what the code and the records name inside them is theirs, and each colour-indexed
    # one takes its palette from the array its row names
    arrays = [a for a in c.assets if a['type'] == 'pngarray']
    by_name = {a['names'][0]: a for a in arrays}
    hand, background = by_name.get('gPakMenuHandImage'), by_name.get('gPakMenuBackgroundImage')
    refs_to = lambda a, by, sym: [r for r in c.refs if r['asset'] is a and r['by'] == by and r['symbol'] == sym]
    regressions.append(('a unit\'s PNG-backed arrays named by its code and its records: references to them '
                        '(the hand by PakMenu_DrawHand, the background by gPakMenuScreenSprites)',
                        bool(hand and background and refs_to(hand, 'code', 'PakMenu_DrawHand')
                             and refs_to(background, 'table', 'gPakMenuScreenSprites')),
                        'a code and a table reference', [len(arrays)]))
    no_pal = [a['names'][0] for a in arrays if a['kind'] == 'texture' and a['fmt'] == 'CI' and
              (a.get('default_palette') is None or a['default_palette'].get('type') != 'pngarray')]
    regressions.append(('each colour-indexed PNG-backed array\'s palette is the array its row names', not no_pal,
                        'all of them', no_pal[:3]))
    # the unheld spans the build's catalogue records (build/eltail.jp.catalogue.json, written before this test)
    c.problems = []
    d_assets, d_refs, _ = c.document()             # the catalogue this build gives, not a file left on disk
    doc = dict(assets=d_assets, references=d_refs)
    un_bad = check_unheld(doc['references'], doc['assets'])
    # the alpha a list's draws use: map 13's decal drawn translucent (XLU_DECAL2, the combiner's alpha TEXEL0);
    # map 1's texture loaded under that mode but drawn after the list sets an opaque decal; a cut-out (TEX_EDGE2)
    by_rom = dict((a['original']['rom'], a['id']) for a in doc['assets'])
    uses = lambda rom: sorted(set(u for r in doc['references'] if r['asset'] == by_rom.get(rom) and r['by'] == 'list'
                                  for u in r.get('alpha') or []))
    modes = lambda rom: sorted(set(m for r in doc['references'] if r['asset'] == by_rom.get(rom) and r['by'] == 'list'
                                   for m in r.get('render_modes') or []))
    alpha_ok = (uses('0x416440') == ['blended'] and uses('0x142670') == ['caller'] and modes('0x142670') == ['0xC8112D18']
                and 'coverage' in uses('0x1444E0'))
    regressions.append(('the alpha a list\'s draws use (alpha, render_modes): gMap13Tex_07 blended, gMap01Tex_07 drawn '
                        'under an opaque decal the list sets after its load, gMap01Tex_11 cut out', alpha_ok, 'as stated',
                        [uses('0x416440'), uses('0x142670'), modes('0x142670'), uses('0x1444E0')]))
    regressions.append(('the bytes drawn windows read that no asset holds (unheld): material 33 0x108 bytes, menu kind 2 '
                        'three spans, every view some, none inside an asset', not un_bad, 'none wrong', un_bad[:3]))
    # the alpha rule on states the original does not have
    def comb(Ad0, Ad1):                             # alpha (0 - 0) * 0 + D in each cycle; colour inputs 0
        return ((7 << 12) | (7 << 9), (7 << 21) | (7 << 18) | (7 << 12) | (Ad0 << 9) | (7 << 3) | Ad1)
    tex2, shade = comb(1, 0), comb(4, 4)            # TEXEL0 then COMBINED; SHADE in both
    tex1 = comb(1, 7)                               # TEXEL0 in cycle 0, 0 in cycle 1: the cycles disagree
    L = lambda low, ac=None: (low | (ac or 0), 0xFFFFFFFF if ac is not None else 0xFFFFFFF8)
    S = lambda low, cmb, ac=None, cycle=None: L(low, ac) + ((cycle << 20, 0x300000) if cycle is not None else (0, 0)) + (cmb,)
    rule = [(S(0xC8104DD8, tex2), 'blended'), (S(0xC8113078, tex2), 'coverage'), (S(0xC8113070, tex2), 'undecided'),
            (S(0xC8104DD8 | 0x2000, tex2, 0), 'ignored'), (S(0xC8104DD8 & ~0x40, tex2), 'undecided'),
            (S(0xC8112038, tex2), 'caller'), (S(0xC8112038, tex2, 0), 'ignored'), (S(0xC8112038, tex2, 1), 'undecided'),
            (S(0xC8112038 & ~0x2000, tex2, 1), 'compare'), (S(0xC8104DD8, shade), 'ignored'),
            (S(0xC8104DD8, tex2, None, 2), 'undecided'), (S(0x00504240, tex2), 'undecided'), (S(0x00504240, tex1, None, 0), 'undecided')]
    wrong = ['0x%08X: %s, expected %s' % (s[0], ac.alpha_use(s), want) for s, want in rule if ac.alpha_use(s) != want]
    regressions.append(('the alpha rule on %d synthetic states (copy, a missing AA_EN, IM_RD or a clear ALPHA_CVG_SEL, '
                        'the cycle type left to the caller, one cycle\'s two combiner cycles disagreeing)' % len(rule),
                        not wrong, 'each as stated', wrong[:3]))
    print('the unchanged build: %s' % ('no problem' if not base else '%d problem(s): %s' % (len(base), base[:3])))
    for name, ok, expect, got in results:
        print('%-8s %s%s' % ('caught' if ok else 'MISSED', name, '' if ok else ' (expected "%s"; got %s)' % (expect, got[:3])))
    for name, ok, expect, got in regressions:
        print('%-8s %s%s' % ('holds' if ok else 'FAILS', name, '' if ok else ' (expected %s; got %s)' % (expect, got[:3])))
    bad = [r for r in results + regressions if not r[1]]
    print('%d faults injected, %d caught; the %d regressions %s' % (
        len(results), sum(1 for r in results if r[1]), len(regressions),
        'hold' if all(r[1] for r in regressions) else 'FAIL'))
    return 1 if base or bad else 0


if __name__ == '__main__':
    sys.exit(main())
