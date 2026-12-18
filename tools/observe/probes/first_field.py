"""first_field: a new game walked by the stick to its first fights: do the enemies' turns reach a Brian who stands still where tools/combat.py says?
Class: input (the controller alone: nothing is written).

**The question** is `first_turns`', asked of the game as anyone starts it. The first field outside Melrode, the Holy Plains, has six monsters. For
four of them, the Were Hare, the Hell Hound, the Big Mouth and the Bumbershoot, docs/MONSTERS.md gives distances at which a fight can put them and
from which their turn cannot touch a Brian who stays where he is. Do such turns happen there, and do they miss?

**What it does.** From the first room of a new game Brian walks through the eight doors to the Holy Plains, along the paths `story_route` works out.
There he walks round a point near a fight spot until a random battle begins, by the game's own rolls. In the battle he stands still: on each of
his turns A passes it (or swings the staff, if an enemy has come within its reach). When every enemy has had its first turn he walks out of the
battle's circle, which is how the game lets a player leave, and goes on to the next fight. A game ends after a number of fights, or when his HP
is low.

The game's random numbers start from the same seed whenever it is switched on, so two new games walked alike go almost alike. From the second game on he
therefore waits in the monastery's yard, the last room before the field, five seconds longer each time: three people walk about there, and every walk
draws random numbers. Three games are played, and then more, up to eight, until five turns have started where the tool says that the enemy cannot touch him.

**What it checks:**
- no enemy that starts its turn where the tool says that it cannot touch him does so (a unit and a half is left at each end of those distances);
- every move begun is one the rules allow from where it is begun, each walk ends where the tool has it end, and each blow and spell touches him or not
  as the tool has it for where the two stood (`first_turns` has these checks and says more of them);
- coverage: at least five turns started where the tool says that the enemy cannot touch him.

Every turn of every game is judged. A further game is for more turns, never to try again: the first game in which anything goes otherwise than it should is
the last, and the probe fails. Eight games without five such turns fail it too, as insufficient coverage, which is not a contradiction.

**What it records:** each turn, kind by kind; how many started where the tool says the enemy can touch him, and how many of those did.

**What it does not show:** how a player fares, who would walk and fight; the other fields' monsters (`first_turns`); how likely each distance is,
since he walks round one point. The ground is the field's, not level."""
import math
import os
import sys

import battle
import reach
import scenario
from session import Session

sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import first_turns                              # noqa: E402
import story_route                              # noqa: E402

NAME = 'first_field'
CLASS = 'input'
CLAIMS = ['docs/MONSTERS.md, "What an enemy\'s first turn can do": in the first field of a new game, the distances from which a monster\'s turn '
          'cannot touch a Brian who stands still']

FIELD = (2, 0)              # the Holy Plains
FIGHTS = 16
ROUNDS = 1                  # turns each enemy has before he leaves: a later one starts nearer to him
GAMES, MOST = 3, 8          # new games: so many, and more, up to MOST, while fewer than LEAST such turns have come
LATER = 300                 # retraces he waits longer in the yard in each further game
LOW = 14                    # his HP (50 at first) at which he leaves, and walks into no other fight
LEAST = 5                   # turns that must have started where the tool says they cannot touch him (coverage)
LIMIT = 3600                # seconds of emulated time


def doors(sc, bt, W, legs):
    """A step: Brian walks through the doors of `legs` (story_route.the_legs), one after another, by the stick"""
    r, D = sc.r, sc.b.define
    held_up = D('GAME_STATE_MAP_CHANGE') | D('GAME_STATE_MESSAGE') | D('GAME_STATE_LOAD_NEXT') | D('GAME_STATE_FADE_IN')
    walks = [D('BRIAN_STATE_' + n) for n in ('STAND', 'WALK', 'RUN')]
    bag = sc.b.addr('gInventory')
    st = dict(i=0, path=None, n=0, best=1e9, idle=0, tries=0)

    def steer():
        if st['i'] >= len(legs) or sc.mode != sc.MODE['gameplay'] or r.u32(bt.game_bits) & held_up or (
                bt.u16(bt.flags) & bt.BUSY or bt.u16(bt.brian_state) not in walks):
            return 0, 0
        g, place, at = legs[st['i']], sc.place(), bt.brian_xz()
        if place == g['to'] and st['path']:
            st.update(i=st['i'] + 1, path=None, tries=0)
            return 0, 0
        if place != g['room']:
            raise RuntimeError('in map %d room %d, not in map %d room %d' % (place + g['room']))
        if st['path'] is None:
            way, past = story_route.plan(W, g, *at, {v for v in r.read(bag, 150) if v != 0xFF})
            if way is None:
                raise RuntimeError('no path in map %d room %d from (%.0f, %.0f)' % (place + at))
            st.update(path=way + past, n=0, best=1e9, idle=0)
        while st['n'] < len(st['path']) - 1 and math.dist(st['path'][st['n']], at) < story_route.NEAR:
            st.update(n=st['n'] + 1, best=1e9, idle=0)
        to = st['path'][st['n']]
        far = math.dist(to, at)
        if far < st['best'] - 0.5:
            st.update(best=far, idle=0)
        else:
            st['idle'] += 1
            if st['idle'] > story_route.STUCK:
                st.update(path=None, tries=st['tries'] + 1)
                if st['tries'] > story_route.TRIES:
                    raise RuntimeError('stuck in map %d room %d at (%.0f, %.0f)' % (place + at))
                return 0, 0
        return bt.stick_toward(*to, push=story_route.RUN if far > 12 or st['n'] < len(st['path']) - 4 else 40)

    def step(sc, t):
        if st['i'] >= len(legs):
            sc.release()
            return True
        if sc.hold is None:
            sc.hold_stick(steer, 'walking to the first field')
        sc.read_windows(t)
        return False
    step.why = 'the %d doors walked through' % len(legs)
    return step


