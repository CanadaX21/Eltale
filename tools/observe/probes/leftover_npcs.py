"""leftover_npcs: an NPC of the room Brian has just left, still listed on the next room's first frame, pushes him there.
Class: forced (Brian is set down on each door).

**The mechanism** (docs/VIEW.md, "For a port"; `src/actors/npc_enemy.c`, `src/actors/player.c`). `DrawNPCs` lists the NPCs within
300 units of Brian (`gNpcsDrawn`, `gNpcsDrawnList`), and the next frame's logic reads that list. `SetupNPCs`, at a room's
set-up, counts the new room's NPCs from 0 and spawns them over the first slots of `gNpcs`. It clears neither the list nor
the slots past the new count. So until the new room's first `DrawNPCs`, the list points at the old room's slots. A slot
below the new count holds a new NPC by then. A slot at or past it still holds the old room's NPC, at its old place: a
leftover. `PushBrianOutOfEnemies` pushes Brian out of it like any other NPC.

**Which arrivals read the list on that frame.** All but two of the game's 538 doors move Brian on his first frame: he
walks in, or comes through the door (`SpawnBrian`'s WALK_IN and THROUGH_DOOR), and `MoveBrian` pushes him out of what is
listed. The other two (`DOOR_ARRIVE_STANDING`), and every warp, set him down standing, so nothing pushes him until the
list is right. The following camera (`CameraAboveNpcs`) reads the list in that frame after any arrival.

**The doors.** The probe reads every door of every submap from the build's data (`rooms.py`). For each it takes the old
room's NPCs that its last frame can have drawn, those of them left past the new room's count, the point where Brian
arrives, and how far each of them can stand from its own place: an NPC that does not wander stays on it, one that does
can be up to 74 units off. It passes every door where a leftover can stand within its push of Brian, with 3 units to
spare for his first step.

**At each door** the Wings' transition (`forced.py`) sets Brian down on the door, facing its way. The game then takes him
through it as if he had walked there. In the new room the probe stops at the first call of `PushBrianOutOfEnemies`
and where it returns, and reads the list, the slots it names, and Brian's step before and after.

**What it checks:**
- the first push in each new room is what the function's own rule gives for the list it found: the first listed NPC
  nearer than the sum of the two radii moves him out to that distance. The probe works that out from the values in RAM
  before the call;
- at least one shipped door's push comes from a leftover.

**What it does not show:** every case of a wandering NPC. Where one stands depends on how long Brian has been in the room,
and the probe passes each door once, soon after the room has loaded; walls, which can keep an NPC away from a door, are not
in its choice of doors. Nor what the camera does with the list: for an NPC within 30 units of its eye it aims 30 units
above that NPC, and moves a small part of the way each frame (a leftover that near is recorded)."""
import math
import struct

import scenario
from rooms import Rooms

