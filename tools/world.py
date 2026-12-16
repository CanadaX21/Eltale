#!/usr/bin/env python3
"""world.py: the game's world as this build holds it, for docs/WORLD.md, docs/WORLD_INDEX.md and any tool that wants it: the
regions, maps and rooms, the doors between them, the characters, chests, spirits, signs, bosses and monsters placed in
them, the items and where each comes from, and the order in which the doors, the bosses and the walls let the story go.

    python3 tools/world.py json [OUT]     the whole index as JSON (default build/eltail.jp.world.json)
    python3 tools/world.py docs           write the tables of docs/WORLD.md and docs/WORLD_INDEX.md
    python3 tools/world.py check          the names file and the pages' tables are right for this build (exit 1 if not)
    python3 tools/world.py quest64 ROM    check the official names and compare this data with your own US Quest 64 ROM

It needs the build and its catalogue (`ninja`, then `ninja -f catalogue.ninja build/eltail.jp.catalogue.json`). The pages'
tables describe the original ROM, so `docs` runs only on the original build. Python's standard library only.

**Where each part comes from.**
- Facts are read from the build (its ELF, through the types of the project's headers: tools/observe/build.py and rooms.py).
  Nothing here is a second copy of the game's data, and a changed build gives its own answers.
- Names the game gives as text (items, characters, save places, bosses, monsters) are read from the build too. The names it
  only draws in pictures or speaks of, the official English names of Quest 64's US release, and the few labels that are
  ours are in tools/world_names.tsv, each with its source.

**Rules of the code restated here,** each with the function that has it. If one of them is changed in the source, change it here:
- which door takes Brian: one whose box has a size, its item test passed, while he stands in its rectangle
  (`passes`, `Grid.touches`: CheckDoorTriggers, CheckDoorKeyItem);
- how near he must come: the same rectangle test for a chest's use box, within the root of 300 (FindMapObjectInFront); 20 for a
  spirit (CheckSpiritPickup); 15 or 25 for a character (FindTalkTarget); a sign's own radius (FindSignTarget);
- a boss's fight starts inside his talk radius, and no door works while it lasts (`ways_out`: IsNearBoss, CheckDoorTriggers); the
  last boss's defeat starts the ending (`possible`: OnBossDefeated);
- the walls hold Brian off by his radius (`Grid`: PushOutOfWalls, InitBrian);
- which place a room shows on the Map page (`read_regions`: MapCursorToWorld), and the name its saves have (`save_place`:
  DrawSaveList);
- an item of ITEM_TYPE_NONE is never usable (`read_items`: NoEffectItem);
- which enemies a random fight can bring: the packs of the zones in which a fight spot lies 50 to 90 units from some point
  (`read_monsters`: RollRandomEncounter, CreateEncounter).

**What the result does not say.** "Connected" means that the doors, the bosses and the walls leave a way. Slopes that slide Brian
back, and characters and props in his way, are not worked out, and a boss counts as beaten as soon as Brian can get to him. On a
changed build `progress` is the same model of connections, by the original's rules: it does not show that the changed game can be
finished. docs/WORLD.md keeps the kinds of statement apart, and lists what the model leaves out ("The data, for tools")."""
import collections
import json
import math
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'observe'))
import text_codec                               # noqa: E402
from build import ORIGINAL_SHA1, Build          # noqa: E402
from rooms import Rooms                         # noqa: E402

NAMES = os.path.join('tools', 'world_names.tsv')
JSON_OUT = os.path.join('build', 'eltail.jp.world.json')
START = (13, 17)                # a new game's first room: GameLoop sets gNextMap 13 and gNextSubmap 17 (src/game/main.c)
SOURCES = ('game', 'quest64', 'translation', 'editorial')
KINDS = ('region', 'marker', 'map', 'room', 'save', 'item', 'boss', 'character', 'monster', 'spell')
ELEMENTS = ('fire', 'earth', 'water', 'wind')
# Two movers for two questions about a room's walls, as parts of Brian's radius (3.5), on a grid of 1 unit. Both are narrower than he is,
# each by as much as its question needs, so that no way he can take is missed; a gap a little too narrow for him can be called open.
FIT = 0.8                       # is there a way between two places? Between two walls he needs 7 units, which leaves this mover 1.4: more than a cell
PAST_BOSS = 0.5                 # does a boss's circle leave a way round? Only one wall holds him off there: 3.5 units, which leaves it 1.75 (FIT: 0.7)
MODEL = ('connections only: the doors and their item tests, the bosses\' circles and drops, the key items people give, and the walls, by the '
         'original\'s rules. It does not show that a changed game can be finished (docs/WORLD.md, "The data, for tools")')


def save_place(m, s):
    """The index into gSavePlaceNames of a save made in map m, room s: DrawSaveList's switch (src/game/save_menu.c). None for a map
    it does not list. It names a place for every room of a listed map, but the game saves only at its inns."""
    two = {15: (5, 0, 16), 16: (7, 1, 2), 18: (6, 3, 5), 22: (22, 7, 8)}
    if m in two:
        room, here, other = two[m]
        return here if s == room else other
    if m == 23:
        return {0: 9, 8: 12, 19: 10, 22: 11}.get(s)
    return {17: 4, 20: 6, 25: 14, 26: 13, 30: 15}.get(m)


def rid(m, s):
    return '%d.%d' % (m, s)


