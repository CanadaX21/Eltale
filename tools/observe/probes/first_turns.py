"""first_turns: in ordinary random fights, does each enemy's first turn reach a Brian who stands still where tools/combat.py says?
Class: forced (where in each room he starts, the odds of an encounter and Brian's HP; the fights themselves are the game's).

**The question.** `enemy_reach` sets one enemy at distances chosen by the probe. Here nothing about a fight is chosen: the pack, the kinds, their
places, the order of the turns and the moves are the game's own. docs/MONSTERS.md says, for each monster, from which distances nothing it can
begin will touch a Brian who stays where he is, and that many fights start there.

**What it does.** In each of ten rooms, one at least for each monster set, Brian is set down by the Wings' transition at three points of its fight areas, one after another, on floor that he can
walk to from a door and clear of the walls (`points`). From each he walks in a small circle into a random battle and then stands still: on each of his turns A passes it. Each enemy's
first turn is followed: how far from Brian it starts, the move it begins and from where, its shots and what they touch. When all have had one, the
battle is left by the Escape spell's bit, and he walks into the next.

**What it checks:**
- no enemy that starts its turn where the tool says that it cannot touch him does so (a unit and a half is left at each end of those distances).
  The tables leave out slopes and what stands in an enemy's way, so one that does is excused, and listed, only where the tool itself has that touch, from its own places,
  once it is given the two's heights and what stood about the enemy, and does not have it without them;
- a turn that began where all the enemy can begin is a spell on itself is one from which the tool says that it cannot touch him;
- every move begun is one the rules allow from where it is begun (`Combat.choices`, `Combat.starting_places`);
- each walk ends where the tool has it end for the way the enemy faced as its turn began and for what stood about it in each frame (`Combat.walk`):
  an enemy that walks into another, or into a prop, is stopped by it or goes round (`PushEnemyOut`), and the room's walls hold it (`PushOutOfWalls`);
- as each move begins, the root of the enemy's animation is where the tool says it can be, and in every frame of the move the enemy is where the tool
  has it from there (`Combat.path_in_fight`), past what stood in its way and off the room's walls.
  For both the run gives the tool how the walk or the move began (where the enemy and Brian stood, and which way it faced or where the root was) and
  where the others and the props were in each frame, and not where the enemy itself went. The walls are the build's;
- each blow and each spell that does not ask for the ground (`SPELL_GROUND_NONE`) touches him or not as the tool has it, both from its own places and from
  those the game had, for the heights the two stood at.

**What it records:** how many first turns started where the tool says the enemy can touch him, and what came of those; for each kind of enemy,
its turns; the same comparison for the spells that land or roll; how many moves the tool has to the last bit in every frame; how many walks ended
elsewhere than they would have with nothing in the way; and a walk the tool does not have, if there is one, frame by frame.

**What it does not show:** how likely each distance is when someone plays. Brian walks round one point of each room here, and players also walk
during a turn."""
import collections
import itertools
import json
import math
import struct

import battle
import fight
import reach
import scenario

NAME = 'first_turns'
CLASS = 'forced'
CLAIMS = ['docs/MONSTERS.md, "What an enemy\'s first turn can do": the distances from which a monster\'s turn cannot touch a Brian who stands '
          'still',
          'docs/MONSTERS.md, "How an enemy picks its move": what is begun, and from where, in fights the game sets up itself']

ROOMS = [(2, 0), (5, 0), (7, 0), (31, 0), (32, 0), (27, 0), (28, 0), (29, 0), (33, 0), (34, 2)]
BATTLES = 3
LEAST = 5                   # turns that must have started where the tool says that they cannot touch him, for the check to count
MARGIN = reach.EDGE
LIMIT = 7200                # seconds of emulated time
ACT = 100                   # frames of a move that are followed: its last shot has left by then, or its swing is over
IN_ITS_WAY = 'an enemy', 'a prop', 'a wall'     # what can keep an enemy from where its walk would take it