NAME = 'leftover_npcs'
CLASS = 'forced'
CLAIMS = ['docs/VIEW.md, "For a port": SetupNPCs does not clear gNpcsDrawn, so on a room\'s first frame the '
          'list still names the last room\'s NPCs; one left past the new count pushes Brian on arrival',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the run']

LIST_RANGE = 300.0          # DrawNPCs: an NPC is listed within 300 units of Brian
SPARE = 3.0                 # Brian's first step in the new room, taken before the push
NPC_RADIUS, BRIAN_RADIUS = 50.0, 50.0    # times each one's scale (SpawnNPCs, SpawnBrian: collisionScale)
WAIT = 20                   # seconds at most for a door
LIMIT = 1500                # seconds of emulated time


def leftovers(rooms, brian_scale):
    """(doors read, doors that walk Brian in with a leftover that can be listed, those to pass: (map, submap, door number,
    the door, whether a leftover there always stands near enough))."""
    every, moving, visit = rooms.doors(), 0, []
    for m, s, i, d in every:
        old, new = rooms.npcs(m, s), rooms.npcs(*d['dest'][:2])
        if len(old) <= len(new) or d['flags'] & rooms.standing:
            continue
        (x, z), listed, near = rooms.arrival(d, brian_scale), False, []
        for n in old[len(new):]:
            far = rooms.wander(m, s, n)
            if math.hypot(n['x'] - d['x'], n['z'] - d['z']) - far < LIST_RANGE:
                listed = True
                push = NPC_RADIUS * n['scale'] + BRIAN_RADIUS * brian_scale
                if math.hypot(n['x'] - x, n['z'] - z) - far < push + SPARE:
                    near.append(far == 0.0)
        moving += listed
        if near and not d['flags'] & rooms.needs:
            visit.append((m, s, i, d, any(near)))
    return every, moving, visit


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    r, rooms = s.r, Rooms(b)
    T, at = b.layout('ActorTransform'), b.layout('ActorTransform').member
    pos, scale, coll = at('pos').offset, at('scale').offset, at('collisionScale').offset
    G = b.layout('BrianData1')
    gs = b.addr('gNewGameStats')
    sec = next(x['name'] for x in b.elf.section_at(gs) if x['type'] == 1)
    bscale = struct.unpack('>f', b.elf.bytes_at(gs + G.member('modelScale').offset, 4, section=sec))[0]
    every, moving, visit = leftovers(rooms, bscale)
    rep.record('the doors', '%d read; %d walk Brian in with a leftover NPC that can still be listed; %d where one can '
               'stand within its push of him and %.0f units: %d where it always does, the others if it has wandered there' % (
                   len(every), moving, len(visit), SPARE, sum(1 for v in visit if v[4])))
    npcs, npc = b.addr('gNpcs'), b.layout('Npc')
    npc_t = npc.member('transform').offset
    count, drawn, listed = b.addr('gNpcCount'), b.addr('gNpcsDrawn'), b.addr('gNpcsDrawnList')
    enemies_drawn, near_props = b.addr('gEnemiesDrawn'), b.addr('gPropsNearCount')
    cam = b.addr('gCamera')
    camx, camz = (cam + b.layout(b.var_type('gCamera')).member(n).offset for n in ('cam_x', 'cam_z'))
    push = b.addr('PushBrianOutOfEnemies')
    mb = b.elf.sym('MoveBrian')
    code = b.elf.bytes_at(mb['value'], mb['size'], section=mb['section'])
    calls = [i for i in range(0, len(code), 4) if struct.unpack_from('>I', code, i)[0] == (3 << 26) | ((push >> 2) & 0x3FFFFFF)]
    if len(calls) != 1:
        raise RuntimeError('MoveBrian calls PushBrianOutOfEnemies %d times in the build, not once' % len(calls))
    back = mb['value'] + calls[0] + 8
    st = dict(i=0, phase='place', t0=0, now=None)
    done = []

    def fl(a, n):
        return struct.unpack('>%df' % n, r.read(a, 4 * n))

    def on_setup(stop):
        d = st['now']
        if st['phase'] == 'through' and sc.place() == d['to'] and 'old' not in d:
            d['old'] = r.u32(drawn)
            r.break_at(push)
        return False

    def on_push(stop):
        g, d = r.regs(), st['now']
        r.unbreak(push)
        d['at'] = (g['a0'], g['a1'])
        dx, dz = fl(g['a0'], 1)[0], fl(g['a1'], 1)[0]
        x, _, z = fl(g['a2'] + pos, 3)
        mine = fl(g['a2'] + coll, 1)[0] * fl(g['a2'] + scale, 1)[0]
        n, d['count'], d['enemies'] = r.u32(drawn), r.u32(count), r.u32(enemies_drawn)
        slots = []
        for p in struct.unpack('>%dI' % n, r.read(listed, 4 * n)) if 0 < n <= 32 else ():
            i, rem = divmod(p - npc_t - npcs, npc.size)
            t = r.read(p, T.size)
            f = lambda o: struct.unpack_from('>f', t, o)[0]
            slots.append((i if rem == 0 else -1, f(pos), f(pos + 8), f(coll) * f(scale)))
        d.update(step=(dx, dz), brian=(x, z), slots=slots, want=None, by=None)
        for i, nx, nz, rad in slots:                         # PushBrianOutOfEnemies's rule, over the list it found
            ex, ez, rr = x + dx - nx, z + dz - nz, rad + mine
            dist = math.hypot(ex, ez)
            if dist < rr:
                d.update(want=(nx + ex * rr / dist - x, nz + ez * rr / dist - z), by=i, dist=dist, reach=rr)
                break
        r.break_at(back)
        return False

    def on_back(stop):
        d = st['now']
        r.unbreak(back)
        d['got'] = (fl(d['at'][0], 1)[0], fl(d['at'][1], 1)[0])
        eye = fl(camx, 1)[0], fl(camz, 1)[0]
        d['eye'] = min([math.hypot(nx - eye[0], nz - eye[1]) for i, nx, nz, _ in d['slots'] if i >= d['count']] or [None],
                       key=lambda v: v if v is not None else 1e9)
        done.append(d)
        return False

    sc.breaks[b.addr('SetupNPCs')] = on_setup
    sc.asleep[push], sc.asleep[back] = on_push, on_back

    def through_doors(sc, t):
        if st['i'] >= len(visit):
            return True
        m, sub, i, d, always = visit[st['i']]
        if st['phase'] == 'place':
            if sc.pending is None and sc.settled() and sc.forced.can_warp():
                st['now'] = dict(door=(m, sub, i), to=tuple(d['dest'][:2]), always=always)
                sc.at_poll(lambda: sc.forced.wings(m, sub, d['x'], d['z'], d['angle']), 'set down on door %d of map %d, '
                           'submap %d' % (i, m, sub))
                st.update(phase='arrive', t0=t)
            else:
                sc.read_windows(t)
        elif st['phase'] == 'arrive':
            if sc.pending is None and sc.mode == sc.MODE['gameplay'] and sc.place() == (m, sub):
                st['phase'] = 'through'
        elif 'got' in st['now'] or t - st['t0'] > WAIT * 60:
            if 'got' not in st['now']:
                done.append(st['now'])
                for a in (push, back):
                    if a in r.bps:
                        r.unbreak(a)
            st.update(i=st['i'] + 1, phase='place')
        return False
    through_doors.why = '%d doors passed' % len(visit)

    sc.write_canaries()
    sc.run([scenario.new_game, through_doors], LIMIT)
    sc.finish()
    sc.details()

    passed = [d for d in done if 'got' in d]
    rep.record('the doors passed', '%d of %d%s' % (len(passed), len(visit), ''.join(
        '; map %d/%d door %d not passed' % d['door'] for d in done if 'got' not in d)))
    bad, by_left, by_new = [], [], []
    for d in passed:
        want = d['want'] or d['step']
        err = math.hypot(want[0] - d['got'][0], want[1] - d['got'][1])
        props = d['want'] is None and d['got'] != d['step']
        if err > 0.01 and not props:
            bad.append('map %d/%d door %d: step (%.2f, %.2f) became (%.2f, %.2f), the rule gives (%.2f, %.2f)' % (
                d['door'] + d['step'] + d['got'] + want))
        if d['by'] is not None:
            (by_left if d['by'] >= d['count'] else by_new).append(d)
    rep.check('each first push is the rule applied to the list it found (PushBrianOutOfEnemies)', bool(passed) and not bad,
              '; '.join(bad[:4]) or '%d rooms entered: %d pushes by a leftover, %d by a new NPC, %d by neither' % (
                  len(passed), len(by_left), len(by_new), len(passed) - len(by_left) - len(by_new)))
    rep.check('a shipped door whose leftover pushes Brian on arrival (VIEW.md)', bool(by_left), '; '.join(
        'map %d submap %d, door %d to map %d submap %d: slot %d (%d NPCs in the new room, %d listed), %.1f units away of '
        '%.1f, moves him %.1f units' % (d['door'] + d['to'] + (d['by'], d['count'], len(d['slots']), d['dist'],
                                                             d['reach'], math.hypot(d['got'][0] - d['step'][0],
                                                                                    d['got'][1] - d['step'][1])))
        for d in by_left) or 'none of the %d' % len(passed))
    stale = [d for d in passed if any(i >= d['count'] for i, *_ in d['slots'])]
    rep.record('leftovers listed on the first frame', 'in %d of the %d rooms; the nearest to Brian in each: %s' % (
        len(stale), len(passed), '; '.join('map %d/%d door %d %.1f' % (d['door'] + (min(math.hypot(
            d['brian'][0] + d['step'][0] - nx, d['brian'][1] + d['step'][1] - nz) for i, nx, nz, _ in d['slots']
            if i >= d['count']),)) for d in stale)))
    rep.record('a leftover within 30 units of the camera\'s eye as the room\'s set-up placed it (CameraAboveNpcs)', ', '.join(
        'map %d/%d door %d (%.1f)' % (d['door'] + (d['eye'],)) for d in stale if d['eye'] is not None and d['eye'] < 30) or
        'none')
