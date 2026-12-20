#!/usr/bin/env python3
"""ids.py: the names of the game's numbers, each list in the folder of its system: the maps (src/world/map_ids.h), the items
(src/interface/item_ids.h), the spells (src/battle/spell_ids.h), the monsters and the bosses (src/actors/enemy_ids.h).

    python3 tools/ids.py check        each line of those headers against the built ROM (exit 1 if one is wrong)
    python3 tools/ids.py write        write the headers' lists again, from the built ROM and tools/world_names.tsv
    python3 tools/ids.py test         show that the check finds a fault: it puts several into a copy of the headers, one at a time

It needs the build and its catalogue, as tools/world.py does, and shares that tool's readers. Python's standard library only.

**What ties a name to its number.** A line holds three things: the identifier, the number, and the game's own name for that number, read from
the ROM: an item's from `gItemNamePtrs`, a boss's from `gBossNames`, a monster's from its set's name table, a spell's from `gSpellNames`. The
check reads them again, so a number that moved, or a line changed by mistake, is found. Two kinds have no name in the game to compare:
- the bosses' spells. Their identifiers are the project's readings of labels in the US release's data (tools/world_names.tsv quotes each);
- the maps. The game names places, not maps: a line says which places its rooms are, from the Map page's list (`gMapLocationTable`) and the
  places' recorded names. The check finds a map whose rooms moved to another place; that a place's name belongs to it rests on the evidence
  recorded in tools/world_names.tsv.

**Where an identifier comes from.** The English name in capitals (`identifier`, below): the project's own where tools/world_names.tsv has one, else the
official one, from the US release of Quest 64. That table holds both, with their evidence; a line whose name is the project's says what Quest 64 has. `MAPS`, below, gives the maps whose rooms are in several places, or whose place has another name than the one wanted, with
the reason; those names are this project's own. `GLOSS` says what the game's own name means where the official one says something else, and `NOTES` what a
spell does where its name lets one expect something else. A number with no recorded English name (an item, a spell or a monster that a mod adds) keeps the identifier that its line in the list has:
write the line, `#define ITEM_LANTERN 26`, then run `write`, which adds its name from the ROM.

The headers' other lines and their comments are written by hand: the tool changes only what stands between its marks (`/* ids.py: items */` to
`/* end */`)."""
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import world                                    # noqa: E402
from world import runs                          # noqa: E402

HEADERS = {'maps': 'src/world/map_ids.h', 'items': 'src/interface/item_ids.h', 'spells': 'src/battle/spell_ids.h', 'monsters': 'src/actors/enemy_ids.h', 'bosses': 'src/actors/enemy_ids.h'}
MARK = re.compile(r'(/\* ids\.py: (\w+) \*/\n)(.*?)(/\* end \*/)', re.S)
LINE = re.compile(r'#define (\w+) +(0x[0-9A-Fa-f]+|\d+)(?: +/\* ?(.*?) ?\*/)?$')

