"""staff_swings: the staff's first swing and its second: when A earns the second, and what each does.
Class: forced (the fights are arranged: `fight.py`).

**The rule** (docs/BATTLE.md, "The staff"; `BrianState_StaffSwing`, src/actors/player.c). A or Z with an enemy in reach starts a swing. Its timer runs down,
and at 0 the hit is rolled. A or Z pressed while the timer is at or below `comboWindow`, in the last frames of the swing, earns a second swing of
18 frames at half the power. The window is a tenth of Brian's four spirits' total, plus one, at most 16 (each spirit counted only up to a quarter
of the total): so a Brian of few spirits must press within a frame or two of the hit, and one of 150 has half a second.

**What it does.** In a room of level ground, one enemy stands 12 units in front of Brian. He swings again and again, with A pressed a second time
when the timer reaches a chosen value: the first frame of the window, the frame before it, the last frame of the swing, or not at all. First with
5 spirits of each element (a window of 3 frames), then, in a second battle, with 40 (16 frames, the most).

**What it checks:**
- the window `SetupBrianForBattle` works out is the rule's, for both;
- a press inside the window earns the second swing, one a frame too early or none does not;
- the second swing hits 18 frames after the first;
- each swing's power as `DamageEnemy` gets it is `CalcStaffPower`'s, and the second's is half of it, rounded down. A swing can be a critical,
  half as much again, by a roll of its own.

**What it does not show:** an enemy that the first swing kills (there is then no second: read from the code), other spirits' totals, or a swing
by Z."""
import battle
import fight
import reach
import scenario
from fight import powered

NAME = 'staff_swings'
CLASS = 'forced'
CLAIMS = ['docs/BATTLE.md, "The staff": A in a swing\'s last comboWindow frames earns a second swing, 18 frames long, at half power',
          'docs/BATTLE.md, "SetupBrianForBattle": comboWindow from the spirits, at most 16']

ROOM, AREA = (34, 2), 1
APART = 12.0
TWICE = 2                   # each press tried so often in each battle
MIDDLE = (-120.0, 195.0)    # the fight spot farthest from the room's walls
LIMIT = 1800                # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r, D = battle.Battle(sc), s.r, b.define
    f, C, done, windows = fight.Fight(sc, bt), reach.tool(b), [], {}
    PS = b.layout('PlayerState')
    timer, window = bt.ps + PS.member('timer').offset, bt.ps + PS.member('comboWindow').offset
    SWING, COMBO = D('BRIAN_STATE_STAFF'), D('BRIAN_STATE_STAFF_COMBO')
    st = dict(case=None, phase='arrange', t0=0)

    def pads():
        """at each read of the controller: the timer as it stands before this frame's count down. The stick is held from before the first
        press, so that no frame of the swing passes unseen: a window of 16 frames opens on its third"""
        if st['phase'] == 'arrange':
            return 0, 0
        c, state, n = st['case'], bt.u16(bt.brian_state), bt.u16(timer)
        if c.get('seen') != (state, n):
            c['seen'] = (state, n)
            c['track'].append((state, n))
        if state == SWING and c['at'] is not None and n - 1 == c['at'] and not c['pressed']:
            c['pressed'] = True
            return 0, 0, sc.A
        return 0, 0

    def swings(spirits):
        st_ = dict(todo=None)

        def step(sc, t):
            if sc.pending is not None:
                return False
            if not bt.u16(bt.state) & bt.ACTIVE:
                raise RuntimeError('the battle ended')
            if st['phase'] == 'arrange':
                if not f.ready():
                    return False
                if st_['todo'] is None:
                    w = windows[spirits] = r.u32(window)
                    st_['todo'] = [dict(spirits=spirits, window=w, at=at) for at in (w, w + 1, 1, None) for _ in range(TWICE)]
                if not st_['todo']:
                    sc.release()
                    return True
                c = st['case'] = dict(st_['todo'].pop(0), track=[], pressed=False)
                f.become(0, hp=20000)
                f.apart(APART)
                f.rest()
                f.quick()
                f.watch(case=c)
                f.at_turn = f.lose_turn
                st.update(phase='first', t0=t)
                if sc.hold is None:
                    sc.hold_stick(pads, 'the swings: A at the frame wanted')
                sc.press(sc.A, 'A: a swing (a second press at %s)' % c['at'])
            elif st['phase'] == 'first':
                if bt.u16(bt.brian_state) == SWING:
                    st['phase'] = 'swing'
                elif t - st['t0'] > 60:
                    raise RuntimeError('A started no swing')
            elif f.ready() and not f.at_turn:
                done.append(f.stop_watching())
                st['phase'] = 'arrange'
            return False
        step.why = 'the swings with %d spirits of each' % spirits
        return step

    plan = [scenario.new_game]
    for n in (5, 40):
        plan += [powered(f, bt, ROOM, AREA, n, 50), f.start(MIDDLE), swings(n)]
    sc.run(plan, LIMIT)
    rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
    rep.record('the run', 'ended at retrace %d; %d swings' % (sc.t_end, len(done)))
    rep.check('the window is a tenth of the total and one, at most 16 (SetupBrianForBattle)',
              len(windows) == 2 and all(v == min(4 * k // 10 + 1, 16) for k, v in windows.items()), str(windows))
    earned, half, late = [], [], []
    for log in done:
        c = log['case']
        hits = [v for _, w, v in log['events'] if w == 'enemy hurt']
        second = [n for state, n in c['track'] if state == COMBO]
        want = c['at'] is not None and c['at'] <= c['window']
        full = (lambda p: (p, p + (p >> 1)))((4 * c['spirits'] >> 1) + 4 * c['spirits'])
        rep.detail('%2d spirits of each, window %2d, A again at %s: %s; power %s; the timer over the second swing: %s' % (
            c['spirits'], c['window'], c['at'], 'a second swing' if second else 'one swing', [h[0] for h in hits], second[:1] or 'none'))
        if bool(second) != want or c['pressed'] != (c['at'] is not None):
            earned.append('at %s of %d: %s%s' % (c['at'], c['window'], 'a second swing' if second else 'none',
                                                 '' if c['pressed'] or c['at'] is None else ', A not pressed'))
        if len(hits) != (2 if second else 1) or hits[0][0] not in full or second and hits[1][0] not in [p // 2 for p in full]:
            half.append('%s, not %s then half' % ([h[0] for h in hits], full))
        if second and second[0] not in (17, 18):
            late.append(str(c['track'][-20:]))
    rep.check('A inside the window earns the second swing; a frame too early, or no press, does not', bool(done) and not earned,
              '; '.join(earned[:6]) or '%d swings' % len(done))
    rep.check('the first swing has CalcStaffPower\'s power and the second half of it', not half, '; '.join(half[:4]) or 'every one')
    rep.check('the second swing lasts 18 frames', not late, '; '.join(late[:2]) or 'every one')