def points(C, place):
    """where he is set down in a room, BATTLES points: in one of its zones with a fight spot as far off as battle.py wants it (a battle starts when
    both are so), with room to walk round it, and on floor that a door leads to; one near the middle of those there are, then each as far from the
    ones before as can be"""
    import world                        # (the build's reader has put tools/ on the path)
    W, (m, s) = C.W, place
    h, sec, _ = W.R.maps[m]
    walls, sm = W.walls(m, s), W.R.submap(m, s)
    es = C.rec('EncounterSet', h['encounterSets'] + s * C.L['EncounterSet'].size, sec)
    spots = [(c['x'], c['z']) for c in C.recs('EncounterCircle', es['circles'], es['circle_count'], sec)]
    me = C.actor('brian').r
    floor, clear, seen = world.Grid(walls, 2.0, me + 0.1), world.Grid(walls, 2.0, me + battle.ORBIT + 4.0), None
    for e in sorted({d['entrance'] for r in W.rooms.values() for d in r['doors'] if d['opens'] and tuple(d['to']) == place}):
        p = W.R.rec('MapEntrance', sm['entrances'] + e * W.R.L['MapEntrance'].size, sec)
        got = floor.fill(floor.start(p['x'], p['z']))
        seen = got if seen is None or sum(got) > sum(seen) else seen
    good = []
    for z in C.fights[place]['zones']:
        x0, z0, w, d = z['box']
        for px in range(int(x0 + battle.EDGE), int(x0 + w - battle.EDGE) + 1, 8):
            for pz in range(int(z0 + battle.EDGE), int(z0 + d - battle.EDGE) + 1, 8):
                k = [(round((px - g.x0) / g.step), round((pz - g.z0) / g.step)) for g in (floor, clear)]
                if all(0 <= i < g.nx and 0 <= j < g.nz for (i, j), g in zip(k, (floor, clear))) and seen[k[0][1] * floor.nx + k[0][0]] and (
                        not clear.shut[k[1][1] * clear.nx + k[1][0]]) and any(abs(math.hypot(cx - px, cz - pz) - battle.AIM) < 5 for cx, cz in spots):
                    good.append((px, pz))
    if not good:
        raise RuntimeError('no open point with a fight spot near in map %d, submap %d' % place)
    mx, mz = sum(p[0] for p in good) / len(good), sum(p[1] for p in good) / len(good)
    out = [min(good, key=lambda p: math.dist(p, (mx, mz)))]
    while len(out) < BATTLES:
        out.append(max(good, key=lambda p: min(math.dist(p, q) for q in out)))
    return out


