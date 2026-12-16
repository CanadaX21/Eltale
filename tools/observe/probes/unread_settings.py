"""unread_settings: the monsters', moves' and spells' settings that no code seems to read, watched through whole battles: does the game read them?
Class: forced (the fights are arranged: `fight.py`). It runs in ares's interpreter, where the stop for a watched read falls right after the load.

**The question.** Some fields of `MonsterBaseData`, `EnemyAIOption` and `SpellDef` are read by nothing in the source. A search of the source can
miss a read through another type or an address worked out. So this probe asks the running game: with a read watchpoint on each of those fields, does
any instruction load it while the record is in use?

**What it does.** Two random battles in a room of level ground, against a Were Hare (a spell move) and a Mad Doll (a melee move and a spell move),
then the battle with the first boss, Solvaring. The watchpoints are set in the field, before the battle begins: on the enemy's record, on each of
its moves, and on the records of its spells and of three of Brian's. The enemy then takes its turns at the distances of `enemy_reach` or
`boss_reach`, Brian casts Homing Arrow, Magnet Rock and Wind Bomb, and the enemy, its HP written to 1, falls to his staff. They are lifted once the
field is quiet again, so each record is watched from the enemy's appearance to what its defeat brings.

**What it checks:**
- the watch held from end to end: `maxHP` is seen read as the enemy appears (`SpawnEnemy`, `SpawnBoss`), and `expValue` as it falls
  (`EnemyKnockback`);
- `aiFlags`, `move_flags` and `on_hit`, whose bits the source does test, are seen read, and only by the functions the source names;
- no load touches `MonsterBaseData.unk2E`, `unk35` or `unk36`, `EnemyAIOption.unkE`, or `SpellDef.unk9`, `unk1A` or `unk3E`.

**What it shows of single bits:** nothing. A load brings the whole halfword, and which of its bits matter is in the code that tests it: the report
names each loading function, and docs/MONSTERS.md and docs/SPELLS.md say which bits each of those tests.

**What it does not show:** a read in some other part of the game than these battles. The source's own census covers the rest (the same pages)."""
import collections
import os
import struct
import sys

import battle
import fight
import reach
import scenario
from fight import powered

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boss_reach                               # noqa: E402 (where Solvaring and Brian are set)

NAME = 'unread_settings'
CLASS = 'forced'
INTERPRETER = True          # (observe.py)
CLAIMS = ['docs/MONSTERS.md, "Settings with no known use": the fields no load touches in a battle',
          'docs/SPELLS.md, "Settings with no known use": the same for the spells\' records']

ROOM = (34, 2)
RANDOM = ['0.0', '1.3']     # Were Hare, Mad Doll: the first is also the kind the arranged battle starts with, so its appearance is watched too
BOSS = 'boss.0'             # Solvaring
CASTS = [(0, 3), (1, 6), (3, 8)]
WATCHED = {'MonsterBaseData': ('maxHP', 'expValue', 'aiFlags', 'unk2E', 'unk35', 'unk36'), 'EnemyAIOption': ('move_flags', 'unkE'),
           'SpellDef': ('on_hit', 'unk9', 'unk1A', 'unk3E')}
KNOWN = {('MonsterBaseData', 'aiFlags'): {'PickEnemyAIOption'}, ('EnemyAIOption', 'move_flags'): {'EnemyCastAttack', 'EnemyMeleeAttack'},
         ('SpellDef', 'on_hit'): {'GetSpellAvailability', 'UpdateSpells', 'SpellEffect_Damage', 'SpellTarget_Facing'}}
