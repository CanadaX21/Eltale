"""carried_input: spell input opened in the field, still open when a battle starts, lets Brian cast in the enemy's turn,
and once more than the turns allow; pressed as a killing blow lands, the cast also keeps him from being defeated. Class:
forced (the way to the field; Brian's agility, so that an enemy has the first turn; his HP in the second run). The
controller alone does the rest.

**The question** (docs/BATTLE.md, "Spell input carried into a battle"): can Brian act when it is not his turn? In a battle
he can open the spell input only in his own turn and with no spell in the air (`CanBrianAct`). But:
- once the input is open (`GAME_STATE_SPELL_INPUT`), `UpdateBrian` takes the casting press without asking whose turn it
  is, or what Brian is doing;
- in the field the input opens whenever he can act, and `RollRandomEncounter` starts a battle unless he is busy, which the
  open input does not make him. He coasts for a few frames after the press, so the roll can come after it.

**What it does.** A new game; the Return spell's transition to a field; round and round a point with the stick, C (fire)
pressed on the last poll from which his coasting still reaches an encounter roll, B when no battle came of it
(`battle.py`, `carry_input`), until a battle starts with the input open. Then it waits for the enemy's turn and presses
A. After that it plays on as usual: on Brian's turn a fire spell. Every cast, spawn, hit and end of a turn is logged in
the order the game runs them (`battle.py`, `log_turns`).

**When the battle is not the one it needs.** A roll can come with no press before it, and the battle then begins with the
input closed. Such a run says nothing about the question. It is set aside and noted in the report, and another starts from
power-on, up to four for each of the three runs below. If none brings the battle it needs, the probe fails and says so.
Each run started over has Brian stand 20 frames longer before he walks: from power-on the same presses can bring the
same random numbers, and so the same battle again.

**What it checks:**
- a battle starts with `GAME_STATE_SPELL_INPUT` set;
- A casts the spell with `BATTLE_ENEMY_TURN` set: `BrianStartCast`, then `SpawnSpell` for Brian;
- he casts again in the same round, by one of two ways, and the report says which. His early cast ends while the turn is
  still the enemy's, so its `EndBattleTurn` gives the turn to him; or the enemy's action breaks that cast, which then
  never ends a turn, and the enemy's own end of the turn gives it to him.

**The second run: A as the battle starts.** The same, with A at once, during the battle's opening camera. That cast is over
before the enemy's turn begins, about 82 frames into the battle. The check: the turn that was due never begins. Brian
casts again, and the first enemy to have a turn is the second in the order (`gTurnOrder`, read at the battle's start); if
there is only one enemy, its turn comes after both casts.

**The third run: a killing blow.** The same way into a battle, with his HP at 1. This time it waits, the input still open,
until a hit has brought him to 0 HP, and presses A in the next frame. A hit puts him in `BRIAN_STATE_HIT` for 15 frames,
and the end of that state is where the game looks for 0 HP and starts the defeat. The cast replaces the state. The check:
he casts, then stands, at 0 HP, and no defeat starts (`BRIAN_STATE_DEFEATED`). Then he passes his turns until he is hit
again with no press, and that hit does start the defeat: the control that the probe would have seen one. (An attack
can miss, or its spell fall short; the turn then comes to him with no blow, and the probe starts over, up to twelve
times, each a little later.)

**What is forced:** the warp's writes, Brian's agility 1 (a new game's is 5), and in the third run his HP.
`RollRandomEncounter` gives the first turn to the fastest enemy when Brian is slower: four of this field's six monsters are
faster than 5 anyway.

**What it does not show:** how often a player meets this. At a full run he coasts about 7 units, of the 50 between two
rolls, so about one C press in seven made while running leaves the input open at a roll; a roll then has to start a
battle, and an enemy has to have its first turn."""
import itertools
import os
import struct

import battle
import scenario
from session import Session