class Fights(fight.Fight):
    """fight.py's instruments for all six places of `gEnemies`, with nothing arranged: each enemy's first `rounds` turns in a fight"""

    def __init__(self, sc, bt, rounds=1):
        super().__init__(sc, bt)
        self.size, self.inside = self.b.layout('EnemyAction').size, self.off('EnemyAction', 'battleData')
        self.first, self.turns, self.now, self.where, self.rounds, self.acts = self.enemy, [], {}, None, rounds, []
        self.L.update({n: self.b.layout(n) for n in ('ActorTransform', 'MonsterBattleData', 'ModelTransform')})
        self.seen_props = b'', []
        sc.breaks[self.b.addr('SelectEnemyAction')] = self._on_walk

    def begin(self, number, where):
        """a fight to come, in a room with the monsters of set `number`"""
        self.set, self.where, self.now, self.turn, self.acts = number, where, {}, None, []
        self.watch()

    def had(self, i):
        """how many turns enemy i has had in this fight"""
        return self.now[i]['round'] if i in self.now else 0

    def over(self):
        """on Brian's turn, with nothing in the air: the turns so far, and all they threw, are done"""
        for x in self.now.values():
            x['over'] = True

    def number(self, actor):
        return (actor - self.first - self.inside) // self.size

    def at_number(self, i):
        self.enemy = self.first + i * self.size                        # `get` and `place` read this one

    def who_is(self, i):
        self.at_number(i)
        return '%d.%d' % (self.set, (self.get('monBaseData', '>I') - self.record(0)[0]) // self.L['MonsterBaseData'].size)

    def far(self):
        (ex, ez, *_), (bx, bz, *_) = self.place('enemy'), self.place('brian')
        return math.hypot(bx - ex, bz - ez)

    def bodies(self):
        """the enemies there are, each as (its number, x, z, its radius), in the order they are drawn"""
        T, n = self.L['ActorTransform'], self.b.elf.sym('gEnemies')['size'] // self.size
        raw, o = self.r.read(self.first, n * self.size), self.inside + self.L['MonsterBattleData'].member('transform').offset
        one = lambda j, name, k=0: struct.unpack_from('>f', raw, j * self.size + o + T.member(name).offset + k)[0]
        there = [j for j in range(n) if struct.unpack_from('>h', raw, j * self.size + o + T.member('modelID').offset)[0] != -1]
        return [(j, one(j, 'pos'), one(j, 'pos', 8), one(j, 'collisionScale') * one(j, 'scale')) for j in there]

    def props(self):
        """the props of the tiles near the camera, which is what an enemy can run into, each as (x, z, its radius, twice its scale)"""
        P, n = self.L['ModelTransform'], self.r.u32(self.b.addr('gPropsNearCount'))
        at = self.r.read(self.b.addr('gPropsNear'), 4 * n) if n else b''
        if at != self.seen_props[0]:                                    # the camera has come to other tiles
            one = lambda v, m: struct.unpack_from('>f', v, P.member(m).offset)[0]
            self.seen_props = at, [(one(v, 'x'), one(v, 'z'), 2.0 * one(v, 'model_scale')) for v in self._many(
                *((p, P.size) for p in struct.unpack('>%dI' % n, at)))] if n else []
        return self.seen_props[1]

    def _on_walk(self, stop):
        """SelectEnemyAction: one frame of an enemy's walk begins. The enemies before it have moved in this frame already and those after it have not,
        so all stand where its PushEnemyOut will find them"""
        i = (self.r.regs()['a1'] - self.first) // self.size
        x = self.now.get(i) if self.log is not None and self.turn == i else None
        if x and x['move'] is None and not x.get('over'):
            if not x['walk']:
                x['props'] = []
            x['walk'].append(self.bodies())
            x['props'].append(self.props())
        return False

    def _on_turn(self, stop):
        i = self.bt.u16(self.b.addr('gTurnOrder') + 2 * self.bt.u16(self.b.addr('gTurnIndex')))
        if self.log is not None and self.had(i) < self.rounds:
            who = self.who_is(i)
            (ex, ez, yaw, _), (bx, bz, *_) = self.place('enemy'), self.place('brian')
            self.now[i] = dict(who=who, where=self.where, round=self.had(i) + 1, start=self.far(), move=None, shots=[], touches=[], events=[],
                               number=i, at=(ex, ez), brian=(bx, bz), yaw=yaw, here=self.bodies(), props=[self.props()], walk=[])
            self.turns.append(self.now[i])
        self.turn = i
        return False

    def _on_move(self, stop):
        g = self.r.regs()
        i = (g['a0'] - self.first) // self.size
        if self.log is not None and self.turn == i and i in self.now and self.now[i]['move'] is None and not self.now[i].get('over'):
            self.at_number(i)
            at = self.get('monBaseData', '>I')
            d = self.b.decode(self.L['MonsterBaseData'], self.r.read(at, self.L['MonsterBaseData'].size))
            self.now[i]['move'] = ((g['a2'] - d['aiOptions']) // self.L['EnemyAIOption'].size, self.far())
            self.now[i]['act'] = dict(at=self.place('enemy')[:2], brian=self.place('brian')[:2], root=self.root(), bodies=[], props=[])
            self.acts.append(self.now[i]['act'])
            self._arm(True)                                             # (the next UpdateSpells is this same frame's)
        return False

    def _on_spawn(self, stop):
        g = self.r.regs()
        if self.log is not None and g['a0'] != self.bt.brian:
            i = self.number(g['a0'])
            if i in self.now and not self.now[i].get('over'):
                self.at_number(i)
                self.now[i]['shots'].append(dict(by='enemy', spell=g['a1'] & 0xFFFF, shot=g['a2'], flags=g['a3'] & 0xFFFF, frame=0,
                                                 caster=self.place('enemy'), target=self.place('brian')))
        return self._spawned(stop)

    def _on_touch(self, stop):
        g = self.r.regs()
        if self.log is not None and g['a1'] == self.bt.brian:
            S = self.L['SpellSlot']
            i = self.number(self.r.u32(self.slots + g['a0'] * S.size + S.member('caster').offset))
            if i in self.now and not self.now[i].get('over'):
                self.now[i]['touches'].append(g['a0'])
        return False

    def _note(self, what, v):
        """a melee hit or its dodge: the turn's own enemy's"""
        x = self.now.get(self.turn) if self.log is not None and what in ('brian hurt', 'brian dodges') else None
        if x and not x.get('over'):
            x['events'].append(what)
        return False

    def _on_frame(self, stop):
        """UpdateSpells' entry, while a move is followed: where everyone stands at the end of the enemies' part of this frame. The first is the frame the
        move is begun in. (A spell's later shots can leave while the next enemy has its turn, so more than one can be followed)"""
        self.acts = [a for a in self.acts if len(a['bodies']) < ACT]
        if not self.acts or self.log is None:
            self._arm(False)
            return False
        bodies, props = self.bodies(), self.props()
        for a in self.acts:
            a['bodies'].append(bodies)
            a['props'].append(props)
        return False


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt = battle.Battle(sc)
    f, C, plan = Fights(sc, bt), reach.tool(b), [scenario.new_game]
    C.judge_turns()

    def fights(place):
        st = dict(n=0, phase='set', asked=None, walk=None, t0=0)
        at = points(C, place)

        def step(sc, t):
            if sc.pending is not None:
                return False
            active = bt.u16(bt.state) & bt.ACTIVE
            if st['phase'] == 'set':
                if not sc.settled():
                    sc.read_windows(t)
                    return False
                if st['n'] == BATTLES:
                    return True
                if st['asked'] is None:
                    if sc.forced.can_warp() and not active:
                        st['asked'], (x, z) = t, at[st['n']]
                        bt.pick_point = lambda: (x, z)
                        sc.at_poll(lambda: sc.forced.wings(*place, x, z, 0.0), 'set down at (%d, %d) in map %d, submap %d' % (x, z, *place))
                elif sc.place() == place and t > st['asked'] + 30:
                    st.update(phase='field', asked=None)
            elif st['phase'] == 'field':
                f.rest(hp=2000)
                sc.forced.write('gEncounterChance = 2000', bt.chance, struct.pack('>H', 2000))
                bt.point = None
                st['walk'], st['phase'] = bt.encounter(len(bt.starts)), 'walk'
                f.begin(C.fights[place]['set'], place)
            elif st['phase'] == 'walk':
                if st['walk'](sc, t):
                    sc.release()
                    st.update(n=st['n'] + 1, phase='turns', t0=t, all=set(bt.starts[-1]['order']))
            elif st['phase'] == 'turns':
                if not active:
                    f.stop_watching()
                    st['phase'] = 'set'
                elif bt.my_turn() and f.quiet():
                    f.over()
                    if st['all'] <= set(f.now) or t - st['t0'] > 120 * 60:
                        f.escape()
                        st['phase'] = 'leave'
                    f.brian('hp', '>H', 2000)
                    sc.press(sc.A, 'A: the turn passed')
            elif st['phase'] == 'leave' and not active:
                f.stop_watching()
                st['phase'] = 'set'
            return False
        step.why = '%d fights in map %d, submap %d' % (BATTLES, *place)
        return step

    for place in ROOMS:
        plan.append(fights(place))
    try:
        sc.run(plan, LIMIT)
    finally:                    # a run that breaks off still says what it had seen by then
        rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
        rep.record('the run', 'ended at retrace %d; %d battles; %d first turns followed; %d forced writes' % (
            getattr(sc, 't_end', 0), len(bt.starts), len(f.turns), len(sc.forced.writes)))
        judge(C, f.turns, rep)


def rounded(v):
    """a record with its numbers to a thousandth, for the report"""
    return round(v, 3) if isinstance(v, float) else {k: rounded(w) for k, w in v.items()} if isinstance(v, dict) else [rounded(w) for w in v] if isinstance(v, (list, tuple)) else v


def began(x):
    """where a turn's walk began: (how far from Brian, which way the enemy faced from the way to him, its place and that way). The first frame of
    the walk has the place from which the enemy looked at him (EnemyIdle moves it once more in the frame of its turn)"""
    ex, ez = next((v[1:3] for v in x['walk'][0] if v[0] == x['number']), x['at'][:2]) if x['walk'] else x['at'][:2]
    bx, bz = x['brian']
    way = math.atan2(bx - ex, bz - ez)
    return math.hypot(bx - ex, bz - ez), math.remainder(x['yaw'] - way, 2 * math.pi), (ex, ez, way)


def about(x, kinds=IN_ITS_WAY):
    """what stood about the enemy in each frame of its walk, of these kinds but for the walls, as Combat.walk takes it: Brian at 0, 0, the enemy at 0, -far as it began,
    each body with the two radii together"""
    mine, (far, _, at) = next((v[3] for v in x['here'] if v[0] == x['number']), 0.0), began(x)

    def seen(px, pz, r):
        side, ahead = fight.turned(at, px, pz)
        return side, ahead - far, r + mine
    frames = [([seen(*v[1:]) for v in f if v[0] != x['number']] if 'an enemy' in kinds else []) + ([seen(*p) for p in props] if 'a prop' in kinds else [])
              for f, props in zip(x['walk'] or [x['here']], x['props'])]
    return (lambda i: frames[min(i, len(frames)) - 1]) if any(frames) else ()


def told(C, x, kinds=IN_ITS_WAY):
    """what Combat.walk is told of a turn besides how its walk began: what of these kinds was in the enemy's way, and what the game's sums can lose at the edge of its ring there (Combat.lost)"""
    e, at = C.enemies[x['who']], began(x)[2][:2]
    return dict(others=about(x, kinds), edge=C.lost(*at, e['bound']), poll=C.wall_poll(e, at, x['brian'], C.W.walls(*x['where'])) if 'a wall' in kinds else None)


def acted(x):
    """the turn's move as reach.strayed takes it: what it began with, and the enemy's place in each frame"""
    return dict(x['act'], places=[next((v[1:3] for v in f if v[0] == x['number']), (1e9, 1e9)) for f in x['act']['bodies']])


def in_its_way(x):
    """what stood about the enemy in each frame of its move, as Combat.path_in_fight takes it: the other enemies, then the props, each as (x, z, its radius). The enemies
    move one after another, so those before it in gEnemies have moved in the frame already, and those after it stand where the last frame left them"""
    a = x['act']

    def others(i):
        now, last = a['bodies'][min(i, len(a['bodies']) - 1)], a['bodies'][min(i, len(a['bodies'])) - 1]
        there = sorted([v for v in now if v[0] < x['number']] + [v for v in last if v[0] > x['number']])
        return [v[1:] for v in there] + a['props'][min(i, len(a['props']) - 1)]
    return others if a['bodies'] else ()


def way_of(C, x):
    """the enemy's walk beside the nearest of the tool's ways for it, frame by frame: (how far the two were apart at the most, the frame from which they were farther apart than NEAR or 0,
    its frames, and how it was held at the edge of its ring: 'to the end', 'not at all' or 'for a while', the last only where neither of the others fits; '' if it did not come to it)"""
    e, (far, yaw, at), best = C.enemies[x['who']], began(x), {}
    seen = [fight.turned(at, *v[1:3]) for f in x['walk'] for v in f if v[0] == x['number']][1:]         # (a frame's place is seen as the next begins)
    for stand in e['stands']:
        paths = []
        C.walk(e, far, stand, yaw, fine=True, paths=paths, **told(C, x))
        for way, first, until in paths:
            gaps = [math.dist((s, a - far), w) for (s, a), w in zip(seen, way)]
            how = '' if not first or first > len(seen) else 'to the end' if until >= len(seen) else 'not at all' if until == first else 'for a while'
            if gaps and max(gaps) < best.get(how, (99.0,))[0]:
                best[how] = max(gaps), next((i + 1 for i, g in enumerate(gaps) if g > reach.NEAR), 0), len(gaps), how
    least = min((v[0] for v in best.values()), default=99.0)
    return next((best[how] for how in ('', 'to the end', 'not at all', 'for a while') if how in best and best[how][0] <= least + 0.05), (99.0, 0, 0, ''))


def as_they_stood(C, x, m, at):
    """(how many touches the tool has for the turn's move from where the two stood as each of its shots left, how many the game had, how much higher
    than the enemy Brian then stood); None for a spell on itself, one whose shots fall at random, and a turn that threw nothing"""
    if m['spell'] is None:
        near = m['stored']['hit_range'] * C.enemies[x['who']]['stored']['modelScale'] + C.actor('brian').r
        hits = acted(x)['places'][m['windup'] + 1:m['windup'] + m['stored']['hold'] + 1]
        return int(any(math.dist(p, x['act']['brian']) < near for p in hits)), int(bool(x['events'])), 0.0
    d = C.spells[m['spell']]['stored']
    if m['outcome'] == 'self' or d['originType'] == 7 or not x['shots']:
        return None, None, 0.0
    log = dict(shots=x['shots'], path=[], actors=[], touches=[(0, s, 'brian') for s in x['touches']])
    want, got, *_ = reach.flights(C, log, x['who'], 'brian', d)
    first = x['shots'][0]
    return len(want), len(got), (first['target'][3] - C.actor('brian').y) - (first['caster'][3] - C.actor(x['who']).y)


def out_of_reach(C, x):
    """whether the turn started where the tool says that the enemy cannot touch him, MARGIN inside those distances"""
    e = C.enemies[x['who']]
    return any(lo + MARGIN <= x['start'] <= hi - MARGIN for lo, hi in e['misses'] + e['idle'])


def judge(C, turns, rep, least=LEAST, seen=''):
    """the turns against the tool. `least`: how many must have started where it says that they cannot touch him, for the claim to have been tried (None: a run cut short, whose coverage is
    not judged); `seen`: in what, for the report. Gives back whatever contradicted the tool, in words: too few turns are no contradiction"""
    inside = lambda v, x, by: any(lo + by <= x <= hi - by for lo, hi in v)
    wrong, yet, odd, can, kinds = [], [], [], [0, 0, 0], collections.defaultdict(lambda: [0, 0, 0])
    stood, differ, walks, astray, ways, moved = [0, 0], [[], []], [], [], [], 0.0
    strays, off_way, off_root, pushed, selfish = [(0.0, 'any')], [], [], 0, []
    for x in turns:
        e, name = C.enemies[x['who']], C.enemy_name(x['who'], False)
        touched = bool(x['touches'] or x['events'])
        none = e['misses'] + e['idle']
        safe, edge = out_of_reach(C, x), inside(none, x['start'], -MARGIN)
        k = kinds[name]
        k[0] += 1
        k[1] += safe
        k[2] += touched
        what, own, then, want, got, mine, why = 'no move', False, '', None, None, None, ''
        if x['move']:
            n, at = x['move']
            m = e['moves'][n]
            own = m['outcome'] == 'self'                                # on the enemy itself: nothing to reach
            what = '%s from %.1f' % (C.move_words(x['who'], m), at)
            off = None
            if x['start'] - at > reach.EDGE or (n, 'at once') not in C.choices(x['who'], x['start']):       # it walked first
                far, yaw, _ = began(x)
                by = lambda *kinds: reach.off_by(C, x['who'], far, n, at, yaw, **told(C, x, kinds))
                off, alone, there = by(*IN_ITS_WAY), by(), lambda v: v is not None and v <= reach.NEAR
                walks.append((off, abs(math.degrees(yaw)), alone))
                moved = max(moved, math.dist(x['at'], began(x)[2][:2]))
                if x['walk']:
                    ways.append(way_of(C, x))
                then = '; it had faced %.0f degrees past him, and its walk ended %s' % (
                    walks[-1][1], 'where the tool has no end' if off is None else '%.2f units from the tool\'s end' % off)
                if there(off) and not there(alone):
                    then += ', with %s in its way: alone it would have ended %s' % (
                        next(' and '.join(k) for i in (1, 2, 3) for k in itertools.combinations(IN_ITS_WAY, i) if there(by(*k))),
                        'elsewhere' if alone is None else '%.1f units from there' % alone)
                if not there(off):
                    astray.append('%s from %.1f to %.1f%s%s' % (name, x['start'], at, then, '; off the tool\'s way from frame %d of %d, by %.1f units at the most' % (
                        ways[-1][1], ways[-1][2], ways[-1][0]) if x['walk'] else ''))
                    rep.record('a walk the tool does not have (%s)' % name, json.dumps(rounded(dict(x, to=at))))
            if not reach.allowed(C, x['who'], x['start'], n, at) and (off is None or off > reach.NEAR):
                odd.append('%s at %.1f: %s' % (name, x['start'], what))
            walked = off is not None or x['start'] - at > reach.EDGE
            walls = C.W.walls(*x['where'])
            (gap, frame), whole = reach.strayed(C, x['who'], m, acted(x), in_its_way(x), walls)
            strays.append((gap, '%s, %s, frame %d' % (name, what, frame)))
            if gap > reach.CLOSE or not whole:
                off_way.append('%s, %s: %s' % (name, what, '%.2f units off in frame %d' % (gap, frame) if whole else 'not followed to its end'))
            pushed += reach.strayed(C, x['who'], m, acted(x))[0][0] > reach.CLOSE
            if not reach.root_stands(C, x['who'], 'walk' if walked else 'at once', x['act']['root']):
                off_root.append('%s, %s: at %.2f aside, %.2f on' % (name, what, *x['act']['root']))
            want, got, up = as_they_stood(C, x, m, at)
            if want is not None:
                higher = [(s['target'][3] - C.actor('brian').y) - (s['caster'][3] - C.actor(x['who']).y) for s in x['shots']]
                mine, level = (reach.reckoned(C, x['who'], m, x['act'], o, u, walls) for o, u in ((in_its_way(x), higher), (None, [0.0] * len(x['shots']))))
                land = bool(m['spell'] and C.spells[m['spell']]['stored']['groundMode'])
                stood[land] += 1
                then += '; %s: %s' % ('from there' if m['spell'] is None else 'as they stood, Brian %.1f units %s' % (abs(up), 'higher' if up > 0 else 'lower'),
                                     'it touches' if want else 'it does not')
                if not want == mine == got:
                    differ[land].append('%s, %s: %d, not %d%s' % (name, what, got, want, '' if want == mine else ', and from the tool\'s own places %d' % mine))
                # a touch that the tables leave out: the tool has it with the slope and with what stood about the enemy, and not without them
                why = '' if not mine or mine != got else 'the slope or what stood in its way' if not level else (
                    'what stood in the way of its walk' if off is not None and there(off) and not there(alone) else '')
        elif not inside(e['idle'], x['start'], -MARGIN) and None not in {k for k, *_ in C.begins(
                x['who'], began(x)[0], (began(x)[1],), none=True, **told(C, x))}:
            odd.append('%s at %.1f: no move' % (name, x['start']))
        rep.detail('%d.%d %-18s starts %5.1f: %-34s %s%s%s' % (
            *x['where'], name, x['start'], what, 'touches him' if touched else 'on itself' if own else 'does not touch him',
            '; the tool: cannot' if safe else '' if edge else '; the tool: can', then))
        if safe and touched:
            (yet if why else wrong).append('%s at %.1f: %s touched him%s%s' % (name, x['start'], what, then, '; for ' + why if why else ''))
        if own and not edge and all(e['moves'][j]['outcome'] == 'self' for j, *_ in C.begins(x['who'], x['start'])):
            selfish.append('%s at %.1f: %s' % (name, x['start'], what))
        if not edge:
            can[0] += 1
            can[1] += touched
            can[2] += own
    n = sum(k[1] for k in kinds.values())
    against = wrong + selfish + odd + astray + off_root + off_way + differ[0]
    rep.check('no enemy touches him from where the tool says it cannot', not wrong,
              '; '.join(wrong[:8]) or '%d turns of %d started there%s' % (n, len(turns), '; %d of them touched him, and the tool has that for where they stood' % len(yet) if yet else ''))
    if least is None or (n < least and against):
        rep.record('coverage', 'not judged, for what failed; turns that started where the tool says that the enemy cannot touch him: %d%s' % (n, seen))
    else:
        rep.check('coverage: enough turns started where the tool says that the enemy cannot touch him', n >= least, '%d%s; at least %d are asked for%s' % (
            n, seen, least, '' if n >= least else '. INSUFFICIENT COVERAGE, not a contradiction: every turn seen went as the tool has it'))
    rep.check('no turn that can only go to a spell on the enemy itself is taken for one that can touch him', bool(turns) and not selfish, reach.some(selfish) or '%d turns' % len(turns))
    rep.check('every move begun is one the rules allow from there', bool(turns) and not odd, '; '.join(odd[:8]) or '%d turns' % len(turns))
    rep.check('each walk ends where the tool has it end, for the way the enemy faced and what stood about it', bool(walks) and not astray, reach.some(
        astray) or '%d walks, never more than %.2f units off, the enemies facing up to %.0f degrees past him at first' % (
            len(walks), max((w[0] for w in walks), default=0), max((w[1] for w in walks), default=0)))
    rep.check('as a move begins, its animation\'s root stands where the tool has it stand', len(strays) > 1 and not off_root, reach.some(off_root) or '%d moves' % (len(strays) - 1))
    rep.check('each enemy is where the tool has it in every frame of its move, for what stood in its way', len(strays) > 1 and not off_way,
              reach.some(off_way) or '%d moves, never more than %.3f units off (%s); %d of them moved by what stood in its way' % (len(strays) - 1, *max(strays), pushed))
    rep.check('each blow, and each spell that does not ask for the ground, touches him or not as the tool has it, from its own places and from where the two stood',
              bool(stood[0]) and not differ[0], reach.some(differ[0]) or '%d turns' % stood[0])
    rep.record('moves the tool has to the last bit in every frame', '%d of %d' % (sum(gap == 0.0 for gap, _ in strays[1:]), len(strays) - 1))
    rep.record('from where the tool says it can', '%d turns: %d touched him, %d were a spell on the enemy itself, %d did not touch him' % (
        can[0], can[1], can[2], can[0] - can[1] - can[2]))
    rep.record('the spells that land or roll, as the two stood', '%d of %d as the tool has it; the others: %s' % (
        stood[1] - len(differ[1]), stood[1], '; '.join(differ[1]) or 'none'))
    held = [w[2] for w in walks if w[2] is None or w[2] > reach.NEAR]
    rep.record('the walks', '%d; ended elsewhere than they would have alone: %d%s; moved between the turn\'s start and the first step by %.2f units at the most' % (
        len(walks), len(held), ', by up to %.1f units' % max(h for h in held if h is not None) if any(h is not None for h in held) else '', moved))
    held = collections.Counter(w[3] for w in ways)
    rep.record('the walks, frame by frame', '%d; never more than %.2f units from the tool\'s way for it; at the edge of its ring %d, held there to the end %d, not at all %d, for a while %d' % (
        len(ways), max((w[0] for w in ways), default=0), len(ways) - held[''], held['to the end'], held['not at all'], held['for a while']))
    rep.record('touched from where the tables say it cannot, as the tool has it with the slope and what stood in the way', '; '.join(yet) or 'none')
    rep.record('kind by kind (turns, where it cannot, touched)', '; '.join('%s %d, %d, %d' % (w, *k[:3]) for w, k in sorted(kinds.items())))
    return against