class World:
    def __init__(self, root=ROOT):
        self.b = b = Build(root)
        self.R, D = Rooms(b), b.define
        self.enc = text_codec.Encoding(os.path.join(root, 'text', 'encoding.json'))
        self.root = root
        self.names, self.name_rows = read_names(os.path.join(root, NAMES))
        self.L = {n: b.layout(n) for n in ('MapObjTable', 'MapObjList', 'MapObjRec', 'SubmapSpirits', 'SpiritSpot',
                                           'SignObject', 'BossPlacement', 'MonsterSet', 'MonsterBaseData', 'ItemData',
                                           'WingDest', 'RespawnLocation', 'EncounterZoneList', 'EncounterSet',
                                           'EncounterZone', 'EncounterCircle', 'EncounterPack', 'EnemySpawnData',
                                           'NavMeshData', 'VertexGroup', 'BrianData1', 'MapCameras', 'CameraSetup',
                                           'EnemyAIOption', 'BgmEntry', 'MapLight', 'LightKey', 'SpellDef')}
        self.flag = {n: D(n) for n in ('SUBMAP_ENCOUNTERS', 'SUBMAP_NO_RETURN', 'SUBMAP_NO_EXIT', 'DOOR_NEEDS_KEY',
                                       'DOOR_REFUSES_KEY', 'MAP_TOWN', 'MAP_INTERIOR', 'MAP_FIELD', 'MAP_DUNGEON',
                                       'NPC_TALK_ITEM', 'NPC_TALK_BOSS_FLAG', 'NPC_TALK_INN', 'ITEM_TYPE_HEAL',
                                       'ITEM_TYPE_WINGS', 'ITEM_TYPE_SPELL', 'ITEM_USE_FIELD', 'ITEM_USE_BATTLE',
                                       'ITEM_NOT_BOSS', 'NPC_REC_WIDE_TALK')}
        self.read_rooms()
        self.read_regions()
        self.read_items()
        self.read_monsters()
        self.collect_sources()
        self.read_ways()
        self.progress()

    # -- reading ------------------------------------------------------------------------------------------------------
    def recs(self, typ, addr, n, sec=None):
        L = self.L[typ]
        raw = self.b.elf.bytes_at(addr, n * L.size, section=sec) if n else b''
        return [self.b.decode(L, raw, i * L.size) for i in range(n)]

    def recs2(self, typ, addr, n, sec):
        """as recs, for the types rooms.py lays out"""
        L = self.R.L[typ]
        raw = self.b.elf.bytes_at(addr, n * L.size, section=sec) if n else b''
        return [self.b.decode(L, raw, i * L.size) for i in range(n)]

    def string(self, addr, sec=None):
        """the text of a name at addr (dialogue encoding), its palette and font codes left out"""
        raw = b''
        while not raw.endswith(b'\xff'):
            raw += self.b.elf.bytes_at(addr + len(raw), 1, section=sec)
        t = self.enc.decode(raw)
        t = t[0] if isinstance(t, tuple) else t
        return re.sub(r'\{(?:pal|font) \d+\}', '', t)

    def hud_string(self, addr, sec=None):
        """the text of a name at addr in the HUD's font (the monsters', the bosses' and the spells')"""
        if not hasattr(self, 'hud'):
            self.hud = text_codec.HudEncoding(os.path.join(self.root, 'text', 'hud_font.json'))
        raw = b''
        while not raw.endswith(b'\xff'):
            raw += self.b.elf.bytes_at(addr + len(raw), 1, section=sec)
        t = self.hud.decode(raw)
        return t[0] if isinstance(t, tuple) else t

    def ptrs(self, name, n):
        return struct.unpack('>%dI' % n, self.b.elf.bytes_at(self.b.addr(name), 4 * n))

    def spell_count(self, school):
        """how many spells a school's table holds: the four elements', then the bosses' (tools/combat.py)"""
        return self.b.elf.sym('gSpellDefGroup%d' % school)['size'] // self.L['SpellDef'].size

    def count(self, name):
        """how many elements a table of main holds (the catalogue's count, from its declaration or its size)"""
        return self.b.vars[name]['count']

    def read_rooms(self):
        b, R, f = self.b, self.R, self.flag
        self.maps, self.rooms = [], collections.OrderedDict()
        for m, (h, sec, npcs) in enumerate(R.maps):
            kinds = [n[4:].lower() for n in ('MAP_TOWN', 'MAP_INTERIOR', 'MAP_FIELD', 'MAP_DUNGEON') if h['flags'] & f[n]]
            self.maps.append(dict(id=m, flags=h['flags'], kinds=kinds, rooms=h['submapCount'], npcs=len(npcs)))
            for s in range(h['submapCount']):
                sm = R.submap(m, s)
                self.rooms[(m, s)] = dict(map=m, room=s, flags=sm['flags'], area=sm['area'],
                                          encounters=bool(sm['flags'] & f['SUBMAP_ENCOUNTERS']), doors=[], characters=[],
                                          chests=[], spirits=[], signs=[], boss=None, monsters=[])
        for m, s, i, d in R.doors():
            key = ('needs' if d['flags'] & f['DOOR_NEEDS_KEY'] else 'refuses' if d['flags'] & f['DOOR_REFUSES_KEY'] else None)
            self.rooms[(m, s)]['doors'].append(dict(
                door=i, to=[d['dest'][0], d['dest'][1]], entrance=d['dest'][2], kind=(d['flags'] >> 8) & 0xF, x=d['x'], z=d['z'],
                test=key, item=d['keyItem'] if key else None, opens=bool(d['halfWidth'] and d['halfDepth'])))
        self.characters = collections.OrderedDict()
        for m, (h, sec, npcs) in enumerate(R.maps):
            for k, r in enumerate(npcs):
                s = r['submap']
                shared = b.elf.section_at(r['name'])
                nsec = '.shannon_actor' if any(x['name'] == '.shannon_actor' for x in shared) else (
                    '.npc_blob_%d' % self.rooms[(m, s)]['area'])
                name = self.string(r['name'], nsec)
                t = r['talkType']
                c = dict(map=m, record=k, room=s, name=name, talk=t, x=r['x'], z=r['z'],
                         gives=r['talkParam'] & 0xFF if t == f['NPC_TALK_ITEM'] else None,
                         after_boss=r['talkParam'] if t == f['NPC_TALK_BOSS_FLAG'] else None,
                         inn=t == f['NPC_TALK_INN'], shown=not self.rooms[(m, s)]['encounters'],
                         radius=25.0 if r['flags'] & f['NPC_REC_WIDE_TALK'] else 15.0)
                self.rooms[(m, s)]['characters'].append(c)
                self.characters.setdefault(name, []).append(c)
        self.chests = []
        for row in self.recs('MapObjTable', b.addr('gMapObjectTable'), self.count('gMapObjectTable')):
            m, sec = row['map'], '.map_%02d' % row['map']
            for s, l in enumerate(self.recs('MapObjList', row['submaps'], self.maps[m]['rooms'], sec)):
                for k, o in enumerate(self.recs('MapObjRec', l['recs'], l['count'], sec)):
                    c = dict(map=m, room=s, record=k, item=o['item'], flag=o['openedFlagId'], x=o['x'], z=o['z'],
                             use=[o['useX'], o['useZ'], o['useYaw'], o['useHalfWidth'], o['useHalfDepth']])
                    self.rooms[(m, s)]['chests'].append(c)
                    self.chests.append(c)
        self.spirits = []
        for row in self.recs('SubmapSpirits', b.addr('gSubmapSpiritTable'), self.count('gSubmapSpiritTable')):
            m, s = row['map'], row['submap']
            for k, o in enumerate(self.recs('SpiritSpot', row['spots'], row['count'], '.map_%02d' % m)):
                c = dict(map=m, room=s, record=k, flag=o['flag'], x=o['x'], z=-o['z'])
                self.rooms[(m, s)]['spirits'].append(c)
                self.spirits.append(c)
        self.signs = []
        for k, o in enumerate(self.recs('SignObject', b.addr('gSigns'), self.count('gSigns'))):
            c = dict(sign=k, map=o['map'], room=o['submap'], x=o['x'], z=o['z'], radius=o['radius'])
            self.rooms[(o['map'], o['submap'])]['signs'].append(c)
            self.signs.append(c)

    def read_regions(self):
        """gMapLocationTable (MapCursorToWorld, src/game/start_menu.c): (map, room) pairs by Map page file and marker: -1 starts the next
        file, -2 its next marker, -8 ends. A room in no list gets the last file."""
        n = self.count('gMapLocationTable') // 2 if self.b.vars['gMapLocationTable']['count'] > 400 else \
            self.b.vars['gMapLocationTable']['count']
        raw = struct.unpack('>%db' % (2 * n), self.b.elf.bytes_at(self.b.addr('gMapLocationTable'), 2 * n))
        image, marker, self.groups, self.region_extra = 0, -1, collections.OrderedDict(), []
        for m, s in zip(raw[::2], raw[1::2]):
            if m == -8:
                break
            if m == -1:
                image, marker = image + 1, -1
            elif m == -2:
                marker += 1
            elif (m, s) in self.rooms:
                if 'region' not in self.rooms[(m, s)]:
                    self.rooms[(m, s)].update(region=image, marker=marker if marker >= 0 else None, listed=True)
                    self.groups.setdefault((image, marker), []).append((m, s))
            else:
                self.region_extra.append((image, m, s))
        for r in self.rooms.values():
            if 'region' not in r:
                r.update(region=image, marker=None, listed=False)

    def read_items(self):
        b, f = self.b, self.flag
        n, nrec = b.define('ITEM_COUNT'), b.define('ITEM_RECORD_COUNT')
        recs = self.recs('ItemData', b.addr('gItemData'), nrec)
        wings = self.recs('WingDest', b.addr('gWingData'), sum(1 for r in recs if r['type'] == f['ITEM_TYPE_WINGS']))
        self.items = []
        for i, p in enumerate(self.ptrs('gItemNamePtrs', n)):
            r = recs[i] if i < nrec else None
            it = dict(id=i, name=self.string(p), record=r is not None, use=[], effect=None, sources=[])
            if r:
                it['use'] = [w for w, k in (('field', 'ITEM_USE_FIELD'), ('battle', 'ITEM_USE_BATTLE')) if r['canBeUsed'] & f[k]]
                it['not_boss'] = bool(r['canBeUsed'] & f['ITEM_NOT_BOSS'])
                if r['type'] == f['ITEM_TYPE_HEAL']:
                    it['effect'] = dict(hp=r['itemArg1'], mp=r['itemArg2'])
                elif r['type'] == f['ITEM_TYPE_WINGS']:
                    w = wings[r['itemArg1']]
                    it['effect'] = dict(wings_to=[w['mapID'], w['submapID']])
                elif r['type'] == f['ITEM_TYPE_SPELL']:
                    it['effect'] = dict(spell=[r['itemArg1'] >> 8, r['itemArg1'] & 0xFF])
                else:
                    it['use'] = []               # ITEM_TYPE_NONE: never usable, whatever canBeUsed says (NoEffectItem)
            self.items.append(it)
        self.save_names = [self.string(p) for p in self.ptrs('gSavePlaceNames', 17)]

    def read_monsters(self):
        """The bosses' and the monster sets' base records (for their drops), and which monsters each room can start a fight
        with: the packs its zones name (CreateEncounter), a zone counted only if a fight spot lies 50 to 90 units from
        some point of it (RollRandomEncounter, IsInEncounterCircle)."""
        b = self.b
        place = self.recs('BossPlacement', b.addr('gBossPlacements'), 8)
        base = self.recs('MonsterBaseData', b.addr('gBossBaseData'), 8)
        names = self.ptrs('gBossNames', 8)
        y = b.elf.sym('gBossTalkRadii')
        radii = struct.unpack('>8f', b.elf.bytes_at(y['value'], 32, section=y['section']))
        self.bosses = []
        for i, p in enumerate(place):
            x = dict(id=i, name=self.hud_string(names[i]), map=p['bossMap'], room=p['bossSubmap'], drop=base[i]['itemDrop'],
                     x=p['x'], z=p['z'], talk_radius=radii[i])
            self.bosses.append(x)
            self.rooms[(x['map'], x['room'])]['boss'] = i
        sets = self.recs('MonsterSet', b.addr('gMonsterSets'), self.count('gMonsterSets'))
        self.monsters = collections.OrderedDict()
        for (m, s), r in self.rooms.items():
            h, sec, _ = self.R.maps[m]
            if not r['encounters'] or not h['encounters']:
                continue
            zl = self.recs('EncounterZoneList', h['encounters'] + s * self.L['EncounterZoneList'].size, 1, sec)[0]
            es = self.recs('EncounterSet', h['encounterSets'] + s * self.L['EncounterSet'].size, 1, sec)[0]
            if not zl['count'] or not es['pack_list']:
                continue
            spots = [(c['x'], c['z']) for c in self.recs('EncounterCircle', es['circles'], es['circle_count'], sec)]
            size = self.L['EncounterZone'].size
            raw = b.elf.bytes_at(zl['zones'], zl['count'] * size, section=sec)
            seen = collections.OrderedDict()
            for i in range(zl['count']):
                x, z, w, d, n, *packs = struct.unpack_from('>4h8H', raw, i * size)
                if not any(zone_meets_spot(x, z, w, d, cx, cz) for cx, cz in spots):
                    continue
                allp = self.recs('EncounterPack', es['pack_list'], max(packs[:n]) + 1, sec) if n else []
                for j in packs[:n]:
                    for e in self.recs('EnemySpawnData', allp[j]['spawn_data'], allp[j]['num_enemy_types'], sec):
                        seen[e['enemy_type']] = True
            st = sets[r['area']]
            msec = '.monsters_%d' % r['area']
            for e in sorted(seen):
                key = (r['area'], e)
                if key not in self.monsters:
                    md = self.recs('MonsterBaseData', st['baseStats'] + e * self.L['MonsterBaseData'].size, 1, msec)[0]
                    np = struct.unpack('>I', b.elf.bytes_at(st['namePtr'] + 4 * md['monsterID'], 4, section=msec))[0]
                    self.monsters[key] = dict(set=r['area'], id=e, name=self.hud_string(np, msec), drop=md['itemDrop'], rooms=[])
                self.monsters[key]['rooms'].append([m, s])
                r['monsters'].append(list(key))

    def collect_sources(self):
        for c in self.chests:
            self.items[c['item']]['sources'].append(dict(how='chest', map=c['map'], room=c['room'], flag=c['flag']))
        for v in self.characters.values():
            for c in v:
                if c['gives'] is not None:
                    self.items[c['gives']]['sources'].append(dict(how='gift', map=c['map'], room=c['room'], record=c['record']))
        for x in self.bosses:
            if x['drop'] < len(self.items):
                self.items[x['drop']]['sources'].append(dict(how='boss', boss=x['id'], map=x['map'], room=x['room']))
        for x in self.monsters.values():
            if x['drop'] < len(self.items):
                self.items[x['drop']]['sources'].append(dict(how='monster', set=x['set'], id=x['id'], rooms=x['rooms']))

    # -- the walls --------------------------------------------------------------------------------------------------------
    def walls(self, m, s, h=None, read=None):
        """a room's walls for Brian, as pairs of points: NavMeshData's groups, each a line of `count` segments (PushOutOfWalls,
        src/game/collision.c). Another ROM's with its map header h and its read(address, size)."""
        if h is None:
            h, sec, _ = self.R.maps[m]
            read = lambda a, n: self.b.elf.bytes_at(a, n, section=sec)
        at = lambda fmt, a: struct.unpack(fmt, read(a, struct.calcsize(fmt)))
        rec = lambda typ, a: self.b.decode(self.L[typ], read(a, self.L[typ].size))
        nav, out = rec('NavMeshData', h['actorNavmesh'] + s * self.L['NavMeshData'].size), []
        for i in range(nav['group_count']):
            g = rec('VertexGroup', nav['groups'] + i * self.L['VertexGroup'].size)
            line = [at('>2f', nav['vertices'] + 8 * k) for k in at('>%di' % (g['count'] + 1), nav['indices'] + 4 * g['index'])]
            out += zip(line, line[1:])
        return out

    def read_ways(self):
        """What the walls leave a way to from each place a door sets Brian down: `ways` {(room, entrance): the room's doors, chests,
        spirits, characters, signs, and whether its boss can be met}. A thing counts if open floor comes within the distance its code
        asks for: a door's rectangle, a chest's use box, 20 units of a spirit, 15 or 25 of a character, a sign's own radius. `sides` is the
        same for a boss's room while he is unbeaten, with his circle kept out: inside it the fight starts (IsNearBoss, UpdateBrian), and
        while it lasts no door is tested (CheckDoorTriggers) and nothing else can be used. The two use movers of two widths, on purpose
        (FIT, PAST_BOSS)."""
        stats = self.b.decode(self.L['BrianData1'], self.b.elf.bytes_at(self.b.addr('gNewGameStats'), self.L['BrianData1'].size))
        radius = stats['radius'] * stats['modelScale']
        used = collections.defaultdict(set)
        for r in self.rooms.values():
            for d in r['doors']:
                if d['opens']:
                    used[tuple(d['to'])].add(d['entrance'])
        self.ways, self.sides = {}, {}
        for (m, s), r in self.rooms.items():
            sm, sec, walls = self.R.submap(m, s), self.R.maps[m][1], self.walls(m, s)
            doors = [self.R.rec('MapDoor', sm['doors'] + i * self.R.L['MapDoor'].size, sec) for i in range(sm['doorCount'])]
            at = {e: self.recs2('MapEntrance', sm['entrances'] + e * self.R.L['MapEntrance'].size, 1, sec)[0] for e in used[(m, s)]}
            x = None if r['boss'] is None else self.bosses[r['boss']]
            v = self.walked(r, doors, at, Grid(walls, 1.0, FIT * radius), x)
            self.ways.update({((m, s), e): w for e, w in v.items()})
            r['parts'] = sorted({tuple(w['doors']) for w in v.values()})
            if x:
                v = self.walked(r, doors, at, Grid(walls, 1.0, PAST_BOSS * radius, (x['x'], x['z'], x['talk_radius'])), x)
                self.sides.update({((m, s), e): w for e, w in v.items()})
                x['bars'] = [[e, i] for e, w in sorted(v.items()) for i in range(len(doors)) if i not in w['doors']]

    @staticmethod
    def walked(r, doors, at, g, boss):
        """{entrance: what the filled floor of grid g reaches from it}; entrances on one floor share the answer"""
        out, areas = {}, []
        for e, p in sorted(at.items()):
            k = g.start(p['x'], p['z'])
            v = next((v for seen, v in areas if k is not None and seen[k]), None)
            if v is None:
                seen = g.fill(k)
                near = lambda what, dist: [i for i, o in enumerate(r[what]) if g.near(seen, o['x'], o['z'], o.get('radius', dist))]
                v = dict(doors=[i for i, d in enumerate(doors) if g.touches(seen, d)], spirits=near('spirits', 20.0),
                         characters=near('characters', None), signs=near('signs', None), chests=[
                             i for i, c in enumerate(r['chests']) if g.touches(seen, dict(zip(
                                 ('x', 'z', 'angle', 'halfWidth', 'halfDepth'), c['use'])), 300 ** .5)])
                if boss:
                    v['boss'] = g.near(seen, boss['x'], boss['z'], boss['talk_radius'] + 2)
                areas.append((seen, v))
            out[e] = v
        return out

    # -- what the doors connect -----------------------------------------------------------------------------------------
    def passes(self, d, held):
        """Does the door take Brian with these items? Its box must have a size (CheckDoorTriggers) and its test pass
        (CheckDoorKeyItem)."""
        return d['opens'] and (d['test'] is None or (d['item'] in held) == (d['test'] == 'needs'))

    def ways_out(self, at, held, beaten):
        """the doors that take Brian on from `at` (a room and the entrance he came in by), the walls and an unbeaten boss in the
        way counted"""
        r = self.rooms[at[0]]
        return [d for d in r['doors'] if self.passes(d, held) and (at[1] is None or d['door'] in self.way(at, beaten)['doors'])]

    def way(self, at, beaten):
        """what the walls leave a way to from `at`, an unbeaten boss's circle kept out"""
        x = self.rooms[at[0]]['boss']
        return (self.ways if x is None or x in beaten else self.sides)[at]

    def reach(self, held, beaten, start=START):
        """every (room, entrance) that chains of doors lead to from start with these items held and these bosses beaten"""
        seen, todo = {(start, None)}, [(start, None)]
        while todo:
            for d in self.ways_out(todo.pop(), held, beaten):
                k = (tuple(d['to']), d['entrance'])
                if k not in seen:
                    seen.add(k)
                    todo.append(k)
        return seen

    def things(self, reached, what, beaten):
        """the chests, spirits or characters that can be walked to from those entrances with these bosses beaten: (map, room, number)"""
        return {(*at[0], i) for at in reached for i in (
            range(len(self.rooms[at[0]][what])) if at[1] is None else self.way(at, beaten)[what])}

    def no_way_back(self, reached, held, beaten):
        """the rooms from which no chain of doors leads back to the start, and the doors that take Brian from the others into them"""
        out = {at: {(tuple(d['to']), d['entrance']) for d in self.ways_out(at, held, beaten)} for at in reached}
        back, more = {at for at in reached if at[0] == START}, True
        while more:
            new = {at for at in reached if at not in back and out[at] & back}
            back |= new
            more = bool(new)
        rooms = {at[0] for at in reached} - {at[0] for at in back}
        return sorted(rooms), sorted({(at[0], d['door'], tuple(d['to'])) for at in back for d in self.ways_out(at, held, beaten)
                                      if tuple(d['to']) in rooms})

    def met(self, at, did):
        """can what a step does be done from `at` (a room and the entrance Brian came in by): the boss's circle entered, the giver
        talked to?"""
        (place, e), (kind, n) = at, did
        r = self.rooms[place]
        if kind == 'boss':
            return r['boss'] == n and (e is None or self.ways[at]['boss'])          # `ways`: the circle is the goal here
        return any(c['gives'] == n for i, c in enumerate(r['characters']) if e is None or i in self.ways[at]['characters'])

    def chain(self, start, did, held, beaten):
        """The shortest chain of doors from start (a room and an entrance) to where `did` can be done, by reach()'s rules: [(room, the
        entrance he arrives at, the door he leaves by)], the goal last."""
        came, todo = {start: None}, collections.deque([start])
        while todo:
            at = todo.popleft()
            if self.met(at, did):
                out = [(*at, None)]
                while came[at]:
                    at, door = came[at]
                    out.append((*at, door))
                return out[::-1]
            for d in self.ways_out(at, held, beaten):
                k = (tuple(d['to']), d['entrance'])
                if k not in came:
                    came[k] = (at, d['door'])
                    todo.append(k)
        return None

    def route(self):
        """The shortest chain of doors through the story's steps, to the last boss: [(what is done at its end, chain)]. On a changed build
        it ends with the last thing that can be done, if no chain of doors leads on from there."""
        at, held, beaten, out = (START, None), set(), set(), []
        for did in [st['did'] for st in self.steps[1:]] + [('boss', len(self.bosses) - 1)]:
            c = self.chain(at, did, held, beaten)
            if c is None:
                break
            out.append((did, c))
            self.do(did, held, beaten)
            at = c[-1][:2]
        return out

    def wings_work(self, m, s):
        """where the Wings can be used: CheckIfTeleportPossible (src/game/hud.c)"""
        f = self.flag
        return not self.maps[m]['flags'] & (f['MAP_INTERIOR'] | f['MAP_DUNGEON']) and not (
            self.rooms[(m, s)]['flags'] & f['SUBMAP_NO_RETURN'])

    def progress(self):
        """The story's steps: from a new game, what can be done next that opens a way (a boss beaten, a key item given),
        taken one at a time, and the rooms connected after each."""
        self.keys = sorted({d['item'] for r in self.rooms.values() for d in r['doors'] if d['test']})
        self.key_doors = [dict(d, map=m, room=s) for (m, s), r in self.rooms.items() for d in r['doors'] if d['test']]
        held, beaten, self.steps, before, did = set(), set(), [], set(), None
        ever = {what: set() for what in ('spirits', 'chests', 'characters')}
        while True:
            now = self.reach(held, beaten)
            before |= now
            for what in ever:
                ever[what] |= self.things(now, what, beaten)
            r = {k[0] for k in now}
            stuck, last_doors = self.no_way_back(now, held, beaten)
            self.steps.append(dict(did=did, held=sorted(held), beaten=sorted(beaten), rooms=sorted(r),
                                   new=sorted(r - {tuple(x) for s in self.steps for x in s['new']}),
                                   lost=sorted(set(self.steps[-1]['rooms']) - r) if self.steps else [],
                                   no_way_back=stuck, no_way_back_past=last_doors, **{what: len(v) for what, v in ever.items()}))
            can = self.steps[-1]['next'] = self.possible(now, held, beaten)
            if not can:
                break
            did = can[0]
            self.do(did, held, beaten)
        self.past = {what: sorted({(*k, i) for k, r in self.rooms.items() for i in range(len(r[what]))} - v)
                     for what, v in ever.items()}                               # placed, and never connected
        into = collections.defaultdict(set)
        for k, r in self.rooms.items():
            for d in r['doors']:
                if d['opens']:
                    into[tuple(d['to'])].add(k)
        linked, todo = {START}, [START]
        while todo:
            for d in self.rooms[todo.pop()]['doors']:
                k = tuple(d['to'])
                if d['opens'] and k not in linked:
                    linked.add(k)
                    todo.append(k)
        self.never = sorted(set(self.rooms) - linked)                           # no chain of doors leads there, whatever is held
        self.no_door = [k for k in self.never if not into[k]]                   # of them, those no working door leads to at all
        self.past_last = sorted(linked - {k[0] for k in before})                # connected only past the last boss
        first = {}
        for i, st in enumerate(self.steps):
            for x in st['new']:
                first.setdefault(tuple(x), i)
        for x, r in self.rooms.items():
            r['step'] = first.get(x)
        every = [('boss', i) for i in range(len(self.bosses) - 1)] + [('item', k) for k in self.keys]
        self.needed = [x for x in every if not self.last_room_without(x)]

    def possible(self, reached, held, beaten):
        """what can be done in these rooms that is not done: a boss to beat, a key item a character gives. Not the last
        boss: his defeat starts the ending (OnBossDefeated, src/game/boss.c)"""
        every = [('boss', x['id']) for x in self.bosses[:-1] if x['id'] not in beaten] + [('gift', k) for k in self.keys if k not in held]
        return [x for x in every if any(self.met(at, x) for at in reached)]

    def do(self, what, held, beaten):
        if what[0] == 'boss':
            beaten.add(what[1])
            if self.bosses[what[1]]['drop'] in self.keys:
                held.add(self.bosses[what[1]]['drop'])
        else:
            held.add(what[1])

    def last_room_without(self, skip):
        """can the last boss's room be reached with one boss never beaten, or one key item never taken?"""
        last, held, beaten = (self.bosses[-1]['map'], self.bosses[-1]['room']), set(), set()
        while True:
            r = self.reach(held, beaten)
            if last in {k[0] for k in r}:
                return True
            can = [x for x in self.possible(r, held, beaten) if x != skip and (skip[0], x) != ('item', ('gift', skip[1]))]
            if not can:
                return False
            for x in can:
                self.do(x, held, beaten)
            if skip[0] == 'item':
                held.discard(skip[1])

    # -- names --------------------------------------------------------------------------------------------------------
    def name(self, kind, i, source):
        v = self.names.get((kind, str(i)), {}).get(source)
        return v[0][0] if v else None

    def place(self, m, s):
        """The closest name a room has, as (Japanese or None, English or None, whose English): the room's own, else its
        map's, else its marker's, else its region's."""
        r = self.rooms[(m, s)]
        tries = [('room', rid(m, s)), ('map', m)]
        if r['marker'] is not None:
            tries.append(('marker', '%d.%d' % (r['region'], r['marker'])))
        tries.append(('region', r['region']))
        for kind, i in tries:
            ja = self.name(kind, i, 'game')
            for src in ('quest64', 'translation', 'editorial'):
                en = self.name(kind, i, src)
                if en or ja:
                    if en:
                        return ja, en, src
            if ja:
                return ja, None, None
        return None, None, None

    def to_json(self):
        route = self.route()
        src = lambda kind, i: {k: [dict(text=t, evidence=e) for t, e in v] for k, v in self.names.get((kind, str(i)), {}).items()}
        return collections.OrderedDict(
            schema=1, rom_sha1=self.b.build_rom_sha1(), original=self.b.build_rom_sha1() == ORIGINAL_SHA1,
            regions=[dict(id=i, names=src('region', i), markers=[
                dict(id='%d.%d' % (i, k), names=src('marker', '%d.%d' % (i, k)), rooms=[list(x) for x in v])
                for (j, k), v in self.groups.items() if j == i and k >= 0]) for i in range(10)],
            maps=[dict(m, names=src('map', m['id'])) for m in self.maps],
            rooms=[dict(r, id=rid(*k), names=src('room', rid(*k)), place=self.where(*k), ways={
                str(e): v for (p, e), v in self.ways.items() if p == k}) for k, r in self.rooms.items()],
            characters=[dict(name=k, names=src('character', k), placed=[[c['map'], c['record'], c['room']] for c in v])
                        for k, v in self.characters.items()],
            items=[dict(i, names=src('item', i['id'])) for i in self.items],
            bosses=[dict(x, names=src('boss', x['id'])) for x in self.bosses],
            monsters=[dict(v, names=src('monster', '%d.%d' % k)) for k, v in self.monsters.items()],
            save_places=[dict(id=i, name=t, names=src('save', i)) for i, t in enumerate(self.save_names)],
            progress=dict(model=MODEL, last_boss_connected=bool(route) and route[-1][0] == ('boss', len(self.bosses) - 1),
                          start=list(START), steps=[dict(s, rooms=len(s['rooms']), new=[list(x) for x in s['new']], no_way_back=[list(x) for x in s['no_way_back']],
                                                         lost=[list(x) for x in s['lost']]) for s in self.steps],
                          needed=[list(x) for x in self.needed], never=[list(x) for x in self.never],
                          past_last=[list(x) for x in self.past_last], no_door=[list(x) for x in self.no_door],
                          no_way_to={k: [list(x) for x in v] for k, v in self.past.items()},
                          route=[dict(did=did, rooms=[list(k) for k, _, _ in c]) for did, c in route]))


    # -- the pages' tables ----------------------------------------------------------------------------------------------
    def label(self, kind, i, sep=' / '):
        """a name as the pages print it: the game's own, then the official English one; square brackets round a label of ours"""
        ja, en, own = self.name(kind, i, 'game'), self.name(kind, i, 'quest64'), self.name(kind, i, 'editorial')
        if kind == 'save':
            ja = self.save_names[i]
        tr = self.name(kind, i, 'translation')
        out = sep.join(x for x in (ja, en or (tr and '%s (translation)' % tr)) if x)
        return out or ('[%s]' % own if own else '')

    def where(self, m, s):
        """a room's place: its own name (an inn's: what its saves are called), else its map's, else its mark's on the region
        picture, else its region's; a label of ours in square brackets, followed by the region it lies in"""
        r = self.rooms[(m, s)]
        inn = any(c['inn'] for c in r['characters'])
        own = self.label('room', rid(m, s)) or inn and self.label('save', save_place(m, s)) or self.label('map', m)
        mark = self.label('marker', '%d.%d' % (r['region'], r['marker'])) if r['marker'] is not None else ''
        region = self.label('region', r['region'])
        for x in (own, mark):
            if x:
                return x if not x.startswith('[') else '%s, %s' % (x, region)
        return region

    def item_name(self, i):
        return self.name('item', i, 'quest64') or self.items[i]['name']

    def person(self, name):
        return '%s / %s' % (name, self.name('character', name, 'quest64') or '?')

    def door_list(self, pairs):
        """[(door dict with map, room)] as 'map.room to map.room'"""
        return ', '.join('%s to %s' % (rid(d['map'], d['room']), rid(*d['to'])) for d in pairs)

    def source_words(self, i, how):
        v = [s for s in self.items[i]['sources'] if s['how'] == how]
        if how == 'monster':
            return ', '.join(sorted({'%s / %s' % (self.monsters[k]['name'], self.name('monster', '%d.%d' % k, 'quest64')) for k in (
                (s['set'], s['id']) for s in v)}))
        n = collections.Counter(rid(s['map'], s['room']) for s in v)
        return ', '.join('%s%s' % (k, ' (%d)' % c if c > 1 else '') for k, c in n.items())

    def effect_words(self, it):
        e = it['effect']
        if e is None:
            return 'none: a key item' if it['id'] in self.keys else 'none'
        if 'hp' in e:
            full = lambda v, w: ('all %s' % w) if v >= 9999 else '%d %s' % (v, w)
            return 'restores ' + ' and '.join(full(e[k], k.upper()) for k in ('hp', 'mp') if e[k])
        if 'wings_to' in e:
            return 'takes Brian to %s (%s)' % (rid(*e['wings_to']), self.where(*e['wings_to']))
        return 'casts %s %d (`gSpellName%d_%02d`)' % (ELEMENTS[e['spell'][0]], e['spell'][1], e['spell'][0], e['spell'][1])

    def tables(self):
        T, f = collections.OrderedDict(), self.flag
        row = lambda *c: '| ' + ' | '.join(str(x) for x in c) + ' |'
        head = lambda *c: [row(*c), '|' + '---|' * len(c)]
        span = lambda v: ', '.join('%d' % a if a == b else '%d-%d' % (a, b) for a, b in runs(v))
        # the regions
        t = head('Region', 'Name', 'Quest 64', 'Translation, where it differs', 'Its rooms, by mark on the picture')
        for i in range(10):
            g = []
            for (j, k), v in self.groups.items():
                if j == i:
                    by = collections.OrderedDict()
                    for m, s in v:
                        by.setdefault(m, []).append(s)
                    what = ('the open land' if i < 6 else 'the card') if k < 0 else self.label('marker', '%d.%d' % (j, k))
                    g.append('%s: %s' % (what, ', '.join('map %d%s' % (m, '' if len(s) == self.maps[m]['rooms'] else ' room%s %s' % (
                                           's' if len(s) > 1 else '', span(s))) for m, s in by.items())))
            q = [x for x, _ in self.names.get(('region', str(i)), {}).get('quest64', [])]
            t.append(row(i, self.name('region', i, 'game'), ', '.join(q), self.name('region', i, 'translation') or '', '; '.join(g)))
        T['regions'] = t
        # the maps
        t = head('Map', 'Name', 'Kind', 'Rooms', 'Characters', 'Chests', 'Spirits', 'Rooms with fights')
        for m in self.maps:
            rs = [r for r in self.rooms.values() if r['map'] == m['id']]
            names = list(collections.OrderedDict.fromkeys(self.region_words(r['map'], r['room']) for r in rs))
            own = self.label('map', m['id'])
            kind = ', '.join(m['kinds']) or 'none set'
            t.append(row(m['id'], own or (names[0] if len(names) == 1 else 'rooms of: ' + '; '.join(names)), kind, m['rooms'], m['npcs'] or '',
                         sum(len(r['chests']) for r in rs) or '', sum(len(r['spirits']) for r in rs) or '',
                         sum(r['encounters'] for r in rs) or ''))
        T['maps'] = t
        # the key items
        t = head('Item', 'Name', 'Quest 64', 'Where it comes from', 'Doors that need it', 'Doors that refuse it')
        for k in self.keys:
            s = self.items[k]['sources']
            src = '; '.join('%s drops it (%s)' % (self.bosses[x['boss']]['name'] + ' / ' + self.name('boss', x['boss'], 'quest64'),
                                                  rid(x['map'], x['room'])) if x['how'] == 'boss' else '%s gives it (%s)' % (
                self.person(self.characters_at(x)), rid(x['map'], x['room'])) for x in s)
            t.append(row(k, self.items[k]['name'], self.item_name(k), src,
                         self.door_list([d for d in self.key_doors if d['item'] == k and d['test'] == 'needs']),
                         self.door_list([d for d in self.key_doors if d['item'] == k and d['test'] == 'refuses'])))
        T['keys'] = t
        # the story's steps
        t = head('Step', 'What is done', 'Rooms connected', 'Of them new', 'Where the new ones are', 'Spirits so far', 'Chests so far')
        for n, st in enumerate(self.steps):
            by = collections.Counter(self.region_words(*x) for x in st['new'])
            what = ', '.join('%s (%d)' % (k, v) for k, v in by.most_common())
            if st['lost']:
                what += '%sno longer connected: %s' % ('; ' if what else '', ', '.join(rid(*x) for x in st['lost']))
            t.append(row(n, self.step_words(st['did']), len(st['rooms']), len(st['new']), what or 'none', st['spirits'], st['chests']))
        T['steps'] = t
        t = head('Step', 'What is done', 'Doors', 'The rooms on the way')
        for n, (did, c) in enumerate(self.route()):
            t.append(row(n + 1, self.step_words(did).split(' and drops')[0], len(c) - 1, ' '.join(rid(*k) for k, _, _ in c)))
        T['route'] = t
        # the places and the doors between them
        t = head('Place', 'Place', 'Doors', 'Test')
        joins = collections.OrderedDict()
        for (m, s), r in self.rooms.items():
            for d in r['doors']:
                a, b = self.region_words(m, s), self.region_words(*d['to'])
                if a != b and d['opens']:
                    joins.setdefault(tuple(sorted((a, b), key=self.place_order)), []).append(((m, s), tuple(d['to']), d))
        for (a, b), v in sorted(joins.items(), key=lambda x: (self.place_order(x[0][0]), self.place_order(x[0][1]))):
            two, seen = [], set()
            for k, to, d in v:
                if (to, k) in seen:
                    continue
                seen.add((k, to))
                back = any(x == to and y == k for x, y, _ in v)
                two.append('%s %s %s' % (rid(*k), 'and' if back else 'to', rid(*to)))
            tests = sorted({'%s item %d%s' % (d['test'], d['item'], '' if all(x[2]['test'] for x in v) else ' (%s to %s)' % (
                rid(*k), rid(*to))) for k, to, d in v if d['test']})
            t.append(row(a, b, ', '.join(two), ', '.join(tests)))
        T['joins'] = t
        # the items
        t = head('Item', 'Name', 'Quest 64', 'Usable', 'Effect', 'Chests, by room', 'Given in room', 'Dropped by')
        for it in self.items:
            q = self.item_name(it['id'])
            tr = self.name('item', it['id'], 'translation')
            boss = self.source_words(it['id'], 'boss')
            t.append(row(it['id'], it['name'], q + (' (translation: %s)' % tr if tr else ''), ', '.join(it['use']) + (
                ', not against a boss' if it.get('not_boss') else '') or 'never', self.effect_words(it), self.source_words(it['id'], 'chest'),
                         self.source_words(it['id'], 'gift'), self.source_words(it['id'], 'monster') or (
                             'a boss, in %s' % boss if boss else '')))
        T['items'] = t
        # the inns
        t = head('Row of `gSavePlaceNames`', 'Name', 'Quest 64', 'Room', 'Innkeeper')
        inns = {}
        for v in self.characters.values():
            for c in v:
                if c['inn']:
                    inns[save_place(c['map'], c['room'])] = c
        for i, n in enumerate(self.save_names):
            tr = self.name('save', i, 'translation')
            t.append(row(i, n, self.name('save', i, 'quest64') + (' (translation: %s)' % tr if tr else ''),
                         rid(inns[i]['map'], inns[i]['room']) if i in inns else 'none', self.person(inns[i]['name']) if i in inns else ''))
        T['inns'] = t
        # the characters who give something
        t = head('Item', 'Given by', 'Room', 'Where')
        for v in self.characters.values():
            for c in v:
                if c['gives'] is not None:
                    t.append(row('%d, %s' % (c['gives'], self.item_name(c['gives'])), self.person(c['name']), rid(c['map'], c['room']),
                                 self.where(c['map'], c['room'])))
        t[2:] = sorted(t[2:], key=lambda x: int(re.match(r'\| (\d+)', x).group(1)))
        T['givers'] = t
        # the bosses
        t = head('Boss', 'Name', 'Quest 64', 'Room', 'Where', 'The fight starts within', 'Bars the way', 'Drop')
        for x in self.bosses:
            tr = self.name('boss', x['id'], 'translation')
            room = self.rooms[(x['map'], x['room'])]
            to = lambda i: rid(*room['doors'][i]['to'])
            groups = sorted({tuple(v['doors']) for (k, _), v in self.sides.items() if k == (x['map'], x['room'])})
            bars = ' and '.join(' or '.join(to(i) for i in g) for g in groups if g)
            bars = 'between %s' % bars if len(groups) > 1 else 'to %s' % ', '.join(to(i) for _, i in x['bars']) if x['bars'] else \
                'no: the one door is the one Brian came in by'
            t.append(row(x['id'], x['name'], self.name('boss', x['id'], 'quest64') + (' (translation: %s)' % tr if tr else ''),
                         rid(x['map'], x['room']), self.where(x['map'], x['room']), '%g units' % x['talk_radius'], bars,
                         '%d, %s' % (x['drop'], self.item_name(x['drop'])) if x['drop'] < len(self.items) else 'none'))
        T['bosses'] = t
        # the index: every room of every map, then every character by name
        for m in self.maps:
            t = head('Room', 'Where', 'Characters', 'Chests', 'Spirits', 'Doors to', 'Notes')
            for (a, s), r in self.rooms.items():
                if a != m['id']:
                    continue
                who = '; '.join(self.person(c['name']) + (' (inn)' if c['inn'] else ' (gives %s)' % self.item_name(c['gives'])
                                                          if c['gives'] is not None else '') for c in r['characters'])
                doors = ', '.join(rid(*d['to']) + (' (%s item %d)' % (d['test'], d['item']) if d['test'] else '') + (
                    '' if d['opens'] else ' (never triggers)') for d in r['doors'])
                notes = []
                if r['boss'] is not None:
                    notes.append('boss %d, %s' % (r['boss'], self.name('boss', r['boss'], 'quest64')))
                if r['encounters']:
                    notes.append('random fights, monster set %d' % r['area'] if r['monsters'] else 'marked for fights, none can start')
                if any(c['inn'] for c in r['characters']):
                    notes.append('saves as %s' % self.save_names[save_place(a, s)])
                if [a, s] == list(START):
                    notes.append('a new game starts here')
                if (a, s) in self.never:
                    notes.append('no working door leads here' if (a, s) in self.no_door else 'no way in from the start')
                elif (a, s) in self.past_last:
                    notes.append('only past the last boss, whose defeat starts the ending')
                elif r['step']:
                    notes.append('connected from step %d' % r['step'])
                if (a, s) in self.steps[-1]['no_way_back']:
                    notes.append('no way back to the start')
                if r['signs']:
                    notes.append('%d sign%s' % (len(r['signs']), 's' if len(r['signs']) > 1 else ''))
                if not r['listed']:
                    notes.append('in no region list')
                if len(r['parts']) > 1:
                    notes.append('walls part its doors: %s' % ' '.join('{%s}' % ', '.join(str(i) for i in p) for p in r['parts']))
                t.append(row(s, self.where(a, s), who, ', '.join(self.item_name(c['item']) for c in r['chests']),
                             len(r['spirits']) or '', doors, '; '.join(notes)))
            T['map %d' % m['id']] = t
        t = head('Name', 'Quest 64', 'Placed in', 'What talking does')
        for n, v in self.characters.items():
            say = []
            for c in v:
                say.append('gives %s' % self.item_name(c['gives']) if c['gives'] is not None else 'inn' if c['inn'] else
                           'other words after boss %d' % c['after_boss'] if c['after_boss'] is not None else 'speaks')
            tr = self.name('character', n, 'translation')
            t.append(row(n, self.name('character', n, 'quest64') + (' (translation: %s)' % tr if tr else ''),
                         ', '.join(rid(c['map'], c['room']) for c in v), '; '.join(dict.fromkeys(say))))
        T['characters'] = t
        return T

    def characters_at(self, src):
        return next(c['name'] for v in self.characters.values() for c in v if (c['map'], c['record']) == (src['map'], src['record']))

    def step_words(self, did):
        if did is None:
            return 'a new game'
        if did[0] == 'boss':
            x = self.bosses[did[1]]
            if x is self.bosses[-1]:                        # the route's end: his defeat starts the ending
                return '%s is reached in %s' % (self.name('boss', x['id'], 'quest64'), rid(x['map'], x['room']))
            return '%s is beaten in %s%s' % (self.name('boss', x['id'], 'quest64'), rid(x['map'], x['room']),
                                             ' and drops item %d, %s' % (x['drop'], self.item_name(x['drop'])) if x['drop'] in self.keys else '')
        s = next(s for s in self.items[did[1]]['sources'] if s['how'] == 'gift')
        return '%s gives item %d, %s, in %s' % (self.name('character', self.characters_at(s), 'quest64'), did[1], self.item_name(did[1]),
                                                rid(s['map'], s['room']))

    def place_order(self, name):
        """places in the order the rooms' region lists give them"""
        if not hasattr(self, '_order'):
            self._order = list(collections.OrderedDict.fromkeys(self.region_words(*k) for v in self.groups.values() for k in v))
        return self._order.index(name) if name in self._order else 999

    def region_words(self, m, s):
        r = self.rooms[(m, s)]
        mark = self.label('marker', '%d.%d' % (r['region'], r['marker'])) if r['marker'] is not None else ''
        return mark if mark and not mark.startswith('[') else self.label('region', r['region'])