# the maps whose identifier is not simply the name of their one place: the identifier, and what the line says of it beside the places. The reason stands
# over each. The last dungeon, the World of Mammon, has rooms in five maps besides its own: they keep the name of the place whose models they borrow
MAPS = {
    0: ('MELRODE', ''),                                     # the town. Its other three rooms are the dungeon's: 0.3 is the town's street again
    11: ('BRANNOCH_AND_MOOR', ''),                          # what is out of doors at Brannoch, the town and its castle, and the moor beside it
    12: ('ISLE_OF_SKYE', ''),                               # the island, with the ship's deck; the third room is that deck out on the lake
    14: ('DONDORAN_CASTLE', ''),                            # one of its rooms is the dungeon's
    15: ('MELRODE_HOUSES', ''),                             # the town's buildings; the dungeon's room is one of them again
    16: ('DONDORAN_HOUSES', ''),                            # 14 of its 22 rooms are the town's buildings, the others single houses out in the fields
    17: ('LARAPOOL_INN', 'the inn, and the Crystal Well (room 7)'),
    18: ('LARAPOOL_HOUSES', ''),                            # 5 of its 8 rooms are the town's buildings, the others houses out in the field
    19: ('NORMOON_ROOMS', 'rooms off the town; no working door leads to rooms 0 and 1'),     # the town has two maps of rooms
    20: ('NORMOON_HOUSES', ''),
    22: ('LIMELIN_HOUSES', 'rooms 24 and 25 are in no pair of the list: the last dungeon is their only way in'),     # 22 of its 26 rooms are the town's buildings
    23: ('GREENOCH_BRANNOCH_HOUSES', ''),                   # the buildings of the two towns, and houses in the desert and on the moor
    24: ('SHAMWOOD_ROOMS', ''),                             # what lies inside Shamwood
    25: ('SKYE_AND_SHIP_ROOMS', ''),                        # Colleen's house on the island, the pirate ship below deck (again in the dungeon) and the ferries' cabins
    35: ('NEPTYS_LAIR', "the boss Nepty's room, its only one"),
}
# what the game's own name says in words, where the English one says something else: a reader of the identifier alone would be misled. A name that
# is only another proper name (インパネス, Melrode) has none: the line gives both
GLOSS = {
    ('region', '3'): 'Limelin Suburb', ('region', '4'): 'the Dingam Desert', ('region', '6'): 'Aqua Island', ('region', '9'): 'the floating monastery',
    ('marker', '2.8'): 'Blue Cape', ('marker', '3.1'): 'Limelin Castle',
    ('item', '4'): 'magic liquor', ('item', '7'): 'a restorative', ('item', '10'): 'a stand-in doll',
    ('item', '24'): 'the book of ether',
    ('spell', '1.8'): 'rock combo', ('spell', '2.5'): 'ice gas',
    ('monster', '0.10'): 'the Unseelie Court', ('monster', '1.6'): 'a kind of rose', ('monster', '1.7'): 'face hugger', ('monster', '1.9'): 'wooden doll',
    ('monster', '1.12'): 'invisible stalker', ('monster', '2.0'): 'thousand eyes', ('monster', '2.4'): 'bugbear', ('monster', '3.4'): 'pink sunfish',
    ('monster', '3.7'): 'condensed sand', ('monster', '3.10'): 'magma sunfish', ('monster', '4.5'): 'spider', ('monster', '4.11'): 'giant ant',
    ('monster', '5.2'): 'Nidhogg',
}
# the spells that do something else than their name lets one expect
NOTES = {
    ('spell', '0.11'): "cast on oneself: the caster's blows then heal it", ('spell', '1.9'): 'cast on oneself: damage the caster takes becomes MP',
    ('spell', '2.5'): 'an attack, which freezes its target', ('spell', '2.14'): "cast on oneself: clears the caster's statuses",
}


def identifier(text):
    """an English name as an identifier: "Dragon's Potion" DRAGONS_POTION, "Fire Ball Lv1" FIRE_BALL_1, "The World of Mammon" WORLD_OF_MAMMON"""
    t = re.sub(r'\bLV(?=\d\b)', '', re.sub(r'^THE ', '', text.upper().replace("'", '')))
    return re.sub(r'[^A-Z0-9]+', '_', t).strip('_')


def english(W, kind, i):
    return W.english(kind, i) or W.name(kind, i, 'editorial')


def map_places(W, m):
    """[(the place, its rooms)] of a map: the name the map has of its own, where it holds for the room (World.own_place), else the name of the room's mark on
    the region's picture, else the region's"""
    out = {}
    for (n, s), r in W.rooms.items():
        if n == m:
            tries = ([('map', m)] if W.own_place(n, s) else []) + ([('marker', '%d.%d' % (r['region'], r['marker']))] if r['marker'] is not None else []) + [('region', r['region'])]
            kind, i = next(t for t in tries if W.name(*t, 'game'))
            ja = W.name(kind, i, 'game')
            out.setdefault(('%s, "%s"' % (ja, GLOSS[(kind, str(i))]) if (kind, str(i)) in GLOSS else ja, W.english(kind, i)), []).append(s)
    return list(out.items())


def map_line(W, m):
    """(the identifier, the comment) of a map: its place, or each of its places with the rooms there"""
    places = map_places(W, m)
    words = ['%s / %s' % p for p, _ in places]
    if len(places) > 1:
        span = [', '.join('%d' % a if a == b else '%d-%d' % (a, b) for a, b in runs(v)) for _, v in places]
        words = ['%s (%s%s)' % (w, '' if k else 'room ' if span[0].isdigit() else 'rooms ', s) for k, (w, s) in enumerate(zip(words, span))]
    name, note = MAPS.get(m, (None, ''))
    if name is None and len(places) > 1:
        raise SystemExit('map %d has rooms in %d places: give it an identifier in MAPS (tools/ids.py), with the reason' % (m, len(places)))
    return name or identifier(places[0][0][1]), ', '.join(words) + ('; ' + note if note else '')