ENDS = [('maxHP', 'SpawnEnemy'), ('maxHP', 'SpawnBoss'), ('expValue', 'EnemyKnockback')]
MIDDLE = (-120.0, 195.0)    # the fight spot farthest from the room's walls
LOADS = {0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x31, 0x35, 0x37}        # the opcodes of lb to lwr, lwc1, ldc1 and ld
LIMIT = 3600                # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r = battle.Battle(sc), s.r
    f, C, done = fight.Fight(sc, bt), reach.tool(b), []
    L = {t: b.layout(t) for t in WATCHED}
    seen, points, where, strange = collections.defaultdict(collections.Counter), {}, [], []

    def watch(typ, at, what):
        for name in WATCHED[typ]:
            m = L[typ].member(name)
            for o in range(0, m.type.size, 2):
                a, n = at + m.offset + o, min(m.type.size - o, 2)
                if a not in points:
                    if r.point(3, a, n) != 'OK':
                        raise RuntimeError('no read watchpoint at 0x%08X' % a)
                    points[a] = (typ, name, what, n)

    def loader(pc):
        """The function whose load the stop follows: the instruction before it, or, where that is no load, the one in a delay slot that ran just
        before. At a function's first instruction the slot was the call's, so the load was the caller's (the return address is in it); anywhere
        else it was a branch's, inside the same function."""
        if r.u32(pc - 4) >> 26 in LOADS:
            return b.label(pc - 4)
        here = b.label(pc)
        return here if '+' in here else b.label(r.regs()['ra'])

    def on_read(stop):
        hit = next((v for a, v in points.items() if a <= stop.addr < a + v[3]), None)
        at = loader(stop.pc)
        if hit:
            seen[hit[:2]][at.split('+')[0]] += 1
            where.append((hit, at))
        else:
            strange.append('0x%08X at %s' % (stop.addr, at))

    def arm(who):
        """the watchpoints, in the field: the record the enemy will have, its moves', and the spells'"""
        def step(sc, t):
            if not sc.settled():
                return False
            kind, i = who.split('.')
            at = b.addr('gBossBaseData') + int(i) * L['MonsterBaseData'].size if kind == 'boss' else f.record(int(i))[0]
            d = b.decode(L['MonsterBaseData'], r.read(at, L['MonsterBaseData'].size))
            watch('MonsterBaseData', at, C.enemy_name(who, False))
            for k in range(d['aiScriptNumber']):
                watch('EnemyAIOption', d['aiOptions'] + k * L['EnemyAIOption'].size, '%s, move %d' % (C.enemy_name(who, False), k))
            for g, n in [m['spell'] for m in C.enemies[who]['moves'] if m['spell']] + CASTS:
                watch('SpellDef', r.u32(bt.defs + 4 * g) + n * L['SpellDef'].size, C.spell_name((g, n), False))
            return True
        step.why = 'the watchpoints set for %s' % who
        return step

    def disarm(sc, t):
        for a, (_, _, _, n) in points.items():
            r.point(3, a, n, on=False)
        points.clear()
        return True
    disarm.why = 'the watchpoints lifted'

    def sturdy(sc, t):
        """so much HP that Brian's casts cannot end the battle"""
        if not f.ready():
            return False
        f.put('currHP', fight.U16, 20000)
        f.rest()
        return True
    sturdy.why = 'the enemy given 20000 HP'

    def through(who, apart, lines=()):
        """a whole battle's steps, from the first of the enemy's turns to its defeat and what follows"""
        e, i = C.enemies[who], None if who == BOSS else int(who.split('.')[1])
        todo = [dict(who=who, i=i, move=k, far=far) for k, m in enumerate(e['moves']) for far in reach.distances(m)]

        def on(sc, t):
            f.lines = lines
            return True
        return [on, fight.enemy_turns(f, todo, done, apart=apart), sturdy, bt.cast_list([(g << 8) | n for g, n in CASTS]),
                f.beat(e['contact'] + 4.0, quiet=10), disarm]

    sc.on_read = on_read
    plan = [scenario.new_game]
    for who in RANDOM:
        plan += [powered(f, bt, ROOM, int(who.split('.')[0]), 49, 99), arm(who), f.start(MIDDLE)] + through(who, 70.0)
    plan += [arm(BOSS), f.before_boss(C.enemies[BOSS]['boss_id'])] + through(BOSS, *boss_reach.LINES[C.enemies[BOSS]['boss_id']])
    sc.run(plan, LIMIT)
    rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
    rep.record('the run', 'ended at retrace %d; %d enemies\' turns, %d casts by Brian; %d loads of the fields watched' % (
        sc.t_end, len(done), len(bt.casts), len(where)))
    for (typ, m), v in sorted(seen.items()):
        rep.record('%s.%s read by' % (typ, m), ', '.join('%s (%d)' % x for x in v.most_common()))
    unseen = ['%s by %s' % x for x in ENDS if x[1] not in seen.get(('MonsterBaseData', x[0]), ())]
    rep.check('the watch held from the enemy\'s appearance to its defeat', not unseen, 'not seen: ' + ', '.join(unseen) if unseen else
              ', '.join('%s read by %s' % x for x in ENDS))
    for k, want in KNOWN.items():
        got = set(seen.get(k, ()))
        rep.check('%s.%s is read, and only by the functions the source names' % k, bool(got) and got <= want, ', '.join(sorted(got)) or 'never')
    unused = [(t, m) for t, v in WATCHED.items() for m in v if (t, m) not in KNOWN and m not in ('maxHP', 'expValue')]
    bad = ['%s.%s by %s' % (*k, ', '.join(seen[k])) for k in unused if k in seen]
    rep.check('no load touches a setting with no known use', bool(seen) and not bad, '; '.join(bad) or ', '.join('%s.%s' % k for k in unused))
    rep.check('every read stop was one of the fields\'', not strange, '; '.join(strange[:6]) or '%d stops' % len(where))
    for hit, at in where[:300]:
        rep.detail('%s.%s of %s read at %s' % (hit[0], hit[1], hit[2], at))
