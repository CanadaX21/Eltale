#!/usr/bin/env python3
"""test_record_catalogue.py: each check of the catalogue's records shown to catch its fault (docs/CATALOGUE.md,
"Records"; tools/record_catalogue.py).

    .venv/bin/python3 tools/test_record_catalogue.py   (from the repository's root, after a build of the original ROM
                                                       and `ninja -f catalogue.ninja build/eltail.jp.catalogue.json`)

It reads the build once (tools/asset_catalogue.py, tools/record_catalogue.py) and requires the unchanged build to have
no problem. Then it injects one fault at a time into what a check reads, in memory, and requires the problem that names
it: the registry's rules (a row whose id is not an identity, a row deleted, the highest identity lowered, provenance the
original ROM does not hold, a row of an unknown kind, two rows for one record, a committed row gone, a retired identity
given back), a block without an identity, a table row where no symbol of the build starts, a table whose declared size
is not the registry's, a pointer the build does not relocate, an address held as a number in an integer member, a place
resolved through another block than the one that defines it, a type the headers define that cannot be laid out
(reached only through pointers), a region whose first occupant is linked elsewhere, a parallel table that is not in the
build, a variable's size by its first bound alone (an array of arrays: gFadeRamp), a table declared too short with the
registry agreeing (gBossCameraSetups; and, the one case without a fault, the same table declared as an array of arrays,
which must give no problem: every bound counts), an array declared without a length
whose element type is not laid out (gSigns, its record without a count). Last, the
compiler's check: the layouts' C unit with one member's offset changed must not compile (`ninja -f catalogue.ninja
build/catalogue_layouts.o`; the unit and its object are rebuilt afterwards, as they were).
"""
import copy
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_catalogue          # noqa: E402
import record_catalogue as rc   # noqa: E402

CAUGHT, FAILED = [], []


def run(cat, rows=None, mark=None, committed=None, patch=None):
    cat.problems = []
    saved = (rc.read_registry, rc.committed_registry, rc.Build.object_relocations, list(rc.PARALLEL_TABLES),
             list(rc.SELECTED_TEXTURES))
    more = (rc.segment_of_section, rc.c_layout.Layouts.get, rc.c_layout.Layouts._tag, rc.memory_layout.placed,
            rc.declarations, rc.unsized_roots)
    try:
        if rows is not None:
            rc.read_registry = lambda path=rc.REGISTRY: (rows, mark)
        rc.committed_registry = (lambda path=rc.REGISTRY: committed)
        if patch:
            patch()
        rc.records(cat)
    finally:
        rc.read_registry, rc.committed_registry, rc.Build.object_relocations = saved[:3]
        rc.PARALLEL_TABLES[:] = saved[3]
        rc.SELECTED_TEXTURES[:] = saved[4]
        (rc.segment_of_section, rc.c_layout.Layouts.get, rc.c_layout.Layouts._tag, rc.memory_layout.placed,
         rc.declarations, rc.unsized_roots) = more
    return list(cat.problems)


def fault(name, problems, needle):
    hit = [p for p in problems if needle in p]
    (CAUGHT if hit else FAILED).append(name)
    print('%s  %s%s' % ('caught' if hit else 'MISSED', name, '' if hit else ' (problems: %s)' % problems[:3]))


