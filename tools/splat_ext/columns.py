"""columns.py: how the whole numbers of the game's typed records are written (a part of anim.py, the records' writer).

tools/record_columns.tsv says, for every integer field of every record type, what the number is: a quantity, the number of a row in a table, one
of a set of names, a set of bits; and for the angles among the fractional fields, in which unit. This module reads that table and the headers that define the names, and gives anim.py:
- the text of a value: `text`. A name is looked up by its column, never by its value alone, since 3 is a map in one column and an element in another.
  A value that the table neither names nor lists as left over stops the extraction, so nothing is named by guess and nothing is left out unseen;
- the comments before a table's rows: `row_labels`. Where other records name a row by its number, the row carries that number; where the number is an
  id (a name of src/<system>/<what>_ids.h), the id;
- the unit of an angle: `unit`;
- the headers that the names used in a file come from: `headers`.

The fields marked `depends` have their rule here: what the number is depends on another field of the record, or on the room the record belongs to."""
import fnmatch
import re
from pathlib import Path

TABLE = 'tools/record_columns.tsv'
# where the names are defined. The generated C includes those it uses; common.h brings in the first seven
BY_COMMON = ('include/game_types.h', 'src/actors/actor_types.h', 'src/battle/battle_types.h', 'src/graphics/graphics_types.h', 'src/world/world_types.h',
             'src/interface/interface_types.h', 'src/system/system_types.h')
ID_HEADERS = ('src/world/map_ids.h', 'src/interface/item_ids.h', 'src/battle/spell_ids.h', 'src/actors/enemy_ids.h')
HEADERS = BY_COMMON + ID_HEADERS + ('src/graphics/camera.h', 'src/battle/spells.h', 'src/audio/sound_ids.h', 'src/cutscenes/scene2d.h')
KINDS = ('amount', 'angle', 'switch', 'sound', 'row', 'name', 'bits', 'depends', 'own', 'state', 'unread')
UNITS = ('radians', 'degrees')
LISTS = {'@maps': 'MAP_', '@items': 'ITEM_', '@spells': 'SPELL_', '@bosses': 'BOSS_'}          # of ID_HEADERS
# the tables whose rows an id counts: the record's name, the id's prefix, the number of the first row (by the pattern's groups)
ID_TABLES = (
    (r'g(?:ItemData|ItemNamePtrs|ItemDescriptionPtrs)', '@items', lambda m: 0),
    (r'gSpell(?:DefGroup|AnimDefGroup|BurstDefGroup|NamePtrs)(\d)', '@spells', lambda m: int(m.group(1)) << 8),
    (r'gMonSet(\d)(?:BaseData|NameTable|AnimTables)', 'MONSTER%s_', lambda m: 0),
    (r'gBoss(?:BaseData|TalkRadii|CameraSetups|Names|SceneNames|SceneTexts)', '@bosses', lambda m: 0),
)


class ColumnError(Exception):
    pass