def zone_meets_spot(x, z, w, d, cx, cz):
    """does the zone (corner x, z, size w, d) hold a point 50 to 90 units from the spot?"""
    nx, nz = min(max(cx, x), x + w), min(max(cz, z), z + d)
    near = ((nx - cx) ** 2 + (nz - cz) ** 2) ** 0.5
    far = max(((px - cx) ** 2 + (pz - cz) ** 2) ** 0.5 for px in (x, x + w) for pz in (z, z + d))
    return near <= 90.0 and far >= 50.0


class Grid:
    """The floor of a room that a mover of radius r can stand on, as far as the walls go, in cells `step` apart; with
    `circle` (x, z, radius), that circle kept out of it."""

    def __init__(self, walls, step, r, circle=None):
        self.walls, self.step = walls, step
        xs, zs = [p[0] for a in walls for p in a], [p[1] for a in walls for p in a]
        self.x0, self.z0 = min(xs) - 16, min(zs) - 16
        self.nx, self.nz = int((max(xs) - self.x0 + 16) / step) + 1, int((max(zs) - self.z0 + 16) / step) + 1
        self.shut = bytearray(self.nx * self.nz)
        for a, c in walls:
            self.block(a, c, r)
        if circle:
            self.block(circle[:2], circle[:2], circle[2])

    def block(self, a, c, r):
        """shut every cell nearer than r to the segment a-c: in each row, one run of cells"""
        n = math.hypot(c[0] - a[0], c[1] - a[1])
        nx, nz = ((c[1] - a[1]) / n * r, (a[0] - c[0]) / n * r) if n else (0, 0)
        box = [(a[0] + nx, a[1] + nz), (c[0] + nx, c[1] + nz), (c[0] - nx, c[1] - nz), (a[0] - nx, a[1] - nz)]
        for j in range(max(0, math.ceil((min(a[1], c[1]) - r - self.z0) / self.step)),
                       min(self.nz, math.floor((max(a[1], c[1]) + r - self.z0) / self.step) + 1)):
            z, xs = self.z0 + j * self.step, []
            for x, e in (a, c):
                if abs(z - e) < r:
                    w = math.sqrt(r * r - (z - e) ** 2)
                    xs += [x - w, x + w]
            for (xa, za), (xb, zb) in zip(box, box[1:] + box[:1]):
                if min(za, zb) <= z <= max(za, zb) and za != zb:
                    xs.append(xa + (xb - xa) * (z - za) / (zb - za))
            if xs:
                first = max(0, math.floor((min(xs) - self.x0) / self.step) + 1)
                last = min(self.nx, math.ceil((max(xs) - self.x0) / self.step))
                if last > first:
                    self.shut[j * self.nx + first:j * self.nx + last] = b'\1' * (last - first)

    def start(self, x, z):
        """the nearest open cell to (x, z) that no wall parts from it; None if there is none within 20"""
        i, j, near, n = round((x - self.x0) / self.step), round((z - self.z0) / self.step), [], int(20 / self.step)
        for dj in range(-n, n + 1):
            for di in range(-n, n + 1):
                k = (j + dj) * self.nx + i + di
                if 0 <= j + dj < self.nz and 0 <= i + di < self.nx and not self.shut[k]:
                    near.append((di * di + dj * dj, k))
        close = [w for w in self.walls if distance2(x, z, *w) < 900]
        for _, k in sorted(near):
            at = self.x0 + k % self.nx * self.step, self.z0 + k // self.nx * self.step
            if not any(cross((x, z), at, *w) for w in close):
                return k
        return None

    def fill(self, k):
        """the cells joined to cell k (none for None)"""
        seen, left, todo = bytearray(len(self.shut)), bytearray(self.shut), [] if k is None else [k]
        while todo:
            k = todo.pop()
            if left[k]:
                continue
            row = k - k % self.nx
            a = max(left.rfind(1, row, k) + 1, row)
            b = left.find(1, k, row + self.nx)
            b = row + self.nx if b < 0 else b
            seen[a:b] = left[a:b] = b'\1' * (b - a)
            for lo in (a - self.nx, a + self.nx):
                hi = lo + b - a
                q = left.find(0, lo, hi) if 0 <= lo and hi <= len(left) else -1
                while q >= 0:
                    todo.append(q)
                    q = left.find(1, q, hi)
                    q = left.find(0, q, hi) if q >= 0 else -1
        return seen

    def cells(self, x, z, r):
        """(cell, dx, dz) for the cells within r of (x, z)"""
        for j in range(max(0, int((z - r - self.z0) / self.step)), min(self.nz, int((z + r - self.z0) / self.step) + 2)):
            for i in range(max(0, int((x - r - self.x0) / self.step)), min(self.nx, int((x + r - self.x0) / self.step) + 2)):
                dx, dz = self.x0 + i * self.step - x, self.z0 + j * self.step - z
                if dx * dx + dz * dz <= r * r:
                    yield j * self.nx + i, dx, dz

    def touches(self, seen, d, within=1e9):
        """does the filled floor reach into a door's rectangle (CheckDoorTriggers) or a chest's use box (FindMapObjectInFront)?"""
        c, n = math.cos(d['angle']), math.sin(d['angle'])
        return any(seen[k] and abs(dz * n - dx * c) < d['halfWidth'] and abs(dz * c + dx * n) < d['halfDepth']
                   for k, dx, dz in self.cells(d['x'], d['z'], min(within, math.hypot(d['halfWidth'], d['halfDepth']))))

    def near(self, seen, x, z, r):
        """does it come within r of (x, z)?"""
        return any(seen[k] for k, _, _ in self.cells(x, z, r))


