#!/usr/bin/env python3
"""test_asset_index.py: the index (tools/asset_index.py), the list of files (tools/asset_files.py) and the check of the pictures
(tools/check_images.py) on a build of the original ROM: answers that are known from elsewhere, the index against itself, and
a fault planted for every rule, which the check must name.

    ninja -f catalogue.ninja build/eltail.jp.catalogue.json && .venv/bin/python3 tools/test_asset_index.py

It writes nothing in the tree. Exit status 1 when something is wrong."""
import collections
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
sys.path.insert(0, 'tools')
import asset_catalogue as ac            # noqa: E402
import asset_files                      # noqa: E402
import asset_index                      # noqa: E402
import check_images                     # noqa: E402

fails = 0


def check(ok, what, got=''):
    global fails
    fails += not ok
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', what, '' if ok else ': ' + str(got)[:300]))


# -- what is known from the headers, the pages and the loads ----------------------------------------------------------
ix = asset_index.Index('.')
E, F = collections.defaultdict(list), {f['id']: f for f in ix.files}
for e in ix.entities:
    E[e['kind']].append(e)
count = lambda header, pattern: len(set(re.findall(r'^#define (%s) +\S' % pattern, open(header, encoding='utf-8').read(), re.M)))
named = lambda kind, name: next(e for e in E[kind] if e['name'].get('en') == name)
paths = lambda e, k='files': {F[i]['path'] for i in e[k]}
check(len(E['monster']) == count('src/actors/enemy_ids.h', r'MONSTER\d_\w+') == len({e['name']['en'] for e in E['monster']}), 'every monster of enemy_ids.h, each with a name of its own')
check(len(E['boss']) == count('src/actors/enemy_ids.h', r'BOSS_\w+') and len(E['map']) == count('src/world/map_ids.h', r'MAP_[A-Z]\w*'), 'every boss and every map of the headers')
check(all(e['game'].get('constant') for k in ('monster', 'boss', 'map', 'spell', 'item') for e in E[k]), 'each has its constant')
hare = named('monster', 'Were Hare')
check(hare['game'] == dict(constant='MONSTER0_WERE_HARE', set=0, number=0) and [r['room'] for r in hare['met_in']] == ['2.0', '5.0'] and hare['moves'] == ['SPELL_WIND_CUTTER_1'],
      'the Were Hare: its constant, the rooms and the move that docs/MONSTERS.md gives it', hare)
check({a['number']: a.get('role') for a in hare['models'][0]['animations']} == {0: 'standing', 1: 'walking', 2: None, 3: 'hit', 4: None, 5: 'move 0'}, 'what its animations are for')
check(len(hare['files']) == 30 and all(p.startswith(hare['folder'] + '/') for p in paths(hare)), 'its 30 files, all in its folder', paths(hare))
shannon = named('person', 'Shannon')
page = next(l for l in open('docs/WORLD_INDEX.md', encoding='utf-8') if re.match(r'\| [^|]+ \| Shannon \| [0-9]', l)).split(' | ')[2]
check(set(shannon['gives']) == {'ITEM_ELETALE_BOOK', 'ITEM_DARK_GAOL_KEY'} and [r['room'] for r in shannon['placed']] == page.split(', '),
      'Shannon: what she gives, and the rooms that docs/WORLD_INDEX.md has her in', (shannon.get('gives'), [r['room'] for r in shannon['placed']], page))
check(len(named('person', 'Sheep')['models']) == 2 and len(named('person', 'Leonardo')['models']) == 2, 'two people have two models')
held = next(f for f in ix.files if f['path'].endswith('held_objects/tex_01.i4.png'))
folders = {d for d, _, ns in os.walk('assets/actors/people') for n in ns if n.endswith('.gfx.inc.c') and re.search(r'\bgNpcHeldTex_01\b', open(os.path.join(d, n), encoding='utf-8').read())
           and '/unplaced/' not in d.replace(os.sep, '/') and '/shared/' not in d.replace(os.sep, '/')}
