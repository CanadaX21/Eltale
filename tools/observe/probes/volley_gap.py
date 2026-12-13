"""volley_gap: the one frame between two shots of Nepty's spell in which no shot is in the air: Brian can start a cast in
it, and the next shot can cut that cast off. Class: forced (the way to Nepty; Brian's HP and MP).

**The question** (docs/BATTLE.md, "What can cut off a cast in his own turn?"). In his turn Brian can open the spell
input only while no spell is in the air (`CanBrianAct`, which looks at the live slots, `gSpellSlots`, and not at the
shots still queued, `gSpellQueues`). An enemy's turn ends as its spell starts, so a spell of several shots is still under
way in Brian's turn. Of the 13 such spells that enemies and bosses cast, 12 always have a shot in the air until the last
one is gone, or keep him busy with a hit or a dodge. Nepty's (element 4, index 4) does not:
- its three shots start in frames 0, 14 and 29 of the cast, and `UpdateSpells` ends each one 15 frames after it starts,
  its first frame counted;
- so in frame 29 the second is gone, and the third starts only in that frame's `UpdateSpells`, after `UpdateBrian`.

**What it does.** A new game; the Wings' transition to Nepty's lair (map 35), 62 units in front of her, where her scene
starts by itself; the scene read with A, and the battle. Brian passes his first turn with A. In each volley after that he
runs sideways from the first frame, as a player does to get out of the way, and a C button is pressed in every frame,
two of them in turn so that each frame has a new press. When the game has taken one, A follows in the next frame.
A cast that ends by itself ends his turn, and the next volley comes, up to eight of them. When a cast is cut off, he casts
once more, and that ends the run.

**What it reads.** At every read of the controller during a volley, before that frame's logic: the live slots, the shots
left in the queue, Brian's state and whether the input is open. Every spawn, hit, cast and end of a turn is logged
(`battle.py`, `log_turns`).

**What it checks:**
- the three shots start in frames 0, 14 and 29: the positive control of the count of frames;
- while a shot is still queued, the only frame with none in the air and Brian free is the 29th;
- of the C presses in every frame, the game takes the one in that frame and none before it;
- the third shot cuts a cast begun there: the MP is spent, no spell leaves, no turn ends, and he casts again in the same
  turn.

**What is forced:** the Wings' writes; Brian's HP (500) and MP (99), so that he lasts. The boss picks her own attacks.

**What it does not show:** how often a player meets it. The press has to fall in that one frame, a thirtieth of a
second, and Brian has to be moving: standing still, the second and third shots both go wide."""
import math
import struct

import battle
import scenario