def distance2(x, z, a, c):
    """the square of a point's distance to the segment a-c"""
    dx, dz = c[0] - a[0], c[1] - a[1]
    n = dx * dx + dz * dz
    f = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / n)) if n else 0
    return (x - a[0] - f * dx) ** 2 + (z - a[1] - f * dz) ** 2


def cross(p, q, a, c):
    """do the segments p-q and a-c cross?"""
    side = lambda o, u, v: (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])
    return side(a, c, p) * side(a, c, q) < 0 and side(p, q, a) * side(p, q, c) < 0


def runs(v):
    """[(first, last), ...] of a sorted list's unbroken runs"""
    out = []
    for x in sorted(v):
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


def read_names(path):
    """({(kind, id): {source: [(text, evidence), ...]}}, rows) of tools/world_names.tsv"""
    out, rows = {}, []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        c = line.split('\t')
        if c[0] == 'kind':
            continue
        if len(c) != 5 or c[0] not in KINDS or c[2] not in SOURCES or not c[3] or not c[4]:
            raise SystemExit('%s:%d: not "kind, id, source, text, evidence" with a known kind and source' % (path, n))
        out.setdefault((c[0], c[1]), {}).setdefault(c[2], []).append((c[3], c[4]))
        rows.append((n,) + tuple(c))
    return out, rows



