#!/usr/bin/env python3
"""asset_index.py: what belongs to what, and who uses it (docs/CATALOGUE.md, "The index"): the monsters, the bosses, the
people, Brian, the maps, the spells, the items, the songs and the sounds, each with its names, its files and its relations;
and every extracted file with what it uses and what uses it.

    .venv/bin/python3 tools/asset_index.py find WORDS       a thing or a file by its name: find were hare
    .venv/bin/python3 tools/asset_index.py uses WHAT        who uses a file, a record or an identity, and what it uses
    .venv/bin/python3 tools/asset_index.py show ID          everything the index has on an identity, as JSON
    .venv/bin/python3 tools/asset_index.py check            the identities of the things against this build
    .venv/bin/python3 tools/asset_index.py mint             an identity for each thing of the original without one
    .venv/bin/python3 tools/asset_index.py build CATALOGUE  add the index to the catalogue (catalogue.ninja runs it)

`find`, `uses` and `show` read build/eltail.jp.catalogue.json, which they have ninja bring up to date first.

Nothing here is kept by hand but the identities (tools/entity_ids.tsv). Which file uses which is read from the linked
program: every relocation of every object names what it leads to. What belongs to a thing is what can be reached from its
own records. The names come from the game's own strings, tools/world_names.tsv and the headers' constants, the places from
tools/world.py. So the index of a changed build tells of the changed game.

The build's Python (.venv): PyYAML reads the configuration."""
import bisect
import collections
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_files                              # noqa: E402

CATALOGUE, REGISTRY = 'build/eltail.jp.catalogue.json', 'tools/entity_ids.tsv'
ID_FORMAT = 'entity-%05d'
PAGES = {'player': ['docs/PLAYER.md'], 'monster': ['docs/MONSTERS.md'], 'boss': ['docs/MONSTERS.md'],
         'person': ['docs/NPCS.md', 'docs/WORLD_INDEX.md'], 'map': ['docs/MAPS.md', 'docs/WORLD.md'],
         'spell': ['docs/SPELLS.md', 'docs/EFFECTS.md'], 'item': ['docs/INTERFACE.md', 'docs/WORLD.md'],
         'song': ['docs/AUDIO.md'], 'sound': ['docs/AUDIO.md']}
HEAD = '''# tools/entity_ids.tsv: the identities of the game's things in the index (docs/CATALOGUE.md, "The index"; tools/asset_index.py).
# One row per identity. It is a name, not a place: it says nothing of the thing's name, its number in a table or its files, so
# none of those can change it. The rules are the asset registry's (tools/asset_ids.tsv): append-only, the rows from
# entity-00001 in order, none deleted, moved or renumbered, an identity never given to another thing.
# Columns: id; kind; status (active, retired); rom: where the record that tells the thing from all others begins in the original
# ROM: the record of its name, or, for a thing without one, its own record (a map's file, a song, a sound, the row of a
# boss's spell); batch: the run that gave it; number: the thing's place in the original's table (4; 0.12, a set or a school and
# a place in it), under which tools/world_names.tsv has its English name, so that the name stays with the thing when a table is
# put in another order; note: the record, and the thing's name then, for a reader.
'''




def read_registry(text):
    """(the rows, the highest identity ever given) of the registry's text"""
    m = re.search(r'^# highest identity given: entity-(\d{5})$', text, re.M)
    return [l.split('\t') for l in text.split('\n') if l.startswith('entity-')], int(m.group(1)) if m else None


def committed_registry():
    """the rows and the mark of the version that this registry is held to, as the asset registry is (asset_catalogue.py,
    registry_baseline): the last commit's, or, where nothing changed since, the one before it; None without a history"""
    import asset_catalogue as ac
    git = lambda *a: (lambda p: p.stdout.decode('utf-8') if p.returncode == 0 else None)(subprocess.run(['git', *a], capture_output=True))
    try:
        head, work, before = git('show', 'HEAD:' + REGISTRY), None, None
        with open(REGISTRY, encoding='utf-8') as f:
            work = f.read()
        last = (git('log', '-1', '--format=%H', '--', REGISTRY) or '').strip() if head == work else ''
        before = git('show', '%s^:%s' % (last, REGISTRY)) if last else None
    except OSError:
        return None
    text, _ = ac.registry_baseline(work, head, before)
    return read_registry(text) if text else None


# ------------------------------------------------------------------------------------------------ the linked program

class Graph:
    """the symbols of every linked object, and which names which"""

    def __init__(self, c):
        import asset_catalogue as ac
        self.c, self.ac = c, ac
        self.defs, self.starts, self.uses, self.used = {}, {}, collections.defaultdict(set), collections.defaultdict(set)
        self.blocks = collections.defaultdict(set)      # block -> the nodes that name where it lies in the ROM, to load it
        paths, objects = sorted({p for e in c.ld.values() for p, _ in e}), {}
        for p in paths:
            if not c.built(p):
                continue
            objects[p] = o = ac.Elf(p)
            found = collections.defaultdict(list)
            for n, v, size, typ, bind, sx in o.symbols():
                if n and typ in (0, 1, 2) and 0 < sx < 0xFF00 and n[0] not in '.$' and not n.startswith('_binary_'):
                    found[o.sections[sx]['name']].append((v, n, size))
            for sec, d in found.items():
                d.sort()
                self.defs[(p, sec)] = d
                self.starts[(p, sec)] = [x[0] for x in d]
        for p, o in objects.items():
            syms = o.symbols()
            for shndx, rl in o.relocations().items():
                sec = o.sections[shndx]['name']
                pl = c.place.get((p, sec))
                if pl is None:
                    continue
                for off, typ, si, addend in ac.with_addends(o.section_data(shndx), rl):
                    if typ == ac.R_MIPS_HI16:
                        continue                        # its LO16 counts the use once
                    r = c.resolve(p, o, syms[si], addend, pl[0])
                    if r[0] == 'segment' and r[1].endswith('_ROM_START'):
                        self.blocks[r[1][:-len('_ROM_START')]].add(self.node((p, sec), off))
                    if r[0] == 'asset':
                        a = r[1]
                        to = (*a['object'], a['names'][0]) if a.get('type') == 'pngarray' else self.node(a['object'], 0)
                    elif r[0] == 'holder' and r[5:] != ('absolute',):
                        to = self.node(r[1], r[2])
                    else:
                        continue
                    by = self.node((p, sec), off)
                    if by != to:
                        self.uses[by].add(to)
                        self.used[to].add(by)

    def node(self, section, off):
        """(object, section, symbol) whose bytes hold the offset; '' for the symbol where the object names none before it"""
        i = bisect.bisect_right(self.starts.get(section, ()), off) - 1
        return (*section, self.defs[section][i][1] if i >= 0 else '')

    def at(self, section, vma):
        """the node at an address of an output section, or None"""
        c = self.c
        items = c.items.get(section, [])
        i = bisect.bisect_right(c.item_starts.get(section, []), vma) - 1
        if i < 0 or not items[i][0] <= vma < items[i][0] + items[i][1]:
            return None
        return self.node((items[i][2], items[i][3]), vma - items[i][0])

    def reach(self, roots, stop=lambda n: False):
        seen, q = set(), [n for n in roots if n]
        while q:
            n = q.pop()
            if n not in seen:
                seen.add(n)
                q += [x for x in self.uses.get(n, ()) if not stop(x)]
        return seen