def lists(W):
    """{section: [(prefix, the name wanted or None, the number as the header writes it, what the comment says)]}, as the built ROM has it"""
    elf, sec = W.b.elf, '.spell_bank'
    of = lambda kind, i: english(W, kind, i) and identifier(english(W, kind, i))
    says = lambda kind, i, ja: ja + (', "%s"' % GLOSS[(kind, str(i))] if (kind, str(i)) in GLOSS else '') + ('; Quest 64: %s' % W.name(kind, i, 'quest64') if W.name(kind, i, 'project') else '') + ('; %s' % NOTES[(kind, str(i))] if (kind, str(i)) in NOTES else '')
    tables = struct.unpack('>4I', elf.bytes_at(W.b.addr('gSpellNames', sec), 16, section=sec))
    spells = []
    for g in range(5):
        for i in range(W.spell_count(g)):
            k = '%d.%d' % (g, i)
            ja = says('spell', k, W.hud_string(struct.unpack('>I', elf.bytes_at(tables[g] + 4 * i, 4, section=sec))[0], sec)) if g < 4 else ''
            spells.append(('SPELL_', of('spell', k), '0x%03X' % (g << 8 | i), ja))
    return dict(
        maps=[('MAP_', map_line(W, m['id'])[0], str(m['id']), map_line(W, m['id'])[1]) for m in W.maps],
        items=[('ITEM_', of('item', i['id']), str(i['id']), says('item', i['id'], i['name'])) for i in W.items],
        spells=spells,
        monsters=[('MONSTER%d_' % s, of('monster', '%d.%d' % (s, i)), str(i), says('monster', '%d.%d' % (s, i), v['name'])) for (s, i), v in sorted(W.monsters.items())],
        bosses=[('BOSS_', of('boss', x['id']), str(x['id']), says('boss', x['id'], x['name'])) for x in W.bosses])


def read_header(text):
    """{section: [(identifier, number, comment)]} of the header's lists"""
    out = {}
    for m in MARK.finditer(text):
        rows = []
        for line in m.group(3).split('\n'):
            x = LINE.match(line)
            if not x and line.strip():
                raise SystemExit('%s: not "#define NAME number /* the name in the game */": %s' % (HEADERS.get(m.group(2), 'the lists'), line))
            if x:
                rows.append((x.group(1), x.group(2), x.group(3) or ''))
        out[m.group(2)] = rows
    return out


def key(prefix, number):
    return prefix, int(number, 0)


def prefix_of(section, name):
    return re.match(r'MONSTER\d+_', name).group(0) if section == 'monsters' and re.match(r'MONSTER\d+_', name) else name.split('_')[0] + '_'


def other_names(root):
    """{name: file} of every macro that the project's other headers and sources define"""
    out = {}
    for top in ('include', 'src'):
        for d, _, files in os.walk(os.path.join(root, top)):
            for f in files:
                p = os.path.relpath(os.path.join(d, f), root)
                if f.endswith(('.h', '.c')) and p.replace(os.sep, '/') not in HEADERS.values():
                    for x in re.findall(r'^[ \t]*#[ \t]*define[ \t]+(\w+)', open(os.path.join(d, f), encoding='utf-8', errors='replace').read(), re.M):
                        out.setdefault(x, p)
    return out


def faults(want, text, others):
    """what is wrong with the header's text, for the lists `want` and the names `others` define"""
    bad, have, seen = [], read_header(text), {}
    for section in want:
        if section not in have:
            bad.append('no list of %s' % section)
    for section, rows in have.items():
        if section not in want:
            bad.append('a list of %s, which is none of %s' % (section, ', '.join(want)))
            continue
        rom, done = {key(p, n): (p, name, n, ja) for p, name, n, ja in want[section]}, set()
        for name, number, ja in rows:
            p = prefix_of(section, name)
            if name in seen:
                bad.append('%s is there twice' % name)
            seen[name] = True
            if name in others:
                bad.append('%s is defined in %s too' % (name, others[name]))
            k = key(p, number)
            if k not in rom:
                bad.append('%s is %s: the build has no such number' % (name, number))
                continue
            if k in done:
                bad.append('%s is %s, which another line has too' % (name, number))
            done.add(k)
            _, wanted, _, theirs = rom[k]
            if wanted and name != p + wanted:
                bad.append('%s is %s, but %s is %s%s' % (name, number, number, p + wanted, ' (%s)' % theirs if theirs else ''))
            elif ja != theirs:
                bad.append('%s: the line says "%s", the build "%s"' % (name, ja, theirs))
        for k in rom:
            if k not in done:
                bad.append('%s%s%s has no line' % (k[0], rom[k][1] or k[1], ' (%s)' % rom[k][3] if rom[k][3] else ''))
    return bad


