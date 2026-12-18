"""brian_spells: each of Brian's 58 battle spells cast at an enemy at chosen distances: where it touches, when, and what it does.
Class: forced (the fights are arranged: `fight.py`; the spells are cast with the controller).

**What it does.** In a room of level ground Brian walks into a battle against one enemy, a Goblin, the one tools/combat.py measures his spells
against. He has 49 spirits of each element, so that every spell can be cast and none of the rewards for 50 applies. On each of his turns the two
are made whole and set apart by the distance wanted, facing each other, and the spell is cast with its own C buttons and A. The enemy then loses
its turn (`STATUS_IMMOBILE`, set as its turn begins), so that every case starts from the same state. The distances come from the tool's table: four tenths of a
unit from each limit between where a spell touches and where it does not, on both sides of it. A second battle, with 50 spirits of each, casts six spells from where only the
boosted ones reach. Extinction and Escape come last, each in a battle that it ends. After them, five spells are cast at the four enemies that the
tool says each of them cannot touch from any distance, from beside the enemy and from 25 units farther off.

**What it checks,** for every cast:
- it leaves from the distance wanted, but for what the enemy sways as it stands;
- each shot touches the enemy in the frame the tool's model gives, or not at all where it says so. The model is given the enemy's place in every
  frame: the first shot that hits sets it moving (`EnemyKnockback`), and the others meet it where it has got to. Avalanche's rocks are each followed from
  the place the game's rolls gave them;
- the spell leaves with the number pressed, and costs what `gSpellMpCosts` says for its presses (a level of MP that comes during a cast,
  `UpdateBrianGrowth`, raises his MP and his maximum by one each, so a rise of the maximum is reckoned with);
- its power as `DamageEnemy` gets it is what `CalcSpellPower` gives for those spirits (tools/combat.py's own sum);
- what it is said to do happened at least once where it touched: the statuses it gives, with their levels, to the enemy or to Brian
  (the `ApplyStatus_` functions); the HP or MP it gives; the battle it ends;
- a hit carries the Goblin as the root of its hit animation does, in every frame of it (the casts with a single touch).
A status is a roll, so a cast whose status did not take is tried again.

**What it does not show:** several enemies at once (the spells that strike them all are seen to strike one), an enemy that moves, uneven ground, other
enemies' sizes, or Exit and Return, which are cast in the field."""
import collections
import math
import struct

import battle
import fight
import reach
import scenario
from fight import powered

NAME = 'brian_spells'
CLASS = 'forced'
CLAIMS = ['docs/SPELLS.md, "Brian\'s spells": what each does, its cost and its power',
          'docs/SPELLS.md, "How far each reaches": the distances and frames',
          'docs/SPELLS.md, "How a spell travels": the flights, frame for frame']

