"""hidden_spirit: Brian slips through a crack exactly as wide as he is, walks round the building and takes the spirit behind it.
Class: forced (he is set down in the corridor; everything after that is the controller).

**The place.** In Shamwood's first room (map 10, submap 0) a spirit stands outside the corridor's west wall. The room's walls leave one
way there: a crack 7.0 units wide at the corridor's south-east corner, a small pocket, a gap of 7.07 units past the end of a short
wall, and a channel 8 units wide round the outside of the building. Brian's radius for the walls is 3.5, so he needs 7.0.
`PushOutOfWallSegment` (`src/world/collision.c`) pushes him only when he is nearer to a wall than that, so the crack should let him through with
nothing to spare.

**What it does.** The Wings' transition (`forced.py`) sets him down in the corridor, facing the crack. The stick then holds him
toward one point of the way after another (WAY, read off the walls), at a walk. At its end he turns to the spirit, and A is pressed.

**What it checks:** he passes the crack, reaches the channel's end, and the spirit's bit is set in `gSpiritsFound`.

**What it does not show:** how a player would find the way; nothing marks it. Nor anything of the other 97 spirits: that they can be
reached is worked out from the data (docs/WORLD.md, "Places worth knowing")."""
import math
import struct

import scenario
from battle import Battle

NAME = 'hidden_spirit'
CLASS = 'forced'
CLAIMS = ['docs/WORLD.md, "Places worth knowing": the spirit behind a gap exactly as wide as Brian can be walked to and taken',
          'docs/MOVEMENT.md, "The service": a mover is pushed out of a wall only where his circle overlaps it']

PLACE, FLAG, SPIRIT = (10, 0), 33, (-82.5, 1037.5)
START = (4.0, 1010.0)
WAY = [(14, 1023.5), (34, 1023.5), (31, 1029), (33, 1036), (84, 1036), (84, 1204), (-84, 1204), (-84, 1047)]
CRACK = (25.0, 28.0)        # x: the crack runs from the corridor's east wall to the pocket
PUSH = 40                   # the stick: a walk, 1 unit a frame
NEAR = 2.0                  # a point of the way this near counts as reached
LIMIT = 300                 # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r = Battle(sc), s.r
    found, gs = b.addr('gSpiritsFound'), b.addr('gGameState')
    yrot = bt.brian + b.layout('ActorTransform').member('yrot').offset
    doing = bt.ps + b.layout('PlayerState').member('state').offset
    free = [b.define('BRIAN_STATE_' + n) for n in ('STAND', 'WALK', 'RUN')]
    byte, bit = found + FLAG // 8, 1 << FLAG % 8
    st = dict(n=0, track=[], pressed=0, at_end=None, before=None)

    def steer():
        if sc.mode != sc.MODE['gameplay'] or sc.place() != PLACE or bt.u16(doing) not in free or r.u32(gs) & b.define('GAME_STATE_MAP_CHANGE'):
            return 0, 0
        x, z = bt.brian_xz()
        st['track'].append((x, z))
        while st['n'] < len(WAY) and math.hypot(WAY[st['n']][0] - x, WAY[st['n']][1] - z) < NEAR:
            st['n'] += 1
        if st['n'] < len(WAY):
            return bt.stick_toward(*WAY[st['n']], push=PUSH)
        st['at_end'] = st['at_end'] or (x, z)
        want = math.atan2(SPIRIT[0] - x, SPIRIT[1] - z)
        yaw = struct.unpack('>f', r.read(yrot, 4))[0]
        if abs((want - yaw + math.pi) % (2 * math.pi) - math.pi) > 0.2:
            return bt.stick_toward(*SPIRIT, push=12)
        st['pressed'] += 1
        return 0, 0, sc.A if st['pressed'] % 10 == 1 else 0

    def step(sc, t):
        if st['before'] is None:
            if sc.pending is None and sc.settled() and sc.forced.can_warp():
                st['before'] = r.read(byte, 1)[0]
                sc.at_poll(lambda: sc.forced.wings(*PLACE, START[0], START[1], math.pi / 2), 'set down in the corridor of map 10, submap 0')
            return False
        if sc.hold is None and sc.pending is None:
            sc.hold_stick(steer, 'the way round, then A at the spirit')
        return bool(r.read(byte, 1)[0] & bit)
    step.why = 'the spirit taken'

    sc.run([scenario.new_game, step], LIMIT)
    sc.details()
    crack = [p for p in st['track'] if CRACK[0] <= p[0] <= CRACK[1] and 1020 <= p[1] <= 1027]
    rep.check('the spirit was not taken before', st['before'] is not None and not st['before'] & bit, 'gSpiritsFound byte %d' % (FLAG // 8))
    rep.check('he passes the crack', bool(crack) and st['n'] >= 2, 'z %s while in it; %d of %d points of the way reached' % (
        '%.2f to %.2f' % (min(p[1] for p in crack), max(p[1] for p in crack)) if crack else 'never', st['n'], len(WAY)))
    rep.check('he reaches the end of the channel', st['at_end'] is not None, 'at %s, %.1f units from the spirit' % (
        '(%.1f, %.1f)' % st['at_end'], math.hypot(st['at_end'][0] - SPIRIT[0], st['at_end'][1] - SPIRIT[1])) if st['at_end'] else 'never')
    rep.check('A takes the spirit', bool(r.read(byte, 1)[0] & bit), 'bit %d of gSpiritsFound' % FLAG)
    rep.record('his way', ' '.join('(%.0f, %.0f)' % p for p in st['track'][::60]))