def written(want, text):
    """the header's text with its lists written again"""
    have = {s: {key(prefix_of(s, n), v): n for n, v, _ in rows} for s, rows in read_header(text).items()}

    def fill(m):
        s = m.group(2)
        rows = [(p + name if name else have[s].get(key(p, n), p + n), n, ja) for p, name, n, ja in want[s]]
        wide = max(len(r[0]) for r in rows)
        return m.group(1) + ''.join(('#define %-*s %s' % (wide, a, n)) + ('%s/* %s */' % (' ' * (max(len(r[1]) for r in rows) - len(n) + 3), ja) if ja else '') + '\n'
                                    for a, n, ja in rows) + m.group(4)
    return MARK.sub(fill, text)


def main():
    cmd = sys.argv[1] if len(sys.argv) == 2 else ''
    if cmd not in ('check', 'write', 'test'):
        raise SystemExit(__doc__)
    texts = {p: open(os.path.join(ROOT, p), encoding='utf-8').read() for p in HEADERS.values()}
    want, others = lists(world.World()), other_names(ROOT)
    if cmd == 'write':
        for p, t in texts.items():
            new = written(want, t)
            if new != t:
                with open(os.path.join(ROOT, p), 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(new)
            print('%s: %s' % (p, 'written' if new != t else 'nothing changed'))
            texts[p] = new
    text = '\n'.join(texts.values())
    bad = ['%s: no list of %s' % (p, s) for s, p in HEADERS.items() if s not in read_header(texts[p])] + faults(want, text, others)
    for x in bad:
        print(x)
    if cmd == 'test' and not bad:
        bad = test(want, text, others)
    print('%s\nRESULT: %s' % (', '.join('%d %s' % (len(v), k) for k, v in want.items()), 'FAILED' if bad else 'OK'))
    return 1 if bad else 0


def test(want, text, others):
    """The faults a hand can make, each put into a copy of the header: the check has to find every one."""
    def swap(a, b):
        return lambda t: re.sub(r'\b(%s|%s)\b' % (a, b), lambda m: b if m.group(1) == a else a, t)
    cases = (
        ('two items\' names exchanged', swap('ITEM_DEW_DROP', 'ITEM_MINT_LEAVES')),
        ('two maps\' names exchanged', swap('MAP_LIMELIN', 'MAP_NORMOON')),
        ('two bosses\' spells exchanged', swap('SPELL_ZELSE_BEAM', 'SPELL_NEPTY_BALLS')),
        ('a monster of another set', lambda t: t.replace('MONSTER2_MIMIC ', 'MONSTER3_MIMIC ')),
        ('a wrong number', lambda t: re.sub(r'(#define SPELL_HEALING_1 +)0x202', r'\g<1>0x203', t)),
        ('a name spelt another way', lambda t: t.replace('BOSS_SYLPH ', 'BOSS_SHILF ')),
        ('a name that the game does not have', lambda t: re.sub(r'(#define ITEM_FIRE_RUBY +23 +/\* )\S+', r'\g<1>x', t)),
        ('a line taken out', lambda t: re.sub(r'#define ITEM_REPLICA_DOLL .*\n', '', t)),
        ('a line twice', lambda t: re.sub(r'(#define ITEM_REPLICA_DOLL .*\n)', r'\1\1', t)),
        ('a name another header has', lambda t: t),
    )
    bad = []
    for what, change in cases:
        t, o = change(text), dict(others, ITEM_REPLICA_DOLL='src/interface/interface_types.h') if what.startswith('a name another') else others
        if t == text and o is others:
            bad.append('%s: the test changed nothing' % what)
            continue
        found = faults(want, t, o)
        print('%-40s %s' % (what, found[0] if found else 'NOT FOUND'))
        if not found:
            bad.append(what)
    return bad


if __name__ == '__main__':
    sys.exit(main())