ROOM, AREA = (34, 2), 1     # level ground; the Goblin is number 0 of set 1
SPIRITS, MP = 49, 99
BOOSTED = [(0, 0), (0, 3), (0, 12), (3, 0), (3, 1), (3, 6)]
LAST = [(0, 13), (2, 8)]    # Extinction, Escape: each ends its battle
CARRIED = [((0, 5), 71.0)]  # Fire Ball Lv3 from where the first shot's hit carries the Goblin out of the way of the others
TRIES = 12
MIDDLE = (-120.0, 195.0)    # the fight spot farthest from the room's walls, 110 units
LIMIT = 5400                # seconds of emulated time
MOST = 180.0                # how far apart the two are set at the most: there is level ground for that


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r, D = battle.Battle(sc), s.r, b.define
    f, C, done = fight.Fight(sc, bt), reach.tool(b), []
    ref, immobile = '%d.%d' % C.reference_kind, D('STATUS_IMMOBILE')
    near = C.actor('brian').r + C.actor(ref).r

    def places(k):
        v = C.spells[k]
        if 'reach' not in v:
            return [60.0]
        parts, at = [], near
        for a, c in v['reach']:
            parts += ([(at, a)] if a - at > 0.2 else []) + [(a, c)]
            at = c
        return reach.beside([(a, min(c, MOST)) for a, c in parts + [(at, MOST)] if a < min(c, MOST)], True)

    def casts(todo, ends=False):
        st = dict(case=None, phase='arrange', t0=0, k=0)

        def arrange(c):
            d = C.spells[c['spell']]['stored']
            f.apart(c['far'])
            f.rest(mp=MP)
            f.quick()
            if d['spell_type'] == 1:
                f.brian('hp', '>H', 100)
            if d['spell_type'] == 2:
                f.brian('mp', '>H', 30)
                f.put('currMP', '>H', 64)
            if d['spell_type'] == 8:
                sc.forced.write('a status for Brian: his attack up', f.stats + f.S.member('statusFlags').offset,
                                struct.pack('>H', D('STATUS_ATTACK_UP')))
            c['before'] = bt.vitals()
            f.watch(case=c)
            f.at_turn = f.lose_turn

        def after(c, log):
            log['after'] = dict(bt.vitals(), enemy=f.get('battleData.statsBuf.statusFlags', '>H') & ~immobile, brian=f.brian_status(),
                                state=bt.u16(bt.state), enemy_mp=f.get('currMP', '>H'))
            done.append(log)
            return took(C, log) or c['tries'] >= TRIES

        def step(sc, t):
            if sc.pending is not None:
                return False
            active = bt.u16(bt.state) & bt.ACTIVE
            c = st['case']
            if not active:
                if not ends:
                    raise RuntimeError('the battle ended with %d casts left' % len(todo))
                if f.log is not None:
                    after(c, f.stop_watching())
                return True
            if st['phase'] == 'arrange':
                if not f.ready():
                    return False
                if c is None:
                    if not todo:
                        return True
                    c = st['case'] = dict(todo.pop(0), tries=0)
                c['tries'] += 1
                f.become(int(c['at'].split('.')[1]), hp=20000)
                st.update(phase='settle', t0=t)
            elif st['phase'] == 'settle':                         # the first step of another monster carries off what is left of the last one's root
                if t - st['t0'] < 12 or not f.ready():
                    return False
                arrange(c)
                st.update(phase='press', k=0, t0=t, path=bt.spell_path((c['spell'][0] << 8) | c['spell'][1]), casts=len(bt.casts))
                sc.press(st['path'][0], 'C 1 for %d.%d at %.1f units' % (*c['spell'], c['far']))
            elif st['phase'] == 'press':
                n = bt.u16(bt.presses)
                if n == st['k'] + 1:
                    st.update(k=n, t0=t)
                    if n < len(st['path']):
                        sc.press(st['path'][n], 'C %d' % (n + 1))
                    else:
                        st['phase'] = 'cast'
                        sc.press(sc.A, 'A: cast')
                elif t - st['t0'] > 30:
                    sc.press(st['path'][st['k']], 'C %d again' % (st['k'] + 1))
                    st['t0'] = t
            elif st['phase'] == 'cast':
                if len(bt.casts) > st['casts']:
                    st['phase'] = 'wait'
                elif t - st['t0'] > 60:
                    raise RuntimeError('%d.%d was not cast' % c['spell'])
            elif st['phase'] == 'wait':
                if not bt.my_turn():
                    st['phase'] = 'back'
            elif f.ready() and not f.at_turn:                     # the enemy's turn has come and gone
                if after(c, f.stop_watching()):
                    st['case'] = None
                st['phase'] = 'arrange'
            return False
        step.why = '%d casts' % len(todo)
        return step

    def between(k):
        """a distance that only the boosted spell covers"""
        v = C.spells[k]
        return (v['reach'][0][1] + min([a for a, _ in v['reach'][1:]] + [v['reach_boosted'][0][1], 170.0])) / 2

    every = [k for k, v in C.spells.items() if k[0] < 4 and v['stored']['flags'] & D('SPELL_IN_BATTLE')]
    first = [dict(spell=k, far=far, at=ref) for k in every if k not in LAST for far in places(k)] + [dict(spell=k, far=far, at=ref) for k, far in CARRIED]
    boosted = [dict(spell=k, at=ref, far=between(k)) for k in BOOSTED]
    plan = [scenario.new_game, powered(f, bt, ROOM, AREA, SPIRITS, MP), f.start(MIDDLE), casts(first)]
    plan += [powered(f, bt, ROOM, AREA, 50, MP), f.start(MIDDLE), casts(boosted)]
    for k in LAST:
        plan += [powered(f, bt, ROOM, AREA, SPIRITS, MP), f.start(MIDDLE), casts([dict(spell=k, far=60.0, at=ref)], ends=True)]
    out = [dict(spell=k, at=w, far=C.actor('brian').r + C.actor(w).r + more)
           for k, v in C.never_touched().items() for w in v for more in (2.0, 25.0)]
    for area in sorted({c['at'].split('.')[0] for c in out}):
        plan += [powered(f, bt, ROOM, int(area), SPIRITS, MP), f.start(MIDDLE), casts([c for c in out if c['at'].split('.')[0] == area])]
    rep.record('the cases', '%d casts of %d spells; %d boosted; %d at enemies that the tool says a spell cannot touch' % (
        len(first) + len(LAST), len(every), len(boosted), len(out)))
    try:
        sc.run(plan, LIMIT)
    finally:                    # a run that breaks off still says what it had seen by then
        rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
        rep.record('the run', 'ended at retrace %d; %d casts followed; %d forced writes' % (
            getattr(sc, 't_end', 0), len(done), len(sc.forced.writes)))
        judge(C, D, done, every, rep)