# -- the pages ---------------------------------------------------------------------------------------------------------------
PAGES = ('docs/WORLD.md', 'docs/WORLD_INDEX.md')


def fill_pages(W, write, pages, tool):
    """Put each of W's tables between its marks in the pages (`<!-- TOOL: name -->` to `<!-- end -->`); the pages that differ from what this
    build gives, and the tables no page shows."""
    T, stale, used = W.tables(), [], set()
    mark = re.compile(r'(<!-- %s: ([\w ]+) -->\n)(.*?)(<!-- end -->)' % re.escape(tool), re.S)
    for page in pages:
        path = os.path.join(W.root, page)
        text = open(path, encoding='utf-8').read()

        def table(m):
            if m.group(2) not in T:
                raise SystemExit('%s: no table called "%s"' % (page, m.group(2)))
            used.add(m.group(2))
            return m.group(1) + '\n'.join(T[m.group(2)]) + '\n' + m.group(4)
        new = mark.sub(table, text)
        if new != text:
            stale.append(page)
            if write:
                with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(new)
    return stale, sorted(set(T) - used)


def report_pages(W, write, pages, tool):
    """fill_pages, said: the exit status. A table no page shows and a page out of date are both failures."""
    stale, unused = fill_pages(W, write, pages, tool)
    for x in unused:
        print('no page shows the table "%s"' % x)
    if write:
        print('written: %s' % (', '.join(stale) or 'nothing changed'))
        stale = []
    for x in stale:
        print('%s: its tables are not what this build gives (python3 tools/%s docs)' % (x, tool))
    print('RESULT: %s' % ('FAILED' if stale or unused else 'OK'))
    return 1 if stale or unused else 0