owners = {F[i]['path'].rsplit('/', 1)[0] for e in E['person'] if held['id'] in e['shared_files'] for i in e['files'] if F[i]['path'].endswith('.gfx.inc.c')}
check(folders and folders <= owners, 'the picture that most people share belongs to everyone whose lists name it (%d folders)' % len(folders), sorted(folders - owners)[:4])
check(all(e['files'] for k in ('monster', 'boss', 'person', 'map', 'song', 'item', 'player') for e in E[k]), 'every thing with a body has files of its own')

with open(asset_index.CATALOGUE, encoding='utf-8') as f:
    doc = json.load(f)
ix.read_past(doc)
after = {r['file']: r['bytes'] for f in ix.files if f['path'].endswith('held_objects/tex_02.i4.png') for r in f['read_past_by']}
check({F[i]['path'].split('/')[-2]: n for i, n in after.items()} == {'edgar': 0x18, 'ryure': 0x8}, 'who reads past a picture into the next one: the two that tools/asset_constraints.tsv tells of', after)
after = [(r['symbol'], r['bytes'], r.get('raw')) for f in ix.files if f['path'].endswith('held_objects/tex_11.rgba16.png') for r in f['read_past_by']]
check(sorted(after, key=str) == [('gNpcHeldDL_00Raw', 0xE0, True), ('gNpcHeldDL_01', 0xE0, None)], 'the two lists that read past held_objects/tex_10, the one kept as raw words marked', after)
# a scrolling model names its texture by a number (MODEL_KIND_SCROLLING): the maps that src/world/map_data.h's records give the kind to
scrolls = {}
for d, _, ns in os.walk('assets/world/maps'):
    for n in ns:
        with open(os.path.join(d, n), 'rb') as h:
            text = h.read().decode('utf-8', 'replace') if n.endswith('.c') else ''
        for k in re.findall(r'\bMODEL_KIND_SCROLLING(_\d)?\b', text):
            scrolls.setdefault(int(k[1:] or 0), set()).add(int(os.path.relpath(d, 'assets/world/maps').replace(os.sep, '/').split('/')[0][:2]))
has = lambda path: {e['game']['number'] for e in E['map'] for p in paths(e) | paths(e, 'shared_files') if re.search(path, p)}
got = [has(r'/%s\.rgba16\.png$' % n) for n in ('gameplay_common/tex_093b0', 'gameplay_common/tex_0a3b0', r'maps/32_\w+/tex_18', r'maps/17_\w+/tex_06', r'maps/27_\w+/tex_17')]
check(got == [scrolls[k] for k in range(5)] == [{3, 5}, {4, 5, 7, 10}, {32}, {17}, {27}], 'a scrolling texture belongs to the maps whose models have its kind', (got, scrolls))
exact = {m: {re.sub(r'.*/(\w+/tex_\w+)\.rgba16\.png$', r'\1', F[p]['path'] if p in F else p) for p in ix.scrolling(m, ix.W.R.maps[m][1])} for m in range(len(ix.W.R.maps))}
want = {m: {n for k, n in enumerate(('gameplay_common/tex_093b0', 'gameplay_common/tex_0a3b0')) if m in scrolls[k]} for m in exact}
check(all(len(exact[m]) == 1 and '_common' not in str(exact[m]) for m in (17, 27, 32)) and all(exact[m] == want[m] for m in exact if m not in (17, 27, 32)), 'and to no other: each map has the scrolling textures of its own kinds alone', exact)
horse = named('person', 'Horse')
unplayed = {F[i]['path'] for f in ix.files if f['path'] in paths(horse) and '.anim' in f['path'] for i in f['uses'] if 'chr00d90' in F[i]['path']}
check(unplayed and not unplayed & (paths(horse) | paths(horse, 'shared_files')), 'what only an animation that never plays names is not the Horse\'s', unplayed)
check('DLG_NPC_0C98' in next(f for f in ix.files if f['path'].endswith('text/npc.dialogue.txt'))['records'] and 'DLG_NPC_0C98' in named('person', 'Edgar')['says'], 'a line that is said, by its label')
place = named('person', 'Edgar')['placed'][0]
check((place['room'], place['symbol'], place['row']) == ('0.0', 'gMap00Npcs', 0) and os.path.isfile(place['file']), 'the record that places a person', place)
check({'stats', 'moves', 'place', 'name', 'words', 'talk range', 'camera', 'arena', 'HP reward'} <= {r['holds'] for r in named('boss', 'Guilty')['records']}, 'the records of a boss')

