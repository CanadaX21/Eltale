"""key_doors: every door that tests an item, stood in without the item and with it: does the game take Brian through?
Class: forced (Brian is set down in each doorway, and the inventory is written).

**The rule** (docs/GAME_FLOW.md, "Through a door"; `src/world/collision.c`). Once a frame, while Brian can act, `CheckDoorTriggers` goes
through the room's doors in the order the map lists them. It passes over a door whose item test fails (`CheckDoorKeyItem`:
`DOOR_NEEDS_ITEM` wants `keyItem` in `gInventory`, `DOOR_REFUSES_ITEM` wants it absent). The first remaining door whose
rectangle holds Brian is the one he uses, if he faces its way (`SetDoorWarp`). So a shut door does not stop him: the game
acts as if it were not there, and a second door in the same place can take him somewhere else.

**The doors.** The probe reads every door of every room from the build's data (`rooms.py`) and takes those with either flag.
The Wings' transition (`forced.py`) then sets Brian down in the doorway, facing its way, with `gInventory` holding nothing
or that one item. At the game's own door test the probe reads where he stands and which way he faces, and works out from
the data and the rule above which door the game should use.

**What it checks,** for every door, without its item and with it:
- the game ran its door test while Brian stood there (`CheckDoorTriggers`);
- the door it used is the expected one (`SetDoorWarp`'s argument is that door's record), and he arrives in its room;
- where no door is expected, none is used for 3 seconds, after which the game runs its door test again: so it was still
  running, and the door was shut.

**Where he is set down:** the middle of the doorway, but for the last boss's door (map 34, room 3), a square of 100 units in
whose exact middle Shannon stands: there, 35 units off.

**What it does not show:** that a player can walk to the doorway. Brian is set down in it. Nor how each item is come by."""
import math
import struct

import scenario
from rooms import Rooms

NAME = 'key_doors'
CLASS = 'forced'
CLAIMS = ['docs/WORLD.md, "What opens the way": the doors that test an item, each shut or open as the item is absent or held',
          'docs/GAME_FLOW.md, "Through a door": CheckDoorTriggers takes Brian through a door he stands in only if its item test passes, '
          'and otherwise through the next such door in the room\'s list']

HOLD = 3                    # seconds without a door used, the game's door test still running, that count as shut
WAIT = 25                   # seconds at most for one visit
LIMIT = 900                 # seconds of emulated time
CLEAR = 30                  # units between Brian and any character where he is set down
SLOTS = 150                 # the slots CheckDoorKeyItem searches
EMPTY = 0xFF


def inside(d, x, z):
    """Is (x, z) in the door's rectangle, turned as the door is (rotateCoordinatesByAngle)?"""
    ox, oz, c, n = x - d['x'], z - d['z'], math.cos(d['angle']), math.sin(d['angle'])
    return abs(oz * n - ox * c) < d['halfWidth'] and abs(oz * c + ox * n) < d['halfDepth']


def used_door(rooms, refuses, m, s, x, z, yaw, held):
    """The number of the door CheckDoorTriggers would use for Brian at (x, z) facing yaw with the items held, or None."""
    sm, (_, sec, _) = rooms.submap(m, s), rooms.maps[m]
    for i in range(sm['doorCount']):
        d = rooms.rec('MapDoor', sm['doors'] + i * rooms.L['MapDoor'].size, sec)
        if d['flags'] & rooms.needs and d['keyItem'] not in held or not d['flags'] & rooms.needs and \
                d['flags'] & refuses and d['keyItem'] in held:
            continue
        if inside(d, x, z):
            turn = (yaw - d['angle'] + math.pi) % (2 * math.pi) - math.pi
            return i if d['flags'] & 0x2 or abs(turn) < math.radians(22) else None       # DOOR_ANY_FACING, IsAngleWithin22
    return None