def check_names(W):
    """What is wrong with tools/world_names.tsv for this build: a row that names nothing, text evidence that does not hold
    the name, a character, item or place left without an official name."""
    bad, strings = [], text_strings(W.root)
    ids = dict(region={str(i) for i in range(10)}, map={str(m['id']) for m in W.maps}, room={rid(*k) for k in W.rooms},
               marker={'%d.%d' % g for g in W.groups if g[1] >= 0}, item={str(i['id']) for i in W.items},
               save={str(i) for i in range(len(W.save_names))}, boss={str(x['id']) for x in W.bosses}, character=set(W.characters),
               monster={'%d.%d' % k for k in W.monsters}, spell={'%d.%d' % (g, i) for g in range(5) for i in range(W.spell_count(g))})
    for n, kind, i, source, text, ev in W.name_rows:
        if i not in ids[kind]:
            bad.append('line %d: no %s %s in this build' % (n, kind, i))
        if source == 'game' and 'text:' not in ev:
            bad.append('line %d: %s rests on a picture alone: cite a string that has it (text:LABEL)' % (n, text))
        for tok in ev.split() if source == 'game' else ():
            if tok.startswith('text:') and text not in strings.get(tok[5:], ''):
                bad.append('line %d: %s does not hold %s' % (n, tok, text))
            if tok.startswith('picture:') and not os.path.isdir(os.path.join(W.root, 'assets', tok[8:])):
                bad.append('line %d: no picture %s' % (n, tok))
    for kind in ('character', 'item', 'save', 'boss', 'region', 'monster', 'spell'):
        for i in sorted(ids[kind]):
            if not W.name(kind, i, 'quest64') and not W.name(kind, i, 'translation') and not W.name(kind, i, 'editorial'):
                bad.append('%s %s has no English name or label' % (kind, i))
    for i in sorted(ids['marker']):
        if not W.label('marker', i):
            bad.append('marker %s has no name or label' % i)
    return bad


def text_strings(root):
    """{label: text without its codes and line breaks} of the build's text sources (./configure writes them)"""
    out = {}
    for d, _, files in os.walk(os.path.join(root, 'assets')):
        for f in files:
            if f.endswith(('.dialogue.txt', '.strings.txt')):
                t = open(os.path.join(d, f), encoding='utf-8').read()
                for m in re.finditer(r'^@(\w+).*?\n(.*?)(?=^@|\Z)', t, flags=re.S | re.M):
                    out[m.group(1)] = re.sub(r'\{(?:pal|font) \d+\}|\\n|\\f|\n|\u3000', '', m.group(2))
    return out


# -- your own US Quest 64 ROM ---------------------------------------------------------------------------------------------------
US_SHA1 = '91b96e938c6d91699057fad91d726ee5a23ce33a'
US = dict(gMapBgmTable=0x54700, gMapTable=0x55B10, gMapObjectTable=0x4D070, gSubmapSpiritTable=0x4D110, gMonsterSets=0x54D60, gNpcBlobs=0x553F0, gItemData=0xD86AC0,
          gWingData=0xD86A60, gRespawnLocationTbl=0x54C48, gBossPlacements=0xD873A0, gBossBaseData=0xD877F0, gMapLocationTable=0x5FE78,
          gSpellNamePtrs0=0xD4B81C, gSpellDefGroup0=0xD4BA60)
US_SPELL_BANK = 0x7F374C40                      # the US spell bank's RAM address less its ROM offset: its names' pointers are RAM addresses


class Us:
    """The same tables of the US release, read through its own pointers with this project's types. The layouts are taken to be the
    same; the comparison itself shows it (nearly every record comes out equal)."""

    def __init__(self, W, path):
        import hashlib
        try:
            with open(path, 'rb') as fh:
                self.d = fh.read()
        except OSError as e:
            raise SystemExit('cannot read %s: %s' % (path, e.strerror))
        self.W, self.sha1 = W, hashlib.sha1(self.d).hexdigest()
        if self.sha1 != US_SHA1:
            raise SystemExit('%s is not the ROM this is written for: the US release of Quest 64 as a big-endian .z64 (SHA-1 %s). Its SHA-1 is %s.'
                             % (path, US_SHA1, self.sha1))
        L = W.R.L['sMapData']
        self.maps = [W.b.decode(L, self.d, US['gMapTable'] + m * L.size) for m in range(len(W.maps))]
        self.counts = [self.d[US['gMapTable'] + m * L.size + L.member('unk40').offset + 3] for m in range(len(W.maps))]

    def recs(self, typ, off, n):
        L = self.W.L.get(typ) or self.W.R.L[typ]
        return [self.W.b.decode(L, self.d, off + i * L.size) for i in range(n)]

    def at(self, m, addr):
        """the ROM offset of an address inside map m's file"""
        return self.maps[m]['romStart'] + addr - self.maps[m]['ram']

    def monster(self, s, k):
        """a monster's name, plain text in its set's file"""
        st = self.recs('MonsterSet', US['gMonsterSets'] + s * self.W.L['MonsterSet'].size, 1)[0]
        off = lambda a: st['fileStart'] + a - self.W.b.elf.by_name['.monsters_%d' % s]['addr']
        r = self.recs('MonsterBaseData', off(st['baseStats'] + k * self.W.L['MonsterBaseData'].size), 1)[0]
        o = off(struct.unpack_from('>I', self.d, off(st['namePtr'] + 4 * r['monsterID']))[0])
        return self.d[o:self.d.index(b'\0', o)].decode('ascii')

    def spell(self, school, i):
        """a spell's name, plain text in the spell bank: 15 pointers for each element, then 17 for the bosses' spells, whose names the game
        never shows (its table of these tables, gSpellNames, has only the four elements')"""
        o = struct.unpack_from('>I', self.d, US['gSpellNamePtrs0'] + 4 * (15 * school + i))[0] - US_SPELL_BANK
        return self.d[o:self.d.index(b'\0', o)].decode('ascii')

    def music(self):
        """gMapBgmTable's rows: as many as name a map, a room and a song (-1: none)"""
        out = []
        for r in self.recs('BgmEntry', US['gMapBgmTable'], 100):
            if not (0 <= r['map'] < len(self.maps) and -1 <= r['room'] < self.counts[r['map']] and (r['song'] == -1 or 0 < r['song'] < 64)):
                break
            out.append(r)
        return out

    def string(self, off):
        """the letters of a string in the US font (capitals in row 0x81, small letters in 0x82), upper case"""
        out, row = '', 0x80
        for c in self.d[off:off + 220]:
            if c == 0xFF:
                break
            if 0xA0 <= c <= 0xC7:
                continue
            if 0x80 <= c <= 0x8F:
                row = c
                continue
            out += chr(65 + c) if row in (0x81, 0x82) and c < 26 else "'" if c == 0x1A else ' '
        return re.sub(' +', ' ', out).strip()