# -- the index against itself and against the disk ---------------------------------------------------------------------
back = collections.defaultdict(set)
for f in ix.files:
    for i in f['uses']:
        back[i].add(f['id'])
check(all(back[f['id']] == set(f['used_by']) for f in ix.files), 'what uses a file is what the others say they use')
check(all(os.path.isfile(f['path']) for f in ix.files), 'every file is on the disk')
on_disk = {'assets/' + os.path.relpath(os.path.join(d, n), 'assets').replace(os.sep, '/') for d, _, ns in asset_files.walk('assets') for n in ns if n[0] != '.'}
check(on_disk == {f['path'] for f in ix.files}, 'and every file on the disk is in the index', sorted(on_disk ^ {f['path'] for f in ix.files})[:4])
check(all(i in F for e in ix.entities for i in e['files'] + e['shared_files']), 'every file that a thing names is in the index')
check(all(os.path.isfile(r['file']) for e in ix.entities for r in e.get('records', ())), 'every record that describes a thing is in a file that is there',
      [r for e in ix.entities for r in e.get('records', ()) if not r['file'] or not os.path.isfile(r['file'])][:2])
check(all(os.path.isfile(p) for e in ix.entities for p in e['described_in']), 'and every page')
check(not ix.check(), 'no fault in the original\'s build', ix.check())

# the English name goes with the thing, not with the row it stands in (a table put in another order, a thing of your own added)
check(ix.names('item', 1, '魔法の火酒', 'gItemName04')['en'] == "Dragon's Potion", 'an item in another row keeps its name', ix.names('item', 1, '魔法の火酒', 'gItemName04'))
ix._original = False
check('en' not in ix.names('item', 1, 'ハーブティー', 'gItemNameOfMyOwn'), 'a thing of one\'s own does not get the name of the original\'s thing in its row')
ix._original = True

# -- a fault for every rule of the identities --------------------------------------------------------------------------
keep = (ix.rows, ix.mark, ix.committed, ix.list)


def planted(expect, what, **kw):
    for k, v in kw.items():
        setattr(ix, k, v)
    got = ix.check()
    ix.rows, ix.mark, ix.committed, ix.list = keep
    check(any(expect in g for g in got), what, got)


rows = keep[0]
put = lambda i, j, v: [r if n != i else r[:j] + [v] + r[j + 1:] for n, r in enumerate(rows)]
planted('run from entity-00001', 'a row of the registry taken out', rows=rows[:5] + rows[6:])
planted('rows were removed', 'the last row taken out', rows=rows[:-1])
planted('two active rows', 'two identities for one record', rows=put(5, 3, rows[4][3]) if rows[5][1] == rows[4][1] else rows)
planted('run from entity-00001', 'a kind that is none', rows=put(5, 1, 'thing'))
planted('not the committed row', 'an identity given to another thing', rows=put(5, 3, '0x10'), committed=(rows, keep[1]))
planted('not the committed row', 'a retired identity given back', committed=([rows[0][:2] + ['retired'] + rows[0][3:]] + rows[1:], keep[1]))
planted('its number is', 'the number of another thing', rows=put(5, 5, rows[4][5]))
planted('run from entity-00001', 'a place written another way', rows=put(5, 3, rows[5][3].lower()))
planted('went down', 'the mark lowered', committed=(rows, keep[1] + 1))
planted('have one identity', 'two files with one identity', list=keep[3][:1] + [keep[3][1]._replace(id=keep[3][0].id)] + keep[3][2:])
planted('has no identity', 'a file without one', list=[keep[3][0]._replace(id=None)] + keep[3][1:])
planted('no file has it', 'an identity whose file is gone', list=[f for f in keep[3] if f.path != keep[3][900].path])