def recoil(C, who):
    """how far a hit has carried an enemy back in each frame after it, from its hit animation's root: DamageEnemy plays the animation at ten times its
    speed (not a boss's), and its last frame is the standing animation's first, which moves nothing"""
    e = C.enemies[who]
    a, hit, k = e['anims'], e['stored']['hitAnim'], e['stored']['modelScale']
    return [(a.at(0, 0)[2] - a.at(hit, f)[2]) * k for f in range(10, a.length(hit), 10)]


def took(C, log):
    """did the cast do what its record says, as far as one cast can show it?"""
    d, a, c = C.spells[log['case']['spell']]['stored'], log['after'], log['case']
    hit = [v for _, w, v in log['events'] if w == 'enemy hurt']
    want = {(i, v, 'brian' if d['target_type'] == 2 else 'enemy') for i, v in enumerate(d['effects']) if v}
    given = {v for _, w, v in log['events'] if w == 'status'}
    kind = d['spell_type']
    if not log['touches']:
        return True                         # it did not reach: nothing to see
    if kind in (0, 9):
        return bool(hit and hit[0][0]) and want <= given
    if kind == 1:
        return a['hp'] > c['before']['hp']
    if kind == 2:
        return a['mp'] > c['before']['mp'] - 3 and a['enemy_mp'] < 64
    if kind == 3:
        return bool(a['state'] & 0x10)      # BATTLE_ESCAPED
    if kind == 7:
        return any(w == 'the battle won' for _, w, _ in log['events'])      # the one enemy gone
    if kind == 8:
        return a['brian'] == 0
    return want <= given