def quest64(W, path):
    """The official names checked against the US ROM, and this module's data compared with the US ROM's, record by record."""
    U = Us(W, path)
    print('US ROM SHA-1 %s' % U.sha1)
    bad = 0
    skip = {'NpcRecord': ('message', 'altMessage', 'name', 'anims'), 'Submap': ('doors', 'entrances'), 'MonsterBaseData': ('aiOptions',)}
    packs = {}                                               # the enemy packs, each once: rooms can share a table
    R, f = W.R, W.flag

    def compare(what, typ, ours, theirs, where):
        n = [i for i in range(max(len(ours), len(theirs))) if i >= len(ours) or i >= len(theirs) or any(
            ours[i][k] != theirs[i][k] for k in ours[i] if k not in skip.get(typ, ()))]
        tally[what][0] += max(len(ours), len(theirs))
        tally[what][1] += len(n)
        for i in n:
            a, q = ours[i] if i < len(ours) else {}, theirs[i] if i < len(theirs) else {}
            diffs.append('  %s %s: %s' % (what, where(i), ', '.join('%s %s, in Quest 64 %s' % (k, short(a.get(k)), short(q.get(k))) for k in sorted(
                set(a) | set(q)) if a.get(k) != q.get(k) and k not in skip.get(typ, ())) or 'only in one of the two'))
    short = lambda v: '%g' % v if isinstance(v, float) else str(v)
    tally, diffs = collections.OrderedDict((k, [0, 0]) for k in (
        'rooms', 'walls', 'placed models', 'lights', 'cameras', 'doors', 'entrances', 'characters', 'chests', 'spirits', 'fight zones', 'fight spots', 'enemy packs',
        'items', 'Wings', 'respawn places', 'boss placements', 'boss records', 'boss options', 'monster records', 'monster options', 'spells', 'music', 'region table')), []
    for m, (h, sec, npcs) in enumerate(R.maps):
        n, q = h['submapCount'], U.maps[m]
        if U.counts[m] != n:
            diffs.append('  map %d: %d rooms, in Quest 64 %d' % (m, n, U.counts[m]))
        mine = [R.submap(m, s) for s in range(n)]
        his = U.recs('Submap', U.at(m, q['submaps']), U.counts[m])
        compare('rooms', 'Submap', mine, his, lambda i: rid(m, i))
        read = lambda a, k: W.b.elf.bytes_at(a, k, section=sec)
        us_read = lambda a, k: U.d[U.at(m, a):U.at(m, a) + k]
        for k in range(max(x['modelSet'] for x in mine) + 1):
            for i, (x, y) in enumerate(zip(placed(W, read, h, k), placed(W, us_read, q, k))):
                tally['placed models'][0] += 1
                if x != y:
                    tally['placed models'][1] += 1
                    diffs.append('  placed model %d of %s: %s' % (i, ', '.join(rid(m, s) for s, x2 in enumerate(mine) if x2['modelSet'] == k), ', '.join(
                        '%s %s, in Quest 64 %s' % (f, short(x[f]), short(y[f])) for f in x if x[f] != y[f])))
        for k in range(max(x['light'] for x in mine) + 1):
            tally['lights'][0] += 1
            x, y = light(W, read, h, k), light(W, us_read, q, k)
            if x != y:
                tally['lights'][1] += 1
                what = sorted({f for a, b in zip(x[1], y[1]) for f in a if a[f] != b[f]} | {f for f in x[0] if x[0][f] != y[0][f]})
                diffs.append('  light of %s: %s' % (', '.join(rid(m, s) for s, x2 in enumerate(mine) if x2['light'] == k), ', '.join(what)))
        for s in range(min(n, U.counts[m])):
            tally['walls'][0] += 1
            if W.walls(m, s) != W.walls(m, s, q, us_read):
                tally['walls'][1] += 1
                diffs.append('  walls of %s' % rid(m, s))
            a, b = cameras(W, read, h, s), cameras(W, us_read, q, s)
            tally['cameras'][0] += max(len(a), len(b))
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    tally['cameras'][1] += 1
                    diffs.append('  camera %d of %s: %s' % (i, rid(m, s), ', '.join('%s %s, in Quest 64 %s' % (k, short(x[k]), short(y[k])) for k in x if x[k] != y[k])))
        for s in range(min(n, U.counts[m])):
            def both(what, typ, a, na, b, nb):
                x = [dict(v, **({'dest': struct.unpack_from('>HHH', W.b.elf.bytes_at(a + i * R.L[typ].size + R.L[typ].member('dest').offset, 6, section=sec))}
                                if typ == 'MapDoor' else {})) for i, v in enumerate(W.recs2(typ, a, na, sec))]
                y = [dict(v, **({'dest': struct.unpack_from('>HHH', U.d, U.at(m, b) + i * R.L[typ].size + R.L[typ].member('dest').offset)}
                                if typ == 'MapDoor' else {})) for i, v in enumerate(U.recs(typ, U.at(m, b), nb) if nb else [])]
                compare(what, typ, x, y, lambda i: '%s number %d' % (rid(m, s), i))
            both('doors', 'MapDoor', mine[s]['doors'], mine[s]['doorCount'], his[s]['doors'], his[s]['doorCount'])
            # an entrance list's length: the u16 at +0x10 of its room, which no code reads
            o = s * R.L['Submap'].size + R.L['Submap'].member('unk10').offset
            both('entrances', 'MapEntrance', mine[s]['entrances'], struct.unpack('>H', W.b.elf.bytes_at(h['submaps'] + o, 2, section=sec))[0],
                 his[s]['entrances'], struct.unpack_from('>H', U.d, U.at(m, q['submaps']) + o)[0])
        theirs = []
        if q['npcList']:
            o = U.at(m, q['npcList'])
            theirs = U.recs('NpcRecord', U.at(m, struct.unpack_from('>I', U.d, o + 4)[0]), struct.unpack_from('>H', U.d, o)[0])
        compare('characters', 'NpcRecord', npcs, theirs, lambda i: 'map %d record %d' % (m, i))
        for s in range(min(n, U.counts[m])):
            if mine[s]['flags'] & f['SUBMAP_ENCOUNTERS'] and h['encounters'] and q['encounters']:
                a, b = fights(W, read, h, s), fights(W, us_read, q, s)
                packs.update({(m, k): (v, b['enemy packs'].get(k)) for k, v in a['enemy packs'].items()})
                for what in ('fight zones', 'fight spots'):
                    tally[what][0] += max(len(a[what]), len(b[what]))
                    if a[what] != b[what]:
                        same = len(set(a[what]) & set(b[what]))
                        tally[what][1] += max(len(a[what]), len(b[what])) - same
                        diffs.append('  %s in %s: %d, in Quest 64 %d; %d in both' % (what, rid(m, s), len(a[what]), len(b[what]), same))
    key = lambda c: (c['map'], c['room'], c['record'])
    for what, table, typ, mine in (('chests', 'gMapObjectTable', 'MapObjRec', W.chests), ('spirits', 'gSubmapSpiritTable', 'SpiritSpot', W.spirits)):
        theirs = {}
        for i in range(W.count(table)):
            if what == 'chests':
                r = U.recs('MapObjTable', US[table] + i * W.L['MapObjTable'].size, 1)[0]
                lists = [(r['map'], s, l['count'], l['recs']) for s, l in enumerate(U.recs('MapObjList', U.at(r['map'], r['submaps']), U.counts[r['map']]))]
            else:
                r = U.recs('SubmapSpirits', US[table] + i * W.L['SubmapSpirits'].size, 1)[0]
                lists = [(r['map'], r['submap'], r['count'], r['spots'])]
            for m, s, n, p in lists:
                for k, o in enumerate(U.recs(typ, U.at(m, p), n) if n else []):
                    theirs[(m, s, k)] = (o['item'], o['openedFlagId'], o['x'], o['z']) if what == 'chests' else (o['flag'], o['x'], -o['z'])
        ours = {key(c): (c['item'], c['flag'], c['x'], c['z']) if what == 'chests' else (c['flag'], c['x'], c['z']) for c in mine}
        tally[what] = [len(set(ours) | set(theirs)), sum(ours.get(k) != theirs.get(k) for k in set(ours) | set(theirs))]
        for k in sorted(set(ours) | set(theirs)):
            if ours.get(k) != theirs.get(k):
                a, q = ours.get(k), theirs.get(k)
                diffs.append('  %s in %s number %d: %s' % (what, rid(*k[:2]), k[2], 'item %s, in Quest 64 item %s' % (
                    W.item_name(a[0]), W.item_name(q[0])) if what == 'chests' and a and q and a[1:] == q[1:] else '%s, in Quest 64 %s' % (a, q)))
    main = lambda name, typ, n: (W.recs(typ, W.b.addr(name), n), U.recs(typ, US[name], n))
    for what, name, typ, n in (('items', 'gItemData', 'ItemData', W.b.define('ITEM_RECORD_COUNT')), ('Wings', 'gWingData', 'WingDest', 6),
                               ('respawn places', 'gRespawnLocationTbl', 'RespawnLocation', W.count('gRespawnLocationTbl')),
                               ('boss placements', 'gBossPlacements', 'BossPlacement', 8), ('boss records', 'gBossBaseData', 'MonsterBaseData', 8)):
        a, q = main(name, typ, n)
        compare(what, typ, a, q, lambda i: '%d' % i)
    away = q[0]['aiOptions'] - US['gBossBaseData'] - (a[0]['aiOptions'] - W.b.addr('gBossBaseData'))      # their bank's address in RAM less its ROM offset
    compare('boss options', 'EnemyAIOption', *([o for r in v for o in options(W, read, r)] for v, read in (
        (a, lambda ad, k: W.b.elf.bytes_at(ad, k)), (q, lambda ad, k: U.d[ad - away:][:k]))), lambda i: 'number %d' % i)
    spells = [(g, i) for g in range(5) for i in range(W.spell_count(g))]
    L = W.L['SpellDef']
    ends = [m.offset for m in L.members[1:]] + [L.size]

    def whole(raw):
        """a spell's record by field, its small arrays (the directions, the statuses' levels) as bytes"""
        d = W.b.decode(L, raw)
        return dict(d, **{m.name: raw[m.offset:e].hex() for m, e in zip(L.members, ends) if m.name not in d})
    compare('spells', 'SpellDef', [whole(W.b.elf.bytes_at(W.b.addr('gSpellDefGroup%d' % g) + i * L.size, L.size)) for g, i in spells],
            [whole(U.d[US['gSpellDefGroup0'] + i * L.size:][:L.size]) for i in range(len(spells))], lambda i: '%d.%d' % spells[i])
    for i, st in enumerate(W.recs('MonsterSet', W.b.addr('gMonsterSets'), 6)):
        us = U.recs('MonsterSet', US['gMonsterSets'] + i * W.L['MonsterSet'].size, 1)[0]
        n = max(e for s, e in W.monsters if s == i) + 1
        base = us['fileStart'] + us['baseStats'] - W.b.elf.by_name['.monsters_%d' % i]['addr']
        compare('monster records', 'MonsterBaseData', W.recs('MonsterBaseData', st['baseStats'], n, '.monsters_%d' % i),
                U.recs('MonsterBaseData', base, n), lambda k: 'set %d number %d' % (i, k))
        a = [options(W, lambda ad, k: W.b.elf.bytes_at(ad, k, section='.monsters_%d' % i), r) for r in W.recs('MonsterBaseData', st['baseStats'], n, '.monsters_%d' % i)]
        link = W.b.elf.by_name['.monsters_%d' % i]['addr']
        b = [options(W, lambda ad, k: U.d[us['fileStart'] + ad - link:][:k], r) for r in U.recs('MonsterBaseData', base, n)]
        tally['monster options'][0] += n
        for k in range(n):
            if a[k] != b[k]:
                tally['monster options'][1] += 1
                diffs.append('  options of monster %d in set %d: %s' % (k, i, '; '.join('option %d: %s' % (j, ', '.join('%s %s, in Quest 64 %s' % (
                    f, short(x[f]), short(y[f])) for f in x if x[f] != y[f])) for j, (x, y) in enumerate(zip(a[k], b[k])) if x != y)))
    tally['enemy packs'] = [len(packs), sum(x != y for x, y in packs.values())]
    ours, theirs = ({(r['map'], r['room']): r['song'] for r in v} for v in (
        W.recs('BgmEntry', W.b.addr('gMapBgmTable'), W.count('gMapBgmTable')), U.music()))
    tally['music'] = [len(set(ours) | set(theirs)), sum(ours.get(k) != theirs.get(k) for k in set(ours) | set(theirs))]
    for k in sorted(set(ours) | set(theirs)):
        if ours.get(k) != theirs.get(k):
            diffs.append('  music of map %d%s: song %s, in Quest 64 %s' % (k[0], '' if k[1] < 0 else ' room %d' % k[1], ours.get(k, 'of the map'), theirs.get(k, 'of the map')))
    n = 2 * W.b.vars['gMapLocationTable']['count']
    tally['region table'] = [n // 2, sum(a != b for a, b in zip(W.b.elf.bytes_at(W.b.addr('gMapLocationTable'), n), U.d[US['gMapLocationTable']:][:n]))]
    print('compared with it, record by record (the text, the models and the addresses left out):')
    for k, (n, d) in tally.items():
        print('  %-16s %5d, %s' % (k, n, 'the same' if not d else '%d differ' % d))
    print('\n'.join(diffs))
    bare = lambda x: re.sub("[^A-Z]", '', x.upper())
    area = U.recs_raw = [struct.unpack_from('>II', U.d, US['gNpcBlobs'] + 8 * i) for i in range(7)]
    checked = collections.Counter()
    for n, kind, i, source, text, ev in W.name_rows:
        for tok in ev.split() if source in ('quest64', 'editorial') else ():
            got, want = None, text
            if tok.startswith('us:'):
                got = U.string(int(tok[3:], 16))
            elif tok.startswith('us-monster:'):
                s, k = (int(x) for x in tok[11:].split('.'))
                got = U.monster(s, k) if '%d.%d' % (s, k) == i else ''
            elif tok.startswith('us-spell:'):
                k, _, held = tok[9:].partition('=')
                got, want = U.spell(*(int(x) for x in k.split('.'))) if k == i else '', held or text
            elif tok.startswith('us-record:'):
                m, k = (int(x) for x in tok[10:].split('.'))
                h = U.maps[m]
                rec = U.recs('NpcRecord', U.at(m, struct.unpack_from('>I', U.d, U.at(m, h['npcList']) + 4)[0]), k + 1)[k]
                ours = next(c for v in W.characters.values() for c in v if (c['map'], c['record']) == (m, k))
                if rec['name'] >= 0x802A0000:
                    got = U.string(shannon(W, U) + rec['name'] - 0x802A0000)
                else:
                    got = U.string(area[W.rooms[(m, ours['room'])]['area']][0] + rec['name'] - W.b.elf.by_name['.npc_blob_0']['addr'])
                if ours['name'] != i:
                    got = ''
            if got is not None:
                checked[tok.split(':')[0]] += 1
                if bare(want) not in bare(got):
                    bad += 1
                    print('  names line %d: "%s" is not in the US ROM at %s ("%s")' % (n, want, tok, got[:50]))
    print('official names: %s checked, %d not found' % (', '.join('%d by %s' % (v, k) for k, v in checked.items()), bad))
    return 1 if bad else 0


def shannon(W, U):
    """where the US ROM holds Shannon's file: right after the last NPC area's"""
    return struct.unpack_from('>II', U.d, US['gNpcBlobs'] + 48)[1]


def placed(W, read, h, k):
    """model set k's placed models (ModelTransform), read with `read(address, size)`"""
    M, T = W.R.L['MapModelData'], W.R.L['ModelTransform']
    raw = read(h['modelSets'] + k * M.size, M.size)
    at = struct.unpack_from('>I', raw, M.member('transforms').offset)[0]
    return [W.b.decode(T, read(at + i * T.size, T.size)) for i in range(W.b.decode(M, raw)['transform_count'])]


def light(W, read, h, k):
    """light record k without its addresses, and its keys' time, colours and fog, each field's bytes"""
    L, K = W.L['MapLight'], W.L['LightKey']
    r = W.b.decode(L, read(h['lights'] + k * L.size, L.size))
    ends = sorted(x.offset for x in K.members)[1:] + [K.size]
    keys = []
    for i in range(r['count']):
        raw = read(r['keys'] + i * K.size, K.size)
        keys.append({x.name: raw[x.offset:e].hex() for x, e in zip(sorted(K.members, key=lambda x: x.offset), ends)})
    return {f: v for f, v in r.items() if f not in ('keys', 'skyRecord')}, keys


def cameras(W, read, h, s):
    """a room's camera setups, read with `read(address, size)`"""
    if not h['cameras']:
        return []
    c = W.b.decode(W.L['MapCameras'], read(h['cameras'] + s * W.L['MapCameras'].size, W.L['MapCameras'].size))
    L = W.L['CameraSetup']
    out = []
    for i in range(c['count']):
        raw = read(c['setups'] + i * L.size, L.size)
        v = {k: x for k, x in W.b.decode(L, raw).items() if k != 'view'}
        v.update(zip(('field of view', 'near', 'far'), struct.unpack_from('>3f', raw, L.member('view').offset)))
        out.append(v)
    return out


def options(W, read, r):
    """a monster's moves (EnemyAIOption)"""
    L = W.L['EnemyAIOption']
    return [W.b.decode(L, read(r['aiOptions'] + i * L.size, L.size)) for i in range(r['aiScriptNumber'])]


def fights(W, read, h, s):
    """a room's fight zones and fight spots, and {(its table, number): pack}, as comparable values, read with `read(address, size)`"""
    L = W.L
    z = W.b.decode(L['EncounterZoneList'], read(h['encounters'] + s * L['EncounterZoneList'].size, L['EncounterZoneList'].size))
    e = W.b.decode(L['EncounterSet'], read(h['encounterSets'] + s * L['EncounterSet'].size, L['EncounterSet'].size))
    zones = [struct.unpack('>4h8H', read(z['zones'] + i * L['EncounterZone'].size, L['EncounterZone'].size)) for i in range(z['count'])] if z['zones'] else []
    spots = [struct.unpack('>hh', read(e['circles'] + 4 * i, 4)) for i in range(e['circle_count'])] if e['circles'] else []
    packs, top = {}, max([p for v in zones for p in v[5:5 + v[4]]] or [-1])
    for i in range(top + 1) if e['pack_list'] else ():       # a room can have a zone and no packs (map 34's 6 and 9)
        p = W.b.decode(L['EncounterPack'], read(e['pack_list'] + i * L['EncounterPack'].size, L['EncounterPack'].size))
        n = p['num_enemy_types']
        packs[(e['pack_list'], i)] = (p['position_index'], read(p['spawn_data'], n * L['EnemySpawnData'].size))
    return {'fight zones': [v[:5 + v[4]] for v in zones], 'fight spots': spots, 'enemy packs': packs}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd not in ('json', 'docs', 'check', 'quest64') or cmd == 'quest64' and len(sys.argv) != 3:
        raise SystemExit(__doc__)
    W = World()
    if cmd == 'json':
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, JSON_OUT)
        data = W.to_json()
        with open(out, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print('%s: %d maps, %d rooms, %d doors, %d characters placed under %d names, %d chests, %d spirits, %d items' % (
            os.path.relpath(out, ROOT), len(W.maps), len(W.rooms), sum(len(r['doors']) for r in W.rooms.values()),
            sum(len(v) for v in W.characters.values()), len(W.characters), len(W.chests), len(W.spirits), len(W.items)))
        p = data['progress']
        print('progress: from a new game the doors, the bosses and the walls lead %s. (A model of connections, not a test that the game can be '
              'finished.)' % ('to the last boss' if p['last_boss_connected'] else 'no further than "%s": no chain of doors leads on to the last boss' % (
                  W.step_words(p['route'][-1]['did'] if p['route'] else None).split(' and drops')[0])))
        return 0
    if cmd == 'quest64':
        return quest64(W, sys.argv[2])
    original = W.b.build_rom_sha1() == ORIGINAL_SHA1
    if cmd == 'docs' and not original:
        raise SystemExit('this build is not the original ROM: the pages describe the original, so their tables are left as they are')
    bad = check_names(W)
    for x in bad:
        print('%s: %s' % (NAMES, x))
    if bad:
        print('RESULT: FAILED (the pages are compared once the names are right)')
        return 1
    if not original:
        print('not the original ROM: the pages were not compared\nRESULT: OK')
        return 0
    return report_pages(W, cmd == 'docs', PAGES, 'world.py')


if __name__ == '__main__':
    sys.exit(main())