# -- what an earlier version left in assets/ ----------------------------------------------------------------------------
tmp = tempfile.mkdtemp(prefix='asset_index_')
try:
    for f in ('actors/new/dl_00.gfx.inc.c', 'old_block/dl_00.gfx.inc.c', '.original/actors/new/dl_00.gfx.inc.c'):
        os.makedirs(os.path.dirname(os.path.join(tmp, 'assets', f)), exist_ok=True)
        open(os.path.join(tmp, 'assets', f), 'w').close()
    with open(os.path.join(tmp, asset_files.LIST), 'w', encoding='utf-8') as f:
        f.write('# id\tpath\n' + '\t'.join(('asset-00001', 'actors/new/dl_00.gfx.inc.c', 'display-list', 'new', '0x10', '0x10')) + '\n')
    got = [os.path.join(d, n) for d, _, ns in asset_files.walk_listed(os.path.join(tmp, 'assets'), tmp) for n in ns]
    check(got == [os.path.join(tmp, 'assets', 'actors/new/dl_00.gfx.inc.c')], 'the build passes over the files of an earlier version', got)
    check(any(ns for _, _, ns in asset_files.walk_listed('src')), 'and other folders are walked whole')
finally:
    shutil.rmtree(tmp)

def refuses(f, *a):
    try:
        f(*a)
    except SystemExit as ex:
        return str(ex)
    return ''


ix.rows = rows[:-1]
check('rows were removed' in refuses(ix.mint), 'no new identity while a row is missing: it could be the missing one, for another thing')
ix.rows = rows

# -- what a change of the configuration does to a file's identity -------------------------------------------------------
tmp = tempfile.mkdtemp(prefix='asset_index_')
try:
    os.makedirs(os.path.join(tmp, 'tools'))
    for f in ('symbol_addrs.txt', asset_files.REGISTRY, asset_files.BASEROM):
        shutil.copyfile(f, os.path.join(tmp, f))
    with open(asset_files.CONFIG, encoding='utf-8') as f:
        config = f.read()
    was = {f.path: f.id for f in asset_files.files('.')}
    a, b = 'actors/monsters/were_hare/vtx_00', 'actors/creatures/a_hare/body'
    line = re.search(r'\n( +- \[)(0x[0-9A-F]+)(, vtx, )%s\]' % re.escape(a), config)

    def changed(text):
        with open(os.path.join(tmp, asset_files.CONFIG), 'w', encoding='utf-8') as f:
            f.write(text)
        os.utime(os.path.join(tmp, asset_files.CONFIG), (len(text), len(text) + hash(text) % 1000))
        rows = asset_files.files(tmp)
        return {f.path: f.id for f in rows}, asset_files.faults(rows, tmp)
    now, bad = changed(config.replace(a + ']', b + ']'))
    check(now[b + '.vtx.inc.c'] == was[a + '.vtx.inc.c'] and not bad, 'a file keeps its identity under another name in another folder', bad)
    now, bad = changed(config.replace(line.group(0), line.group(0) + '\n      - [0x%X, vtx, %s_b]' % (int(line.group(2), 16) + 0x20, a)))
    check(now[a + '.vtx.inc.c'] == was[a + '.vtx.inc.c'] and now[a + '_b.vtx.inc.c'] is None and any('has no identity' in x for x in bad), 'of a file made two, the one with the first byte keeps it and the other asks for one', bad)
    check(any('its row says' in x and 'was 0x' in x for x in bad), 'and its row has to say the new length, with the old one in its note', bad)
    first = re.search(r'\n( +- \[)(0x[0-9A-F]+)(, rgba16, )actors/monsters/were_hare/tex_081\.rgba16', config) or re.search(
        r'\n( +- \[)(0x[0-9A-F]+)(, rgba16, )actors/monsters/were_hare/tex_\d+[^\]]*', config)
    now, bad = changed(config.replace(first.group(0), first.group(0).replace(first.group(2), '0x%X' % (int(first.group(2), 16) + 0x10))))
    check(any('has no identity' in x for x in bad), 'a picture whose first byte moved is not the same one unsaid', bad)
    with open(os.path.join(tmp, asset_files.REGISTRY), encoding='utf-8') as f:
        registry = f.read()

    def registry_with(text):
        with open(os.path.join(tmp, asset_files.REGISTRY), 'w', encoding='utf-8') as f:
            f.write(text)
        got = changed(config)[1], refuses(asset_files.mint, tmp)
        with open(os.path.join(tmp, asset_files.REGISTRY), 'w', encoding='utf-8') as f:
            f.write(registry)
        return got
    regs = [l for l in registry.split('\n') if l.startswith('asset-')]
    two = [l.split('\t') for l in regs if '\tvertices\t' in l][:2]
    swapped = registry.replace('\t'.join(two[0]), '\t'.join(two[0][:3] + two[1][3:4] + two[0][4:])).replace('\t'.join(two[1]), '\t'.join(two[1][:3] + two[0][3:4] + two[1][4:]))
    for expect, what, text in (('other bytes', 'two rows with their places exchanged', swapped), ('rows were taken out', 'the last row taken out', registry.replace(regs[-1] + '\n', '')),
                               ('in order', 'a row in the middle taken out', registry.replace(regs[700] + '\n', ''))):
        bad, said = registry_with(text)
        check(any(expect in x for x in bad) and expect in said, what + ': named, and no new identity is given', (bad[:2], said))
    now, bad = changed(config.replace(line.group(0), ''))
    check(any(was[a + '.vtx.inc.c'] in x for x in bad), 'a file taken into the one before it: the identity left over is named', bad)
    now, bad = changed(config.replace('were_hare/vtx_01]', 'were_hare/vtx_00]'))
    check(any('two pieces' in x for x in bad), 'two files with one name', bad)