NAME = 'carried_input'
CLASS = 'forced'
CLAIMS = ['docs/BATTLE.md, "Spell input carried into a battle": the input opened in the field stays open when a battle '
          'starts, and A then casts in the enemy\'s turn',
          'docs/BATTLE.md, "Spell input carried into a battle": Brian casts once more than the turns allow',
          'docs/BATTLE.md, "Spell input carried into a battle": A as the battle starts, and the first enemy\'s turn never comes',
          'docs/BATTLE.md, "A cast pressed during a hit": A pressed as a killing blow lands casts the spell, and he stands at '
          '0 HP until he is hit again (forced: his HP)',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the run']

FIELD = (2, 0)          # as battle_spells: a field with random encounters
CASTS = 4               # in all: the early one, the one it buys, and two more, to see the turns that follow
LIMIT = 900             # seconds of emulated time
ATTEMPTS = 12           # runs at most for the killing blow: an attack can miss, or its spell not reach
STARTS = 4              # runs at most for a battle that begins with the input open
LATER = 20              # frames more that each run started over has Brian stand before he walks
IDLE = 60               # frames of his own turn with no blow after which the attack is taken to have missed
AGAIN = 120             # seconds for the next hit after it


def stats(bt, values, why):
    """A step: Brian's stats written in the field, before any battle: {member of BrianData1: value}."""
    L, st = bt.sc.b.layout('BrianData1'), {}

    def step(sc, t):
        if sc.settled() and sc.pending is None and not st:
            st['done'] = True

            def go():
                for name, v in values.items():
                    sc.forced.write('gBrianStats.%s = %d' % (name, v), bt.stats + L.member(name).offset, struct.pack('>H', v))
            sc.at_poll(go, why)
            return False
        return bool(st) and sc.pending is None
    step.why = why
    return step


def at_once(s, b, rep, late):
    """The second run: A during the battle's opening camera."""
    sc = scenario.Scenario(s, b, rep, audio=False)
    bt = battle.Battle(sc)
    bt.log_turns()

    def early(sc, t):
        if not bt.casts and sc.pending is None:
            sc.press(sc.A, 'A, as the battle starts (gBattleState 0x%04X)' % bt.u16(bt.state))
        return bool(bt.casts)
    early.why = 'A pressed as the battle starts'

    sc.run([scenario.new_game, bt.field(FIELD), stats(bt, {'agi': 1}, 'Brian slower than any enemy'), bt.carry_input(late), early,
            bt.cast(3), sc.wait(6, 'after the last cast')], LIMIT)
    order = bt.start['order'] if bt.start else []
    rep.record('the turns, in the order the game ran them', '; '.join(
        'retrace %d %s [gBattleState 0x%04X, Brian %s]' % (e['t'], e['what'], e['battle'], e['brian']) for e in bt.log) or
        'none')
    begun = [(i, int(e['what'].split()[1].split('\'')[0])) for i, e in enumerate(bt.log) if 'turn begins' in e['what']]
    ends = [i for i, e in enumerate(bt.log) if e['what'].startswith('Brian\'s turn ends')]
    ok = bool(bt.start and bt.start['input'] and order and begun and len(ends) > 1) and ends[1] < begun[0][0] and (
        begun[0][1] == order[1 % len(order)]) and bool(bt.log[ends[0]]['battle'] & bt.ENEMY)
    rep.check('A as the battle starts: the enemy\'s turn that was due never begins, and Brian casts twice before any enemy\'s '
              'does (BATTLE.md)', ok, 'the enemies in turn order: %s; his casts at retraces %s; the first turn to begin after the '
              'battle\'s start at %s: %s' % (order, ', '.join(str(c['t']) for c in bt.casts[:2]), bt.start['t'] if bt.start else
                                             None, 'enemy %d\'s, at %d' % (begun[0][1], bt.log[begun[0][0]]['t']) if begun else
                                             'none'))


def killing_blow(s, b, rep, late):
    """The third run: HP 1, the input carried in, A in the frame after the hit that brings him to 0. False if the enemy's
    attack missed him, so that the turn came to him with no blow: nothing was tried."""
    sc = scenario.Scenario(s, b, rep, audio=False)
    bt = battle.Battle(sc)
    bt.log_turns()
    D = b.define
    stand, hit, dead = D('BRIAN_STATE_STAND'), D('BRIAN_STATE_HIT'), D('BRIAN_STATE_DEFEATED')
    st = dict(seen=[], pressed=None, missed=False, down=False, idle=0)

    def watch():
        """At every read of the controller in the battle: HP and Brian's state; A once, right after the blow."""
        g = bt.glance()
        if not st['seen'] or st['seen'][-1][1:] != (g['hp'], g['state']):
            st['seen'].append((g['t'], g['hp'], g['state']))
        if st['pressed'] is None:
            if g['hp'] == 0 and g['state'] == hit:
                st['pressed'] = (g['t'], g['input'])
                return 0, 0, sc.A
            st['idle'] = st['idle'] + 1 if g['mine'] else 0      # his turn begins as an enemy's spell starts, still in flight
            st['missed'] = st['missed'] or st['idle'] >= IDLE
            return 0, 0
        st['down'] = g['mine'] and not st['down']               # from here on he passes his turns
        return 0, 0, sc.A if st['down'] else 0

    def blow(sc, t):
        if sc.hold is None:
            sc.hold_stick(watch, 'his HP and state, frame by frame')
        return st['missed'] or any(x[2] == dead for x in st['seen']) or not bt.u16(bt.state) & bt.ACTIVE or (
            st['pressed'] is not None and t > st['pressed'][0] + AGAIN * 60)
    blow.why = 'hit at 1 HP, A, and the battle after it'

    sc.run([scenario.new_game, bt.field(FIELD), stats(bt, {'agi': 1, 'currHP': 1}, 'agility 1 and HP 1'), bt.carry_input(late),
            blow], LIMIT)
    if st['missed']:
        rep.record('an attempt', 'the enemy\'s attack missed him: no blow, nothing tried')
        return False
    name = lambda x: bt.state_names.get(x, 'state %d' % x)
    sc.forced.report(rep)
    rep.record('the turns, in the order the game ran them', '; '.join(
        'retrace %d %s [gBattleState 0x%04X, Brian %s]' % (e['t'], e['what'], e['battle'], e['brian']) for e in bt.log) or
        'none')
    rep.record('his HP and state, as they changed', '; '.join('retrace %d HP %d %s' % (t, hp, name(x))
                                                             for t, hp, x in st['seen'][:60]))
    at = st['pressed'] or (None, False)
    after = [x for x in st['seen'] if at[0] and x[0] > at[0]]
    cast = next((c['t'] for c in bt.casts if at[0] and c['t'] >= at[0]), None)
    stood = next((x[0] for x in after if cast and x[0] > cast and x[1:] == (0, stand)), None)
    died = next((x[0] for x in after if x[2] == dead), None)
    rep.check('a cast pressed as the killing blow lands keeps him from being defeated: he stands at 0 HP (BATTLE.md)', bool(
        at[1] and cast and stood and (died is None or died > stood)), 'the blow seen at retrace %s, the input %s; he casts at '
              '%s and stands at 0 HP from %s' % (at[0], 'open' if at[1] else 'shut', cast, stood))
    again = [x for x in after if x[2] == hit and stood and x[0] > stood]
    rep.check('the next hit, with no press, starts the defeat: the control (BrianState_KnockedDown)', bool(
        again and died and died > again[-1][0]), 'hit again at retrace %s, defeated from %s' % (
            again[-1][0] if again else None, died))
    return True


def in_the_enemys_turn(s, b, rep, late):
    """The first run: A in the enemy's turn."""
    sc = scenario.Scenario(s, b, rep)
    bt = battle.Battle(sc)
    bt.log_turns()
    sc.write_canaries()

    def cast_early(sc, t):
        """A as soon as the enemy's turn has begun."""
        battle_state = bt.u16(bt.state)
        if bt.casts or not battle_state & bt.ACTIVE:
            return True
        if sc.pending is None and battle_state & bt.ENEMY and not battle_state & bt.INTRO:
            sc.press(sc.A, 'A, in the enemy\'s turn (gBattleState 0x%04X)' % battle_state)
        return False
    cast_early.why = 'A pressed in the enemy\'s turn'

    sc.run([scenario.new_game, bt.field(FIELD), stats(bt, {'agi': 1}, 'Brian slower than any enemy'), bt.carry_input(late),
            cast_early, bt.cast(CASTS), sc.wait(8, 'after the last cast')], LIMIT)
    out = bt.outcome()
    sc.finish()
    sc.details()

    rep.record('the C presses before a roll', '%d until a battle started' % getattr(bt, 'tries', 0))
    rep.record('the turns, in the order the game ran them', '; '.join(
        'retrace %d %s [gBattleState 0x%04X, Brian %s]' % (e['t'], e['what'], e['battle'], e['brian']) for e in bt.log) or
        'none')
    start = bt.start
    rep.check('a battle started with the spell input open (GAME_STATE_SPELL_INPUT)', bool(start and start['input']),
              'at retrace %d, gBattleState 0x%04X' % (start['t'], start['state']) if start else 'no battle')
    if not start:
        return
    kinds = [(i, e) for i, e in enumerate(bt.log)]
    casts = [(i, e) for i, e in kinds if 'BrianStartCast' in e['what']]
    first = casts[0] if casts else None
    in_enemy_turn = bool(first and first[1]['battle'] & bt.ENEMY)
    spawned = first and any('Brian\'s spell' in e['what'] for i, e in kinds[first[0]:])
    rep.check('A cast the spell in the enemy\'s turn, and it spawned (BATTLE_ENEMY_TURN at BrianStartCast; SpawnSpell)',
              bool(in_enemy_turn and spawned), 'at retrace %d, gBattleState 0x%04X' % (
                  first[1]['t'], first[1]['battle']) if first else 'no cast')
    if not first:
        return
    second = casts[1][1] if len(casts) > 1 else None
    between = bt.log[first[0] + 1:casts[1][0] if second else len(bt.log)]
    broken = [e for e in between if ('DamageBrian' in e['what'] or 'StartBrianDodge' in e['what']) and e['brian'] == 'CAST']
    own = [e for e in between if e['what'].startswith('Brian\'s turn ends')]
    stolen = [e for e in own if e['battle'] & bt.ENEMY]
    acted = [e for e in between if e['what'].startswith('enemy') and ('spawns' in e['what'] or 'turn ends' in e['what'])]
    how = ('his first cast\'s own end of the turn, at retrace %d, came with BATTLE_ENEMY_TURN set and gave the turn to him'
           % stolen[0]['t'] if stolen else 'his first cast was broken (%s, retrace %d) and never ended a turn' % (
               broken[0]['what'], broken[0]['t']) if broken and not own else 'neither: %d ends of his turn between' % len(own))
    rep.check('he casts again in the same round: two spells where the turns allow one', bool(
        second and not second['battle'] & bt.ENEMY and (stolen or (broken and not own))), '%s; the second cast at %s; '
              'enemy actions finished between the two: %d' % (how, 'retrace %d' % second['t'] if second else 'no retrace',
                                                              len(acted)))
    rep.record('the battle at the end', 'gBattleState 0x%04X; Brian HP %d of %d, MP %d' % (
        out['state'], out['vitals']['hp'], out['vitals']['max_hp'], out['vitals']['mp']))


def run(s, b, rep):
    def again(name, part, rep, late):
        """A part of the probe in a run of its own, from power-on."""
        s2 = Session(s.build, s.ares, s.rom, os.path.join(s.out, name), s.port, s.interpreter, s.show, s.extra)
        try:
            s2.start()
            return part(s2, b, rep, late)
        finally:
            s2.close()

    def carried(name, part, rep, runs, first=None):
        """`part` in a run whose battle began with the input open: one that began with it closed is set aside, and another starts.
        `runs` counts the part's runs, each a little later than the one before; `first` is the session already under way, for the
        first of them. What `part` returns; None when no run served."""
        for k in range(STARTS):
            late = LATER * next(runs)
            try:
                if first is None or k:
                    return again(name, part, rep, late)
                try:
                    return part(first, b, rep, late)
                finally:
                    first.close()
            except battle.InputClosed as e:
                rep.record('a run set aside, the next from power-on', str(e))
        rep.check('a battle that began with the spell input open', False, 'in none of %d runs' % STARTS)
        return None

    carried('over', in_the_enemys_turn, rep, itertools.count(), first=s)
    carried('at_once', at_once, scenario.Named(rep, 'A at once: '), itertools.count())
    runs = itertools.count()
    for k in range(ATTEMPTS):
        if carried('blow', killing_blow, scenario.Named(rep, 'at 1 HP: '), runs) is not False:
            return
    rep.check('at 1 HP: a blow landed while the input was open', False, 'in none of %d runs' % ATTEMPTS)
