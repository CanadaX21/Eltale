"""known_defects: defects of the original that the docs say were seen in ares, seen again in one tour, each with the numbers
its page gives. Class: forced (Brian is set down at each place by the game's own transitions).

Each stop of the tour is one defect. docs/PORTING.md lists them all ("Defects of the original game", and the latent
wall vertices) and points to the page that explains each.

1. **Return after the Wings to map 6** (docs/GAME_FLOW.md). `LoadMap` records any arrival in map 6 as the Return point
   with the arrival's entrance, which is -1 after the Wings: "where the last arrival was". The probe sets Brian down on
   map 6's door 0 by the Wings' transition, which makes that record, and the game takes him through it to map 27; map
   27's door 0 takes him on to map 5. Then it makes the Return spell's transition to the recorded point, as the spell
   does. He should land in map 6 at map 5's arrival place, (-685, 1325), at height 0, on no floor.
2. **A water surface's rest moves at each room change** (docs/MAPS.md). `LoadMap` clears the rests, and the next draw
   takes the model's place as its new rest, though the drawing has swayed it. The model sways in both rooms. The probe
   reads its place as each `LoadMap` within the map begins, and its rest once back in the first room: the rest is the
   place it had as Brian left the second, so the model wanders by its sway at each change. A change of map loads the
   record again and puts the rest back (the control).
3. **A door arrival's unset local** (docs/MOVEMENT.md). `SpawnBrian`'s arrival through a DOOR_SWINGS door passes
   `StartDoorAnimation` a model pointer that only a DOOR_THROUGH door sets. The probe reads the argument at that call: the stack word
   0xFFFFFFFC, which names no model.
4. **The frame's model lists overflow** (docs/MAPS.md): 56 models in map 27's translucent list, declared for 44, and 286
   in map 26's first list, sized for 256. Brian stands where they were counted before. The second place is also the
   densest view measured: 357 matrices in a frame (docs/VIEW.md).
5. **A text with nothing to show runs on** (docs/INTERFACE.md): the blank text of the NPC in map 34, submap 1, types on
   for 95 frames past its end. No play reaches that room.
6. **A wall's end at an exact place stops the game's thread** (docs/MOVEMENT.md): `PushOutOfWallSegment` divides 0 by 0
   at (3150, -1750) in map 27 and at (72, 170) in map 0; 0.37 units away nothing happens (the control, tried first at
   each place). The game does not come back from this, so it ends each of the probe's two runs.

**What it does not show:** that play reaches these places by itself. The docs say what is known of that for each."""
import math
import os
import struct

import scenario
from frame_pools import FramePools
from rooms import Rooms
from session import Session