def play(s, b, rep, C, wait):
    """One new game: what was seen in it. `wait`: retraces he stands in the last room before the field"""
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt = battle.Battle(sc)
    f = first_turns.Fights(sc, bt, rounds=99)
    legs = story_route.the_legs(C.W)
    legs = legs[:next(i for i, g in enumerate(legs) if g['room'] == FIELD)]
    st = dict(n=0, phase='field', walk=None, at=None, still=0, left=[], since=None)

    def stand(sc, t):
        st['since'] = t if st['since'] is None else st['since']
        return t - st['since'] >= wait
    stand.why = '%d retraces in the last room before the field' % wait

    def away():
        """the stick, straight away from the battle's middle"""
        (x, z), (cx, cz) = bt.brian_xz(), st['middle']
        return bt.stick_toward(2 * x - cx, 2 * z - cz, 80)

    def fights(sc, t):
        if sc.pending is not None:
            return False
        active, hp = bt.u16(bt.state) & bt.ACTIVE, bt.vitals()['hp']
        if st['phase'] == 'field':
            if not sc.settled():
                sc.read_windows(t)
                return False
            if st['n'] == FIGHTS or hp <= LOW:
                return True
            bt.point = None
            f.begin(C.fights[FIELD]['set'], FIELD)
            st.update(walk=bt.encounter(len(bt.starts)), phase='walk')
        elif st['phase'] == 'walk':
            if st['walk'](sc, t):
                st.update(n=st['n'] + 1, phase='turns', all=set(bt.starts[-1]['order']), middle=bt.starts[-1]['center'])
        elif not active:
            sc.release()
            st['left'].append(hp)
            f.stop_watching()
            st['phase'] = 'field'
        elif st['phase'] == 'turns' and bt.my_turn() and f.quiet():
            f.over()
            if hp <= LOW or all(f.had(i) >= ROUNDS for i in st['all']):
                st.update(phase='leave', at=None, still=0)
            else:
                sc.press(sc.A, 'A: the turn passed')
        elif st['phase'] == 'leave':
            if not (bt.my_turn() and f.quiet()):
                return False
            f.over()
            at = bt.brian_xz()
            if sc.hold is None:
                sc.hold_stick(away, 'walking out of the battle\'s circle')
            elif st['at'] and math.dist(at, st['at']) < 0.5:
                st['still'] += 1
            st['at'] = at
            if st['still'] > 2 or math.dist(at, st['middle']) > 103:         # at the edge of what one turn allows, or outside
                sc.release()
                sc.press(sc.A, 'A: the turn passed, on the way out')
                st.update(at=None, still=0)
        return False
    fights.why = 'the fights in the Holy Plains'

    sc.run([scenario.new_game, doors(sc, bt, C.W, legs[:-1]), stand, doors(sc, bt, C.W, legs[-1:]), fights], LIMIT)
    sc.release()
    return dict(turns=f.turns, left=st['left'], fights=len(bt.starts), doors=len(legs), writes=len(sc.forced.writes), end=sc.t_end or 0,
                done=sc.stop_reason or 'stopped')


class Unsaid:
    """A report that says nothing, to judge one game by itself."""
    check = record = detail = lambda self, *a: None


def strange(C, g):
    """whatever went otherwise than it should in one game: its plan not done, the game written to, a turn that contradicts the tool"""
    return [g['done']] * (g['done'] != 'the plan done') + ['the game written to'] * bool(g['writes']) + first_turns.judge(C, g['turns'], Unsaid(), None)


def run(s, b, rep):
    C, games, odd = reach.tool(b), [], []
    C.judge_turns()
    seen = lambda: sum(first_turns.out_of_reach(C, x) for g in games for x in g['turns'])
    while not odd and (len(games) < GAMES or (len(games) < MOST and seen() < LEAST)):
        k = len(games)
        if k == 0:
            games.append(play(s, b, rep, C, 0))
            s.close()
        else:
            again = Session(s.build, s.ares, s.rom, os.path.join(s.out, 'game%d' % (k + 1)), s.port, s.interpreter, s.show, s.extra)
            try:
                again.start()
                games.append(play(again, b, rep, C, k * LATER))
            finally:
                again.close()
        odd = strange(C, games[-1])
    rep.check('the plan done', all(g['done'] == 'the plan done' for g in games), ', '.join(g['done'] for g in games))
    rep.check('nothing was written', not any(g['writes'] for g in games), '%d forced writes' % sum(g['writes'] for g in games))
    rep.record('the games', '; '.join('%.0f seconds, %d doors, %d fights, %d turns followed, HP %s' % (
        g['end'] / 60, g['doors'], g['fights'], len(g['turns']), '/'.join(map(str, g['left']))) for g in games))
    first_turns.judge(C, [x for g in games for x in g['turns']], rep, None if odd else LEAST, ' in %d game%s%s' % (
        len(games), 's' * (len(games) > 1), '; it stopped there, for what went otherwise in the last one' if odd else ', the most it plays' if len(games) == MOST else ''))