finally:
    shutil.rmtree(tmp)

# -- the pictures against what loads them ------------------------------------------------------------------------------
import record_catalogue                 # noqa: E402
c = ac.Catalogue().run()
c.identify(ac.read_registry(), ac.read_mark())
c.geometry = record_catalogue.records(c)['geometry']
accepted = ac.read_rows(ac.CONSTRAINTS, 5)
check(check_images.faults(c, accepted) == ([], []), 'every load of the original fits its picture, or is one of the accepted')
pic = lambda name: next(a for a in c.assets if name in a['names'])


def picture(expect, what, a, notes=False, refs=(), **kw):
    old, was = {k: a[k] for k in kw}, [{k: dict(v) if isinstance(v, dict) and k != 'asset' else v for k, v in r.items()} for r in refs]
    a.update(kw)
    for r in refs:
        r.update(size=a['size'], timg=dict(r['timg'], width=a['width'] if r['load'] == 'tile' else r['timg']['width']),
                 render=dict(r['render'], line=(a['width'] * a['bits'] + 63) // 64))
    bad, said = check_images.faults(c, accepted if kw.get('_accepted') is None else [])
    a.update(old)
    for r, w in zip(refs, was):
        r.update(w)
    got = said if notes else bad
    check(not bad if expect is None else any(expect in x for x in got) and (notes or bool(bad)) and not (notes and bad), what, bad + said)


ear = pic('gMonSet0Tex_080')                                            # 8 x 8, RGBA16, one load
loads = [r for r in c.refs if r['asset'] is ear and r['by'] == 'list']
picture('loads it in rows of 16', 'a picture twice as wide, its list as it was', ear, width=16, height=16, size=512)
picture(None, 'and with its list changed to it', ear, refs=loads, width=16, height=16, size=512)
picture('bytes more than it has', 'a picture half as high', ear, height=4, size=64)
picture('nothing loads its rows from 8', 'a picture twice as high is only noted', ear, notes=True, height=16, size=256)
picture('loads it as RGBA16', 'a picture of another format', ear, fmt='IA', bits=8, size=64)
sheet = next(a for a in c.assets if a['file'] and a['file'].endswith('menus/sheet/sprite_00.ci8.png'))
picture('gMenu', 'a sprite whose size a table gives', sheet, width=32, height=32, size=1024)
code = next(r for r in c.refs if r['by'] == 'code' and isinstance(r.get('loads'), list) and r['asset']['kind'] == 'texture' and r['asset']['coverage'] == 'typed' and
            any(p.get('width') and p.get('bits') and p['kind'] == 'tile' for p in r['loads']))
picture(code['symbol'], 'a picture that the game\'s C loads itself (%s)' % code['symbol'], code['asset'], width=2 * code['asset']['width'], size=2 * code['asset']['size'])
check(check_images.faults(c, accepted[1:])[0], 'one of the original\'s own uses, were it not accepted')
print('FAILED: %d' % fails if fails else 'OK')
sys.exit(1 if fails else 0)
