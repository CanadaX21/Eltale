"""enemy_reach: every move of the 67 monsters begun in the game from chosen distances: does it reach Brian where tools/combat.py says?
Class: forced (the fights are arranged: `fight.py`).

**The question.** An enemy picks a move by its distance from Brian (`PickEnemyAIOption`). How far that move's spell then gets is another matter:
it follows from the spell's start, speed, steering, fall, lifetime and size. `tools/combat.py` works both out from the build's data, and says
that some of the monsters' moves are begun from distances at which they cannot touch a Brian who stands still. This probe has the game do it.

**What it does.** For each monster set, the Return spell's transition takes Brian to a room of level ground with that set loaded, and he walks
into a battle against one enemy. On each of his turns the enemy is given the next monster's record, and he passes. As its turn begins the two are
set apart by the distance wanted and the enemy's standing animation is put at a frame of its own for each case, since a move counts from where
that animation has the enemy. From there everything is the game's: the enemy picks its move, winds up and acts, while Brian stands still.
The distances come from the tool's tables: four tenths of a unit from each end of the distances a move is picked from, and from each limit between
those from where it reaches him and those from where it does not, on both sides of it. From where the frame decides, a move is begun once in a frame from
which it touches and once in one from which it does not. Each monster that walks is also set twice beyond its longest
range: where it picks that move and walks up to it, and so far off that it can pick nothing, walks, and picks again. And for each limit between
where a walk can leave it to reach him and where not, it is set so that its walk ends near that limit, on each side where there is such a walk.
One whose walk sways is also set where the tool has it slide the farthest along the edge of its ring (`MoveEnemy`).

**What it checks,** in every turn:
- the move begun is one that the rules allow from where it is begun: picked at once, or after a walk (`Combat.choices`,
  `Combat.starting_places`);
- a move begun after a walk is begun where the tool has such a walk end (to within 0.6 units);
- as a move begins, the root of the enemy's animation is where the tool says it can be, and in every frame of the move, to its last shot or the end of its
  swing, the enemy is where the tool has it from there (to within a twentieth of a unit);
- each shot touches Brian in the frame the tool's model gives for the places the two really stood in as it started, or not at all where the model
  says so (each of Avalanche's rocks from the place the game's rolls gave it);
- each move touches him, or not, as the tool's tables have it for the distance it was begun from, and as the tool has it for the frame too;
- every one of the monsters' moves was seen.

**What it records:** for each turn the distances, the model's touches and the game's, and how far the first shot's path ever was from the model's.

**What it does not show:** a Brian who walks (he can, while the shots fly), uneven ground, other enemies in the way, the bosses' moves
(`boss_reach`), or how often play brings these distances about. Whether a touch then hits is the accuracy roll's matter (docs/BATTLE.md)."""
import battle
import fight
import reach
import scenario

NAME = 'enemy_reach'
CLASS = 'forced'
CLAIMS = ['docs/MONSTERS.md, "Where a move reaches": from which of the distances it is begun at each monster\'s move touches a Brian who stands '
          'still',
          'docs/MONSTERS.md, "How an enemy picks its move": the moves PickEnemyAIOption can return at a distance',
          'docs/SPELLS.md, "How a spell travels": the flights, frame for frame']

ROOM = (34, 2)              # the World of Mammon: level ground for 100 units round every fight spot
MIDDLE = (-120.0, 195.0)    # the fight spot farthest from the room's walls, 110 units
LIMIT = 10800               # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt = battle.Battle(sc)
    f, C, done, plan, n = fight.Fight(sc, bt), reach.tool(b), [], [scenario.new_game], 0
    field = [w for w, e in C.enemies.items() if not e['boss']]
    for area in sorted({w.split('.')[0] for w in field}):
        mine = [(w, int(w.split('.')[1]), C.enemies[w]) for w in field if w.split('.')[0] == area]
        todo = [dict(c, who=w, i=i) for w, i, e in mine for c in reach.cases(C, w)]
        n += len(todo)
        plan += [f.enter(ROOM, int(area)), f.start(MIDDLE), fight.enemy_turns(f, todo, done)]
    rep.record('the cases', '%d, for %d monsters' % (n, len(field)))
    try:
        sc.run(plan, LIMIT)
    finally:                    # a run that breaks off still says what it had seen by then
        rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
        rep.record('the run', 'ended at retrace %d; %d turns followed; %d forced writes' % (
            getattr(sc, 't_end', 0), len(done), len(sc.forced.writes)))
        reach.judge_enemies(C, done, rep, field)