# ------------------------------------------------------------------------------------------------ the index

class Index:
    def __init__(self, root='.'):
        import asset_catalogue as ac
        import asset_patches
        self.root, self.problems = root, []
        self.c = ac.Catalogue()
        self.c.read_typed()
        self.g = Graph(self.c)
        self.list = asset_files.files(root)
        self.by_path = {f.path: f for f in self.list}
        # the nodes that are each file's: an object of its own; else the records it defines, inside the C file or the table
        # that takes it in
        self.file_of, self.nodes, texts, defined = {}, collections.defaultdict(set), {}, {}
        sections = collections.defaultdict(list)
        for p, sec in self.c.place:
            sections[p].append(sec)
        for f in self.list:
            obj = 'build/assets/%s.o' % f.path
            if obj in sections:
                for sec in sections[obj]:
                    self.nodes[f.path] |= {(obj, sec, n) for _, n, _ in self.g.defs.get((obj, sec), ())} | {(obj, sec, '')}
            elif f.path.endswith(('.inc.c', '.txt')):
                with open(os.path.join(root, 'assets', f.path), encoding='utf-8') as h:
                    texts[f.path] = [n for n, _, _ in asset_patches.records(h.read().splitlines(True), f.path)]
        for (p, sec), d in self.g.defs.items():
            for _, n, _ in d:
                defined.setdefault(n, (p, sec, n))
        for a in (a for v in self.c.inner.values() for _, _, a in v):
            self.nodes[a['file'][len('assets/'):]].add((*a['object'], a['names'][0]))
        for path, names in texts.items():
            self.nodes[path] |= {defined[n] for n in names if n in defined}
        for kind, label in (('sound', None), ('song', 'gSong%02d')):
            for f in (f for f in self.list if f.kind == kind):
                n = int(re.search(r'(\d+)\.\w+$', f.path).group(1))
                name = label % n if label else {'music': 'gMusicSample%02d', 'sfx': 'gSfxSample%02d'}[f.path.split('/')[-2]] % n
                if name in defined:
                    self.nodes[f.path].add(defined[name])
        order = sorted(self.nodes, key=lambda p: (p.endswith(('.inc.c', '.s')), p))     # a picture, a sound before the file round it
        for p in order:
            for n in self.nodes[p]:
                self.file_of.setdefault(n, p)
        self.defined = defined
        self.place_of = {}
        for (n, _), at in asset_files.record_places(root, os.path.join(root, asset_files.CONFIG)).items():
            self.place_of.setdefault(n, at)
        self.place_of.update(asset_files.sound_places(root))
        self.rows, self.mark = [], 0
        if os.path.isfile(REGISTRY):
            with open(REGISTRY, encoding='utf-8') as h:
                self.rows, self.mark = read_registry(h.read())
        self.committed = committed_registry()
        self.ids = {(r[1], int(r[3], 16)): r[0] for r in self.rows if r[2] == 'active'}
        self.row, self.called, self._original = {r[0]: r for r in self.rows}, {}, None
        self.things()

    # -- small readers ------------------------------------------------------------------------------------------------
    def symbol(self, section, addr, like=''):
        """the name the build gives an address of a section, or None"""
        found = [n for n in self.c.names_at.get((section, addr), ()) if re.search(like, n) and not re.search(r'__(png|c|s|txt)$|_bin$', n)]
        return sorted(found, key=lambda n: (n not in self.place_of, n))[0] if found else None

    def constants(self, header, pattern):
        """{the groups of the pattern's number: the constant}"""
        with open(os.path.join(self.root, header), encoding='utf-8') as f:
            return {int(m.group(2), 0): m.group(1) for m in re.finditer(r'^#define\s+(%s)\s+(0x[0-9A-Fa-f]+|\d+)\b' % pattern, f.read(), re.M)}

    def record(self, holds, name, row=None, row_name=None):
        """a record that describes a thing: what it holds, its symbol and file, and the row there"""
        n = self.defined.get(name)
        f = self.file_of.get(n)
        r = dict(holds=holds, symbol=name, file='assets/' + f if f else n and re.sub(r'^build/(.*)\.o$', r'\1', n[0]))
        if row is not None:
            r['row'] = row
        if row_name:
            r['row_name'] = row_name
        return r

    def number(self, kind, key, anchor):
        """the number under which the names file has a thing: its place in the original's table, which its identity keeps. A
        thing that the original does not have has none: the name of the original's thing in that row is not its own"""
        at = self.place(anchor)
        row = self.row.get(self.ids.get((kind, at)))
        return row[5] if row else str(key) if self.original() else None

    def place(self, anchor):
        symbol, off = anchor if isinstance(anchor, tuple) else (anchor, 0)
        at = self.place_of.get(symbol)
        return None if at is None else at + off

    def names(self, kind, key, ja=None, anchor=None):
        W, out = self.W, {}
        if anchor is not None:
            key = self.number(kind, key, anchor)
        if ja or W.name(kind, key, 'game'):
            out['ja'] = ja or W.name(kind, key, 'game')
        for source in ('project', 'quest64', 'translation', 'editorial'):
            v = W.names.get((kind, str(key)), {}).get(source)
            if v and 'en' not in out:
                out.update(en=v[0][0], en_source=source, evidence=v[0][1])
            elif v and source == 'quest64' and v[0][0] != out.get('en'):
                out['quest64'] = v[0][0]
        return out

    def add(self, kind, anchor, names, roots=(), files=(), **more):
        """a thing: `anchor` the record that tells it from all others (a symbol, or (symbol, the row's offset)), `roots` the
        records everything of its own is reached from, `files` what belongs to it besides"""
        symbol, off = anchor if isinstance(anchor, tuple) else (anchor, 0)
        at = self.place_of.get(symbol)
        e = dict(id=self.ids.get((kind, at + off)) if at is not None else None, kind=kind, name=names, told_by=symbol)
        if off:
            e['told_by'] = '%s + 0x%X' % (symbol, off)
        e.update((k, v) for k, v in more.items() if v not in (None, [], {}))
        g = e.get('game', {})
        e['_number'] = '' if 'number' not in g else '.'.join(str(g[k]) for k in ('set', 'school', 'number') if k in g)
        self.called[(kind, e['_number'])] = names.get('en')
        e['_rom'], e['_roots'], e['_files'] = None if at is None else at + off, [self.defined.get(r) for r in roots], set(files)
        self.entities.append(e)
        return e

    def model(self, section, table, roles):
        """a model by its animation table: the parts of each animation, what plays it, the file of its keys"""
        E, L = self.W.b.elf, self.W.R.L['AnimEntry']
        s = E.sym(table, section) if section else E.sym(table)
        out = []
        for i in range(s['size'] // L.size):
            r = self.W.b.decode(L, E.bytes_at(s['value'] + i * L.size, L.size, section=s['section']))
            n = self.g.at(s['section'], r['parts']) if r['parts'] else None
            a = dict(number=i, role=roles.get(i), parts=r['count'], frames=r['frames'])
            if n in self.file_of:
                a['file'] = 'assets/' + self.file_of[n]
            out.append({k: v for k, v in a.items() if v is not None})
        return dict(table=table, animations=out)

    # -- the things of the game -----------------------------------------------------------------------------------------
    def things(self):
        import world
        self.W = W = world.World(self.root)
        self.entities = []
        for read in (self.player, self.monsters, self.bosses, self.people, self.maps, self.spells, self.items, self.sounds):
            read()
        self.own()
        self.describe_files()

    def player(self):
        table = self.symbol('.brian_model', self.W.ptrs('gBrianAnims', 1)[0])
        role = {n: c[len('BRIAN_ANIM_'):].lower().replace('_', ' ') for n, c in
                self.constants('src/actors/player.h', r'BRIAN_ANIM_\w+').items()}
        files = [f.path for f in self.list if f.segment == 'brian_model' or f.segment.startswith('brian_anim_')]
        model = self.model('.brian_model', table, role)
        for a in model['animations']:                   # each animation is a file of its own, loaded when it plays
            a['file'] = next('assets/' + f.path for f in self.list if f.segment == 'brian_anim_%02d' % a['number'])
        self.add('player', table, dict(en='Brian', en_source='quest64'), files=[f for f in files if not f.endswith('.bin')], models=[model])

    def monsters(self):
        W, b = self.W, self.W.b
        size = W.L['MonsterBaseData'].size
        spells = self.constants('src/battle/spell_ids.h', r'SPELL_[A-Z]\w*')
        for s, st in enumerate(W.recs('MonsterSet', b.addr('gMonsterSets'), W.count('gMonsterSets'))):
            sec, const = '.monsters_%d' % s, self.constants('src/actors/enemy_ids.h', r'MONSTER%d_\w+' % s)
            base = self.symbol(sec, st['baseStats'])
            count = b.elf.sym(base, sec)['size'] // size
            words = lambda a: [int.from_bytes(b.elf.bytes_at(a + 4 * i, 4, section=sec), 'big') for i in range(count)]
            names, anims = words(st['namePtr']), words(st['anims'])
            for k, r in enumerate(W.recs('MonsterBaseData', st['baseStats'], count, sec)):
                m = r['monsterID']
                name, table = self.symbol(sec, names[m]), self.symbol(sec, anims[m], 'Anims')
                options = self.symbol(sec, r['aiOptions'])
                role, moves = {0: 'standing', 1: 'walking'}, []
                for i, o in enumerate(W.recs('EnemyAIOption', r['aiOptions'], r['aiOptionCount'], sec)):
                    spell = spells.get(o['action_tag'] & 0xFFF) if o['action_tag'] & 0x8000 else None
                    moves.append(spell or 'a blow')
                    for member, what in (('anim', ''), ('next_anim', ', held'), ('recover_anim', ', its end')):
                        if o[member] >= 0:
                            role.setdefault(o[member], 'move %d%s' % (i, what))
                role.setdefault(r['hitAnim'], 'hit')
                met = W.monsters.get((s, m))
                rooms = [world_room(W, *x) for x in met['rooms']] if met else []
                self.add('monster', name, self.names('monster', '%d.%d' % (s, m), W.hud_string(names[m], sec), name), (table, options, name),
                         game=dict(constant=const.get(m), set=s, number=m), models=[self.model(sec, table, role)],
                         records=[self.record('stats', base, k, const.get(m)), self.record('moves', options), self.record('name', name)],
                         moves=moves, met_in=rooms)

    def bosses(self):
        W, b = self.W, self.W.b
        const = self.constants('src/actors/enemy_ids.h', r'BOSS_\w+')
        base = W.recs('MonsterBaseData', b.addr('gBossBaseData'), len(W.bosses))
        tables = W.ptrs('gBossAnimTables', len(W.bosses))
        for x in W.bosses:
            i, r = x['id'], base[x['id']]
            found = [(sec, n) for (sec, at), ns in self.c.names_at.items() if sec.startswith('.boss_') and at == tables[r['monsterID']]
                     for n in ns if n.endswith('Anims')]
            # the boss files share their link address: the one that gBossFiles loads for this boss is his
            own = 'boss_' + const[i][len('BOSS_'):].lower()
            sec, table = next((f for f in found if f[0] == '.' + own), found[0])
            options = self.symbol(b.elf.sym('gBossBaseData')['section'], r['aiOptions'])
            role = {0: 'standing', 1: 'walking', r['hitAnim']: 'hit'}
            for k, o in enumerate(W.recs('EnemyAIOption', r['aiOptions'], r['aiOptionCount'])):
                for member, what in (('anim', ''), ('next_anim', ', held'), ('recover_anim', ', its end')):
                    if o[member] >= 0:
                        role.setdefault(o[member], 'move %d%s' % (k, what))
            told = []
            for holds, name, like in (('name', 'gBossNames', 'Name'), ('scene name', 'gBossSceneNames', 'Name'), ('words', 'gBossSceneTexts', 'Text')):
                n = self.symbol(b.elf.sym(name)['section'], W.ptrs(name, len(W.bosses))[i], like)
                told += [self.record(holds, n)] if n else []
            told += [self.record(holds, name, i, const.get(i)) for holds, name in (
                ('talk range', 'gBossTalkRadii'), ('camera', 'gBossCameraSetups'), ('arena', 'gBossBattleRadii'),
                ('HP reward', 'gBossHpBonus'), ('MP reward', 'gBossMpBonus'))]
            self.add('boss', table, self.names('boss', i, x['name'], table), (table,), [f.path for f in self.list if f.segment == sec[1:] and f.kind != 'raw'],
                     game=dict(constant=const.get(i), number=i), models=[self.model(sec, table, role)],
                     records=[self.record('stats', 'gBossBaseData', i, const.get(i)), self.record('moves', options),
                              self.record('place', 'gBossPlacements', i, const.get(i))] + told, met_in=[world_room(W, x['map'], x['room'])])

    def people(self):
        W = self.W
        with open(os.path.join(self.root, 'build/include/dialogue/npc.h'), encoding='utf-8') as f:
            text = {int(m.group(2), 0): m.group(1) for m in re.finditer(r'^#define (DLG_NPC_\w+)\s+(\w+)', f.read(), re.M)}
        items = self.constants('src/interface/item_ids.h', r'ITEM_[A-Z]\w*')
        for ja, placed in W.characters.items():
            tables, names, says, gives, where = {}, set(), [], [], []
            for c in placed:
                r, area = W.R.maps[c['map']][2][c['record']], W.rooms[(c['map'], c['room'])]['area']
                for sec in ('.npc_blob_%d' % area, '.shannon_actor'):
                    t, n = self.symbol(sec, r['anims'], 'Anims'), self.symbol(sec, r['name'], 'Name')
                    if t:
                        tables.setdefault(t, (sec, set()))[1].add(r['talkAnim'])
                    if n:
                        names.add(n)
                row = self.record('', 'gMap%02dNpcs' % c['map'], c['record'])
                where.append(dict(world_room(W, c['map'], c['room']), symbol=row['symbol'], file=row['file'], row=c['record'], x=c['x'], z=c['z']))
                second = [r['altMessage']] if c['gives'] is not None or c['after_boss'] is not None else []
                says += [text[v] for v in [r['message']] + second if v in text and text[v] not in says]
                if c['gives'] is not None:
                    gives.append(items.get(c['gives'], c['gives']))
            known = sorted((self.place_of[n], n) for n in names if n in self.place_of)
            english = self.names('character', ja, ja)
            models = [self.model(sec, t, {0: 'standing', 1: 'walking', **{k: 'talking' for k in talk if k > 1}})
                      for t, (sec, talk) in sorted(tables.items())]
            # a name that stands in several files is one person's: the first in the original ROM tells who it is
            first = next((n for at, n in known if ('person', at) in self.ids), known[0][1] if known else sorted(names)[0])
            self.add('person', first, english, tables, models=models, placed=where, says=says, gives=gives,
                     records=[self.record('name', n) for n in sorted(names)])

    def maps(self):
        import ids
        W = self.W
        const = self.constants('src/world/map_ids.h', r'MAP_[A-Z]\w*')
        for m in W.maps:
            seg = 'map_%02d' % m['id']
            files = [f.path for f in self.list if f.segment == seg and f.kind != 'raw'] + self.scrolling(m['id'], '.' + seg)
            at = next(f.rom for f in self.list if f.segment == seg)
            places = [dict(ja=p, en=e, rooms=r) for (p, e), r in ids.map_places(W, m['id'])]
            small = {'And': 'and', 'Of': 'of'}
            name = ' '.join(small.get(w, w) for w in const[m['id']][len('MAP_'):].replace('_', ' ').title().split())
            own = [p['en'] for p in places if p['en'] and ids.identifier(p['en']) == const[m['id']][len('MAP_'):]]
            names = dict(en=own[0] if own else name, en_source='place' if own else 'constant')
            first = min((n for n in self.place_of.items() if n[1] >= at), key=lambda n: n[1])[0]
            self.add('map', first, names, files=files, reach=seg, game=dict(constant=const.get(m['id']), number=m['id']), places=places, rooms=m['rooms'])

    def spells(self):
        W, b, sec = self.W, self.W.b, '.spell_bank'
        const = self.constants('src/battle/spell_ids.h', r'SPELL_[A-Z]\w*')
        word = lambda a: int.from_bytes(b.elf.bytes_at(a, 4, section=sec), 'big')
        looks, spawn = b.addr('gSpellAnimDefs', sec), b.layout('EffectSpawnDef')
        defs, look = W.L['SpellDef'], b.layout('SpellAnimDef')
        for g in range(5):
            table = 'gSpellDefGroup%d' % g
            for i in range(W.spell_count(g)):
                at = word(b.addr('gSpellNames', sec) + 4 * g) if g < 4 else 0
                name = self.symbol(sec, word(at + 4 * i), 'SpellName') if at else None
                row = word(looks + 4 * g) + i * look.size
                r = b.decode(look, b.elf.bytes_at(row, look.size, section=sec))
                stages = {what: r[member] for member, what in (('model', 'itself'), ('trail_model', 'its trail'), ('land_model', 'where it lands'),
                                                              ('hit_model', 'what it hits')) if r[member] >= 0}
                draws = sorted({p for n in stages.values() for p in self.effect(n, spawn)})
                ja = W.hud_string(word(at + 4 * i), sec) if at else None
                key = '%d.%d' % (g, i)
                self.add('spell', name or (table, i * defs.size), self.names('spell', key, ja, name or (table, i * defs.size)), files=draws,
                         game=dict(constant=const.get(g << 8 | i), school=g, number=i), shows=stages,
                         records=[self.record('what it does', table, i, const.get(g << 8 | i)),
                                  self.record('its look', self.symbol(sec, word(looks + 4 * g)), i)] + ([self.record('name', name)] if name else []))

    def effect(self, n, spawn):
        """the files of a picture that a spell shows (a row of gEffectModels): its shape, its material's texture and palette,
        its movement"""
        b, sec = self.W.b, '.spell_bank'
        def word(name, i):
            y = b.elf.sym(name)
            return int.from_bytes(b.elf.bytes_at(y['value'] + 4 * i, 4, section=y['section']), 'big')
        r = b.decode(spawn, b.elf.bytes_at(b.addr('gEffectModels', sec) + n * spawn.size, spawn.size, section=sec))
        L, A = b.layout('ProjModelDef'), self.W.R.L['AnimEntry']
        m = b.decode(L, b.elf.bytes_at(b.addr('gProjModelDefs', sec) + r['texture'] * L.size, L.size, section=sec))
        a = b.decode(A, b.elf.bytes_at(b.addr('gProjAnims', sec) + r['anim'] * A.size, A.size, section=sec))
        roots = [word('gProjGfx', r['gfx']), m['texture'], a['parts']]
        if m['texture'] and not m['flags'] & b.define('PROJ_TEX_GREY'):
            roots.append(word('gProjPalettes', m['palette']))
        return {self.file_of[x] for x in self.g.reach([self.g.at(sec, v) for v in roots if v]) if x in self.file_of}

    def items(self):
        W = self.W
        const = self.constants('src/interface/item_ids.h', r'ITEM_[A-Z]\w*')
        sec = W.b.elf.sym('gItemNamePtrs')['section']
        ptrs = W.ptrs('gItemNamePtrs', len(W.items))
        for it in W.items:
            i, name = it['id'], self.symbol(sec, ptrs[it['id']], 'ItemName')
            icon = [f.path for f in self.list if f.segment == 'item_icon_%02d' % i]
            rec = [self.record('what it does', 'gItemData', i, const.get(i))] if it['record'] else []
            self.add('item', name or 'gItemName%02d' % i, self.names('item', i, it['name'], name or 'gItemName%02d' % i), files=icon,
                     game=dict(constant=const.get(i), number=i), records=rec + ([self.record('name', name)] if name else []),
                     found=[self.source(s) for s in it['sources']])

    def source(self, s):
        W, out = self.W, dict(how=s['how'])
        if s['how'] == 'monster':
            out['who'] = self.called.get(('monster', '%d.%d' % (s['set'], s['id'])))
        elif s['how'] == 'boss':
            out['who'] = self.called.get(('boss', str(s['boss'])))
        return dict(out, **(world_room(W, s['map'], s['room']) if 'room' in s else {}))

    def sounds(self):
        songs = self.constants('src/audio/sound_ids.h', r'SONG_[A-Z]\w*')
        effects = self.constants('src/audio/sound_ids.h', r'SFX_[A-Z]\w*')
        plain = lambda c, n: dict(en=c[n].split('_', 1)[1].replace('_', ' ').lower(), en_source='constant') if n in c else {}
        for f in self.list:
            if f.kind == 'song':
                n = int(f.path[-6:-4])
                self.add('song', 'gSong%02d' % n, plain(songs, n), files=[f.path], game=dict(constant=songs.get(n), number=n))
        for (p, sec), d in sorted(self.g.defs.items()):
            for _, name, _ in d:
                m = re.fullmatch(r'gSfxCtlSound(\d+)', name)
                if m:
                    n = int(m.group(1))
                    samples = {self.file_of[x] for x in self.g.reach([(p, sec, name)]) if x in self.file_of and self.file_of[x].endswith('.wav')}
                    self.add('sound', name, plain(effects, n), files=samples, game=dict(constant=effects.get(n), number=n),
                             records=[self.record('the sound', name)])

    # -- what belongs to whom ---------------------------------------------------------------------------------------------
    def scrolling(self, m, section):
        """the textures that DrawMapTranslucent (src/world/map.c) loads for a map's scrolling models. A model names its texture only by its
        kind, an index into the function's sTextures, so no address leads from the map to a texture of a block that maps share"""
        import world
        W, E = self.W, self.W.b.elf
        first, last = (W.b.define('MODEL_KIND_SCROLLING' + x) for x in ('', '_4'))
        h, sec, _ = W.R.maps[m]
        read = lambda a, n: E.bytes_at(a, n, section=sec)
        sets = {W.R.submap(m, s)['modelSet'] for s in range(h['submapCount'])}
        drawn = {t['flags'] & W.b.define('MODEL_KIND') for k in sets for t in world.placed(W, read, h, k) if not t['flags'] & W.b.define('MODEL_PATH')}
        out = set()
        for kind in (k for k in drawn if first <= k <= last):
            at = int.from_bytes(E.bytes_at(E.sym('sTextures')['value'] + 4 * (kind - first), 4), 'big')
            # several blocks are linked at one address: the map's own comes first, then a block that is in RAM with the map (interiors_common
            # only with an interior, gameplay_common only with the others)
            absent = '.gameplay_common' if h['flags'] & W.b.define('MAP_IS_INTERIOR') else '.interiors_common'
            inside = lambda x: x in E.by_name and 0 <= at - E.by_name[x]['addr'] < E.by_name[x]['size']
            home = next((x for x in (section,) + world.SHARED if x != absent and inside(x)), None)
            n = home and self.g.at(home, at)
            if n in self.file_of:
                out.add(self.file_of[n])
        return sorted(out)

    def own(self):
        """the files that each thing's own records reach, told apart: its own, and those it shares with others of the index"""
        tables = {self.defined.get(m['table']) for e in self.entities for m in e.get('models', ())}
        owners = collections.defaultdict(list)
        for k, e in enumerate(self.entities):
            seg = e.pop('reach', None)
            if seg:                                     # a map places people: they are met there, and are not part of it
                e['_roots'] = [n for p in e['_files'] for n in self.nodes[p]]
                got = self.g.reach(e['_roots'], lambda n: n in tables)
            else:
                got = self.g.reach(e['_roots'])
            e['_files'] |= {self.file_of[n] for n in got if n in self.file_of}
            for p in e['_files']:
                owners[p].append(k)
        self.owners = owners
        for k, e in enumerate(self.entities):
            files = sorted(e.pop('_files'))
            own = [p for p in files if len(owners[p]) == 1]
            e['files'], e['shared_files'] = [self.by_path[p].id for p in own], [self.by_path[p].id for p in files if len(owners[p]) > 1]
            dirs = collections.Counter(os.path.dirname(p) for p in own)
            if own:
                top = os.path.commonpath(list(dirs))
                e['folder'] = 'assets/' + (top if top.count('/') else dirs.most_common(1)[0][0])
            e['described_in'] = PAGES[e['kind']]
            del e['_roots']

    def describe_files(self):
        self.files = []
        src = lambda n: (re.sub(r'^build/(.*)\.o$', r'\1', n[0]), n[2])
        near = collections.defaultdict(set)
        for n, to in self.g.uses.items():
            if n in self.file_of:
                near[self.file_of[n]] |= {self.file_of[x] for x in to if x in self.file_of}
        back, code = collections.defaultdict(set), collections.defaultdict(set)
        for n, by in self.g.used.items():
            p = self.file_of.get(n)
            for x in by if p else ():
                (back[p].add(self.file_of[x]) if x in self.file_of else code[p].add(src(x)))
        ident = lambda ps, me: sorted(self.by_path[p].id or p for p in ps if p != me)
        for f in self.list:
            nodes = self.nodes.get(f.path, ())
            names = sorted({n for _, _, n in nodes if n})
            e = dict(id=f.id, path='assets/' + f.path, kind=f.kind, block=f.segment, original=dict(rom='0x%X' % f.rom, size='0x%X' % f.size))
            pl = next((self.c.place[(p, s)] for p, s, n in nodes if not n and (p, s) in self.c.place and self.c.place[(p, s)][2]), None)
            if pl:
                e['build'] = dict(rom='0x%X' % self.c.load_address(pl[0], pl[1]), size='0x%X' % pl[2])
            if f.kind == 'text':                        # a line that someone says has a label there
                with open(os.path.join(self.root, 'assets', f.path), encoding='utf-8') as h:
                    names = sorted(set(names) | set(re.findall(r'^@(\w+)', h.read(), re.M)))
            if names:
                e['records'] = names
            e['uses'], e['used_by'] = ident(near[f.path], f.path), ident(back[f.path], f.path)
            e['code'] = [dict(file=a, symbol=b) for a, b in sorted(code[f.path])]
            e['loaded_by'] = [dict(file=a, symbol=b) for a, b in sorted(map(src, self.g.blocks.get(f.segment, ())))]
            e['read_past_by'] = []
            e['belongs_to'] = [self.entities[k]['id'] or self.entities[k]['told_by'] for k in self.owners.get(f.path, ())]
            e['kept_as'] = None if f.kind in ('raw', 'song') else 'whole' if f.path.endswith(('.png', '.wav')) else 'patch'
            self.files.append(e)

    def read_past(self, doc):
        """the few loads of the original that read past their picture's end, from the catalogue's references: who changes what
        lies there changes what they show"""
        assets, at = {a['id']: a for a in doc['assets']}, {f['path']: f['id'] for f in self.files}
        built = [(int(f['build']['rom'], 16), int(f['build']['size'], 16), f) for f in self.files if 'build' in f]
        for r in doc['references']:
            a, size = assets.get(r['asset']), r.get('size')
            if a is None or a['coverage'] != 'typed' or not (size or r['by'] == 'table' and r.get('drawn')):
                continue
            n = int(size, 16) if size else r['drawn']['width'] * r['drawn']['height'] * r['drawn']['bits'] // 8
            lo = int(a['build']['rom'], 16) + int(a['build']['size'], 16)
            hi = int(a['build']['rom'], 16) + int(r['offset'], 16) + n
            for rom, size, f in built if hi > lo else ():
                if min(hi, rom + size) > max(lo, rom):
                    row = dict(file=at.get(r['in']['file'], r['in']['file']), symbol=r['in']['symbol'], bytes=min(hi, rom + size) - max(lo, rom), past_the_end_of=a['id'])
                    f['read_past_by'].append(dict(row, raw=True) if r['in'].get('raw') else row)     # raw: a list that nothing is known to draw

    # -- the identities ------------------------------------------------------------------------------------------------
    def registry_faults(self):
        """what is wrong with the registry by itself, and against the version that it is held to"""
        out = []
        for i, r in enumerate(self.rows):
            if r[0] != ID_FORMAT % (i + 1) or len(r) != 7 or r[2] not in ('active', 'retired') or r[1] not in PAGES or not re.match(r'0x[1-9A-F][0-9A-F]*$', r[3]):
                out.append('%s: row %d is %s: the rows run from entity-00001 in order, each with its kind and its status' % (REGISTRY, i + 1, r[0]))
                break
        if self.rows and self.mark != len(self.rows):
            out.append('%s: the highest identity given is %s, and there are %d rows: rows were removed' % (REGISTRY, self.mark, len(self.rows)))
        if len({(r[1], r[3]) for r in self.rows if r[2] == 'active'}) != sum(r[2] == 'active' for r in self.rows):
            out.append('%s: two active rows join one record' % REGISTRY)
        if self.committed:
            now = {r[0]: r for r in self.rows}
            for c in self.committed[0]:
                w = now.get(c[0])
                if w is None or w[1] != c[1] or w[3] != c[3] or w[5] != c[5] or (c[2], w[2]) == ('retired', 'active'):
                    out.append('%s: %s is not the committed row (%s, %s, %s): an identity keeps its thing, and a retired one is never given back' % (
                        REGISTRY, c[0], c[1], c[2], c[3]))
            if (self.mark or 0) < (self.committed[1] or 0):
                out.append('%s: the highest identity given went down from %s' % (REGISTRY, ID_FORMAT % self.committed[1]))
        return out

    def check(self):
        """what is wrong with the identities: the registry's rules, and in a build of the original every thing has one"""
        seen = collections.Counter(e['id'] for e in self.entities if e['id'])
        out = list(self.problems) + self.registry_faults()
        out += ['%s is given to %d things' % x for x in seen.items() if x[1] > 1]
        if self.original():
            out += ['a %s, %s: no identity (run `.venv/bin/python3 tools/asset_index.py mint`)' % (e['kind'], e['told_by'])
                    for e in self.entities if e['id'] is None]
            number = {r[0]: r[5] for r in self.rows}
            out += ['%s: its number is %s, and the original has it as %s' % (e['id'], number[e['id']] or 'none', e['_number'] or 'none')
                    for e in self.entities if e['id'] and number.get(e['id'], e['_number']) != e['_number']]
            out += ['%s: no %s of the build is told by its record (0x%X)' % (i, k, at) for (k, at), i in sorted(self.ids.items()) if i not in seen]
        return out + asset_files.faults(self.list, self.root)

    def original(self):
        """whether this build is the original game, from the linked program: the ROM in build/ may be an earlier build's"""
        if self._original is not None:
            return self._original
        import asset_catalogue as ac
        elf = ac.Elf(os.path.join(self.root, ac.ELF))
        with open(os.path.join(self.root, asset_files.BASEROM), 'rb') as f:
            rom = f.read()
        image = bytearray(max(paddr + size for _, size, _, paddr in elf.loads))
        for at, size, _, paddr in elf.loads:
            image[paddr:paddr + size] = elf.data[at:at + size]
        self._original = bytes(image) == rom
        return self._original

    def mint(self):
        bad = self.registry_faults()
        if bad:                                         # a row that is gone could be given again, to another thing
            raise SystemExit('asset_index: no identity given: ' + '; '.join(bad[:3]))
        batch, last = max([int(r[4]) for r in self.rows] or [0]) + 1, len(self.rows)
        new = []
        for e in self.entities:
            if e['id'] is None and e['_rom'] is not None:
                last += 1
                note = '%s: %s' % (e['told_by'], e['name'].get('en') or e.get('game', {}).get('constant') or 'no name')
                new.append('\t'.join((ID_FORMAT % last, e['kind'], 'active', '0x%X' % e['_rom'], str(batch), e['_number'], note)) + '\n')
        head = HEAD + '# highest identity given: %s\nid\tkind\tstatus\trom\tbatch\tnumber\tnote\n' % (ID_FORMAT % last)
        with open(REGISTRY, 'w', encoding='utf-8', newline='\n') as f:
            f.write(head + ''.join('\t'.join(r) + '\n' for r in self.rows) + ''.join(new))
        return len(new), last


def world_room(W, m, s):
    return {k: v for k, v in dict(room='%d.%d' % (m, s), place=W.place(m, s)[1]).items() if v}


def build(path=CATALOGUE):
    """the two sections `files` and `entities` put into the catalogue that asset_catalogue.py wrote"""
    ix = Index('.')
    bad = ix.check()
    for e in ix.entities:
        del e['_number']
        del e['_rom']
    with open(path, encoding='utf-8') as f:
        doc = json.load(f)
    with open(path, encoding='utf-8') as f:
        text = f.read()
    ix.read_past(doc)
    line = lambda x: json.dumps(x, ensure_ascii=False, separators=(', ', ': '))
    summary = dict(doc['summary'])
    last = summary.pop('problems')
    summary['files'] = len(ix.files)
    for k, v in sorted(collections.Counter(e['kind'] for e in ix.entities).items()):
        summary['entities: ' + k] = v
    summary['problems'] = last + len(bad)
    old = '"summary": %s,\n' % line(doc['summary'])
    at = text.index('"problems": [\n')
    assert text.count(old) == 1
    head = text[:at].replace(old, '"summary": %s,\n' % line(summary))
    parts = ['"%s": [\n%s\n],\n' % (k, ',\n'.join(line(x) for x in rows)) for k, rows in (('files', ix.files), ('entities', ix.entities))]
    tail = '"problems": [\n' + ',\n'.join(line(p) for p in doc['problems'] + bad) + '\n]\n}\n'
    with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(head + ''.join(parts) + tail)
    os.replace(path + '.tmp', path)
    print('the index: %d files, %d things (%s)' % (len(ix.files), len(ix.entities), ', '.join(
        '%d %s' % (v, k) for k, v in collections.Counter(e['kind'] for e in ix.entities).items())))
    for p in bad[:20]:
        print('PROBLEM: ' + p)
    return 1 if bad else 0


# ------------------------------------------------------------------------------------------------ asking it

def load():
    """the present build's catalogue, brought up to date"""
    when = lambda: os.stat(CATALOGUE).st_mtime_ns if os.path.isfile(CATALOGUE) else None
    before = when()
    r = subprocess.run(['ninja', '-f', 'catalogue.ninja', CATALOGUE], capture_output=True, text=True)
    doc = {}
    if os.path.isfile(CATALOGUE):
        with open(CATALOGUE, encoding='utf-8') as f:
            doc = json.load(f)
    if 'entities' not in doc or r.returncode and when() == before:     # a build that failed before it: what is there is an earlier one's
        raise SystemExit('the catalogue does not build (ninja -f catalogue.ninja %s):\n%s' % (CATALOGUE, (r.stdout + r.stderr)[-1500:]))
    if doc['problems']:
        print('note: the catalogue of this build reports %d problem(s), the first: %s (docs/CATALOGUE.md, "What it reports of a '
              'changed game")' % (len(doc['problems']), doc['problems'][0]), file=sys.stderr)
    return doc


def title(e):
    n = e['name']
    return '%s%s' % (n.get('en') or e.get('game', {}).get('constant') or e['told_by'], ' (%s)' % n['ja'] if n.get('ja') else '')


def rooms(v):
    by = collections.OrderedDict()
    for r in v:
        by.setdefault(r.get('place', ''), []).append(r['room'] if 'room' in r and 'who' not in r else 'from %s%s' % (
            r.get('who') or r['how'], ', ' + r['room'] if 'room' in r else ''))
    return '; '.join('%s%s' % (', '.join(dict.fromkeys(x)), ' ' + p if p else '') for p, x in by.items())


def tell(e, files, things):
    g = e.get('game', {})
    const = lambda m: ' '.join(m.group(0)[len('SPELL_'):].split('_')).lower()
    role = lambda x: re.sub(r'^move (\d+)', lambda m: 'move %s' % m.group(1) + (' (%s)' % re.sub(r'^SPELL_\w+$', const, e['moves'][int(m.group(1))])
                            if int(m.group(1)) < len(e.get('moves', ())) else ''), x.get('role') or '(nothing known plays it)')
    out = ['%s: %s %s' % (title(e), {'item': 'an', 'player': 'the'}.get(e['kind'], 'a'), e['kind']),
           '  identity   %s%s' % (e['id'] or 'none: not a thing of the original', '; in the C, %s' % g['constant'] if g.get('constant') else '')]
    if e.get('folder'):
        out.append('  files      %s/ (%d of its own%s)' % (e['folder'], len(e['files']), ', %d shared' % len(e['shared_files']) if e['shared_files'] else ''))
    for m in e.get('models', ()):
        a = m['animations']
        out.append('  model      %s: %s' % (m['table'], ', '.join('%d %s' % (x['number'], role(x)) for x in a)))
        for p in dict.fromkeys(x['file'] for x in a if 'file' in x):
            out.append('             its keys: %s' % p)
    for r in e.get('records', ()):
        out.append('  %-10s %s: %s%s' % (r['holds'][:10] if len(r['holds']) < 11 else 'record', r['file'], r['symbol'],
                                         ', row %s' % (r.get('row_name') or r['row']) if 'row' in r else ''))
    if e.get('shows'):
        out.append('  shows      ' + ', '.join('%s: picture %d' % x for x in e['shows'].items()))
    for k, what in (('moves', 'uses'), ('gives', 'gives'), ('says', 'says')):
        if e.get(k):
            out.append('  %-10s %s' % (what, ', '.join(map(str, e[k]))))
    for k, what in (('met_in', 'met in'), ('placed', 'stands in'), ('found', 'found')):
        if e.get(k):
            out.append('  %-10s %s' % (what, rooms(e[k])))
    for r in e.get('placed', ())[:3]:
        out.append('             by %s: %s, row %d' % (r['file'], r['symbol'], r['row']))
    if e['shared_files']:
        for n, i in enumerate(e['shared_files'][:8]):
            others = [title(things[k]) if k in things else k for k in files[i]['belongs_to'] if k not in (e['id'], e['told_by'])]
            out.append('  %-10s %s (with %s)' % ('shares' if n == 0 else '', files[i]['path'], ', '.join(others) if len(others) < 4 else '%d others' % len(others)))
        if len(e['shared_files']) > 8:
            out.append('             and %d more: `show %s`' % (len(e['shared_files']) - 8, e['id']))
    out.append('  more       ' + ', '.join(e['described_in']))
    return '\n'.join(out)


def find(doc, words):
    files = {f['id']: f for f in doc['files']}
    key = ' '.join(words).lower()
    squash = lambda s: re.sub(r'[^0-9a-z\u3040-\u9fff]+', '', s.lower())
    names = lambda e: [x for x in (e['name'].get('en'), e['name'].get('ja'), e['name'].get('quest64'), e.get('game', {}).get('constant'), e['id']) if x]
    exact = [e for e in doc['entities'] if squash(key) in map(squash, names(e))]
    part = [e for e in doc['entities'] if e not in exact and any(squash(key) in squash(n) for n in names(e))]
    if not squash(key):
        return 'find: name something'
    hits = [f for f in doc['files'] if squash(key) in squash(f['path']) or f['id'] == key or any(squash(key) == squash(n) for n in f.get('records', ()))]
    things = {e['id'] or e['told_by']: e for e in doc['entities']}
    out = [tell(e, files, things) for e in exact]
    if part:
        out.append('\n'.join(['%s in the name of:' % key] + ['  %-12s %-8s %s' % (e['id'], e['kind'], title(e)) for e in part[:30]]
                             + (['  ... and %d more' % (len(part) - 30)] if len(part) > 30 else [])))
    if hits and not exact:
        out.append('\n'.join(['files:'] + ['  %s  %s' % (f['id'], f['path']) for f in hits[:30]] + (['  ... and %d more' % (len(hits) - 30)] if len(hits) > 30 else [])))
    return '\n\n'.join(out) or 'nothing of that name: %s' % key


def uses(doc, what):
    files, things = {f['id']: f for f in doc['files']}, {e['id'] or e['told_by']: e for e in doc['entities']}
    path = os.path.normpath(what).replace(os.sep, '/')
    hits = [f for f in doc['files'] if what == f['id'] or path in (f['path'], f['path'][len('assets/'):]) or what in f.get('records', ())]
    if not hits:
        return 'uses: no file, record or identity is called %s (`find` looks for a part of a name)' % what
    out, name = [], lambda i: files[i]['path'] if i in files else i
    for f in hits:
        out.append('%s  %s (%s)' % (f['id'], f['path'], f['kind']))
        out.append('  belongs to ' + (', '.join('%s (%s)' % (title(things[i]), things[i]['kind']) if i in things else i for i in f['belongs_to']) or 'nothing of the index alone'))
        for k, w in (('used_by', 'is used by'), ('uses', 'uses')):
            out += ['  %-10s %s' % (w if n == 0 else '', name(i)) for n, i in enumerate(f[k])]
        out += ['  %-10s %s, %s' % ('the code' if n == 0 else '', c['file'], c['symbol']) for n, c in enumerate(f['code'])]
        for r in f['read_past_by']:
            own = [title(things[i]) if i in things else i for i in files[r['file']]['belongs_to']] if r['file'] in files else []
            out.append('  is read by   %s, 0x%X bytes of it, past the end of %s%s%s' % (
                name(r['file']), r['bytes'], name(r['past_the_end_of']), ' (%s)' % ', '.join(own) if own else '',
                ' [%s, a list that nothing is known to draw]' % r['symbol'] if r.get('raw') else ''))
        said = [title(e) for e in doc['entities'] if what in e.get('says', ())]
        if said:
            out.append('  %s is said by %s' % (what, ', '.join(said)))
        if not f['used_by'] and not f['code'] and not f['read_past_by']:
            out.append('  no record and no code names it by itself' if f['kind'] != 'raw' else '  bytes that nothing names')
        if f['loaded_by']:
            out.append('  its block, %s, is loaded by %s' % (f['block'], '; '.join('%s, %s' % (c['file'], c['symbol']) for c in f['loaded_by'])))
    return '\n'.join(out)


def main(argv):
    if not argv or argv[0] not in ('find', 'uses', 'show', 'check', 'mint', 'build'):
        print(__doc__)
        return 2
    os.chdir(ROOT)
    cmd, rest = argv[0], argv[1:]
    if cmd == 'build':
        return build(*rest)
    if cmd in ('check', 'mint'):
        ix = Index('.')
        if cmd == 'mint':
            print('entity_ids: %d identities given; the highest is %s' % (lambda n, last: (n, ID_FORMAT % last))(*ix.mint()))
            return 0
        bad = ix.check()
        print('\n'.join(bad + ['%d things, %d files: %s' % (len(ix.entities), len(ix.files), 'OK' if not bad else 'FAILED, %d fault(s)' % len(bad))]))
        return 1 if bad else 0
    if not rest:
        print('%s: name something' % cmd)
        return 2
    doc = load()
    if cmd == 'show':
        rows = [x for k in ('entities', 'files', 'assets') for x in doc[k] if x['id'] == rest[0]]
        print(json.dumps(rows, ensure_ascii=False, indent=1) if rows else 'show: no %s' % rest[0])
        return 0 if rows else 1
    print(find(doc, rest) if cmd == 'find' else uses(doc, rest[0]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
