"""story_route: Brian walks the shortest chain of doors from a new game to Mammon, 95 of them: a walk, not a play-through.
Class: forced (the bosses count as beaten, their items are handed over, and random fights are held off; he walks all of it).

**The route** is the one docs/WORLD.md lists: `tools/world.py` works it out from the doors, their item tests, the bosses and
the walls of each room. It is static, and it leaves things out: slopes that slide Brian back, gaps in the floor, props and
people in the way. This probe has the original game show that the way can be walked.

**How he walks.** In each room the probe reads where Brian stands and finds a path to the next door on a grid made from the
room's walls, round its people and its other doors. It then holds the stick toward the next point of that path at every read
of the controller, as a player steers. The door takes him through by itself, and the next room starts from wherever the game
puts him. He is never set down anywhere.

**What is forced,** each written at a read of the controller:
- a boss's story flag, before Brian goes into the boss's room, so that the room loads without its boss (`LoadMapBoss`);
- the boss's item, put in the inventory once he is inside the circle in which the boss's fight would start;
- the distance walked since the last roll for a random fight (`gEncounterWalkDistance`), held at 0, so that none is rolled.
The Eletale Book and the Dark Gaol Key are not handed over: he walks up to Shannon, presses A and reads the windows, and the game
gives them.

**What it checks:** he goes through every door of the route, in its order, on foot; no fight starts; both gifts come from
Shannon; and at the end he walks up to Mammon, whose scene starts.

**What it does not show:** the battles, so not that the game can be finished; the ending, since the run stops as Mammon's scene
starts; that the way is easy to find or to walk among monsters; any room off the route."""
import heapq
import math
import os
import struct
import sys

import scenario
from battle import Battle

sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import world                                # noqa: E402

NAME = 'story_route'
CLASS = 'forced'
CLAIMS = ['docs/WORLD.md, "The order this makes": the shortest chain of doors from a new game to Mammon can be walked, with the bosses\' '
          'defeats supplied and random fights held off; "What opens the way": Shannon gives Eletale\'s Book and the Dark Gaol Key']

LIMIT = 7200                # seconds of emulated time
RUN = 80                    # the stick's push: 2 units a frame, a run
STEP = 2.0                  # the path grid's step
WIDE, NARROW = 6.0, 3.6     # how far the path keeps from the walls: the first that leaves a way
NEAR = 4.0                  # a point of the path this near counts as reached
STUCK = 150                 # reads of the controller without getting nearer: a new path from where he stands
TRIES = 8                   # new paths in one room before the probe gives up
TALK = 11.0                 # how near he walks to someone he talks to (FindTalkTarget: 15)