def spot(rooms, m, s, d):
    """Where in the door's rectangle to set Brian down: its middle, else the first of a few places clear of every character."""
    people = [(n['x'], n['z']) for n in rooms.maps[m][2] if n['submap'] == s]
    c, n = math.cos(d['angle']), math.sin(d['angle'])
    for u, v in ((0, 0), (0, .7), (0, -.7), (.7, 0), (-.7, 0)):
        a, f = u * d['halfWidth'], v * d['halfDepth']           # along the doorway's width, along the way it faces
        x, z = d['x'] - a * c + f * n, d['z'] + a * n + f * c
        if all(math.hypot(x - px, z - pz) >= CLEAR for px, pz in people) or (u, v) == (0, 0) and max(
                d['halfWidth'], d['halfDepth']) < CLEAR and (x, z) not in people:
            return x, z
    raise RuntimeError('no place in door (%d, %d) at %g, %g is clear of the characters' % (m, s, d['x'], d['z']))


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    r, rooms = s.r, Rooms(b)
    refuses, size = b.define('DOOR_REFUSES_ITEM'), b.layout('MapDoor').size
    every = rooms.doors()
    tests = [x for x in every if x[3]['flags'] & (rooms.needs | refuses)]
    last = max(m for m, *_ in tests)
    tests.sort(key=lambda x: (x[0] == last, x[:3]))            # the last boss's door last: his room starts his scene
    visits = [dict(door=(m, sub, i), d=d, item=d['keyItem'], held=held, at=spot(rooms, m, sub, d))
              for m, sub, i, d in tests for held in (False, True)]
    rep.record('the doors', '%d read; %d test an item: %d need it, %d refuse it; items %s' % (
        len(every), len(tests), sum(1 for x in tests if x[3]['flags'] & rooms.needs), sum(
            1 for x in tests if not x[3]['flags'] & rooms.needs), sorted({x[3]['keyItem'] for x in tests})))
    inv = b.addr('gInventory')
    ps = b.addr('gPlayerState')
    T = b.layout('ActorTransform').member
    brian = ps + b.layout('PlayerState').member('brian').offset + b.layout('MonsterBattleData').member('transform').offset
    pos, yrot = brian + T('pos').offset, brian + T('yrot').offset
    check, warp = b.addr('CheckDoorTriggers'), b.addr('SetDoorWarp')
    st = dict(i=0, phase='place', t0=0)

    def on_check(stop):
        v = visits[st['i']] if st['i'] < len(visits) else None
        r.unbreak(check)
        if v is not None and st['phase'] == 'stand' and sc.place() == v['door'][:2]:
            x, _, z = struct.unpack('>3f', r.read(pos, 12))
            yaw, = struct.unpack('>f', r.read(yrot, 4))
            held = {i for i in r.read(inv, SLOTS) if i != EMPTY}
            now = used_door(rooms, refuses, *v['door'][:2], x, z, yaw, held)
            if 'stood' not in v:
                v.update(stood=inside(v['d'], x, z), holds=held, want=now, t=sc.now())
            else:
                v['again'] = now == v['want'] and held == v['holds']
        return False

    def on_warp(stop):
        v = visits[st['i']] if st['i'] < len(visits) else None
        if v is not None and st['phase'] == 'stand' and 'used' not in v:
            m, sub, _ = v['door']
            at, rem = divmod(r.regs()['a0'] - rooms.submap(m, sub)['doors'], size)
            v['used'] = at if rem == 0 else -1
        return False

    sc.asleep[check] = on_check
    sc.breaks[warp] = on_warp

    def stand_in_doors(sc, t):
        if st['i'] >= len(visits):
            return True
        v = visits[st['i']]
        m, sub, i = v['door']
        d = v['d']
        if st['phase'] == 'place':
            if sc.pending is None and sc.settled() and sc.forced.can_warp():
                def put():
                    sc.forced.write('gInventory: %s' % ('item %d alone' % v['item'] if v['held'] else 'nothing'), inv,
                                    bytes([v['item'] if v['held'] else EMPTY, EMPTY]))
                    sc.forced.wings(m, sub, v['at'][0], v['at'][1], d['angle'])
                sc.at_poll(put, 'set down in door %d of map %d, submap %d, %s item %d' % (
                    i, m, sub, 'with' if v['held'] else 'without', v['item']))
                st.update(phase='arrive', t0=t)
            else:
                sc.read_windows(t)
        elif st['phase'] == 'arrive':
            if sc.mode != sc.MODE['gameplay']:
                st['left'] = True                                # MODE_NONE: the next field start loads the place
            elif st.get('left'):
                st.update(phase='stand', left=False)
                r.break_at(check)
        else:
            to = None
            if v.get('used') is not None and v['used'] >= 0:
                sm, (_, sec, _) = rooms.submap(m, sub), rooms.maps[m]
                to = rooms.rec('MapDoor', sm['doors'] + v['used'] * size, sec)['dest'][:2]
            if to and sc.place() == tuple(to) and sc.mode == sc.MODE['gameplay']:
                v['arrived'] = sc.place()
            if 'stood' in v and 'used' not in v and 'asked' not in v and t - v['t'] > HOLD * 60:
                v['asked'] = True
                r.break_at(check)                                # does the game still run its door test?
            if 'arrived' in v or 'again' in v or t - st['t0'] > WAIT * 60:
                if check in r.bps:
                    r.unbreak(check)
                st.update(i=st['i'] + 1, phase='place')
            elif to is None:
                sc.read_windows(t)
        return False
    stand_in_doors.why = '%d doors stood in, without their item and with it' % len(tests)

    sc.run([scenario.new_game, stand_in_doors], LIMIT)
    sc.details()

    def line(v):
        m, sub, i = v['door']
        got = 'shut' if v.get('again') else 'door %s used, to map %s room %s' % (
            (v['used'],) + tuple(v.get('arrived', ('?', '?')))) if 'used' in v else 'no answer'
        return 'map %d room %d door %d, %s item %d: %s' % (m, sub, i, 'with' if v['held'] else 'without', v['item'], got)

    rep.check('the game ran its door test with Brian in each doorway, its item held or not', all(
        v.get('stood') and v['holds'] == ({v['item']} if v['held'] else set()) for v in visits), '%d of %d visits' % (
            sum(1 for v in visits if v.get('stood')), len(visits)))
    wrong = [v for v in visits if not ('want' in v and (v.get('again') and 'used' not in v if v['want'] is None else
                                                       v.get('used') == v['want'] and 'arrived' in v))]
    rep.check('each door shut or used as the item tests and the list\'s order say', not wrong, '; '.join(
        line(v) + ' (expected %s)' % ('none' if v.get('want') is None else 'door %d' % v['want']) for v in wrong[:5]) or
        '%d visits as expected: shut %d times, used %d times' % (
            len(visits), sum(1 for v in visits if v.get('again')), sum(1 for v in visits if 'arrived' in v)))
    alone = sum(1 for k in range(0, len(visits), 2) if (visits[k].get('used') == visits[k]['door'][2]) != (
        visits[k + 1].get('used') == visits[k + 1]['door'][2]))
    rep.check('the item alone decides whether Brian goes through that door', alone == len(tests),
              '%d of %d doors' % (alone, len(tests)))
    rep.record('what each door did', '; '.join(line(v) for v in visits))