NAME = 'known_defects'
CLASS = 'forced'
CLAIMS = ['docs/GAME_FLOW.md, "Return after the Wings to map 6": out through map 27 into map 5, Return sets Brian down in map '
          '6 at (-685, 1325), at height 0, on no floor',
          'docs/MAPS.md: every LoadMap resets the water surfaces\' rests, so each room change within a map moves a '
          'water surface\'s rest by its sway; a change of map puts it back',
          'docs/MOVEMENT.md and docs/PORTING.md: an arrival by a DOOR_SWINGS door passes StartDoorAnimation an unset local, 0xFFFFFFFC',
          'docs/MAPS.md and docs/PORTING.md: 286 models in map 26\'s first draw list (256 entries), 56 in map 27\'s '
          'translucent list (declared as 44)',
          'docs/VIEW.md: at most 357 matrices in a frame, at map 26\'s densest view',
          'docs/INTERFACE.md: the blank text in map 34, submap 1 types on for 95 frames',
          'docs/MOVEMENT.md: a mover exactly on certain wall vertices stops the game\'s thread (both cases)',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the tour']

RETURN_PLACE = (-685.0, 1325.0)              # GAME_FLOW.md
WATER = (12, 0, 1)                        # MAPS.md: map 12, between its submaps 0 and 1
LISTS = [(27, 0, 2850.37, -999.63, 'gTranslucentCount', 44, 56), (26, 0, 1950.37, -5399.63, 'gDrawListCounts', 256, 286)]
MATRICES = 357                               # VIEW.md
BLANK = (34, 1, 95)                          # INTERFACE.md: map, submap, frames
TRAPS = [(27, 0, 3150.0, -1750.0), (0, 0, 72.0, 170.0)]          # MOVEMENT.md
OFF = 0.37                                   # MOVEMENT.md: this far off a vertex nothing happens
TYPING = 3                                   # SFX_TYPING (include/game/sound_ids.h)
LIMIT = 900                                  # seconds of emulated time


def trap(s, b, rep, sc, place, name):
    """The last act of a run: Brian exactly on a wall's end. Checked: the exception, the stopped thread, no more polls."""
    r = s.r
    vi, frames, main = b.addr('__osViIntrCount'), b.addr('audFrameCt'), b.addr('gMainThread')
    state_at = main + b.layout('OSThread', sdk=('PR/os.h',)).member('state').offset
    m, sub, x, z = place
    n = len(s.exceptions)
    st = dict(polls=0, asked=False)

    def on_poll(stop):
        if not st['asked'] and sc.forced.can_warp():
            st['asked'] = True                                 # at the controller's poll, as every forced transition
            sc.forced.wings(m, sub, x, z, 0.0)
        st['polls'] += 1
        return r.u32(vi) >= st['until']

    def on_time(stop):
        return r.u32(vi) >= st['until']
    for seconds, label in ((6, 'reach'), (3, 'after')):
        st.update(until=r.u32(vi) + seconds * 60, polls=0)
        f = r.u32(frames)
        r.break_at(sc.pad.site)
        r.interrupt_after = 0.5
        s.run({sc.pad.site: on_poll, 'interrupt': on_time})
        r.interrupt_after = None
        r.unbreak(sc.pad.site)
        st[label] = (st['polls'], r.u32(frames) - f)
    new, state = s.exceptions[n:], r.u16(state_at)
    where = new[-1]['where'] if new else 'none'
    rep.check('%sat (%g, %g) in map %d, submap %d the game\'s thread stops in PushOutOfWallSegment (MOVEMENT.md)' % (
        name, x, z, m, sub), bool(new) and 'PushOutOfWallSegment' in where and state == b.define(
            'OS_STATE_STOPPED', sdk=('PR/os.h',)) and st['after'][0] == 0 and st['after'][1] > 0,
              'an exception at %s (%s); the main thread\'s state %d; in the last 3 s %d reads of the controller and %d '
              'audio frames' % (where, new[-1]['reply'] if new else '-', state, st['after'][0], st['after'][1]))


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    r, rooms, D = s.r, Rooms(b), b.define
    T, PS = b.layout('ActorTransform').member, b.layout('PlayerState')
    brian = b.addr('gPlayerState') + PS.member('brian').offset + b.layout('MonsterBattleData').member('transform').offset
    pos, floor_at = brian + T('pos').offset, brian + T('floorFlags').offset
    ret = [b.addr(n) for n in ('gReturnDest', 'gReturnRoom', 'gReturnEntrance')]
    MT, MD = b.layout('ModelTransform'), b.layout('MapModelData')
    data_at, rests = b.addr('gMapModelData'), b.addr('gWaterRests')
    doors = {}
    for m, sub, i, d in rooms.doors():
        doors[(m, sub, i)] = d
    out = {}

    def xyz(a):
        return struct.unpack('>fff', r.read(a, 12))

    # 1. Return after the Wings to map 6
    def after_return(sc, t):
        if sc.step_start is None:
            sc.step_start = t
        if t < sc.step_start + 60:
            return False
        out['return'] = (sc.place(), xyz(pos), r.u16(floor_at))
        return True
    after_return.why = 'a second where Return put him'

    def record_point(sc, t):
        out['point'] = tuple(struct.unpack('>i', r.read(a, 4))[0] for a in ret)
        out['before'] = sc.place(), xyz(pos)
        return True
    record_point.why = 'the Return point read'

    def cast_return():
        sc.forced.warp(*out['point'])

    # 2. the water surface's rest
    float_log = []

    def water():
        d = r.u32(data_at)
        n = struct.unpack('>H', r.read(d + MD.member('transform_count').offset, 2))[0]
        base = r.u32(d + MD.member('transforms').offset)
        for k in range(n):
            a = base + k * MT.size
            kind = r.u16(a + MT.member('flags').offset) & 0xFF
            if 1 <= kind <= 3:
                return a
        return None

    def on_load(stop):
        if out.get('float') == 'on' and sc.place()[0] == WATER[0]:
            a = water()
            float_log.append(('leaving', xyz(a) if a else None, a, sc.place()[1]))
        return False

    def rest_read(what):
        def step(sc, t):
            out['float'] = 'on'
            if sc.step_start is None:
                sc.step_start = t
            if t < sc.step_start + 90:
                return False
            float_log.append((what, xyz(rests), water(), sc.place()[1]))
            return True
        step.why = 'a second and a half in map 12, submap 0: the rest, %s' % what
        return step

    def float_off(sc, t):
        out['float'] = 'off'
        return True
    float_off.why = 'the water surface done'

    # 3. an arrival by a DOOR_SWINGS door's argument
    door_calls = []

    def on_door(stop):
        g = r.regs()
        door_calls.append((b.label(g['ra']).split('+')[0].split(' ')[0], g['a3']))
        return False

    def kind3():
        for (m, sub, i), d in sorted(doors.items()):
            if (d['flags'] >> 8) & 15 == 3 and not d['flags'] & (rooms.standing | rooms.needs | D('DOOR_REFUSES_ITEM')):
                return (m, sub, i), d
        raise RuntimeError('no DOOR_SWINGS door walks Brian in')

    # 4. the lists, read at each frame's end with the matrices
    fp = FramePools(b)

    def on_frame(stop):
        c = out['counting']
        got = r.batch(['m%x,4' % a for a in c['at']] + fp.cmds(sc.vi))
        v = [int(x, 16) for x in got]
        c['most'] = max(c['most'], v[0])
        c['matrices'] = max(c['matrices'], v[2])
        c['late'] = max(c['late'], v[1])
        c['frames'] += 1
        return False

    def count_list(m, sub, sym, cap, said):
        def step(sc, t):
            if sc.step_start is None:
                sc.step_start = t
                out['counting'] = dict(at=(b.addr(sym), b.addr('gLateDrawCount')), most=0, late=0, matrices=0, frames=0)
            if fp.site not in r.bps and t >= sc.step_start + 120:
                r.break_at(fp.site)
            if t < sc.step_start + 240:
                return False
            r.unbreak(fp.site)
            out[(m, sub)] = dict(out['counting'], place=xyz(pos))
            return True
        step.why = 'map %d, submap %d: %s counted over two seconds' % (m, sub, sym)
        return step

    # 5. the blank text
    npc, count = b.layout('Npc'), b.addr('gNpcCount')
    npcs, npc_t = b.addr('gNpcs'), npc.member('transform').offset
    target, play = b.addr('gTalkTarget'), b.addr('PlaySound')
    talk = dict(side=0, typed=0, shown=None)
    OPEN = sc.F['OPEN']

    def on_sound(stop):
        if r.regs()['a1'] & 0xFF == TYPING:
            talk['typed'] += 1
        return False

    def stand_by(sc, t):
        """Brian in front of the room's NPC, side by side until the game picks it to talk to."""
        if 'asked' not in talk:
            if talk['side'] >= 8:
                raise RuntimeError('on none of eight sides did the game pick the NPC')
            if sc.pending is None and sc.settled() and sc.forced.can_warp():
                x, _, z = xyz(npcs + npc_t + T('pos').offset)
                a = talk['side'] * math.pi / 4
                bx, bz = x + 11.0 * math.sin(a), z + 11.0 * math.cos(a)
                talk['asked'] = t
                sc.at_poll(lambda: sc.forced.wings(BLANK[0], BLANK[1], bx, bz, math.atan2(x - bx, z - bz)),
                           'set down 11 units from the NPC, side %d' % talk['side'])
            return False
        if sc.pending is not None or not sc.settled():
            talk['asked'] = max(talk['asked'], t)
            return False
        if r.u32(target) == 1:
            return True
        if t - talk['asked'] > 60:
            talk['side'] += 1
            del talk['asked']
        return False
    stand_by.why = 'Brian in front of map 34 submap 1\'s NPC'

    def listen(sc, t):
        if 'asked2' not in talk:
            talk['asked2'] = t
            r.break_at(play)
            sc.press(sc.A, 'A to talk')
            return False
        wins, _ = sc.windows()
        if any(w & OPEN for w in wins):
            talk['shown'] = talk['shown'] or t
            if any(w & OPEN and w & (sc.F['PAGE_FULL'] | sc.F['LAST_PAGE']) for w in wins):
                r.unbreak(play)
                return True
        if t - talk['asked2'] > 600:
            r.unbreak(play)
            return True
        return False
    listen.why = 'the blank text typed to its end'

    # 6. the control beside the first trap
    def beside(place):
        m, sub, x, z = place
        return sc.goto(lambda: sc.forced.wings(m, sub, x + OFF, z + OFF, 0.0), (m, sub),
                       '%.2f units beside the wall\'s end at (%g, %g) in map %d' % (math.hypot(OFF, OFF), x, z, m))

    def control(sc_, log):
        def step(sc, t):
            if sc.step_start is None:
                sc.step_start, log['n'] = t, len(sc.s.exceptions)
            if t < sc.step_start + 120:
                return False
            log['after'] = len(sc.s.exceptions) - log['n']
            return True
        step.why = 'two seconds beside it'
        return step

    sc.breaks[b.addr('LoadMap')] = on_load
    sc.breaks[b.addr('StartDoorAnimation')] = on_door
    sc.asleep[fp.site], sc.asleep[play] = on_frame, on_sound
    (m3, s3, i3), d3 = kind3()
    f_map, f_a, f_b = WATER
    to_a = lambda: sc.goto(lambda: sc.forced.warp(f_map, f_a, 0), (f_map, f_a), 'map 12, submap 0')
    to_b = lambda: sc.goto(lambda: sc.forced.warp(f_map, f_b, 0), (f_map, f_b), 'map 12, submap 1')
    lists = []
    for m, sub, x, z, sym, cap, said in LISTS:
        lists += [sc.goto(lambda m=m, sub=sub, x=x, z=z: sc.forced.wings(m, sub, x, z, math.pi / 2), (m, sub),
                          'the place in map %d where the list was counted' % m), count_list(m, sub, sym, cap, said)]
    ctl = {}
    sc.write_canaries()
    sc.run([scenario.new_game,
            sc.through_door(6, 0, doors[(6, 0, 0)]), sc.through_door(27, 0, doors[(27, 0, 0)]), record_point,
            sc.goto(cast_return, (6, 0), 'the Return spell\'s transition to the recorded point'), after_return,
            to_a(), rest_read('first'), to_b(), to_a(), rest_read('after one round trip'), to_b(), to_a(),
            rest_read('after two'), float_off, sc.goto(lambda: sc.forced.warp(0, 0, 0), (0, 0), 'another map'),
            to_a(), rest_read('after a change of map'), float_off,
            sc.through_door(m3, s3, d3)] + lists +
           [sc.goto(lambda: sc.forced.warp(BLANK[0], BLANK[1], 0), BLANK[:2], 'map 34, submap 1'), stand_by, listen,
            beside(TRAPS[0]), control(sc, ctl)], LIMIT)
    sc.finish()
    sc.details()

    place, at, floor = out['return']
    rep.record('the Return point after the Wings to map 6', 'map %d, submap %d, entrance %d, read in map %d, submap %d at '
               '(%.1f, %.1f, %.1f)' % (out['point'] + out['before'][0] + out['before'][1]))
    rep.check('Return sets Brian down in map 6 at the last arrival\'s place, at height 0, on no floor (GAME_FLOW.md)',
              out['point'] == (6, 0, -1) and place == (6, 0) and math.dist((at[0], at[2]), RETURN_PLACE) < 1.0 and
              at[1] == 0.0 and bool(floor & D('POLL_NO_FLOOR')), 'map %d, submap %d at (%.2f, %.2f, %.2f), floor flags '
              '0x%04X' % (place + at + (floor,)))

    same = lambda a, c: bool(a and c) and max(abs(x - y) for x, y in zip(a, c)) < 0.002
    show = lambda v: '(%.2f, %.2f, %.2f)' % v if v else 'none'
    seen, trips, last = {}, [], None
    for what, v, addr, room in float_log:
        if what == 'leaving':
            last = (v, addr, room)
        else:
            seen[what] = v
            if what != 'first' and what != 'after a change of map':
                trips.append((v, last[0] if last and last[1] == addr else None, last[2] if last else None))
    first, back = seen.get('first'), seen.get('after a change of map')
    rep.check('a water surface\'s rest becomes the place its sway had reached at each room change (MAPS.md)',
              len(trips) == 2 and all(same(v, was) for v, was, _ in trips) and not same(trips[0][0], first),
              'map 12\'s water: rest %s at first; %s' % (show(first), '; '.join(
                  'after a round trip %s, its place as Brian left submap %s %s' % (show(v), room, show(was))
                  for v, was, room in trips)))
    rep.check('a change of map puts the rest back (the control)', same(back, first), show(back))

    spawn = [a for f, a in door_calls if f == 'SpawnBrian']
    rep.check('an arrival by a DOOR_SWINGS door passes StartDoorAnimation the unset local 0xFFFFFFFC (MOVEMENT.md)', 0xFFFFFFFC in spawn,
              'through door %d of map %d, submap %d; the argument at SpawnBrian\'s calls in the run: %s' % (
                  i3, m3, s3, ', '.join('0x%08X' % a for a in spawn) or 'none'))

    for m, sub, x, z, sym, cap, said in LISTS:
        c = out.get((m, sub))
        rep.check('%s holds more than its %d entries in map %d (MAPS.md)' % (
            'the first draw list' if cap == 256 else 'the translucent list', cap, m), bool(c) and c['most'] > cap,
                  '%d models (MAPS.md: %d) over %d frames, Brian at (%.0f, %.1f, %.0f); the late list %d' % (
                      (c['most'], said, c['frames']) + c['place'] + (c['late'],)) if c else 'not counted')
    c = out.get((26, 0))
    rep.record('the matrices at map 26\'s densest view (VIEW.md: at most %d)' % MATRICES, '%d in a frame, over %d frames' % (
        c['matrices'], c['frames']) if c else 'not counted')
    rep.check('the blank text types on past its end (INTERFACE.md: %d frames)' % BLANK[2], talk['typed'] > 60,
              '%d typing sounds after A' % talk['typed'])
    rep.check('beside the wall\'s end nothing happens (MOVEMENT.md; the control)', ctl.get('after') == 0,
              '%s exceptions in two seconds at (%.2f, %.2f) in map %d' % (ctl.get('after'), TRAPS[0][2] + OFF,
                                                                       TRAPS[0][3] + OFF, TRAPS[0][0]))
    trap(s, b, rep, sc, TRAPS[0], '')
    s.close()

    s2 = Session(s.build, s.ares, s.rom, os.path.join(s.out, 'second'), s.port, s.interpreter, s.show, s.extra)
    try:
        s2.start()
        quiet = Quiet(rep)
        sc2 = scenario.Scenario(s2, b, quiet, audio=False, events=False)
        ctl2, (m, sub, x, z) = {}, TRAPS[1]
        sc2.run([scenario.new_game, sc2.goto(lambda: sc2.forced.wings(m, sub, x + OFF, z + OFF, 0.0), (m, sub),
                                             'beside the second wall\'s end'), control(sc2, ctl2)], 300)
        rep.check('the second run: beside the wall\'s end nothing happens (the control)', ctl2.get('after') == 0,
                  '%s exceptions in two seconds at (%.2f, %.2f) in map %d' % (ctl2.get('after'), x + OFF, z + OFF, m))
        trap(s2, b, rep, sc2, TRAPS[1], 'the second run: ')
    finally:
        s2.close()


class Quiet:
    """The second run's own lines are not the report's: its checks are made by name above."""

    def __init__(self, rep):
        self.rep = rep

    def check(self, what, ok, detail):
        if not ok:
            self.rep.check('the second run: ' + what, ok, detail)

    def record(self, what, value):
        pass

    def detail(self, line):
        pass