NAME = 'volley_gap'
CLASS = 'forced'
CLAIMS = ['docs/BATTLE.md, "What can cut off a cast in his own turn?": Nepty\'s spell leaves one frame, the 29th of the '
          'cast, with no shot in the air and one queued, in which Brian can open the spell input',
          'docs/BATTLE.md, the same: the third shot can then cut the cast off; its MP is spent and his turn stays open',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the battle']

BOSS = 2                # gBossPlacements' row: Nepty
SPELL = 0x404           # element 4, index 4
APART = 62.0            # how far in front of her he is set down (gBossTalkRadii: her scene starts within 65)
HP, MP = 500, 99
VOLLEYS = 8             # at most
RUN = 80                # the stick's push
LAST = 46               # frames of a volley followed: the third shot is gone after the 43rd
STUCK = 400             # frames after which a cast that neither ended nor was cut off is given up
LIMIT = 900             # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    bt = battle.Battle(sc)
    bt.log_turns()
    sc.write_canaries()
    r, D = s.r, b.define
    SL, QU, BP = b.layout('SpellSlot'), b.layout('SpellQueue'), b.layout('BossPlacement')
    slots, queues = b.addr('gSpellSlots'), b.addr('gSpellQueues')
    nslots, nqueues = b.elf.sym('gSpellSlots')['size'] // SL.size, b.elf.sym('gSpellQueues')['size'] // QU.size
    life, left = SL.member('lifetime').offset, QU.member('shots_left').offset
    tr = b.layout('ActorTransform').member('pos').offset
    boss = bt.enemies + bt.enemy_l.member('battleData').offset + b.layout('MonsterBattleData').member('transform').offset + tr
    C = [x for x, _ in bt.buttons[:2]]
    st = dict(phase='turn', volleys=[], asked=None, side=1, again=None)

    def to_nepty(sc, t):
        if st['asked'] is None:
            if sc.pending is None and sc.settled() and sc.forced.can_warp():
                st['asked'] = t
                p = b.decode(BP, r.read(b.addr('gBossPlacements') + BOSS * BP.size, BP.size))
                st['room'] = (p['bossMap'], p['bossSubmap'])
                x, z = p['x'] + APART * math.sin(p['yrot']), p['z'] + APART * math.cos(p['yrot'])

                def go():
                    for what, o, v in (('currHP', bt.hp, HP), ('maxHP', bt.max_hp, HP), ('currMP', bt.mp, MP),
                                       ('maxMP', bt.max_mp, MP)):
                        sc.forced.write('gBrianStats.%s = %d' % (what, v), bt.stats + o, struct.pack('>H', v))
                    sc.forced.wings(p['bossMap'], p['bossSubmap'], x, z, p['yrot'] + math.pi if p['yrot'] < 0 else
                                    p['yrot'] - math.pi)
                sc.at_poll(go, 'set down %.0f units in front of Nepty' % APART)
            else:
                sc.read_windows(t)
            return False
        if t > st['asked'] + 60 * 60:
            raise RuntimeError('no battle with Nepty after a minute')
        state = bt.u16(bt.state)
        if state & bt.ACTIVE and not state & bt.INTRO:
            sc.hold_stick(play, 'in his turns: sideways during a volley, C in every frame')
            return True
        sc.read_windows(t)
        return False
    to_nepty.why = 'the battle with Nepty begun'

    def volley(stop):
        """At SpawnSpell: Nepty's spell, and each of its shots in frames of the cast."""
        g = r.regs()
        if g['a0'] != bt.brian and g['a1'] & 0xFFFF == SPELL:
            if g['a2'] == 0:
                bx, bz = bt.brian_xz()
                nx, _, nz = struct.unpack('>fff', r.read(boss, 12))
                st['volleys'].append(dict(t=sc.now(), k=0, apart=math.hypot(bx - nx, bz - nz), from_=(nx, nz), start=(bx, bz),
                                          side=st['side'], shots=[0], gap=[], alone=[], taken=None, asked=0, hits=[],
                                          cast=None, mp=bt.vitals()['mp'], cut=None, log=len(bt.log)))
                st.update(phase='volley', side=-st['side'])
            elif st['volleys']:
                st['volleys'][-1]['shots'].append(st['volleys'][-1]['k'])
        return first(stop)
    first = sc.breaks[b.addr('SpawnSpell')]
    sc.breaks[b.addr('SpawnSpell')] = volley

    def hit(stop):
        if st['phase'] == 'volley':
            v = st['volleys'][-1]
            v['hits'].append(v['k'])
            if v['cast'] is not None and v['cut'] is None and bt.u16(bt.brian_state) == D('BRIAN_STATE_CAST'):
                v['cut'] = v['k']
        return on_hit(stop)
    on_hit = sc.breaks[b.addr('DamageBrian')]
    sc.breaks[b.addr('DamageBrian')] = hit

    def ended(v):
        """His own turn's end since the volley began."""
        return any(e['what'].startswith('Brian\'s turn ends') for e in bt.log[v['log']:])

    def play():
        """At every read of the controller in the battle: the stick and the buttons of that frame."""
        g = bt.glance()
        if not g['battle'] & bt.ACTIVE:
            return 0, 0
        if st['phase'] == 'turn':                       # no volley under way: pass the turn
            st['down'] = g['mine'] and not st.get('down')
            return 0, 0, sc.A if st['down'] else 0
        if st['phase'] == 'again':                      # his turn still open after a cut cast: once more
            if len(bt.casts) > st['again']:
                return 0, 0
            st['down'] = not st.get('down')
            if g['input']:
                return 0, 0, sc.A if st['down'] else 0
            return 0, 0, C[0] if st['down'] and g['mine'] else 0
        v = st['volleys'][-1]
        v['k'] += 1
        k = v['k']
        raw, q = r.read(slots, nslots * SL.size), r.read(queues, nqueues * QU.size)
        live = sum(1 for i in range(nslots) if struct.unpack_from('>H', raw, i * SL.size + life)[0])
        queued = sum(struct.unpack_from('>H', q, i * QU.size + left)[0] for i in range(nqueues))
        if not live and queued:
            v['gap'].append(k)
            if not g['busy']:
                v['alone'].append(k)
        if v['taken'] is None and g['input']:
            v['taken'] = k - 1                          # the press of the frame before
            v['cast'] = k
            return 0, 0, sc.A
        if v['cast'] is not None:
            return 0, 0
        if k > LAST:
            return 0, 0
        (nx, nz), (bx, bz) = v['from_'], v['start']
        wx, wz = bz - nz, nx - bx                       # square to the line from her to him
        n = v['side'] * 200.0 / max(1.0, math.hypot(wx, wz))
        x, y = bt.stick_toward(bx + wx * n, bz + wz * n, push=RUN)
        v['asked'] += 1
        return x, y, C[k & 1]

    def fight(sc, t):
        state = bt.u16(bt.state)
        if not state & bt.ACTIVE:
            return True
        if st['phase'] == 'again':
            return len(bt.casts) > st['again'] and ended(st['volleys'][-1])
        if st['phase'] == 'volley':
            v = st['volleys'][-1]
            if v['cut'] is not None:
                if v['k'] > STUCK:
                    return True
                if bt.my_turn():
                    v['kept'] = not ended(v) and not state & bt.ENEMY
                    st.update(phase='again', again=len(bt.casts))
            elif ended(v) or v['k'] > (LAST if v['cast'] is None else STUCK):
                if len(st['volleys']) >= VOLLEYS:
                    return True
                st['phase'] = 'turn'
        return False
    fight.why = 'Nepty\'s volleys'

    sc.run([scenario.new_game, to_nepty, fight], LIMIT)
    out = bt.outcome()
    sc.finish()
    sc.details()

    vs = st['volleys']
    for i, v in enumerate(vs):
        rep.record('volley %d' % (i + 1), 'retrace %d, he stands %.1f units from her; the shots start in frames %s; with none '
                   'in the air and one queued: frames %s (he is free in %s); the C press taken: %s of %d; hits in frames %s; '
                   'his cast: %s' % (v['t'], v['apart'], v['shots'], v['gap'] or 'none', v['alone'] or 'none',
                                     'frame %d' % v['taken'] if v['taken'] is not None else 'none', v['asked'], v['hits'] or
                                     'none', 'none' if v['cast'] is None else 'cut off in frame %d' % v['cut'] if v['cut']
                                     is not None else 'begun in frame %d, not cut off' % v['cast']))
    rep.record('the turns, in the order the game ran them', '; '.join(
        'retrace %d %s [gBattleState 0x%04X, Brian %s]' % (e['t'], e['what'], e['battle'], e['brian']) for e in bt.log) or
        'none')
    rep.check('the three shots start in frames 0, 14 and 29 of the cast: the positive control (SpawnSpell)', bool(vs) and all(
        v['shots'] == [0, 14, 29] for v in vs), '; '.join(sorted(set(str(v['shots']) for v in vs))) or 'no volley')
    open_ = [v for v in vs if v['alone']]
    rep.check('while a shot is queued, the only frame with none in the air and Brian free is the 29th (BATTLE.md)',
              bool(open_) and all(v['alone'] == [29] for v in open_), '%d of %d volleys have one: frames %s' % (
                  len(open_), len(vs), sorted(set(f for v in open_ for f in v['alone']))))
    took = [v for v in vs if v['taken'] is not None]
    rep.check('of a C press in every frame the game takes the one in that frame, and none before it (CanBrianAct)',
              bool(took) and all(v['taken'] == 29 and v['asked'] == 29 for v in took) and all(
                  v['taken'] == 29 for v in vs if v['alone']), '; '.join('volley %d: frame %d' % (
                      i + 1, v['taken']) for i, v in enumerate(vs) if v['taken'] is not None) or 'none taken')
    cut = [v for v in vs if v['cut'] is not None]
    if not cut:
        rep.check('the third shot cuts off a cast begun there (BATTLE.md)', False, 'in none of %d volleys' % len(vs))
        return
    v = cut[-1]
    own = [e for e in bt.log[v['log']:] if 'Brian\'s spell' in e['what']]
    casts = [c for c in bt.casts if c['t'] >= v['t']]
    rep.check('the third shot cuts off a cast begun there: no spell of his left, no turn ended, and he casts again in the '
              'same turn (BATTLE.md)', bool(v.get('kept')) and len(casts) == 2 and len(own) == 1, 'hit in frame %d, '
              'the cast begun in frame %d; MP %d, then %d before his second cast; his spells that left: %d of %d casts' % (
                  v['cut'], v['cast'], v['mp'], casts[-1]['mp'] if len(casts) > 1 else -1, len(own), len(casts)))
    rep.record('the battle at the end', 'gBattleState 0x%04X; Brian HP %d of %d, MP %d' % (
        out['state'], out['vitals']['hp'], out['vitals']['max_hp'], out['vitals']['mp']))