class Columns(object):
    def __init__(self, base):
        read = lambda rel: (Path(base) / rel).read_text(encoding='utf-8')
        self.value, self.home = {}, {}                   # a name's number; the header that defines it
        for h in HEADERS:
            for name, v in re.findall(r'^[ \t]*#define[ \t]+(\w+)[ \t]+\(?(-?(?:0[xX][0-9A-Fa-f]+|\d+))\)?[ \t]*(?:/[/*].*)?$', read(h), re.M):
                self.value.setdefault(name, int(v, 0))
                self.home.setdefault(name, h)
            for name in re.findall(r'^[ \t]*#define[ \t]+(\w+)\(\w+(?:, *\w+)*\)', read(h), re.M):      # the macros that write a field inside a number
                self.home.setdefault(name, h)
        ids = {n: v for n, v in self.value.items() if self.home[n] in ID_HEADERS}
        self.lists = {k: {v: n for n, v in ids.items() if n.startswith(p)} for k, p in LISTS.items()}
        self.lists['@songs'] = {v: n for n, v in self.value.items() if n.startswith('SONG_')}
        for n, v in ids.items():
            m = re.match(r'MONSTER\d+_', n)
            if m:
                self.lists.setdefault(m.group(0), {})[v] = n
        self.columns, self.row_tables, self.units = {}, set(), {}
        for k, line in enumerate(read(TABLE).split('\n'), 1):
            if not line or line.startswith('#') or line.startswith('type\t'):
                continue
            c = (line.split('\t') + [''] * 5)[:7]
            if c[2] not in KINDS or (c[0], c[1]) in self.columns:
                raise ColumnError('%s:%d: %s.%s is there twice, or "%s" is no kind' % (TABLE, k, c[0], c[1], c[2]))
            self.columns[(c[0], c[1])] = (c[2], c[3].split(), [int(x, 0) for x in c[5].split()])
            self.row_tables.update(c[4].split())
            if c[2] == 'angle':
                u = re.match(r'\w+', c[6])
                if not u or u.group(0) not in UNITS:
                    raise ColumnError('%s:%d: %s.%s: the note of an angle starts with its unit (%s)' % (TABLE, k, c[0], c[1], ' or '.join(UNITS)))
                self.units[(c[0], c[1])] = u.group(0)
        self.used = set()                                # the names used in the file being written

    # -- values -----------------------------------------------------------------------------------------------------------
    def use(self, name):
        if name not in self.home:
            raise ColumnError('%s: no header of tools/splat_ext/columns.py defines it' % name)
        self.used.add(name)
        return name

    def of(self, names, v, what):
        """the name of v in a list of ID_HEADERS (or of the songs)"""
        t = self.lists[names].get(v) if names in self.lists else None
        if t is None:
            raise ColumnError('%s: no name for %d in %s' % (what, v, names))
        return self.use(t)

    def text(self, typ, field, v, sib, where, k=None, area=None):
        """the text of the value v of typ.field (its element k, of an array), or None: write the number. `sib` gives another field's value, `where` names the
        record for a message, `area` gives the area of the rooms that use the record"""
        if (typ, field) not in self.columns:
            raise ColumnError('%s: %s.%s has no row in %s: say there what the number is' % (where, typ, field, TABLE))
        kind, names, left = self.columns[(typ, field)]
        if kind == 'name':
            for n in names:
                t = self.lists[n].get(v) if n.startswith('@') else (n if self.number(n) == v else None)
                if t:
                    return self.use(t)
            if v in left:
                return None
            raise ColumnError('%s: %s.%s is %d, which %s neither names nor leaves' % (where, typ, field, v, TABLE))
        if kind == 'bits':
            return self.bits(names, left, v, '%s: %s.%s' % (where, typ, field))
        if kind == 'switch' and v not in (0, 1):
            raise ColumnError('%s: %s.%s is %d, not 1 or 0' % (where, typ, field, v))
        if kind == 'depends':
            rule = getattr(self, 'r_%s_%s' % (typ, field), None)
            if rule is None:
                raise ColumnError('%s.%s is marked `depends` in %s, but tools/splat_ext/columns.py has no rule for it' % (typ, field, TABLE))
            return rule(v, sib, '%s: %s.%s' % (where, typ, field), k, area)
        return None

    def unit(self, typ, field):
        """the unit of typ.field, if it is an angle"""
        return self.units.get((typ, field))

    def number(self, name):
        if name not in self.value:
            raise ColumnError('%s names %s, which no header of tools/splat_ext/columns.py defines' % (TABLE, name))
        return self.value[name]

    def bits(self, names, left, v, what):
        out, rest = [], v
        for n in names:
            m, one = re.match(r'(\w+):(\d+):(\d+)$', n), re.match(r'([\w,]+)@(0x[0-9A-Fa-f]+)$', n)
            if m:                                        # a field inside the number, written by its macro
                name, shift, width = m.group(1), int(m.group(2)), int(m.group(3))
                part = v >> shift & (1 << width) - 1
                rest &= ~(((1 << width) - 1) << shift)
                if part:
                    out.append('%s(%d)' % (self.use(name), part))
            elif one:                                    # a field inside it that holds one of several names, or nothing
                part = v & int(one.group(2), 16)
                if part:
                    out += [self.use(x) for x in one.group(1).split(',') if self.number(x) == part] or [None]
                    if out[-1] is None:
                        raise ColumnError('%s: 0x%X is none of %s' % (what, part, one.group(1)))
                rest &= ~int(one.group(2), 16)
            elif v & self.number(n):
                out.append(self.use(n))
                rest &= ~self.number(n)
        for b in left:
            if rest & b:
                out.append('0x%X' % b)
                rest &= ~b
        if rest:
            raise ColumnError('%s: bits 0x%X of 0x%X are neither named nor left in %s' % (what, rest, v, TABLE))
        return ' | '.join(out) or '0'

    # -- the fields that depend on another ------------------------------------------------------------------------------
    def r_EnemyAIOption_action_tag(self, v, sib, what, k, area):
        spell = self.number('AI_ACTION_SPELL')
        if v & spell:
            return '%s | %s' % (self.use('AI_ACTION_SPELL'), self.of('@spells', v & ~spell, what))
        if v != self.number('AI_ACTION_MELEE'):
            raise ColumnError('%s: 0x%X is no spell and not AI_ACTION_MELEE' % (what, v))
        return self.use('AI_ACTION_MELEE')

    def r_EnemySpawnData_enemy_type(self, v, sib, what, k, area):
        return self.of('MONSTER%d_' % area(), v, what)

    def r_MonsterBaseData_monsterID(self, v, sib, what, k, area):
        m = re.match(r'gMonSet(\d)BaseData\b', what)
        return self.of('MONSTER%s_' % m.group(1) if m else '@bosses', v, what)

    def r_ItemData_itemArg1(self, v, sib, what, k, area):
        return self.of('@spells', v, what) if sib('type') == self.number('ITEM_TYPE_SPELL') else None

    def r_MapDoor_keyItem(self, v, sib, what, k, area):
        if sib('flags') & (self.number('DOOR_NEEDS_ITEM') | self.number('DOOR_REFUSES_ITEM')):
            return self.of('@items', v, what)
        if v:
            raise ColumnError('%s: %d, but the door asks for no item' % (what, v))
        return None

    def r_MapDoor_dest(self, v, sib, what, k, area):
        return self.of('@maps', v, what) if k == 0 else None

    def r_NpcRecord_talkParam(self, v, sib, what, k, area):
        t = sib('talkType')
        if t == self.number('NPC_TALK_ITEM'):
            return self.of('@items', v, what)            # StartNPCTalk takes the low byte; no record has more
        return self.of('@bosses', v, what) if t == self.number('NPC_TALK_BOSS_FLAG') else None

    def r_NpcRecord_message(self, v, sib, what, k, area):
        return None                                      # the writer names the string (anim.py, DIALOGUE)
    r_NpcRecord_altMessage = r_NpcRecord_message

    def r_ModelTransform_index(self, v, sib, what, k, area):
        return None

    def r_ModelTransform_flags(self, v, sib, what, k, area):
        n = self.number
        path, sound, door, late, floor = (n(x) for x in ('MODEL_PATH', 'MODEL_SOUND', 'MODEL_DOOR', 'MODEL_LATE', 'MODEL_ON_FLOOR'))
        kind, arg, out = v & n('MODEL_KIND'), (v & n('MODEL_ARG')) >> n('MODEL_ARG_SHIFT'), []
        rest = v & ~(n('MODEL_KIND') | late | floor)
        if v & path or v & sound:                        # bits 8 to 11 are then the path's or the sound's number
            if v & path and (v & sound or kind):
                raise ColumnError('%s: 0x%X: a model on a path with a sound or a frame of its own' % (what, v))
            out.append('%s(%d)' % (self.use('MODEL_ON_PATH' if v & path else 'MODEL_SOUND_SOURCE'), arg))
            rest &= ~(path | sound | n('MODEL_ARG'))
        elif v & door:
            out.append(self.use('MODEL_DOOR'))
            rest &= ~door
        if kind or not (out or v & (late | floor)):      # the plain kind is written where nothing else says what the model is
            names = [x for x in self.columns[('ModelTransform', 'flags')][1] if x.startswith('MODEL_KIND_') and n(x) == kind]
            if len(names) != 1:
                raise ColumnError('%s: kind 0x%02X has %d names' % (what, kind, len(names)))
            out.insert(0, self.use(names[0]))
        out += [self.use(x) for x, bit in (('MODEL_LATE', late), ('MODEL_ON_FLOOR', floor)) if v & bit]
        for b in self.columns[('ModelTransform', 'flags')][2]:
            if rest & b:
                out.append('0x%X' % b)
                rest &= ~b
        if rest:
            raise ColumnError('%s: bits 0x%X of 0x%X have no name' % (what, rest, v))
        return ' | '.join(out)

    def r_Submap_area(self, v, sib, what, k, area):
        return None

    def r_SpellDef_effects(self, v, sib, what, k, area):
        if v == 0:
            return None
        for slot, prefix in ((2, 'ATTACK_UP_'), (3, 'IMMOBILE_'), (4, 'MOVE_SCALE_'), (5, 'AGILITY_SCALE_'), (10, 'DEFENCE_SCALE_')):
            if k == slot:
                for n in self.columns[('SpellDef', 'effects')][1]:
                    if n.startswith(prefix) and self.number(n) == v:
                        return self.use(n)
                raise ColumnError('%s[%d]: no level %d' % (what, k, v))
        if v != self.number('STATUS_ON'):
            raise ColumnError('%s[%d]: %d, in a slot whose handler tells no levels apart' % (what, k, v))
        return self.use('STATUS_ON')

    def r_SpellDef_path(self, v, sib, what, k, area):
        if re.match(r'gSpellDefGroup4\b', what):         # the bosses': no buttons cast them
            if v:
                raise ColumnError('%s[%d]: %d, in a spell that no buttons cast' % (what, k, v))
            return None
        if k >= sib('presses'):
            if v:
                raise ColumnError('%s[%d]: %d after the last press' % (what, k, v))
            return None
        return self.use(('SPELL_DIR_UP', 'SPELL_DIR_LEFT', 'SPELL_DIR_DOWN', 'SPELL_DIR_RIGHT')[v])

    def r_SpellAnimDef_trail_rate(self, v, sib, what, k, area):
        if sib('trail_model') < 0:
            if v:
                raise ColumnError('%s: %d, but the spell has no trail' % (what, v))
            return None
        return '%s(%d, %d)' % (self.use('SPELL_TRAIL'), v >> 8, v & 0xFF)

    # -- rows ---------------------------------------------------------------------------------------------------------------
    def counted(self, name, cdecl):
        """do other records name this table's rows by their number?"""
        return any(p == cdecl or fnmatch.fnmatchcase(name, p) for p in self.row_tables)

    def row_labels(self, name, cdecl, n):
        """the comment before each of a table's n rows, or None: an id where the row's number is one, else the number where other records hold it"""
        for pattern, names, first in ID_TABLES:
            m = re.match(pattern + '$', name)
            if m:
                names = names % m.group(1) if '%s' in names else names
                ids = self.lists.get(names, {})
                out = [ids.get(first(m) + k) for k in range(n)]
                return [x or str(k) for k, x in enumerate(out)]
        if n > 1 and self.counted(name, cdecl):
            return [str(k) for k in range(n)]
        return None

    def headers(self, have):
        """the #include lines for the names used since the last call, but for the headers that the text `have` includes already"""
        out = [h.split('/', 1)[1] for h in HEADERS if h not in BY_COMMON and any(self.home[n] == h for n in self.used)]
        self.used = set()
        return ['#include "%s"' % h for h in out if '"%s"' % h not in have]