def main():
    cat = asset_catalogue.Catalogue().run()
    rows, mark = rc.read_registry()
    base = run(cat, rows, mark, None)
    if base:
        print('the unchanged build has problems: %s' % base[:5])
        return 1
    print('the unchanged build: no problem (%d registry rows)' % len(rows))
    tables = [r for r in rows if r['kind'] == 'table']
    blocks = [r for r in rows if r['kind'] == 'block']

    r2 = copy.deepcopy(rows); r2[0]['id'] = 'record-x'
    fault('a row whose id is not an identity', run(cat, r2, mark), 'is not an identity')
    r2 = copy.deepcopy(rows); del r2[5]
    fault('a row deleted', run(cat, r2, mark), 'must run from record-00001 in order')
    fault('the highest identity lowered', run(cat, rows, mark - 1), 'but the rows end at')
    r2 = copy.deepcopy(rows); r2[3]['sha1'] = '0' * 40
    fault('provenance the original ROM does not hold', run(cat, r2, mark), 'does not hold the bytes')
    r2 = copy.deepcopy(rows); r2[3]['kind'] = 'texture'
    fault('a row of an unknown kind', run(cat, r2, mark), "kind 'texture'")
    r2 = copy.deepcopy(rows); extra = dict(copy.deepcopy(blocks[2]), id=rc.ID_FORMAT % (len(rows) + 1))
    fault('two rows for one record', run(cat, r2 + [extra], mark + 1), 'join the same record')
    fault('a committed row gone', run(cat, rows[:-1], mark, committed=(rows, mark, 'test')),
          'is in the committed registry and gone')
    r2 = copy.deepcopy(rows); c2 = copy.deepcopy(rows); c2[7]['status'] = 'retired'
    fault('a retired identity given back', run(cat, r2, mark, committed=(c2, mark, 'test')), 'was retired')
    r2 = [r for r in rows if r is not blocks[4]]
    r2 = [dict(r, id=rc.ID_FORMAT % (i + 1)) for i, r in enumerate(r2)]
    fault('a block without an identity', run(cat, r2, mark - 1), 'no identity')
    r2 = copy.deepcopy(rows); t = next(x for x in r2 if x['id'] == tables[0]['id'])
    t['rom'] += 4
    rom = cat.rom
    t['sha1'] = rc.sha1(rom[t['rom']:t['rom'] + t['size']])
    fault('a table row where no symbol of the build starts', run(cat, r2, mark), 'no symbol of the build starts')
    r2 = copy.deepcopy(rows); t = next(x for x in r2 if x['id'] == tables[0]['id'])
    t['size'] += t['size'] // max(1, 36)
    t['sha1'] = rc.sha1(rom[t['rom']:t['rom'] + t['size']])
    fault('a table whose declared size is not the registry\'s', run(cat, r2, mark), 'by the registry')
    orig = rc.Build.object_relocations

    def drop_one():
        def f(self, value, total, out=None):
            got = orig(self, value, total, out)
            return got[1:] if got else got
        rc.Build.object_relocations = f
    fault('a pointer the build does not relocate', run(cat, rows, mark, patch=drop_one), 'does not relocate')

    def number_bounds():
        # gBossFiles[0]'s ROM bounds (s32 members, not pointers) written as numbers: their relocations gone
        def f(self, value, total, out=None):
            got = orig(self, value, total, out)
            s = self.symbol('gBossFiles')
            if got and s and value == s[0]:
                got = [g for g in got if g[0] not in (0, 4)]
            return got
        rc.Build.object_relocations = f
    fault('an address held as a number in an integer member', run(cat, rows, mark, patch=number_bounds),
          'where it relocates the same member')

    seg_orig = rc.segment_of_section

    def wrong_block():
        # every place in map_00 resolved through map_30, which the link gives the same address
        rc.segment_of_section = lambda secname, segs: (lambda s: 'map_30' if s == 'map_00' else s)(seg_orig(secname, segs))
    fault('a place resolved through another block', run(cat, rows, mark, patch=wrong_block), 'where the link put it')

    get_orig, tag_orig = rc.c_layout.Layouts.get, rc.c_layout.Layouts._tag

    def unreadable():
        # LightKey (reached only through MapLight's pointer) written in a form the layout reader cannot read
        def g(self, name, *a, **k):
            if name == 'LightKey':
                raise rc.c_layout.LayoutError('LightKey.time: a bit field')
            return get_orig(self, name, *a, **k)

        def tg(self, name, *a, **k):
            if name == 'LightKey':
                raise rc.c_layout.LayoutError('LightKey.time: a bit field')
            return tag_orig(self, name, *a, **k)
        rc.c_layout.Layouts.get, rc.c_layout.Layouts._tag = g, tg
    fault('a type the headers define that cannot be laid out', run(cat, rows, mark, patch=unreadable),
          'cannot be laid out')

    placed_orig = rc.memory_layout.placed

    def moved_region():
        # the spell bank's region placed 0x10 above where the link puts its occupant
        def p(rows_, sym):
            where, by = placed_orig(rows_, sym)
            where = dict(where)
            w = list(where['spell_bank'])
            w[0] += 0x10
            where['spell_bank'] = tuple(w)
            return where, by
        rc.memory_layout.placed = p
    fault('a region whose first occupant is linked elsewhere', run(cat, rows, mark, patch=moved_region),
          'but its first occupant')

    def bad_pair():
        rc.PARALLEL_TABLES[:] = [(p, 'gNoSuchSizeTable', w, h, f, b, why) for p, s, w, h, f, b, why in rc.PARALLEL_TABLES]
    fault('a parallel table that is not in the build', run(cat, rows, mark, patch=bad_pair), 'not both in the build')

    def no_member():
        # the window frame's size table named by a member its struct does not have
        rc.PARALLEL_TABLES[:] = [(p, s.replace('.e', '.f') if s.startswith('gBoxTextures') else s, w, h, f, b, why)
                                 for p, s, w, h, f, b, why in rc.PARALLEL_TABLES]
    fault('a parallel table named by a struct member that is no array', run(cat, rows, mark, patch=no_member),
          'is no array of a laid-out struct')

    def no_variable():
        rc.SELECTED_TEXTURES[:] = [('gNoSuchMaterials',) + t[1:] if t[0] == 'gProjModelDefs' else t
                                   for t in rc.SELECTED_TEXTURES]
    fault('a record rule whose variable is not in the build', run(cat, rows, mark, patch=no_variable),
          'gNoSuchMaterials (ProjModelDef) is not in the build')

    def not_a_pointer():
        rc.SELECTED_TEXTURES[:] = [t[:2] + ('flags',) + t[3:] if t[0] == 'gProjModelDefs' else t
                                   for t in rc.SELECTED_TEXTURES]
    fault('a record rule whose texture member is no pointer', run(cat, rows, mark, patch=not_a_pointer),
          'has no pointer member flags')

    def swapped_formats():
        # the materials' rule with I and CI swapped: the assets their records draw, never in their own types
        side = lambda f: 16 if f['flags'] & 1 else 32
        rule = lambda f: ('CI' if f['flags'] & 2 else 'I', 8, side(f), side(f))
        rc.SELECTED_TEXTURES[:] = [t[:3] + (rule,) + t[4:] if t[0] == 'gProjModelDefs' else t
                                   for t in rc.SELECTED_TEXTURES]
    fault('a record rule that draws in the wrong format', run(cat, rows, mark, patch=swapped_formats),
          'never as its type')

    decl_orig, roots_orig = rc.declarations, rc.unsized_roots

    def first_bound_only():
        # gFadeRamp (u8 [256][4]) read by its first bound alone, as the records were before every bound counted
        def d(texts):
            out = decl_orig(texts)
            h, base, bounds, elem = out['gFadeRamp']
            out['gFadeRamp'] = (h, base, bounds[:1], elem)
            return out
        rc.declarations = d
    fault('a variable\'s size by its first bound alone', run(cat, rows, mark, patch=first_bound_only),
          'gFadeRamp: 0x100 bytes by its declaration')

    def bounds_of_the_camera_table(bounds):
        # gBossCameraSetups (CameraSetup [8]) declared with other bounds
        def patch():
            def d(texts):
                out = decl_orig(texts)
                h, base, _, elem = out['gBossCameraSetups']
                out['gBossCameraSetups'] = (h, base, bounds, elem)
                return out
            rc.declarations = d
        return patch
    # half its length, with its registry row at that extent and its hash: only the build's symbol, 0x1C0 bytes, can see the half table
    r2 = copy.deepcopy(rows)
    half = next(x for x in r2 if x['id'] == 'record-00189')
    half['size'], half['sha1'] = 0xE0, '847bb9ef8a8a0dcc5feb960cd2e2d545d49e7efb'
    fault('a table declared too short, the registry agreeing',
          run(cat, r2, mark, patch=bounds_of_the_camera_table(['4'])), 'gBossCameraSetups is 0xE0 bytes by its declaration')
    # the same eight as an array of arrays: every bound counts, so nothing may be wrong. A count by the first bound alone would be half
    problems = run(cat, rows, mark, patch=bounds_of_the_camera_table(['4', '2']))
    fault('(no fault) a table declared as an array of arrays counts every bound', ['none'] if not problems else problems, 'none')

    def unsized_not_laid_out():
        # SignObject left out of the layouts, as before main's arrays declared without a length had theirs
        rc.unsized_roots = lambda *a: roots_orig(*a) - {'SignObject'}
    fault('an array declared without a length whose element type is not laid out',
          run(cat, rows, mark, patch=unsized_not_laid_out), 'gSigns is declared without a length and its element type')

    # the compiler's check: one offset changed in the generated unit must stop its compile
    src, obj = 'build/catalogue_layouts.c', 'build/catalogue_layouts.o'
    # the unit up to date first: ninja would otherwise write it again from the headers before compiling it
    subprocess.run(['ninja', '-f', 'catalogue.ninja', obj], capture_output=True)
    text = open(src, encoding='utf-8').read()
    line = next(l for l in text.split('\n') if '->' in l and '== ' in l)
    num = line.split('== ')[1].split(')')[0]
    bad = text.replace(line, line.replace('== %s)' % num, '== %d)' % (int(num) + 4), 1), 1)
    try:
        with open(src, 'w', encoding='utf-8', newline='\n') as f:
            f.write(bad)
        os.utime(src, None)
        p = subprocess.run(['ninja', '-f', 'catalogue.ninja', obj], capture_output=True, text=True)
        out = p.stdout + p.stderr
        fault('a member\'s offset the compiler does not give', ['compile failed: ' + out] if p.returncode else [],
              'compile failed')
    finally:
        for f in (src, obj):
            if os.path.exists(f):
                os.remove(f)
        subprocess.run(['ninja', '-f', 'catalogue.ninja', obj], capture_output=True)
    print('%d faults injected, %d caught' % (len(CAUGHT) + len(FAILED), len(CAUGHT)))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