class Path:
    """Ways across one room, on a grid of the room's walls with some circles and rectangles kept out."""

    def __init__(self, W, place, keep_out, doors_out):
        self.W, self.place, self.keep_out, self.doors_out = W, place, keep_out, doors_out
        self.walls = W.walls(*place)

    def find(self, start, goal, reached):
        """points from start to the first cell for which reached(x, z) is true, steering toward goal"""
        for r, past in ((WIDE, True), (NARROW, True), (WIDE, False), (NARROW, False)):
            g = world.Grid(self.walls, STEP, r)
            for x, z, cr in self.keep_out:
                if math.hypot(x - start[0], z - start[1]) > cr and math.hypot(x - goal[0], z - goal[1]) > cr:
                    g.block((x, z), (x, z), cr)
            for d in self.doors_out:
                # the other doors' rectangles; and all that lies past the door he has just come in by, where he would walk out again
                c, n = math.cos(d['angle']), math.sin(d['angle'])
                mine = (start[0] - d['x']) * n + (start[1] - d['z']) * c          # how far past the door he stands himself
                near = math.hypot(start[0] - d['x'], start[1] - d['z']) < math.hypot(d['halfWidth'], d['halfDepth']) + 16
                if near and not past:
                    continue                       # no way round it: a small room whose doors lie close together
                lo, hi, side = (max(mine + 3, -d['halfDepth'] - 2), 24, 8) if near else (-d['halfDepth'] - 2, d['halfDepth'] + 2, 2)
                for k, dx, dz in g.cells(d['x'], d['z'], math.hypot(d['halfWidth'] + side, hi)):
                    if abs(dz * n - dx * c) < d['halfWidth'] + side and lo < dz * c + dx * n < hi and not reached(d['x'] + dx, d['z'] + dz):
                        g.shut[k] = 1
            cells = self.search(g, g.start(*start), goal, reached)
            if cells:
                return self.straighten(g, cells)
        return None

    @staticmethod
    def search(g, first, goal, reached):
        if first is None:
            return None
        at = lambda k: (g.x0 + k % g.nx * g.step, g.z0 + k // g.nx * g.step)
        far = lambda k: math.hypot(at(k)[0] - goal[0], at(k)[1] - goal[1]) / g.step
        came, cost, todo = {first: None}, {first: 0}, [(far(first), first)]
        near = [(1, 1), (-1, 1), (g.nx, 1), (-g.nx, 1), (g.nx + 1, 1.415), (g.nx - 1, 1.415), (1 - g.nx, 1.415), (-g.nx - 1, 1.415)]
        done = set()
        while todo:
            _, k = heapq.heappop(todo)
            if k in done:
                continue
            done.add(k)
            if reached(*at(k)):
                out = []
                while k is not None:
                    out.append(at(k))
                    k = came[k]
                return out[::-1]
            for q, c in near:
                n = k + q
                if 0 <= n < len(g.shut) and not g.shut[n] and cost[k] + c < cost.get(n, 1e9):
                    cost[n], came[n] = cost[k] + c, k
                    heapq.heappush(todo, (cost[n] + far(n), n))
        return None

    @staticmethod
    def straighten(g, cells):
        """the corners of the path: each point the last one in a straight, open line from the one before"""
        def clear(p, q):
            n = int(math.hypot(q[0] - p[0], q[1] - p[1]) / g.step * 2) + 1
            for i in range(n + 1):
                x, z = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
                if g.shut[round((z - g.z0) / g.step) * g.nx + round((x - g.x0) / g.step)]:
                    return False
            return True
        out, i = [cells[0]], 0
        while i < len(cells) - 1:
            j = min(len(cells) - 1, i + 400)
            while j > i + 1 and not clear(cells[i], cells[j]):
                j -= max(1, (j - i) // 8)
            out.append(cells[j])
            i = j
        return out


def raw_doors(W, room):
    sm = W.R.submap(*room)
    return [W.R.rec('MapDoor', sm['doors'] + i * W.R.L['MapDoor'].size, W.R.maps[room[0]][1]) for i in range(sm['doorCount'])]


def plan(W, g, x, z, held):
    """The path of leg g from (x, z) with these items held, and the points past its end: (None, ...) if there is none."""
    room, d = g['room'], raw_doors(W, g['room'])
    mine = d[g['door']] if 'door' in g else None
    out = [q for i, q in enumerate(d) if q is not mine and W.passes(W.rooms[room]['doors'][i], held) and not (
        mine and math.hypot(q['x'] - mine['x'], q['z'] - mine['z']) < 1)]
    people = [(c['x'], c['z'], 8.5) for c in W.rooms[room]['characters'] if c['shown']]
    p = Path(W, room, people, out)
    if mine is None:
        at = g['at']
        return p.find((x, z), at, lambda a, c: math.hypot(a - at[0], c - at[1]) < g['near']), [at]
    c, n = math.cos(mine['angle']), math.sin(mine['angle'])
    inside = lambda a, e: abs((e - mine['z']) * n - (a - mine['x']) * c) < mine['halfWidth'] - 1.5 and abs(
        (e - mine['z']) * c + (a - mine['x']) * n) < mine['halfDepth'] + 6
    # to the doorway, then through it the way it faces
    return p.find((x, z), (mine['x'], mine['z']), inside), [(mine['x'] + n * k, mine['z'] + c * k) for k in (0, 12, 30)]


def the_legs(W):
    """the route as a list of legs: walk to this door, or up to this boss or giver"""
    legs = []
    for did, chain in W.route():
        for (room, e, door), (to, e2, _) in zip(chain, chain[1:]):
            legs.append(dict(room=room, door=door, to=to, entrance=e2))
        room = chain[-1][0]
        x = W.bosses[did[1]] if did[0] == 'boss' else next(c for c in W.rooms[room]['characters'] if c['gives'] == did[1])
        legs.append(dict(room=room, did=did, at=(x['x'], x['z']), near=TALK if did[0] == 'gift' else x['talk_radius'] - 8))
    return legs


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r = Battle(sc), s.r
    W = world.World(b.root)
    inv, flags, walk = b.addr('gInventory'), b.addr('gStoryFlags'), b.addr('gEncounterWalkDistance')
    yrot = bt.brian + b.layout('ActorTransform').member('yrot').offset
    busy, change = b.define('ACTOR_BUSY'), b.define('GAME_STATE_MAP_CHANGE')
    ps_flags, scene = bt.ps + b.layout('PlayerState').member('flags').offset, b.define('PLAYER_BOSS_SCENE')
    doing = bt.ps + b.layout('PlayerState').member('state').offset
    free = [b.define('BRIAN_STATE_' + n) for n in ('STAND', 'WALK', 'RUN')]     # the states BrianFieldMovement runs
    hold = change | b.define('GAME_STATE_MESSAGE') | b.define('GAME_STATE_LOAD_NEXT') | b.define('GAME_STATE_FADE_IN')
    gs = b.addr('gGameState')

    legs = the_legs(W)
    doors = sum(1 for g in legs if 'door' in g)
    rep.record('the route', '%d doors through %d rooms; %d legs to a boss or a giver' % (
        doors, len({g['room'] for g in legs}), len(legs) - doors))

    st = dict(i=0, path=None, taken_on=False, n=0, best=1e9, idle=0, tries=0, fights=0, given=[], taken=[], dist=0.0, last=None, why=None,
              pressed=0)
    last_boss = len(W.bosses) - 1

    used = []

    def on_warp(stop):
        """the door the game takes him through (SetDoorWarp's argument), by its number in the room's list"""
        room = sc.place()
        at, rem = divmod(r.regs()['a0'] - W.R.submap(*room)['doors'], W.R.L['MapDoor'].size)
        used.append((room, at if rem == 0 else -1))
        return False
    sc.breaks[b.addr('SetDoorWarp')] = on_warp

    def steer():
        """At every read of the controller: where the stick goes. All it needs comes in one exchange with ares."""
        got = r.batch(['M%x,4:00000000' % walk, 'm%x,4' % gs, 'm%x,4' % bt.flags, 'm%x,c' % bt.pos, 'm%x,4' % bt.yaw,
                       'm%x,4' % sc.cur_map, 'm%x,4' % sc.cur_sub, 'm%x,2' % doing])
        state, acting, at, (cam,), (m,), (sub,), (now,) = (struct.unpack(f, bytes.fromhex(v.decode())) for f, v in zip(
            ('>I', '>I', '>3f', '>f', '>I', '>I', '>H'), got[1:]))
        if st['i'] >= len(legs) or st['why']:
            return 0, 0
        if sc.mode != sc.MODE['gameplay'] or state[0] & hold or acting[0] & busy or now not in free:
            return 0, 0
        g, place = legs[st['i']], (m, sub)
        if 'door' in g and place == g['to'] and (st['path'] is not None or st['taken_on']):
            st.update(i=st['i'] + 1, path=None, taken_on=False, tries=0)
            return 0, 0
        if place != g['room']:
            st['why'] = 'leg %d: in map %d room %d, not in map %d room %d' % ((st['i'],) + place + g['room'])
            return 0, 0
        x, z = at[0], at[2]
        if st['last'] and math.hypot(x - st['last'][0], z - st['last'][1]) < 20:
            st['dist'] += math.hypot(x - st['last'][0], z - st['last'][1])
        st['last'] = (x, z)
        if st['path'] is None:
            way, past = plan(W, g, x, z, {v for v in r.read(inv, 150) if v != 0xFF})
            if way is None:
                st['why'] = 'leg %d: no path in map %d room %d from (%.0f, %.0f)' % ((st['i'],) + place + (x, z))
                return 0, 0
            st.update(path=way + past, taken_on=False, n=0, best=1e9, idle=0)
        if 'did' in g and g['did'] != ('boss', last_boss) and math.hypot(x - g['at'][0], z - g['at'][1]) < g['near'] + 2:
            return arrived(g, x, z, cam)
        while st['n'] < len(st['path']) - 1 and math.hypot(st['path'][st['n']][0] - x, st['path'][st['n']][1] - z) < NEAR:
            st.update(n=st['n'] + 1, best=1e9, idle=0)
        tx, tz = st['path'][st['n']]
        far = math.hypot(tx - x, tz - z)
        if far < st['best'] - 0.5:
            st.update(best=far, idle=0)
        else:
            st['idle'] += 1
            if st['idle'] > STUCK:
                st.update(path=None, tries=st['tries'] + 1)
                if st['tries'] > TRIES:
                    st['why'] = 'leg %d: stuck in map %d room %d at (%.0f, %.0f), toward (%.0f, %.0f)' % (
                        (st['i'],) + place + (x, z, tx, tz))
                return 0, 0
        push = RUN if far > 12 or st['n'] < len(st['path']) - 4 else 40          # a walk for the last steps
        return toward(x, z, cam, tx, tz, push)

    def toward(x, z, cam, tx, tz, push):
        """the stick that heads Brian from (x, z) for (tx, tz): BrianFieldMovement's rotation by gCamera.target_yaw undone"""
        n = math.hypot(tx - x, tz - z)
        if n < 1e-3:
            return 0, 0
        wx, wz, c, s = (tx - x) / n, (tz - z) / n, math.cos(cam), math.sin(cam)
        return int(round((c * wx - s * wz) * push)), int(round((-s * wx - c * wz) * push))

    def arrived(g, x, z, cam):
        """Brian stands in a boss's circle or by someone who gives something."""
        kind, n = g['did']
        if kind == 'boss':
            drop = W.bosses[n]['drop']
            if drop in W.keys:
                at = r.read(inv, 150).index(b'\xff')
                sc.forced.write('gInventory: item %d, boss %d\'s' % (drop, n), inv + at, bytes([drop]))
            st['taken'].append(n)
            st.update(i=st['i'] + 1, path=None, tries=0)
            return 0, 0
        want = math.atan2(g['at'][0] - x, g['at'][1] - z)
        yaw = struct.unpack('>f', r.read(yrot, 4))[0]
        if abs((want - yaw + math.pi) % (2 * math.pi) - math.pi) > 0.3:
            return toward(x, z, cam, g['at'][0], g['at'][1], 20)
        st['pressed'] += 1
        return 0, 0, sc.A if st['pressed'] % 10 == 1 else 0

    def walking(sc, t):
        if st['fights'] == 0 and r.u16(bt.state) & bt.ACTIVE:
            st['fights'] += 1
            st['why'] = 'a fight started in map %d room %d' % sc.place()
        if st['why'] or st['i'] >= len(legs):
            return True
        g = legs[st['i']]
        if g.get('did', ('',))[0] == 'gift' and g['did'][1] in r.read(inv, 150):
            # given; in map 34, room 3 the door round Shannon takes him on as soon as the window closes
            st['given'].append(g['did'][1])
            st.update(i=st['i'] + 1, path=None, taken_on=True, tries=0)
            return False
        # the next room's boss counts as beaten before he goes in; the last one does not
        x = W.rooms[g['to']]['boss'] if 'door' in g else None
        if x is not None and x != last_boss and not r.read(flags, 1)[0] >> x & 1 and ('boss', x) in [q.get('did') for q in legs[st['i']:]]:
            sc.at_poll(lambda: sc.forced.write('gStoryFlags[0]: boss %d beaten' % x, flags, bytes([r.read(flags, 1)[0] | 1 << x])),
                       'boss %d counts as beaten' % x)               # a byte: IsStoryFlagSet reads byte 0 for the eight bosses
            return False
        if sc.hold is None:
            sc.hold_stick(steer, 'walking the route')
        if g.get('did') == ('boss', last_boss) and r.u32(ps_flags) & scene:
            st['taken'].append(last_boss)                          # Mammon's scene has begun (PLAYER_BOSS_SCENE, UpdateBrian)
            st['i'] += 1
            return True
        sc.read_windows(t)
        return False
    walking.why = 'the route walked'

    sc.run([scenario.new_game, walking], LIMIT)
    sc.details()
    walked = sum(1 for g in legs[:st['i']] if 'door' in g)
    rep.check('Brian walked through every door of the route, in its order', walked == doors and not st['why'],
              '%d of %d doors%s' % (walked, doors, '; ' + st['why'] if st['why'] else ''))
    want = [(g['room'], g['door']) for g in legs if 'door' in g]
    odd = [(i, u, w) for i, (u, w) in enumerate(zip(used, want)) if u != w]
    rep.check('and by those very doors (SetDoorWarp\'s argument each time)', used == want, '%d doors used%s' % (
        len(used), '; the first that differs: number %d, %s for %s' % odd[0] if odd else ''))
    rep.check('Shannon gave both items when he talked to them', st['given'] == [
        g['did'][1] for g in legs if g.get('did', ('',))[0] == 'gift'], 'items %s' % st['given'])
    rep.check('he came within the circle of every boss, and Mammon\'s scene began', st['taken'] == list(range(len(W.bosses))),
              'bosses %s' % st['taken'])
    rep.check('no random fight started', not st['fights'], '%d' % st['fights'])
    rep.record('forced at every read of the controller', 'gEncounterWalkDistance = 0')
    rep.record('how far he walked', '%.0f units in %.0f seconds of play' % (st['dist'], (sc.t_end or 0) / 60))
