"""movement: Brian's speed, frame by frame, as the stick makes him walk, stop, run and skid; and how long a door takes to
change the room. Class: forced (the way to the place, and to each door).

**The claims** (docs/MOVEMENT.md, "The states" and the departures):
- **Walk:** each frame his speed moves 85% of the way to the stick's target: with the stick at 40 (a target of 1.0) 0.85,
  0.9775, 0.9966. With the stick let go, 0.82 of it stays each frame.
- **Run:** 20% of the way: with the stick at 80 (a target of 2.0) 0.4, 0.72, 0.976, 1.181, 1.345.
- **The skid,** when a run's stick is let go: 0.9 of the speed, 1.8 from a full run, and then 0.68 of it each frame:
  1.8, 1.224, 0.832, 0.566.
- **A door:** the room changes 19 frames after Brian steps into a `DOOR_PASSAGE`, and 50 after he steps into a `DOOR_THROUGH` door.

**What it does.** A new game; the Return spell's transition to map 12, submap 0, an open place. There the stick is held
down (away from the rocks behind the entrance) at 40, let go, held at 80 and let go. At every read of the controller
the probe reads Brian's speed (`ActorTransform.xspeed`, `zspeed`: the step his last frame made). Then, for one door of
each kind, the Wings' transition sets him down on it, and the probe counts the frames from `GAME_STATE_MAP_CHANGE` to
the field loop's end.

Each expected series must appear in the speeds read, frame after frame, to 0.002. The first frames of a walk can turn
Brian instead of moving him, so the series is looked for, not expected at a fixed frame. The two stopping series are
checked as ratios to the last speed before the stick was let go.

**What it does not show:** walls, slopes, floors and the camera zones; the other states; NPCs and enemies."""
import math
import struct

import scenario
from rooms import Rooms

