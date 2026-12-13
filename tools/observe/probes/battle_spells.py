"""battle_spells: a new game, the Return spell's transition to a field with random encounters, a battle started by
walking, and spells cast on Brian's turns with the controller (`battle.py`); the RAM docs/MEMORY.md shows unused, the
audio DMA buffers and each frame's pools watched throughout. Class: forced (the way to the field).

**The claims:**
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, through a random battle with spells cast (one of that section's later runs);
  the heap's cursor does not move.
- docs/BATTLE.md, "Starting a battle": a random battle starts at a fight spot 50 to 90 units from Brian, with Brian
  inside one of the submap's zones (read at `SetupBrianForBattle`: Brian's place, `gBattleCenterX` and
  `gBattleCenterZ`, `gSubmapEncounterZones`).
- docs/BATTLE.md, "What Brian can do": a C button starts a spell's input with its element, A casts it
  (`BrianStartCast`) and it spawns (`SpawnSpell` with Brian as the caster).
- docs/AUDIO.md, the hazard table, and docs/VIEW.md, "The frame block": the audio DMA buffers' and the frame pools'
  limits, with the peaks recorded, now in a battle with spells (the earlier probes had none).

**Its positive control:** each cast counted at `BrianStartCast` must have spawned: Brian's spawns at `SpawnSpell` are
at least as many as his casts. A press the game refused counts for nothing.

**What is forced:** the warp's writes, listed in the report. The encounter is walked into, and the spells are a new
game's: Brian's spirits, HP and MP are as a new game leaves them (recorded at the battle's start), so only the spells
those allow are cast, one press each.

**What it does not show:** a battle's end (the run stops a few seconds after the last cast and records how the
battle stood), the spells of two or three presses, boosted spells (all four elements at 50), a boss battle, or the
other fields' monsters. The peaks are this battle's, not the game's."""
import battle
import scenario

NAME = 'battle_spells'
CLASS = 'forced'
CLAIMS = ['docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through a random battle with spells cast',
          'docs/BATTLE.md, "Starting a battle": a random battle starts at a fight spot 50 to 90 units from Brian, with '
          'Brian inside one of the submap\'s zones',
          'docs/BATTLE.md, "What Brian can do": a C button then A casts a spell the game allows (BrianStartCast), and '
          'it spawns (SpawnSpell)',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in '
          'one audio frame, in this run (the peaks recorded; scenario.py)',
          'docs/VIEW.md, "The frame block": at most 550 matrices and 2,560 display-list commands in a frame, in this '
          'run (the peaks recorded; frame_pools.py)']

FIELD = (2, 0)          # a field with random encounters, where BATTLE.md's random battles were traced
SPELLS = 4              # one of each element the new game's spirits allow
AFTER = 5               # seconds after the last cast
LIMIT = 600             # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, frames=True)
    bt = battle.Battle(sc)
    sc.write_canaries()
    sc.run([scenario.new_game, bt.field(FIELD), bt.encounter(), bt.cast(SPELLS), sc.wait(AFTER, 'after the casts')], LIMIT)
    out = bt.outcome()
    sc.finish()
    sc.details()

    w = bt.walk or {}
    rep.record('the walk', 'from (%.0f, %.0f) to the point (%.0f, %.0f) and round it; %d zones, %d fight spots; '
               'gEncounterChance %d when it began' % (w['from_'] + w['point'] + (w['zones'], w['circles'], w['chance']))
               if w else 'not begun')
    bt.report_start(rep)
    bt.report_casts(rep, out)
