"""boss_reach: the eight bosses' own moves begun from chosen distances: does each reach Brian where tools/combat.py says?
Class: forced (Brian is set down before each boss, and the two are set apart: `fight.py`).

**The question** is `enemy_reach`'s, for the bosses. Their 18 moves cast the 17 spells that only they have, and Zelse casts one of Brian's. In a
boss battle an effect script also runs beside the move (`StartBossEffectScript`) and can push the boss about, which the tool reckons with.

**What it does.** For each boss in turn, the Wings' transition sets Brian down in front of him, inside the circle that starts his scene; the scene is
read with A, and the battle begins by itself. On each of his turns Brian passes. As the boss's turn begins the two are set apart by the distance
wanted, twice beyond his longest range among them, so that he walks first; he then picks his move and acts by himself, while Brian stands still. The
places are chosen for each room (`LINES`): level floor under both, off the walls, inside the circle. Mammon picks his moves by chance whatever the
distance, so his turns go on until each has been seen. A battle ends with the Escape spell's bit (`BATTLE_ESCAPED`), which a boss battle never sets
itself.

**What it checks,** in every turn, is what `enemy_reach` checks: the move begun is one the rule allows from that distance; the boss is where the tool
has him in every frame of it; each shot touches Brian in the model's frame, or not at all where the model says so; and the move touches him or not as
the tables have it.

**What it does not show:** a boss fight as it is played: Brian is kept whole, does nothing and is moved about, and no boss is beaten. Nor the
bosses' rooms away from the two, where the ground is not level everywhere."""
import battle
import fight
import reach
import scenario

NAME = 'boss_reach'
CLASS = 'forced'
CLAIMS = ['docs/MONSTERS.md, "Where a move reaches": from which of the distances it is begun at each boss\'s move touches a Brian who stands '
          'still',
          'docs/SPELLS.md, "The bosses\' spells": the flights, frame for frame']

LIMIT = 3600                # seconds of emulated time
# Where each boss and Brian are set, so that both have level floor under them, clear of the walls and inside the circle: how far apart they are kept
# on Brian's own turns, then for distances up to so many units the boss's place from the circle's middle (x, z) and the direction from him to Brian
# in degrees (0 along +z). There is floor behind him as far as his own attack drives him back, too. The rooms are not level floors: Mammon's ends 50
# units behind him and 42 from him at the nearest, Sylph's has pits, Beigis's has gaps and steps. (Beigis's circle has its middle at 0, 0, not where he stands.)
LINES = {
    0: (70.0, [(82.0, 0.0, 0.0, 295.0), (170.0, 30.8, -14.4, 295.0)]),
    1: (100.0, [(137.0, 0.0, 0.0, 230.0)]),
    2: (90.0, [(97.0, 0.0, 0.0, 335.0), (200.0, 9.3, -19.9, 335.0)]),
    3: (100.0, [(145.0, 0.0, 0.0, 120.0), (300.0, -144.1, -38.6, 75.0)]),
    4: (100.0, [(147.0, 0.0, 0.0, 240.0)]),
    5: (90.0, [(97.0, 0.0, 0.0, 225.0), (200.0, 16.3, 16.3, 225.0)]),
    6: (95.0, [(111.6, -41.0, 13.0, 69.0), (139.5, 30.0, 64.0, 195.0)]),
    7: (150.0, [(189.0, 0.0, 0.0, 40.0)]),
}


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    f, C, done, plan = fight.Fight(sc, battle.Battle(sc)), reach.tool(b), [], [scenario.new_game]
    bosses = [w for w, e in C.enemies.items() if e['boss']]

    def on(lines):
        def step(sc, t):
            f.lines = lines
            return True
        step.why = 'the lines the two are set on'
        return step
    for w in bosses:
        e = C.enemies[w]
        todo = [dict(c, who=w, i=None, far=min(c['far'], LINES[e['boss_id']][1][-1][0] - 0.5)) for c in reach.cases(C, w)]
        parked, lines = LINES[e['boss_id']]
        plan += [f.before_boss(e['boss_id']), on(lines), fight.enemy_turns(f, todo, done, apart=parked, tries=12)]
        if w != bosses[-1]:
            plan.append(f.leave())
    try:
        sc.run(plan, LIMIT)
    finally:                    # a run that breaks off still says what it had seen by then
        rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
        rep.record('the run', 'ended at retrace %d; %d turns followed; %d forced writes' % (
            getattr(sc, 't_end', 0), len(done), len(sc.forced.writes)))
        reach.judge_enemies(C, done, rep, bosses)