NAME = 'movement'
CLASS = 'forced'
CLAIMS = ['docs/MOVEMENT.md, "The states": Walk 85% of the way to the target each frame, 0.82 a frame with no input; Run 20% '
          'of the way; the skid 0.9 and then 0.68 a frame',
          'docs/MOVEMENT.md, the departures: the room changes 19 frames after a DOOR_PASSAGE\'s trigger, 50 after a '
          'DOOR_THROUGH door\'s',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the run']

PLACE = (12, 0)                              # MOVEMENT.md: measured in map 12, room 0
PHASES = [('stand', 0, 10), ('walk', -40, 14), ('let go of the walk', 0, 20), ('run', -80, 16), ('let go of the run', 0, 15)]
SERIES = [('walk', 'walk: 85% of the way to 1.0 each frame', [0.85, 0.9775, 0.99663]),
          ('run', 'run: 20% of the way to 2.0 each frame', [0.4, 0.72, 0.976, 1.1808, 1.34464])]
STOPS = [('walk', 'let go of the walk', 'the walk let go: 0.82 a frame', [0.82, 0.6724, 0.55137, 0.45212]),
         ('run', 'let go of the run', 'the run let go, the skid: 0.9, then 0.68 a frame', [0.9, 0.612, 0.41616, 0.28299])]
DOORS = {1: 19, 2: 50}
TOL = 0.002


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    r, rooms = s.r, Rooms(b)
    T, PS = b.layout('ActorTransform').member, b.layout('PlayerState')
    ps = b.addr('gPlayerState')
    brian = ps + PS.member('brian').offset + b.layout('MonsterBattleData').member('transform').offset
    speed = [brian + T(n).offset for n in ('xspeed', 'zspeed')]
    state_at = ps + PS.member('state').offset
    st = dict(phase=0, poll=0)
    log = {name: [] for name, _, _ in PHASES}
    counts = {}

    def stick():
        if st['phase'] >= len(PHASES):
            return 0, 0
        got = r.batch(['m%x,4' % a for a in speed] + ['m%x,2' % state_at])
        x, z = (struct.unpack('>f', bytes.fromhex(v.decode()))[0] for v in got[:2])
        name, y, polls = PHASES[st['phase']]
        log[name].append((math.hypot(x, z), int(got[2], 16)))
        st['poll'] += 1
        if st['poll'] >= polls:
            st.update(phase=st['phase'] + 1, poll=0)
        return 0, y

    def walk_about(sc, t):
        if sc.hold is None and st['phase'] < len(PHASES):
            sc.hold_stick(stick, 'the stick down at 40, let go, at 80, let go')
        if st['phase'] >= len(PHASES):
            sc.release()
            return True
        return False
    walk_about.why = 'walked, stopped, run and skidded'

    doors = {}
    for m, sub, i, d in rooms.doors():
        kind = (d['flags'] >> 8) & 15
        if kind in DOORS and kind not in doors and m == PLACE[0] and not d['flags'] & (
                rooms.needs | b.define('DOOR_REFUSES_ITEM') | b.define('DOOR_LEAVE_STANDING')):
            doors[kind] = (m, sub, i, d)

    def count_door(kind, m, sub, i, d):
        go = sc.through_door(m, sub, d)
        c = counts[kind] = dict(door=(m, sub, i), frames=0)

        def poll():
            if sc.mode == sc.MODE['gameplay'] and sc.place() == (m, sub) and r.u32(sc.gs) & sc.GS['MAP_CHANGE'] and \
                    c.get('armed'):
                c['frames'] += 1
            return 0, 0

        def step(sc, t):
            done = go(sc, t)
            if sc.hold is None and sc.pending is None and not done and 'armed' not in c and sc.place() == (m, sub) and \
                    sc.settled() and t > c.setdefault('t', t) + 2:
                c['armed'] = True                        # arrived: from here each read of the controller is counted
                sc.hold_stick(poll, 'the controller idle, the frames to the room\'s change counted')
            if done:
                sc.release()
            return done
        step.why = go.why
        return step

    sc.write_canaries()
    sc.run([scenario.new_game, sc.goto(lambda: sc.forced.warp(PLACE[0], PLACE[1], 0), PLACE, 'map %d, submap %d' % PLACE),
            walk_about] + [count_door(k, *doors[k]) for k in sorted(doors)], 400)
    sc.finish()

    for name, what, want in SERIES:
        v = [x for x, _ in log[name]]
        at = next((i for i in range(len(v) - len(want) + 1) if all(abs(v[i + k] - w) <= TOL for k, w in enumerate(want))),
                  None)
        rep.check('%s (MOVEMENT.md)' % what, at is not None, 'speeds read: %s%s' % (
            ', '.join('%.4f' % x for x in (v[at:at + len(want) + 1] if at is not None else v[:20])),
            ' (from frame %d of the phase)' % at if at is not None else ''))
    for held, name, what, want in STOPS:
        # the speed at a poll is the last frame's: the first frame with the stick let go shows at the phase's second poll
        v = [x for x, _ in log[name]]
        got = [x / v[0] for x in v[1:len(want) + 1]] if len(v) > len(want) and v[0] > 0.1 else []
        rep.check('%s (MOVEMENT.md)' % what, bool(got) and all(abs(g - w) <= TOL for g, w in zip(got, want)),
                  'from %.4f: %s; as ratios %s' % (v[0] if v else 0, ', '.join('%.4f' % x for x in v[1:len(want) + 1]),
                                                  ', '.join('%.4f' % g for g in got) or '-'))
    for k, want in sorted(DOORS.items()):
        c = counts.get(k)
        rep.check('the room changes %d frames after a kind-%d door\'s trigger (MOVEMENT.md)' % (want, k),
                  bool(c) and c['frames'] == want, 'map %d, submap %d, door %d: %d frames' % (c['door'] + (c['frames'],))
                  if c else 'no such door in map %d without a key' % PLACE[0])