def judge(C, D, done, every, rep):
    wrong, power, cost, shown, off, level, apart, grown = [], [], [], collections.defaultdict(bool), (0.0, 'any'), 0.0, [], 0
    import combat
    for log in done:
        k, c = log['case']['spell'], log['case']
        d, v = C.spells[k]['stored'], C.spells[k]
        want, got, o, dy, left = reach.flights(C, log, 'brian', c['at'], d)
        off, level = max(off, (o[0], '%s from %.1f, frame %d' % (C.spell_name(k, False), c['far'], o[1]))), max(level, dy)
        if left is not None and abs(left - c['far']) > reach.EDGE + reach.sway(C, c['at']):
            apart.append('%s from %.1f, not %.1f' % (C.spell_name(k, False), left, c['far']))
        if d['target_type'] == 2:
            want = got                      # on himself: no flight to compare
        if want != got:
            wrong.append('%s from %.1f: the model %s, the game %s' % (C.spell_name(k, False), c['far'], want, got))
        shots = [x for x in log['shots'] if x['by'] == 'brian']
        if not shots or shots[0]['spell'] & 0xFFF != (k[0] << 8 | k[1]):
            wrong.append('%s did not leave' % C.spell_name(k, False))
        boosted = bool(shots and shots[0]['flags'] & 0x10)
        n = 50 if boosted else SPIRITS
        plain = combat.power(d['power'], n + (n >> 4) + (n >> 3) + (n >> 3))
        for _, w, h in log['events']:
            if w == 'enemy hurt' and d['spell_type'] in (0, 9) and h[0] not in (plain, plain + ((plain + 1) >> 1)):     # or a critical
                power.append('%s: %d, not %d' % (C.spell_name(k, False), h[0], plain))
        more = log['after']['max_mp'] - c['before']['max_mp'] if log['after'] else 0
        grown += more
        if d['spell_type'] != 2 and log['after'] and c['before']['mp'] + more - log['after']['mp'] != C.costs[d['presses'] - 1]:
            cost.append('%s: %d MP, not %d' % (C.spell_name(k, False), c['before']['mp'] + more - log['after']['mp'], C.costs[d['presses'] - 1]))
        if got and took(C, log):
            shown[k] = True
        rep.detail('%d.%-2d %-18s at %-11s from %5.1f%s%s: touches in frames %s, by the model %s; %s; the path within %.2f; after it: the '
                   'enemy\'s statuses 0x%03X, Brian\'s 0x%03X, HP %d, MP %d' % (
                       *k, C.spell_name(k, False), C.enemy_name(c['at'], False), c['far'],
                       '' if left is None or abs(left - c['far']) < 0.05 else ' (%.1f as it left)' % left, ' (boosted)' if boosted else '', got,
                       want, reach.what_else(log), o[0], log['after']['enemy'], log['after']['brian'],
                       log['after']['hp'], log['after']['mp']))
    rep.check('each cast left from the distance wanted', bool(done) and not apart, reach.some(apart) or '%d casts' % len(done))
    rep.check('each shot touches the enemy in the model\'s frame, or not at all where the model says so', bool(done) and not wrong,
              reach.some(wrong) or '%d casts' % len(done))
    rep.check('each spell\'s power is the tool\'s (CalcSpellPower)', not power, reach.some(power) or 'every damaging touch')
    rep.check('each costs what its presses say (gSpellMpCosts)', not cost, reach.some(cost) or 'every cast')
    back, worst, seen = {}, (0.0, 'none'), 0
    for log in done:
        who, there = log['case']['at'], {g: e for g, e, _ in log['actors']}
        if who != '%d.%d' % C.reference_kind or len(log['touches']) != 1 or not any(w == 'enemy hurt' and v[0] for _, w, v in log['events']):
            continue
        g = log['touches'][0][0]
        b = log['shots'][0]['caster']
        far = lambda f: math.hypot(there[f][0] - b[0], there[f][1] - b[1])
        back = back or dict(enumerate(recoil(C, who), 1))
        if all(g + n in there for n in (0, *back)):
            seen += 1
            worst = max([worst] + [(abs(far(g + n) - far(g) - v), '%s, %d frames after' % (C.spell_name(log['case']['spell'], False), n))
                                   for n, v in back.items()])
    rep.check('a hit carries the Goblin as its hit animation\'s root does (EnemyKnockback)', seen > 0 and worst[0] < 0.1,
              '%d casts with one touch; never more than %.2f units off (%s); back by %.2f at the most, after %d frames, and by %.2f at the end' % (
                  seen, *worst, max(back.values(), default=0), max(back, key=back.get, default=0), list(back.values())[-1] if back else 0))
    missing = [C.spell_name(k, False) for k in every if not shown[k]]
    rep.check('each of the battle spells did what its record says', not missing,
              'not seen: %s' % ', '.join(missing) if missing else '%d spells' % len(every))
    rep.record('levels of MP that came during the casts', str(grown))
    rep.record('the first shots\' paths against the model\'s', 'never more than %.2f units off (%s)' % off)
    rep.record('the ground', 'the two never more than %.2f units apart in height' % level)
