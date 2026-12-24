# Battles

[Documentation](README.md) · Gameplay

A battle is a ring on the field. Brian and up to six enemies, or one boss, take turns inside a circle, and on each turn
one side moves within a smaller ring of its own and acts. This page documents the rules implemented by the matched C
code. It covers the state of a battle, its start and end, the order of turns, the actions available to each side, the
calculation of hits, damage, status effects and growth, the differences in boss battles, the data involved, and where to
make changes.

**Where to find the rest.** [SPELLS.md](SPELLS.md) has the spells, and [MONSTERS.md](MONSTERS.md) the monsters and
bosses with their moves. [PLAYER.md](PLAYER.md) has Brian's animations, [MAPS.md](MAPS.md) the maps' encounter data,
[SAVE.md](SAVE.md) what a save keeps.

**The names** are the source's. The constants are in `src/battle/encounter.h` (`BATTLE_`), `src/actors/actor_types.h`
(`STATUS_`, `HIT_`, `ENEMY_ACTION_`, `ENEMY_FLAG_`, `PLAYER_`, `ELEMENT_`, `MONSTER_AI_RANDOM`),
`src/interface/interface_types.h` (`ITEM_`), `src/battle/battle_types.h` (`SPELL_` on `SpellDef`), `src/battle/spells.h`
(`SPELLSLOT_`, `SPELL_DIR_`, GetSpellAvailability's results), `src/actors/player.h` (`BRIAN_STATE_`, `BRIAN_ANIM_`) and
`src/system/main.h` (`GAME_STATE_`).

**How it is known.** Each rule is marked:
- **[traced]**: the original game was run in an emulator with breakpoints on the functions named. An independent
  calculation from the values each call read and the random numbers it drew equals what the call returned and changed,
  call by call. The cases are listed in "How this was checked".
- **[traced, forced]**: the same, in a case set up by writing memory first. What was set is said: a random seed so a
  roll comes out a given way, a growth counter, a stat, a target's element, an HP kept up. The rule then ran as the code
  has it.
- **[observed]**: seen in a traced run, without an independent calculation (an outcome, a sequence).
- **[static]**: read from the code, not run. Where the code leaves something open, this page says so.

**On this page:** [Where it lives](#where-it-lives) · [The battle's state](#the-battles-state) · [Starting a
battle](#starting-a-battle) · [Turns](#turns) · [What Brian can do](#what-brian-can-do) · [What the enemies
do](#what-the-enemies-do) · [Spells in flight and their effects](#spells-in-flight-and-their-effects) ·
[Damage](#damage) · [Statuses](#statuses) · [How a battle ends](#how-a-battle-ends) · [Growth](#growth) · [What differs
in a boss battle](#what-differs-in-a-boss-battle) · [The data a battle reads](#the-data-a-battle-reads) · [What each
side can cast](#what-each-side-can-cast) · [The random numbers](#the-random-numbers) · [Changing the
battle](#changing-the-battle) · [For a port](#for-a-port) · [How this was checked](#how-this-was-checked)

## Where it lives

| Unit | Header | The battle's part |
|---|---|---|
| `src/battle/encounter.c` | `battle/encounter.h` | random encounters, both battle starts, the intro camera, the round loop (`StepBattleRound`), the turn hand-over (`EndBattleTurn`), the drop (`RollItemDrop`); the battle's state (`gBattleState`, the turn index and count, the centre and radius) |
| `src/actors/npc_enemy.c` | `actors/npc_enemy.h` | the enemies (the unit's first half is the NPCs): spawning, turn order, the six action handlers, the choice of a move, movement, the melee roll, `DamageEnemy`, the boss effect script player |
| `src/battle/spells.c` | `battle/spells.h` | spells: which can be cast, the sixteen spell slots, movement and collision, accuracy, the ten effects, the twelve statuses (their rolls, appliers and countdown), spell power |
| `src/actors/player.c` | `actors/player.h` | Brian: his battle states, the staff, `DamageBrian`, the dodge, `CanBrianAct`, growth (`UpdateBrianGrowth`) |
| `src/actors/boss.c` | `actors/boss.h` | bosses: loading, spawning, the boss scene, `OnBossDefeated` |
| `src/interface/hud_items.c` | `interface/hud_items.h` | status icons and effects, the monster card, the inventory and item use |
| `src/graphics/effects.c` | `graphics/effects.h` | damage numbers, level-up effects (presentation only; [EFFECTS.md](EFFECTS.md)) |

A battle runs through seven files in four folders, as the original divided it: moving a function to another file would
change the byte-identical build. So this table is the map.

**One frame** [static]. `FieldLoop` (`src/system/main.c`) runs, in this order:
1. `RollRandomEncounter`, in a submap with `SUBMAP_ENCOUNTERS`;
2. in a battle, `BattleStartCamera` while `BATTLE_INTRO` is set; otherwise `StepBattleRound` (a turn's start, the
   battle's end) and `UpdateEnemies`, which runs each present enemy's action handler and then, in a boss battle, the
   boss's effect script;
3. `UpdateBrian` (Brian's state handler; the handler of states 0 to 2, `BrianFieldMovement`, runs his growth): his step
   and his casts;
4. `UpdateSpells`: the queued shots, then every spell's move and touch ([SPELLS.md](SPELLS.md), "How a spell travels");
5. `BuildFrame`, the drawing. `DrawEnemies` puts a flying enemy at its height (its own floor's or Brian's, whichever is
   higher, plus its height times its scale, kept as `flyY`), draws each enemy, and only then advances its animation
   (`AdvanceAnimation`).

So an enemy's logic in one frame reads the animation frame the last frame's drawing reached; a spell cast by an enemy or
by Brian is first updated in the frame it is cast, and moves then unless its `delay` makes it wait; and the enemies that
`PushEnemyOut` keeps an enemy off are the ones drawn in the last frame. A port that steps the logic at another rate
changes every per-frame sum below: the steps, the turns, the damping ([SPELLS.md](SPELLS.md), "For a port").

## The battle's state

`gBattleState` (u16, `src/battle/encounter.c`):

| Bit | Set by | Cleared by | Meaning |
|---|---|---|---|
| `BATTLE_ACTIVE` 0x1 | both starts | `StepBattleRound` at the end | a battle is on |
| `BATTLE_ENEMY_TURN` 0x2 | a random start when an enemy goes first; `EndBattleTurn` toggles it | (toggled) | the turn is `gTurnOrder[gTurnIndex]`'s; clear: Brian's |
| `BATTLE_TURN_START` 0x4 | both starts, `EndBattleTurn` | `StepBattleRound` | a turn waits to start |
| `BATTLE_WON` 0x8 | `StepBattleRound` | `UpdateBrian` (the rewards) | won |
| `BATTLE_ESCAPED` 0x10 | `StepBattleRound`, `SpellEffect_Escape` | the next start | Brian got away |
| `BATTLE_BOSS` 0x100 | `StartScriptedBattle` | `StepBattleRound` at the end | a boss battle |
| `BATTLE_INTRO` 0x200 | both starts | `BattleStartCamera` | the opening camera runs |
| `BATTLE_ENEMIES_DOWN` 0x400 | `EndBattleTurn` | the next start | no enemy above 0 HP was left to take a turn: won |
| `BATTLE_NO_ENCOUNTERS` 0x8000 | no code in the game | both starts (they assign the whole word); `InitEncounters` keeps it and clears the rest | random encounters do nothing while it is set |

[static; the starts' values traced] No code in the ROM writes `BATTLE_NO_ENCOUNTERS`, and no assembly outside the C
refers to `gBattleState`: only a memory edit can set it, and a battle's start clears it.

## Starting a battle

**A random encounter** (`RollRandomEncounter`, `IsInEncounterCircle`, `FindEncounterZone`, `CreateEncounter`) [traced,
forced chance]:
1. It runs only outside a battle, with `BATTLE_NO_ENCOUNTERS` clear, while Brian is not busy and his step is not 0. His
   steps add up in `gEncounterWalkDistance`: `gBrianStepDistance`, the step as `MoveBrian` copies it, after the pushes
   out of enemies, NPCs and props and before the wall poll. So pressing into a wall counts (0.4 units a frame at full
   stick while he stands still, measured in ares: a roll about every 125 frames), and a push out of an NPC, an enemy or
   a prop changes the step first. The MP he regains and the agility walks count the same steps (Growth). That is the
   original's rule; the code does not show whether it was meant (not shown to be a defect).

   Every 50 units it starts again from 0, `gEncounterChance` grows by 50, and the roll
   `getRandomNumber(2000) < gEncounterChance` asks for a battle. The chance is reset when a random battle starts and at
   every room load (`InitEncounters`, which `FieldLoop` calls each time it loads a room, whatever the room's flags): a
   roll that finds no fight spot or zone leaves it as high as it was. Nothing Brian carries or casts, nor the time or
   the day, changes the chance.
2. The battle needs a fight spot 50 to 90 units away (the distance squared in [2500, 8100]). The first six such spots in
   the submap's table are kept and one is chosen at random. It also needs a zone of the submap's `EncounterZoneList`
   that holds Brian (`x <= Brian.x <= x + width`, the same for z). [MAPS.md](MAPS.md) describes the map data.
   `InitEncounters` points `gSubmapEncounterZones` and `gSubmapEncounterSet` at the room's lists only in a room flagged
   `SUBMAP_ENCOUNTERS`. In any other room both keep the last room's addresses, though that memory has been used again.
   The game does not read them there, because `FieldLoop` rolls for a battle only in a flagged room. Code that turns
   battles on in such a room, or reads the lists, has to set or test them first.
3. `CreateEncounter`: the zone's table is a count followed by that many pack indices, and one pack is chosen at random.
   Each of the pack's spawn entries adds `base_count` enemies, plus `getRandomNumber(count_variance + 1)` when the
   variance is not 0 [traced]. They stand at the pack's positions around the fight spot, rotated by the angle Brian
   approached from, and all face that way. An enemy that waits does not turn (`EnemyIdle`), so on its first turn one at
   the pack's side faces past him, by up to 34 degrees [static; observed in ordinary fights].
4. `SpawnEnemy` copies the monster record's attack into the enemy's battle stats (`atkScale` 0x10, sixteenths: 1.0),
   with its agility and defence, and starts its HP at the record's `maxHP`. Its MP starts from the record's `maxHP` too,
   because every record's `maxMP` is 0. Its movement bound is `(f32)agi * 0.2857 + 17.0` [traced].
5. Who acts first: `SortTurnOrder` orders the enemies by their record's agility, highest first. It is a bubble sort that
   keeps spawn order on ties [traced]. `RollRandomEncounter` then compares Brian with the first of them: if his agility
   is below that enemy's, the enemy goes first (`BATTLE_ENEMY_TURN`, turn index 0). On a tie or better Brian goes first:
   the turn index is set to the last, so the first hand-over wraps to 0 [traced].
6. `gBattleState = BATTLE_ACTIVE | BATTLE_TURN_START | BATTLE_INTRO`. The battle circle has radius 100 around the fight
   spot, the first turn waits 20 frames (`gTurnDelay`), `SetupBrianForBattle` runs, and music 13 starts. The intro
   camera looks at an enemy chosen at random and, by another roll, from one side or the other
   ([VIEW.md](VIEW.md#the-camera), "The opening shot").

**A boss battle**: walking within a boss's talk radius (`IsNearBoss`, `gBossTalkRadii`) starts its scene.
`StartBossScene` shows the boss's name and text and sets its camera, and `UpdateBrian` sets `PLAYER_BOSS_SCENE`. When
the message closes, `BrianFieldMovement` calls `StartScriptedBattle` [traced].

`StartScriptedBattle` sets `BATTLE_ACTIVE | BATTLE_TURN_START | BATTLE_BOSS | BATTLE_INTRO`, gives Brian the first turn
with no delay, and centres the battle on the boss. Boss 6's battle is centred at 0, 0 instead. A boss battle's intro
camera starts at its second step (`gBattleIntroStep` 1), which ends the intro at once: unlike a random battle's, it
draws no random numbers.

Bosses are numbered 0 to 7 in the code by their placement row (`gBossPlacements`; `gBossLoaded` and `gBattleBoss` are
the row + 1), which indexes the story flag, the base record, the radii, the camera setups, the texts and the bonuses;
the boss file is the row's `bossNumber` and the model the base record's `monsterID`, each equal to the row in the
original's data. The battle radius is `gBossBattleRadii[gBattleBoss - 1]`: 85, 140, 100, 150, 150, 100, 100 and 190 for
bosses 0 to 7. The music is 0, or 0x29 for the last boss, Mammon (boss 7). The boss's movement bound is
`sqrtf(agi) * 3.846 + 17.838` [traced: 59.9688 for an agility of 120, radius 100 for boss 5].

**`SetupBrianForBattle`** [static; its results read in every trace]: `gBattleExp` and `gBattleStone` go to 0. Brian's
movement radius is `agi * 0.2857 + 17`. His battle stats: `atk` is **the four spirits' total** at `atkScale` 0x10, `agi`
and `def` are his own, he has no statuses, and `moveScale` is 1.0. `comboWindow` is the total less each spirit's excess
over a quarter of the total, then `/ 10 + 1`, at most 16. He then waits in `BRIAN_STATE_WAIT` for the length of the
battle-start animation.

## Turns

[traced] Brian and the enemies alternate: Brian, an enemy, Brian, the next enemy, and so on. `EndBattleTurn(actor)`
first counts down the actor's own statuses (`CountDownStatuses`, see Statuses). Then, in a battle:
- after Brian's turn it moves `gTurnIndex` to the next enemy in `gTurnOrder` that is present and above 0 HP, wrapping.
  If there is none it sets `BATTLE_ENEMIES_DOWN`. The next turn waits 20 frames (`gTurnDelay`);
- after an enemy's turn there is no wait;
- either way it toggles `BATTLE_ENEMY_TURN` and sets `BATTLE_TURN_START`.

`StepBattleRound` [traced] acts at a turn's start, once `gTurnDelay` has run out and the actor is no longer busy:
- **Won**: no enemy is left (`gEnemyCount` 0), or `BATTLE_ENEMIES_DOWN` is set.
- **Escaped**: `BATTLE_ESCAPED` is set, or, outside a boss battle, Brian stands outside the battle circle
  (`PLAYER_OUTSIDE_CIRCLE`).
- **Otherwise**: the actor's movement ring, centred where it stands (`gTurnCenterX`, `gTurnCenterZ`).
  - The limit is on the actor's centre: its movement bound (or Brian's movement radius) times its `moveScale`, from that
    point. Brian's step is tested before it is made (`MoveBrian`), so his centre stays within it. An enemy's is tested
    one step ahead with the step it made the frame before (`MoveEnemy`, which sets `ENEMY_FLAG_AT_LEASH` at the edge),
    so an enemy can end a step past it ("What the enemies do", "The step").
  - The ring that is drawn (`SpawnBattleRing`) has its points at that radius plus the model's radius times its scale,
    and 4 percent more. The band that is seen stands 2 units inside the line between them and floats above the ground
    ([EFFECTS.md](EFFECTS.md#the-battles-marks-and-the-effects-with-slots-of-their-own)). So with R the farthest the
    actor's edge can reach, the middle of a band lies at about 1.02 R - 2 and its ends at 1.04 R - 2: a little inside R
    for a small ring, on it for the battle circle of 100, outside it for a larger one.
  - Everyone stays inside the battle circle, except Brian outside a boss battle: he may walk out of it, and that is the
    escape.
  - Brian cannot move while an enemy acts, during the intro, or during the turn delay. An enemy's turn ends at its cast:
    `EnemyCastAttack` calls `EndBattleTurn` in the frame it spawns the spell, with no delay after an enemy, so Brian's
    turn starts the next frame while that spell still flies. He can walk in his ring then, and cannot act while a shot
    is in the air (`CanBrianAct`) [static].

Brian's turn ends when his staff swing ends, when his spells have all ended, when an item's use ends, or when he presses
A or Z with no enemy in reach to hit (passing the turn) [traced]. Each of these calls `CountBattleAgility` and
`EndBattleTurn`. A hit or a dodge during his cast is not one of them: each puts its own state in the cast's place
(`DamageBrian`, from any state but `BRIAN_STATE_DEFEATED`; `StartBrianDodge`), and that state ends standing, with
`ACTOR_BUSY` cleared and no `EndBattleTurn`. So a cast cut off by either leaves his turn open, its MP spent, and he can
cast again [observed, for a hit].

### When turns and casts cross

Three cases in which a turn does not go as above. An ordinary fight can be followed without them; a change to the turns,
to spell input or to a spell of several shots cannot.

**What can cut off a cast in his own turn?** An enemy's turn ends as its spell starts, so a spell of several shots is
still under way when Brian's turn begins. But he can open spell input only while no shot is in the air: `CanBrianAct`
looks at the live slots, not at the shots still queued. So for input opened in his own turn it takes a spell that leaves
him a frame with no shot in the air and another to come. Enemies and bosses cast 13 spells of more than one shot
[static, counted over the spell records and every enemy's and boss's options]:
- **Twelve leave no such frame.** A shot left alone is in the air for at least 9 frames after the next has started. One
  that ends early because it hit Brian keeps him busy for 15 frames, and one he dodged for 20; by then the next is in
  the air.
- **Nepty's** (element 4, index 4) does. Counted from the frame the spell starts, its three shots start in frames 0, 14
  and 29. Each lasts 15 frames, its first one counted, so the second is gone by frame 29. The third starts later in that
  same frame, because `UpdateSpells` runs after `UpdateBrian`. If the second shot has gone wide and Brian has recovered
  from the first, he can act in that one frame.

If he starts a cast there, the third shot can hit him before his own spell leaves, 17 frames after A. In ares a C button
was pressed in every frame of Nepty's spell while Brian ran sideways (his HP and MP raised so that he lasted). The game
took the press in frame 29, and none before it. The third shot hit him 8 frames into his cast, no spell of his left, and
he cast again in the same turn [observed].

`STATUS_SPELL_BARRIER` opens more such frames, since a shot that stops at a hit ends when the barrier absorbs it and
leaves him free at once; but the barrier absorbs the later shots too. A new spell leaves no such frame if its `shot_gap`
plus 1 is below its `delay` plus `lifetime`, and its `shot_gap` is below `delay` plus 15 when its shots stop at a hit,
and below `delay` plus 8 when they land [static].

**Spell input carried into a battle** [observed; a defect of the original]. The code tests whose turn it is only when
spell input opens. Once it is open (`GAME_STATE_SPELL_INPUT`), `UpdateBrian` hands the buttons to `BrianSpellInput`
without asking again whose turn it is or what Brian is doing, and A or Z casts. Input opened in the field can still be
open when a battle starts:
1. In the field a C button opens it whenever Brian can act and has the MP and the spirits for the spell.
2. `RollRandomEncounter` still rolls. It holds back only in a battle, while encounters are off (`BATTLE_NO_ENCOUNTERS`),
   while Brian is busy, and when he did not move in the frame before. Open input does not make him busy, and though it
   stops the stick, he coasts for several frames: about 7 units from a full run, of the 50 between two rolls.
3. Nothing closes the input as the battle starts. Only the casting press, B on the last direction, and a new game clear
   the flag.

If an enemy has the first turn (the fastest one's agility is above Brian's), he can then cast in it, and the turns slip,
because `EndBattleTurn` flips `BATTLE_ENEMY_TURN` for whoever calls it. How depends on when he presses A. Seen in ares,
with his agility lowered to 1 so that an enemy went first:
- **As the battle starts,** in about its first second: his cast ends before the enemy's turn has begun, about 82 frames
  in. Its end gives the turn to him, and the turn that was due never comes. After his own turn it is the next enemy's.
- **Later:** his cast ends once the enemy has begun to act. Its end gives the turn to him, and he casts again at once.
  The enemy's action goes on meanwhile, whatever the flag says (`UpdateEnemies` runs each enemy's action every frame),
  and when it ends, it ends Brian's turn. From there the turns alternate again: every enemy has acted in its order, and
  Brian has cast once more. If his first spell hits the enemy while it acts, that enemy loses its action too:
  `DamageEnemy` replaces it with the hit's (`ENEMY_ACTION_HIT`) [static].
- **So late that the enemy's attack lands first** [static]: his cast is cut off, and the enemy's own end of its turn
  gives him his. He has gained nothing and lost the MP.

**A cast pressed during a hit** [observed]. The same missing test can keep Brian from being defeated. A hit puts him in
`BRIAN_STATE_HIT` for 15 frames, and only the end of that state looks for 0 HP and starts the defeat
(`BrianState_KnockedDown`). If the input is open when the hit lands, A or Z in those frames casts, which replaces the
state. With his HP set to 1, a hit left him at 0: he cast, stood at 0 HP and went on, and the next hit, with no press,
defeated him. Input opened in the free frame of Nepty's spell allows the same [static].

## What Brian can do

`CanBrianAct` [static] holds in a battle only on his own turn (neither `BATTLE_ENEMY_TURN` nor `BATTLE_INTRO`), after
the turn delay, with no spell in the air, while he is not busy, and before the battle is won. It never holds during a
map change (`GAME_STATE_MAP_CHANGE`).

**The staff** [traced]. Each frame of his turn, `FindStaffTarget` looks in turn order for an enemy that is:
- closer than (his radius × his scale + its radius × its scale) + 10;
- within the two models' heights vertically (a flying enemy by its flying height; Mammon always);
- in front of him, within 1.5 of its scaled radius sideways.

A or Z with a target starts `BRIAN_STATE_STAFF`. When the swing's timer runs out:
- **The hit roll** (`RollStaffHit`): the chance (s16) is `agi * 100 / (agi + ((target agi + 7) >> 3))`, and the swing
  hits when `getRandomNumber(100) < chance` [traced: hits and misses]. A miss shows the enemy's MISS.
- **The power** (`CalcStaffPower`) [traced: 0, 1, 2 and 3 spirits over a quarter; the critical forced by the seed]:
  1. `atk` is the spirit total and `quarter = atk >> 2`.
  2. `total` is `atk` less, for each spirit above `quarter`, its excess over it; `count` is how many spirits were above.
  3. `damage = (atk >> 1) + total`. If `count` is not 0: `damage = gStaffSpiritScale[count] * damage >> 6`, where the
     table is 64, 64, 57, 60.
  4. `damage = damage * atkScale >> 4`.
  5. A critical when `getRandomNumber(32) == 0` (`getRandomNumber(4)` with all four elements at 50):
     `damage += damage >> 1` and `PLAYER_STAFF_CRITICAL`.
  6. `STATUS_SHRUNK` halves it.
- **The hit**: `DamageEnemy(target, damage, element, HIT_PHYSICAL | HIT_NO_MELEE (| HIT_CRITICAL))`. The element passed
  is that of the last spell Brian chose, and it goes unused because the hit is physical.
  - When `DamageEnemy` returns non-zero, Brian gains 1 MP (up to his maximum), and with `STATUS_DRAIN` he also heals
    `((returned + 3) >> 2) + 1`. `DamageEnemy` returns the incoming damage for a target already at 0 HP (one in its last
    hit reaction), so a hit on such a target counts too, with nothing dealt.
  - `HPXP` grows by 1 on every successful hit roll.
- **The combo** [traced, forced]: A or Z pressed in the swing's last `comboWindow` frames sets `PLAYER_COMBO_INPUT`. If
  the target is still above 0 HP, a second swing follows (`BRIAN_STATE_STAFF_COMBO`, 18 frames) at half damage
  (`* 0.5`). The source keeps the original's dead branch here: it sets `BRIAN_STATE_WAIT` and then tests for
  `BRIAN_STATE_STAFF`, so the wait after a swing always takes the combo animation's length (the comment there says so).

**Spells** [traced]. The C buttons enter up to three directions (`BrianSpellInput`; `SPELL_DIR_UP` 0, left 1, down 2,
right 3). The first direction is the element: up fire (Fire Ball), left earth (Rock), down water (Water Pillar), right
wind (Wind Cutter), as the game's spell banner names them.
- **Refusals**: a direction is refused when the spell it would make is short of MP or of spirits
  (`GetSpellAvailability & (SPELL_LOW_MP | SPELL_LOW_SPIRITS)`). A or Z casts only when the spell can also be cast here
  (`SPELL_NOT_HERE`: `SPELL_IN_BATTLE` / `SPELL_IN_FIELD` in its `SpellDef.flags`). Under `STATUS_SILENCE` no spell
  input starts.
- **Finding the spell**: `GetSpellFromPath` looks it up; it sorts the directions after the first, so their order does
  not matter.
- **Casting** (`BrianStartCast`): the MP cost `gSpellMpCosts[presses - 1]` (1, 2, 3) is paid at the start [traced].
  Brian enters `BRIAN_STATE_CAST`, and the spell spawns 17 frames after the press (an 18-count, the press frame its
  first). With all four elements at 50 it spawns with `SPELLSLOT_BOOSTED`: twice the extra shots, and half again the
  lifetime for the spells `SpawnSpell`'s first placement case places.
- **A spell on himself** plays the item-use animation (`PLAYER_CAST_ON_SELF`).
- His turn can end once the cast animation's length, 30 frames (18 for a spell on himself), has run from the spawn, 47
  (35) frames after the press: at the first check that then finds no spell left in the air; the check repeats every 8
  frames (`BrianState_Cast`).

**Items** [static]. `ItemData.canBeUsed` holds `ITEM_USE_FIELD`, `ITEM_USE_BATTLE` and `ITEM_NOT_BOSS`; its bit 4 (on
items 20 to 24) has no reader. `type`:
- `ITEM_TYPE_HEAL`: `itemArg1` HP and `itemArg2` MP, each up to the maximum; usable only when not already full.
- `ITEM_TYPE_WINGS`: the field only.
- `ITEM_TYPE_SPELL`: casts spell `itemArg1` with `SPELLSLOT_SURE`, so it hits and its statuses take with no rolls
  [traced, forced].
- `ITEM_TYPE_NONE`: never usable.

The 25 item records:

| Items | Effect |
|---|---|
| 0 to 3 | heal HP 9999, 50, 100, 150 |
| 4 to 7 | restore MP 9999, 10, 20, 40 |
| 8 to 13 | spell items (8 to 10 not in a boss battle): which spell each casts is in [SPELLS.md](SPELLS.md) |
| 14 to 19 | the Wings to six destinations |
| 20 to 24 | no effect; the four boss drops are among them |

## What the enemies do

`UpdateEnemies` runs one handler per enemy each frame from `gEnemyActionHandlers`, chosen by `EnemyAction.actionID`:

| ID | Handler | What it does |
|---|---|---|
| `ENEMY_ACTION_IDLE` 0 | `EnemyIdle` | idles. At its turn (`ENEMY_FLAG_TURN`, set by `FlagTurnEnemy` at the turn's start) it shows the monster card (`gCardEnemy`, 60 frames). Under `STATUS_IMMOBILE` it ends the turn at once [traced]; otherwise it chooses a move |
| `ENEMY_ACTION_APPROACH` 1 | `SelectEnemyAction` | walks toward Brian, then makes its move or ends its turn |
| `ENEMY_ACTION_HIT` 2 | `EnemyKnockback` | the hit reaction `DamageEnemy` starts: the record's `hitAnim`, whose root carries the enemy as it plays ([SPELLS.md](SPELLS.md), "How a spell travels"). At its end an enemy at 0 HP dies: `gBattleExp += exp`, `gBattleStone += stone` [traced] |
| `ENEMY_ACTION_FACE` 3 | `EnemyFaceBrian` | **no code sets this action** |
| `ENEMY_ACTION_MELEE` 4 | `EnemyMeleeAttack` | wind-up, the hit window, recovery |
| `ENEMY_ACTION_CAST` 5 | `EnemyCastAttack` | casts the move's spell; its turn ends at the cast |

The rules below are the code's, as pseudocode. Distances are in x and z; `d` is the distance from the enemy's centre to
Brian's edge (from centre to centre, less his radius times his scale), and a move's range is its `max_range` times the
enemy's scale. `rotate(θ, (across, ahead))` turns an offset in the enemy's own frame into the world, as in
[SPELLS.md](SPELLS.md), "How a spell travels". [MONSTERS.md](MONSTERS.md) says what the rules come to for each monster.

**The choice of a move** (`PickEnemyAIOption`) [traced]:

```
walk = movementBoundSize * moveScale             # how far the turn's ring lets it go ("Turns")
opts = its record's first aiOptionCount AI options, sorted by max_range, shortest first
clear ENEMY_FLAG_OUT_OF_RANGE
for each o in opts but the last, with n the one after it:
    if d < range(o): choose o; stop
    if d < range(o) + walk and d < range(n):
        choose n or o, with even chances (getRandomNumber(2)); if o, mark it ENEMY_FLAG_OUT_OF_RANGE; stop
if nothing is chosen, for the last o in opts:
    if d < range(o) + walk: choose o, marked ENEMY_FLAG_OUT_OF_RANGE when d > range(o)
MONSTER_AI_RANDOM (Mammon's record): replace the choice with any of its options at random, the mark as it was
```

**The turn's start** (`EnemyIdle`) [static; its outcomes traced, forced]: in every frame the standing animation's root
motion moves the enemy (the step below, without the ring). At its turn (`ENEMY_FLAG_TURN`) an enemy under
`STATUS_IMMOBILE` ends the turn; any other chooses, and a move that is not marked begins at once (`CommitEnemyAIOption`,
below). A marked move, or none, starts the approach: four tries, the walking animation (1), played at rate 10 by a
monster, so that a cycle lasts its frames / 10, rounded down, and at rate 1 by a boss.

**The approach** (`SelectEnemyAction`) [static; its outcomes traced], every frame:

```
TurnActorToward(Brian)                           # yaw += wrap(bearing - yaw) * 0.05: a twentieth of the angle left
step = a boss: rotate(yaw, (0, 0.4)); a monster: the walking animation's root motion (below)
MoveEnemy(step, with the ring)
at the end of each walking cycle: tries -= 1
    with a move chosen: begin it if d < its range, or tries == 0, or ENEMY_FLAG_AT_LEASH
    with none: choose again, and begin what comes, marked or not; with nothing, if tries == 0 or
               ENEMY_FLAG_AT_LEASH, stand (animation 0) and end the turn
    otherwise: another cycle
```

So a move can begin up to a turn's walk beyond its range [traced, forced]. Where this leaves each enemy as it begins
each of its moves is worked out in [MONSTERS.md](MONSTERS.md).

**The step** (`MoveEnemy`) [static; traced: where each walk ends, forced; every frame of the walks in the ordinary
fights, forced, and in a new game's, not forced]: every movement of an enemy, standing, walking, in a move or in a hit's
recoil, is made by it:

```
step += push; push *= 0.9                        # a boss effect script's push (below); otherwise 0
next = position + the step it made last frame    # the edges are tested one step ahead, with the old step
if walking (the ring) and length(next - turn centre) > walk:
    step = turn centre + walk * normalize(next - turn centre) - position; set ENEMY_FLAG_AT_LEASH
if length(next - battle centre) > battle radius:
    step = battle centre + (battle radius - 0.5) * normalize(next - battle centre) - position
PushEnemyOut(step)                               # below
position += step; remember the step
position = PollWorldCollision(position)          # the floor's height; walls only for a ground enemy that acts
if ENEMY_FLAG_SUNK: y -= 30
```

Because the edges are tested with the step before, an enemy can stand one step over an edge for a frame, and one that
comes to its ring at a slant keeps sliding along it ([MONSTERS.md](MONSTERS.md), "A walk does not always end in one
place"). The polls and their masks are in [MOVEMENT.md](MOVEMENT.md).

**Collision with other actors** (`PushEnemyOut`) [static; traced, forced: walks that another enemy stopped or turned
aside, in the ordinary fights]. The place the step would reach, p, is tested against Brian, then each enemy drawn in the
last frame, then each prop near (`gPropsNear`). Each is a circle in x and z: Brian's and an enemy's of its
`collisionScale` (the record's radius) times its scale, a prop's of twice its scale; p collides when it is nearer to the
centre than the two radii together. The first collision pushes p out along the line from that centre to the two radii's
distance, and the step is changed to reach it. Only one push acts in a frame. A spell's touch is a test of its own
([SPELLS.md](SPELLS.md), "How a spell travels"); Brian's push is `PushBrianOutOfEnemies` ([MOVEMENT.md](MOVEMENT.md)).

**An enemy between two others** is therefore not put clear of both. The one that is tested first pushes it to the two
radii's distance, the limit itself. If its animation gives it no step after that, the next frame asks about the same
place again, and the rounding of the single-precision sums decides whether a place on the limit still collides. While it
does, the other one is never asked: the enemy stays where it is and overlaps that one. When it does not, the other one
is asked, and pushes the enemy by as much as the two overlap. The Ghosts of map 28 stand like that in ordinary play:
their pack brings up to three, at places nearer to each other than their radii allow. [traced, forced: the packs of map
28 made three Ghosts, or three Jack-O'-Lanterns, pressed together. Each of their 144 moves was worked out from its start
alone, and the place in every frame, 7,501 in all, was the game's to the last bit. In 278 of those frames the enemy
rested on one neighbour's limit and overlapped the other. Had the game tested the other one first, one of them would
have stood 4.8 units away.]

**An enemy between another one and a wall** can be held there. The wall poll comes after the push and knows nothing of
it: it puts the enemy a tenth of a unit more than its radius from the wall ([MOVEMENT.md](MOVEMENT.md)), even where that
is back inside the other one. So where the other one leaves a gap to the wall that is narrower than the enemy, the enemy
cannot go round it on that side. The two pushes use up its step but for what carries it along the wall: it creeps on
there, and begins its move from farther off than its walk would have taken it. The other one, if it waits, gives way a
little: in its own step of the frame it is pushed off by as much as the wall put the two together. [traced, forced: a
Nightmare, 25 units wide, came up against a Magma Fish that left it 12 to 14 units to the wall. In the 96 frames of its
walk it crept 8 units along the wall, moved the fish by about 6, and began its move 70 units from Brian. Worked out from
the start of the walk, given where the fish stood, its place was the game's to within 0.13 units in every frame. Worked
out without the wall, it goes round the fish and comes to 43.]

**Root motion and turning** [static; traced, forced: the enemy's place in every frame of each move, and of the walks in
the ordinary fights]. `GetRootMotionOffset` asks `ApplyRootMotion` how far the animation's root has moved since it last
asked, in the model's own axes and times the enemy's scale ([PLAYER.md](PLAYER.md), "Root motion"), and turns that
movement m into a step on the ground by the enemy's yaw θ:

```
step = (m.x * cos θ + m.z * sin θ,  m.z * cos θ - m.x * sin θ)       # forward is (sin θ, cos θ)
```

The code reaches this through two changes of sign (`GetRootMotionOffset` negates x, `rotateCoordinatesByAngle` negates
it back). `TurnActorToward` turns the yaw by a twentieth of the angle left in each frame of the approach;
`CommitEnemyAIOption` turns it to face Brian at once.

**A move** (`CommitEnemyAIOption`, then `EnemyCastAttack` or `EnemyMeleeAttack`) [traced]. `CommitEnemyAIOption` ends
the turn for a spell move under `STATUS_SILENCE`. Otherwise it faces the enemy to Brian; sets the action
(`ENEMY_ACTION_CAST` or `ENEMY_ACTION_MELEE`), phase 0 and a timer of `cast_delay` frames (at least 1); and starts the
move's animation at rate 1, with `next_anim` (or the standing animation) to follow it. In a boss battle it also starts
the boss effect script named by the move's low byte. Then, frame by frame, where "moves" is a step of root motion
(`GetRootMotionOffset`, then `MoveEnemy` without the ring):

```
wind-up (the startup frames), cast_delay frames: moves if MOVE_WITH_ANIM_WINDUP
a spell: in the wind-up's last frame SpawnSpell(the move's spell, shot 0), and EndBattleTurn: Brian's turn can start
         in the next frame, with the spell still in flight. Then, moving if MOVE_WITH_ANIM_WINDUP or _AFTER:
           no next_anim: the rest of the animation, its frames - cast_delay (15 if that is not positive); then stand
           a next_anim:  hold frames of it (15 if not positive), then recover_anim's frames; then stand
a blow:  hold frames (the active frames), moving if either flag. In each, until the swing is resolved:
           if Brian is not ACTOR_NO_MELEE_HIT and his distance in x and z - his radius * scale < hit_range * scale:
               EnemyAgilityCheck: a hit (below) or his dodge; set ENEMY_FLAG_HIT_RESOLVED
         at the hold's end EndBattleTurn; then the recovery, always moving: without next_anim the animation's
         frames - cast_delay, counted from the hold's end, so it runs `hold` frames past the animation's own end;
         with one, recover_anim's frames (at least a frame either way); then stand
```

A spell's later shots come from the queue `SpawnSpell` opened, each from the place the enemy has in its frame. The
animation can end before its phase does: `AdvanceAnimation` then plays `next_anim` or the standing animation, and the
root of that one carries the enemy on for the rest of the phase, where the flags let it move. `CommitEnemyAIOption` sets
the move's animation during the update, while the same frame's `AdvanceAnimation` clears `ANIM_CHANGED` before the next
one. So the move's first step of root motion is measured from where the standing animation had left the root: an enemy
that sways begins the same move from a little nearer or farther ([MONSTERS.md](MONSTERS.md), "What a move does with the
enemy").

**The hit reaction** (`DamageEnemy`, then `EnemyKnockback`): the record's `hitAnim`, at rate 10 for a monster, so that
the reaction lasts its frames / 10 rounded down, and at rate 1 for a boss [static; traced, forced: a Goblin's recoil,
frame by frame]. The enemy is `ACTOR_BUSY` (and `ACTOR_NO_MELEE_HIT` after a hit flagged `HIT_NO_MELEE`), and the
animation's root moves it in every frame. At the end an enemy at 0 HP is removed (its experience and stone are added, as
the table above says); any other stands.

**A boss's push** (`UpdateBossEffectScript`) [static; traced, forced: the bosses' places in every frame of their moves]:
a step of a boss effect script with `BOSS_FX_PUSH` sets the boss's push to the stage's x and z, turned by the boss's
yaw. `MoveEnemy` adds the push to each step and keeps nine tenths of it for the next.

**The animations an enemy plays** [static: every writer and every value enumerated]. An enemy's or a boss's animation
changes only through `SetAnimation`, which sets it and the one to play after it, and `AdvanceAnimation`, which moves to
that one when the first ends. Their thirteen call sites for enemies and bosses take:
- 0: `SpawnEnemy`, `SpawnBoss`, an approach that ends without a move, a silenced move;
- 1: the approach's walk (`EnemyIdle`);
- the base record's `hitAnim` (`DamageEnemy`);
- the move's `anim`, with its `next_anim` after it and, once the hold ends, its `recover_anim`, the two only where
  `next_anim` is not -1 (`CommitEnemyAIOption`, `EnemyMeleeAttack`, `EnemyCastAttack`). The move is one of the record's
  first `aiOptionCount` options (`PickEnemyAIOption`).

Nothing else changes it:
- no other statement stores it, and no copy writes an enemy's or a boss's actor whole;
- no code stores into the fields these values come from (of a base record, only HP and MP change);
- every call of the two functions in the machine code is one of these sites, and none goes through a pointer;
- the code kept as assembly (the seven functions, the SDK, the boot entry) names none of this state.

Every monster record is spawned by some encounter and every boss is placed. So no code sets 149 of the 440 animations of
the 67 monster models (entry 2 in 64 of them, entry 4 in 63, and 22 others), or 2 of the 47 of the boss models (Beigis'
entries 7 and 8).
- **Most repeat an animation the game plays:** 124 of the 149 name a part table that a played entry of the same set uses
  (entries 2 and 4 usually repeat 1 and 3), so only 25 hold keyframes the game never plays.
- **The tables' ends:** in 12 models, 19 of them come after the last entry set, and only the table's structure says they
  are animations. The build keeps those raw (`src/actors/monster_data.h`, "Inferred lengths").
- **Two more are set but never shown** [static timing, not run]. Set 2's model 1 names 5 and 6 as the animations to
  follow its cast (9, 31 frames), but its recover animation replaces the cast after 23 frames (the delay of 22 and a
  hold of 1), before the cast ends. That holds while the enemy's logic and its drawing advance once each per frame.

A modified build can play any of them by naming it in a move or as a `hitAnim`, a change of data alone. Never set does
not mean removable: a move and a `hitAnim` name an animation by its index in the model's table, so removing an entry
renumbers every entry after it (entries 2 and 4 lie between played ones). A build or a port that leaves one out keeps
its slot. Quest 64's enemy code passes the same kinds of values (no constant 2 or 4).

**A melee hit** (`EnemyMeleeAttack`) [traced]. The test in the hold ("A move", above) rolls `EnemyAgilityCheck`, the
staff's formula with the enemy as the attacker.
- **A miss** is Brian's dodge (`StartBrianDodge`) and adds 1 to his `agiXP`.
- **A hit**:
  1. `CalcEnemyMeleeDamage` computes `atk * atkScale >> 4`.
  2. A critical when `getRandomNumber(32) == 0`: + half, and `ENEMY_FLAG_CRITICAL`, which becomes `HIT_CRITICAL`.
  3. `STATUS_SHRUNK` halves it.
  4. `DamageBrian(power, HIT_PHYSICAL | HIT_NO_MELEE (| HIT_CRITICAL))`.
  5. `STATUS_DRAIN` heals the enemy `((dealt + 3) >> 2) + 1`.

## Spells in flight and their effects

[traced] A spell lives in one of sixteen slots (`gSpellSlots`) for its lifetime. Each frame it is moved by its movement
kind and tested by its collision kind; a spell with more shots queues the others (`gSpellQueues`, four queues). When it
touches a target (`UpdateSpells`), the target is marked in the slot's hit mask, so each target is hit once. Then:
1. **The barrier**: if the target has `STATUS_SPELL_BARRIER` and the spell's target type is not `SPELL_TARGET_SELF`,
   nothing more happens: no roll and no effect.
2. **Accuracy** (`RollSpellAccuracy`): `SPELLSLOT_SURE` hits.
   - Otherwise it rolls `getRandomNumber(100) < hit_rate`, and on a target other than the caster also the agility roll:
     `RollStaffHit` on an enemy, `EnemyAgilityCheck` on Brian.
   - `gAccuracyResults` [1, 2, 0] gives 0 for a hit, 1 for a miss on the hit rate, 2 for a dodge; any non-zero result is
     a miss [traced: hits, dodges, a miss on the hit rate].
   - A spell on its own caster still rolls its hit rate [traced: the Escape spell].
   - A miss shows MISS on the caster's own target, or the enemy's MISS. A spell that misses Brian makes him dodge
     (`StartBrianDodge`), without the melee dodge's `agiXP`.
3. **The effect**, by `spell_type` (`gSpellEffectHandlers`): `SPELL_EFFECT_DAMAGE`, `_HEAL`, `_DRAIN_MP`, `_ESCAPE`,
   `_RETURN`, `_STATUS_ONLY`, `_EXIT`, `_INSTANT_KILL`, `_CURE`, `_DAMAGE_CURE` (below).
4. **Statuses**: for each of the twelve slots the spell's `effects[]` names, `RollStatus`; on success
   `RollStatusDuration` and the slot's applier (`gApplyStatusHandlers`) with the level `effects[]` gives. A status-only
   spell all of whose rolls fail shows MISS.
5. **The spell's end**: unless it pierces (`SPELL_PIERCES`), the spell ends at its first hit, the barrier's included.

**Where a spell starts and how it moves**: [SPELLS.md](SPELLS.md), "How a spell travels", has the algorithm: the slot
and the shot queue, the starting place (`originType`) and velocity, the steering, gravity and the ground, the three
tests of touch and the hit mask [static; checked frame by frame in arranged fights]. One example of what it means: Water
Pillar (water 0, target "the first enemy") starts in front of Brian, his radius × his scale plus the spell's radius
away, and stays there (`SPELL_MOVE_STAYS`, set on the ground), so it reaches only an enemy right in front of him. In
three traced runs Water Pillar cast at enemies 50 or more units away never hit.

A spell meets the room only through the floor: its polls (`POLL_MASK_OBJECTS`) are read for their height alone, so a
spell passes through walls [static]. **A spell's reach is not the AI's range.** Nothing ties a move's `max_range` to the
distance its spell covers. Set 0's monster 4, the Bumbershoot, picks Fire Ball Lv1 from up to 80.5 units, centre to
centre, and its shot, which lives 9 updates, reaches a standing Brian from 68.1 at the most [static; traced 0.4 units to
each side of that, forced]. [SPELLS.md](SPELLS.md) has how far each spell reaches, and [MONSTERS.md](MONSTERS.md) the 25
of the enemies' 128 moves that are picked at some distances from which they cannot touch a Brian who stands still. Not
shown to be a defect.

**Spell power** (`CalcSpellPower`) [traced]:
1. The level is the enemy's record `atk`, or, for Brian, his spirits in the spell's element plus a sixteenth of the
   opposed element's and an eighth of each of the other two (`gElementPowerOrder`).
2. `power = (f32)(def->power * 0.02)` and `step = power * 0.2`.
3. Then, level times: `power += step; step *= 1.03`, in single precision with 1.03 a double.
4. The result is truncated.

**`SPELL_EFFECT_DAMAGE`** (`SpellEffect_Damage`) [traced]: the power, halved by the caster's `STATUS_SHRUNK`.
- **On an enemy**: a critical only when Brian has fire at 50 (`PLAYER_AT_50(ELEMENT_FIRE)`), on
  `getRandomNumber(32) == 0` (4 with all four at 50): `+ (power + 1) >> 1` and `HIT_CRITICAL`. Then
  `DamageEnemy(power, element = the spell's path[0], flags = SpellDef.flags | critical)`, and `MPXP` + 1 when it returns
  non-zero (a target already at 0 HP included, as for the staff).
- **On Brian** (an enemy's spell): the critical roll always (`getRandomNumber(32)`), then `DamageBrian`.

**The other effects** [traced: heal, drain; observed: escape; static: the rest]:
- `SPELL_EFFECT_HEAL`:
  - on Brian `(spirits[element] >> 1) + maxHP * power / 100`, plus `getRandomNumber(heal >> 2)`; applied (and
    `MPXP` + 1) only when he is below his maximum, though the roll is drawn either way;
  - on an enemy `maxHP * power / 100` plus the same roll.
- `SPELL_EFFECT_DRAIN_MP`: the target loses `(its MP * 11 + 63) >> 6`. Brian gains it, up to his maximum, only when he
  is below it (then `MPXP` + 1), but the enemy loses it either way. Enemies' MP starts at their record's `maxHP`, so the
  drain is worth the enemy's HP figure. The drain cast on Brian adds the MP to `gEnemies[6]` (`GetEnemyIndex` returns 6
  for Brian), past the table's six entries; no enemy casts the drain spell (see "What each side can cast").
- `SPELL_EFFECT_ESCAPE` (Brian's water spell 8, on himself):
  - on Brian outside a boss battle, `BATTLE_ESCAPED` and `MPXP` + 1 [observed: the battle ended escaped];
  - in a boss battle MISS;
  - its enemy branch (the enemy leaves, no experience) has no boss check, and no enemy casts the spell.
- `SPELL_EFFECT_INSTANT_KILL`:
  - outside a boss battle an enemy leaves at once, giving no experience (`MPXP` + 1);
  - a boss shows MISS;
  - on Brian `DamageBrian(currHP * 4)`; no enemy casts it.
- `SPELL_EFFECT_STATUS_ONLY`: on another target the hit reaction with no damage (`DamageEnemy(0, HIT_NO_MELEE)`,
  `MPXP` + 1, or `DamageBrian(0, HIT_NO_MELEE)`); on a self-target spell nothing.
- `SPELL_EFFECT_CURE`: only when the target has a status. It clears every status bit and puts `atkScale`, `def`, `agi`
  and `moveScale` back from the record (Brian's from his own stats, which share the record's layout). On Brian it adds
  `MPXP` + 1, whoever cast it. It does not put back a shrunk target's model scale: `CountDownStatuses` restores that
  only while the bit is set, so a shrunk target that is cured stays at half size for the rest of the battle. Brian's
  damage-and-cure spell (fire 12, on the first enemy) can reach that on an enemy he has shrunk [static: not run].
- `SPELL_EFFECT_DAMAGE_CURE`: the damage, then the cure, on the same target. Bosses 1 to 7 and two field monsters (set
  3's monster 10, set 4's monster 5) cast spells of this kind: they clear Brian's statuses as they hit him, and when he
  had any, the cure adds to his `MPXP`.
- `SPELL_EFFECT_RETURN` / `_EXIT`: the warps, where the map allows them.

## Damage

[traced] `DamageEnemy(index, damage, element, flags, attacker)` and `DamageBrian(power, flags, attacker)` share one
calculation. Their guards differ:
- `DamageEnemy` leaves a target already at 0 HP as it is and returns the incoming damage;
- `DamageBrian` does nothing only in `BRIAN_STATE_DEFEATED`. A hit while his last hit reaction plays, at 0 HP, still
  runs: the reaction restarts and `HPXP` and `defXP` grow;
- a hit of 0 damage starts only the hit reaction.

1. **Not physical** (`HIT_PHYSICAL` clear), **on an enemy only**: the element pair is `gElementMasks[target element]
   | gElementMasks[attack element]`, with the masks [1, 2, 4, 8, 16] for fire, earth, water, wind and none.
   - The same element (1, 2, 4, 8) halves the damage [traced].
   - An opposed pair, fire and water (5) or earth and wind (10), adds a quarter [traced, forced: the target record's
     element set for the case].
   - Anything else, `ELEMENT_NONE` included, changes nothing [traced].

   **Brian takes no element modifier**: `DamageBrian` has no pair rule [traced].
2. **Physical**: a hit from behind, with the attacker more than 135 degrees off the target's facing (by the game's own
   `Atan2`), adds a half [traced: at 3.142 rad].
3. `damage *= atk / (atk + def)`, with the attacker's battle `atk` and the target's `def`, in single precision and
   truncated.
4. `damage += getRandomNumber((u32)(sqrtf(damage) * 0.75 + 1.0))`, then at least 1 [traced: ranges 2 to 10]. This is the
   function's only random draw.
5. HP falls, floored at 0. The returned damage is the whole amount, even when the target had less HP left.
   `STATUS_MP_ABSORB` adds the damage to the target's MP, capped at its maximum. An enemy's maximum is its record's
   `maxMP`, 0, so its MP becomes 0.
6. **The hit reaction** [traced: an enemy's action, `ACTOR_BUSY` and `ACTOR_NO_MELEE_HIT`, and Brian's state; his flags
   and the lengths static]:
   - an enemy's is `ENEMY_ACTION_HIT`, played at full length for a boss and at a tenth for a field enemy. At its end an
     enemy above 0 HP returns to `ENEMY_ACTION_IDLE` with `ACTOR_BUSY` and `ACTOR_NO_MELEE_HIT` cleared, and one at 0 HP
     dies [traced]. Brian's is `BRIAN_STATE_HIT`;
   - `HIT_NO_MELEE` makes the target `ACTOR_NO_MELEE_HIT` while it reacts;
   - `HIT_PHYSICAL` plays the hit sound, and `HIT_CRITICAL` shows the critical number style.
7. Brian, when damaged: `HPXP` + 1 and `defXP` + 1 [traced].

The flags share one bit space. A spell passes its `SpellDef.flags` as the flags, so `SPELL_PIERCES` (4) arrives as
`HIT_NO_MELEE`, and the bits 0x10 and 0x20 (set on some spells) arrive unread.

## Statuses

`ActorStats.statusFlags` holds one bit per slot (`1 << slot`); `statusTimers[slot]` counts the bearer's turns:
`EndBattleTurn` first counts its actor's statuses down. A status Brian casts on himself lands during his casting turn,
whose end then counts it, so it lasts one turn less than its timer; an enemy's spell on itself lands after its turn has
ended (its turn ends at the cast), so it lasts its whole timer [static]. Not shown to be a defect.
- **`RollStatus`** [traced]:
  - sure for `SPELLSLOT_SURE` and for a spell whose target type is `SPELL_TARGET_SELF`;
  - an enemy's spell: `getRandomNumber(64) < gStatusChances[slot]`;
  - Brian's: `getRandomNumber(32)` (28 with wind at 50) `<` the chance.
- **The chances**: `gStatusChances` is 24 for every slot but 3 and 6, which have 16. That is 75% and 50% for Brian (86%
  and 57% with wind at 50), and 37.5% and 25% for an enemy.
- **`RollStatusDuration`** [traced]: on another target `getRandomNumber(3) + 2` turns, on oneself
  `getRandomNumber(5) + 3` (the tables `gStatusDurationOther` and `gStatusDurationSelf` hold 3 and 5 for every slot).
- **`CountDownStatuses`** runs at the bearer's `EndBattleTurn`: a status whose timer reaches 0 is cleared, and its stat
  or flag is put back [traced: the bits and timers; atkScale, the movement scale and the model scale put back. The
  traced defence and busy-flag cases could not tell, the value being the record's already; agility's return ran only on
  Brian, whose record the trace does not hold. Those three: static].

| Slot | Constant | Effect (the applier; its readers) | In a boss battle | When it runs out |
|---|---|---|---|---|
| 0 | `STATUS_SHRUNK` | half model scale; the bearer's staff, melee and spell damage halved | MISS | scale back |
| 1 | `STATUS_DRAIN` | the bearer's staff and melee hits heal it a quarter of the damage, plus one | applies | |
| 2 | `STATUS_ATTACK_UP` | `atkScale` 0x18 (`ATTACK_UP_X1_5`) or 0x20 (`ATTACK_UP_X2`) | applies | 0x10 |
| 3 | `STATUS_IMMOBILE` | an enemy's turns end at once (`EnemyIdle` tests the bit) [traced]; Brian cannot move (`BrianFieldMovement` zeroes his stick) but can still cast, swing at an enemy in reach, use an item or pass [traced: staff swings while immobile]. The applier also sets `ACTOR_BUSY`, which the end of the hit reaction the spell starts clears (`EnemyKnockback`, or `BrianState_KnockedDown` for Brian, whom `UpdateBrianGrowth` then keeps clear while he stands or walks) [traced: an enemy] | MISS | the busy flag cleared, for Brian also one his own action had set [traced] |
| 4 | `STATUS_MOVE_SCALE` | `moveScale` 0.5 or 2.0 (`MOVE_SCALE_X0_5`, `_X2`) | applies | 1.0 |
| 5 | `STATUS_AGILITY_SCALE` | agility × 2, × 4 or ÷ 2 (`AGILITY_SCALE_X2`, `_X4`, `_X0_5`) | applies | the record's |
| 6 | `STATUS_SILENCE` | no spells | MISS | |
| 7 | `STATUS_REVEALED` | the monster card shows HP, defence, attack, agility and element | applies | |
| 8 | `STATUS_SPELL_BARRIER` | another's spell makes no roll and has no effect on it, though one that does not pierce still ends there; a self-target spell is not stopped | applies | |
| 9 | `STATUS_MP_ABSORB` | damage taken is added to MP | applies | |
| 10 | `STATUS_DEFENCE_SCALE` | defence ÷ 2, × 0.75, × 1.5 or × 2 (`DEFENCE_SCALE_X0_5`, `_X0_75`, `_X1_5`, `_X2`) | applies | the record's |
| 11 | `STATUS_SLOT11` | its applier sets the bit; nothing reads it, and no spell's effects name it | | |

Every applier but slot 11's was run with its effect checked [traced; slots 3 and 4 forced].

## How a battle ends

- **Won** [observed: the end; traced: the drop roll, `OnBossDefeated`; static: the rewards and the discard]:
  `StepBattleRound` sets `BATTLE_WON`. It does so 20 frames after Brian's turn and once the enemy whose turn was last is
  no longer busy, whatever the others are doing, and then removes them all (`ClearEnemies`). An enemy felled by the same
  cast whose hit reaction is not over by then is gone before `EnemyKnockback` has added its experience and stone, and
  they are lost [static: not run].
  1. In a boss battle it sets the boss's story flag (`SetStoryFlag(gBattleBoss - 1)`) and runs `OnBossDefeated`.
  2. It rolls the drop (`RollItemDrop`): a boss always rolls; otherwise the roll is `getRandomNumber(4) == 0` (3 with
     earth at 50). The item is the drop of a random member of the group (`getRandomNumber(gTurnCount)`, those already
     defeated included), and 0xFF means none.
  3. The next `UpdateBrian`:
     - adds `gBattleExp` and `gBattleStone` to Brian's;
     - discards the drop if he already holds three of that item, or 141 items in all;
     - clears his statuses and plays the victory (`BRIAN_STATE_VICTORY`), which turns him back to his heading from
       before the battle and restarts the field music.
  4. `UpdateBrianGrowth` then gives the drop (its message, `AddItemToInventory`).
- **Escaped** [observed]: leaving the circle (not in a boss battle) or the Escape spell. His statuses are cleared and
  there are no rewards.
- **Defeated** [static; the killing hit traced]: when his hit reaction ends at 0 HP:
  - `BRIAN_STATE_DEFEATED` for 230 frames, statuses cleared;
  - music 0x1E and `GAME_STATE_MAP_CHANGE | GAME_STATE_RESPAWN`;
  - the warp to his last save point (`gSavedMap`, `gSavedSubmap`, `gSavedEntrance`).
- **A boss** (`OnBossDefeated`) [traced: boss 5]:
  - bosses 0 to 6 raise Brian's maximum HP by 10, 10, 15, 20, 20, 25, 25 and his maximum MP by 5, 5, 5, 10, 10, 15, 15
    (`gBossHpBonus`, `gBossMpBonus`), each capped at 500, and refill both;
  - Mammon (boss 7) shows its last words and starts the ending instead;
  - the story flag keeps a defeated boss from loading again.

## Growth

Brian has four counters (`BrianData1`):
- `HPXP` grows when a staff swing's hit roll succeeds, and when he takes damage.
- `defXP` grows when he takes damage.
- `MPXP` grows when one of his spells has an effect: each hit `DamageEnemy` returns non-zero for, a heal or MP drain
  that adds, an escape, a warp, a status-only hit on an enemy, an instant kill. It also grows when a cure clears
  statuses on him, whoever cast it (an enemy's damage-and-cure included).
- `agiXP` grows when he dodges a melee attack (not a spell), per 800 units of steps out of battle in a submap with
  encounters (1,500 elsewhere; the encounter roll's steps: a wall counts), and per 35 units of `CountBattleAgility`
  [traced]. That counts, at the end of each battle turn, how far he stands from where the turn began, carried over from
  turn to turn.

`UpdateBrianGrowth` runs on each frame Brian stands, walks or runs, in a battle or out of one: its only caller is
`BrianFieldMovement`, the handler of states 0 to 2. It also clears his `ACTOR_BUSY` there unless a message or the spirit
window is open. [traced, forced: each counter set at its threshold and one below, with and without the element-at-50
bits]
- a counter at `gXPTable[level]` or more gives one point and spends the threshold. For HP and MP the point goes to the
  maximum and the current value; agility and defence get one point each;
- each stat grows at most one point a frame, and its level counter stops at 54 (later points use the 54th threshold);
- HP and MP stop at 500, agility and defence at 255, and a stat at its cap has its counter zeroed;
- MP needs four times the table (three times with water at 50); agility and defence need 0.8 of it with wind and earth
  at 50 respectively.

**Spirit levels come from experience**: `exp` at `gSpiritExpTable[level]` or more gives a level (to 98, where experience
stops) and opens the spirit window (`GAME_STATE_SPIRIT_WINDOW`), in which Brian adds one spirit to an element
(`SpiritGainWindow`). An element reaching 50 sets `PLAYER_AT_50(element)`, and all four set `PLAYER_ALL_AT_50`. Outside
a battle his MP also returns while below its maximum, 1 per 60 units of the same steps (pressing into a wall at full
stick: 1 MP about every 150 frames).

## What differs in a boss battle

[traced: the start, the radius, the movement bound, the first turn, the defeat bonus; static: the rest]
- Brian acts first. The battle centres on the boss, with the boss's own radius. Boss 6, Beigis, is the exception: his
  centres on the room's origin, and he is set down there as it begins (`StartScriptedBattle`), 43 units from where he
  stood.
- Brian cannot leave the circle, and the Escape spell misses.
- The instant kill misses, and `STATUS_SHRUNK`, `STATUS_IMMOBILE` and `STATUS_SILENCE` miss everyone, Brian included.
- The drop always rolls; the record's drop may be none.
- Hit reactions play at full length.
- The boss walks 0.4 units a frame toward Brian instead of by root motion, and its moves run the boss effect scripts
  (`StartBossEffectScript`: effects, pushes, camera shakes).
- Its movement bound comes from the square root of its agility.
- A push from an effect script carries the boss up to ten times its own length, because `MoveEnemy` adds it to each step
  and keeps nine tenths of it. So Solvaring's punch and Beigis's beam drive them back by up to 20 units, and Sylph's
  laser by up to 10 [observed, in arranged fights: 18 to 19, 16 to 19 and 9 by the time the turn had passed].
- Mammon (`gBossBaseData[7]`) stands 30 units lower (`ENEMY_FLAG_SUNK`), carries `ACTOR_IS_LAST_BOSS` in its
  `actorFlags` and chooses its moves at random (`MONSTER_AI_RANDOM`).
- **Mammon has to have a floor under him.** `MoveEnemy` sets his height to what the floor poll gives, less 30, in every
  frame. Where there is no floor the poll gives back his own height, so he sinks 30 units a frame. After some 1,100
  frames he is below -32,768, which a matrix of the console cannot hold, and drawing him stops the game with a
  floating-point exception in `guMtxF2L` [observed, by force: he was set down 80 units behind his place]. His room's
  floor ends 50 units straight behind him, and 42 units from his place where it is nearest (map 34, room 10). Nothing in
  the original game is known to take him there [static]: his hit reaction leaves him where he was, none of his moves or
  effect scripts carries him, and he never walks, because every one of his ranges covers the whole circle. A change that
  makes him walk, pushes him or moves his place has to keep him on the floor.

## The data a battle reads

| Data | Where | Reader |
|---|---|---|
| monster records (`MonsterBaseData`: HP, agility, defence, attack, element, experience, stone, drop, AI options) | the monster sets (`src/actors/monster_data.h`) | `SpawnEnemy`, the AI, the damage |
| AI options (`EnemyAIOption`) | the monster sets | `PickEnemyAIOption`, `CommitEnemyAIOption`, `EnemyMeleeAttack` |
| boss records `gBossBaseData`, names, talk radii, scene names | the resident bank, typed (`src/actors/boss_tables.h`) | `SpawnBoss`, `IsNearBoss`, `StartBossScene`, `OnBossDefeated` |
| `gBossBattleRadii` (`src/battle/encounter.c`), `gBossHpBonus`, `gBossMpBonus` (`src/actors/boss.c`), by placement row | C data | the boss start, `OnBossDefeated` |
| encounter fight spots, zones, packs | each map's typed data ([MAPS.md](MAPS.md)) | the encounter functions |
| spells `gSpellDefs[element][index]` (the bosses' in a fifth row), `gSpellMpCosts` | the spell bank (`src/battle/spell_data.h`) | casting, `CalcSpellPower`, the effects |
| `gElementMasks` (`src/actors/npc_enemy.c`), `gElementPowerOrder`, `gAccuracyResults`, `gStatusChances`, `gStatusDurationOther`, `gStatusDurationSelf` (`src/battle/spells.c`) | C data | the damage, spell power, accuracy, statuses |
| `gXPTable`, `gSpiritExpTable` | `src/actors/player_tables.c` | `UpdateBrianGrowth`, the status page |
| `gStaffSpiritScale` | `src/actors/player.c` | `CalcStaffPower` |
| item records `gItemData`, `gWingData` | the resident bank, typed (`src/interface/interface_data.h`) | item use |
| Brian's animations by state | [PLAYER.md](PLAYER.md) | his battle states |

None of it loads at the battle's start. The area's monster set loads with the room (`ResetEnemies`, at every load of a
room with `SUBMAP_ENCOUNTERS`), the room's encounter data comes with the map file, and the spell bank and the resident
bank are resident; a battle's start loads only the battle music and Brian's animations as he needs them.

## What each side can cast

Read from the 67 monster records' AI options in the six monster sets (`assets/actors/monsters/shared/`) and the 8 boss
records' (`gBossBaseData`), against the spell table in the ROM [static]:
- **The enemies' moves**: 128 moves, 8 of them melee and 120 spells, naming 52 distinct spells. By effect:
  - damage 95;
  - status-only 11 (defence, agility, silence);
  - heal on themselves 4;
  - damage-and-cure 10: bosses 1 to 7, and set 3's monster 10 and set 4's monster 5.

  Three damage spells also roll immobile: water 5, water 6, and boss spell 11, whose immobile always misses because it
  is cast in a boss battle.
- **No enemy casts** drain, escape, return, exit, instant kill or cure. So the instant kill on Brian, the drain on Brian
  (with its `gEnemies[6]` write) and an enemy's escape are never reached in the original game.
- **Brian's spells** reach every effect kind.

## The random numbers

`getRandomNumber(n)` (`src/system/math.c`) is a linear congruential generator:
`gRandomSeed = gRandomSeed * 0x41C64E6D + 0x3039`, and the result is `(gRandomSeed >> 16) % n`.
- **The seed** starts at 0x9B0. Every call with n above 0 advances it, wherever it comes from, the battle intro's camera
  choices included.
- **What draws from it**: 48 call sites in main, each a direct call (no pointer to the function is taken, and no overlay
  calls it); `gRandomSeed` has no other reader or writer. 34 are in the game's logic: the battle's and the spells' rolls
  (some spells are also cast in the field: `SPELL_IN_FIELD`), the encounters, the drop, the battle intro's camera, and
  the spawns of the staff's hit effects and of the spells' sparkle bursts (`SpawnSparkleBurst`). 4 are in the NPCs'
  wandering (`UpdateNPCs`, `ResumeNpcAfterTalk`), 2 in `LoadMap` (at each room load, one draw for each flame model and
  one for each second dust, `MODEL_KIND_DUST_TIMER`, which no map of the original places), and 8 in the frame's drawing.
- **The frame's drawing draws from it.** `FieldLoop` runs the frame's logic and then `BuildFrame`, on the same thread,
  every frame; the ending's and the staff credits' loops build their frames the same way. In `BuildFrame`:
  - for the map models `DrawMapFrame` visits (`SortMapModels`: in a model set of one tile, all of them every frame; in a
    tiled one, those in the tiles around the camera): `UpdateSmokeSource` (`MODEL_KIND_SMOKE`) draws once for a model in
    front of the camera that the last frame's list did not hold, at most 8 a frame; `AddSpinningProp`
    (`MODEL_KIND_SPINNING`) once for a model the last frame's list did not hold, wherever the camera faces, at most 8 a
    frame. Two more sites, `UpdateDustEmitter` and `TickDustEmitter` (the two dust kinds), are never reached: no map of
    the original places those kinds ([MAPS.md](MAPS.md));
  - `UpdateSpiritSparkles` once each time a spirit not yet picked up ends its sparkle cycle;
  - `UpdateSparkleBursts` (from `UpdateEffects`) twice for each active burst, every other frame: the bursts that spells
    and kills queue (`QueueSparkleBurst`);
  - `DrawGlows` once for each active level-up glow while fewer than `EFFECT_MATRIX_LIMIT` (486) of the frame's matrices
    are taken.

  So how many numbers the drawing takes depends on where the camera is and faces, which effects and spirits are active,
  and how many matrices the frame took before the glows; every later draw, a battle's included, depends on what the
  frames before it drew.
- **`getRandomNumber(0)`** returns 0 and leaves the seed as it is. A battle reaches it: an enemy's heal too small to
  roll, such as set 0's monster 5 (13 HP; its heal of 2% is 0, so its roll is `getRandomNumber(0)`).
- **Determinism**: a battle's results follow from the seed and the order of the calls, so the same inputs from the same
  seed give the same battle [traced: every traced draw equals this generator run from the seed before it]. The inputs
  include what the frames before it drew (above).

## Changing the battle

- **The damage formula** is written twice, in `DamageEnemy` (`src/actors/npc_enemy.c`) and `DamageBrian`
  (`src/actors/player.c`): change both for a symmetric rule. The element pair rule is in `DamageEnemy` only.
- **Criticals**: the `getRandomNumber(32)` in `CalcStaffPower`, `CalcEnemyMeleeDamage` and `SpellEffect_Damage`.
- **Hit chance**: `RollStaffHit` and `EnemyAgilityCheck` (the same formula), and a spell's `hit_rate`.
- **Turn order and the first turn**: `SortTurnOrder`, `RollRandomEncounter` and `StartScriptedBattle`; the hand-over is
  in `EndBattleTurn`.
- **The encounter rate**: the 50-unit step and the 50-in-2,000 growth in `RollRandomEncounter`.
- **Growth**: `gXPTable` and `gSpiritExpTable` (`src/actors/player_tables.c`), the multipliers in `UpdateBrianGrowth`,
  and the counters where they are incremented.
- **Status chances and durations, the element masks and the accuracy results** are C data: `gStatusChances`,
  `gStatusDurationOther`, `gStatusDurationSelf`, `gAccuracyResults` and `gElementPowerOrder` in `src/battle/spells.c`,
  `gElementMasks` in `src/actors/npc_enemy.c`; the bosses' HP and MP bonuses in `src/actors/boss.c` and their battle
  radii in `src/battle/encounter.c`. Edit the values in place; a modified build is checked as [ASSETS.md](ASSETS.md)
  describes.
- **Monster, spell and encounter data** are typed sources (the monster sets, the spell bank, the maps). What each of
  their fields moves, besides what its name says, is in [MONSTERS.md](MONSTERS.md), "Changing a monster",
  [SPELLS.md](SPELLS.md), "Changing a spell", and [MAPS.md](MAPS.md), "Changing a map".

### Limits a change must respect

- **The status slots** are `STATUS_SLOT_COUNT` (12, `src/battle/battle_types.h`): a spell record's `effects[]`, the four
  tables a slot indexes (`gStatusChances`, `gStatusDurationOther`, `gStatusDurationSelf`, `gApplyStatusHandlers`) and
  the two loops over them (`UpdateSpells`, `CountDownStatuses`) follow it. The compiler refuses a table with more rows
  than it, and `tools/check_decls.py` one with fewer (the compiler would fill the missing rows with zeros: a missing
  handler would be called as NULL). A thirteenth slot also changes the spell records' layout (0x44 bytes each, the spell
  bank's), and needs a status bit and a timer: an actor's `statusFlags` has 16 bits and it has 16 `statusTimers`, so 16
  slots at most.
- **The boss rows** are `BOSS_COUNT` (8, `src/actors/actor_types.h`): the placement rows (`gBossPlacements`) and the
  main tables a row indexes (`gBossHpBonus`, `gBossMpBonus`, `gBossBattleRadii`) follow it. The resident bank's tables a
  row indexes are generated records with 8 rows each, the base records `SpawnBoss` reads (`gBossBaseData`), the talk
  radii (`gBossTalkRadii`), the camera setups (`gBossCameraSetups`) and the scene names (`gBossSceneNames`): a ninth row
  needs a record in each. A row's defeat is a bit of `gStoryFlags` (4 bytes, 32 rows), but a save keeps only
  `gStoryFlags[0]`: a ninth row's defeat would not survive a load. `LAST_BOSS` (row 7) leads to the ending, and its
  bonuses are never read.
- **The spell handlers** (`gSpellOriginHandlers` and the rest, `src/battle/spells.c`) are indexed by a spell record's
  16-bit fields with no bound check: a new kind is a function and a row, and a record that names a row past the table's
  end calls what lies after it.
- **The enemies** in a battle are six at most (`gEnemies[6]`), and nothing checks it: `CreateEncounter` adds each spawn
  entry's `base_count` and `getRandomNumber(count_variance + 1)` enemies with no bound, so a pack that can reach a
  seventh writes past the table.
- **The elements** are five (`ELEMENT_FIRE` to `ELEMENT_NONE`): `gElementMasks` gives each one bit, and the pair rule
  ORs two.
- **The rest of the battle path's capacities**, none checked by the code (the original's data at most, counted over
  every room [static]):
  - a zone's packs: `EncounterZone.encounters[8]`, the count then 7 packs (7, in seven zones: map 5 room 0's zone 2,
    zone 0 of room 0 in maps 28 and 31, and map 33 room 0's four); a larger count reads the next zone's corners as
    packs;
  - a pack's enemy types: 7, `CreateEncounter`'s stack array `spawn_info` (written, never read), and 8 group heads
    (`gEnemyGroupHeads`, the count after them) (4); an eighth type writes past the array into the function's frame;
  - a pack's positions: one per enemy, from `position_index` in the set's first list (6 at most); maps 28 and 29 read
    past that list's 4 entries into the next one (6 and 5 positions), which holds only because the two lie together in
    the map file;
  - an enemy's AI options: `PickEnemyAIOption` sorts them in a stack array of 5 (3); and with no option
    (`aiOptionCount` 0) its sort runs over the whole unsigned range;
  - the spells: four queues, `SpawnSpell` taking the first free of the first three or else the fourth, busy or not;
    sixteen slots, the first free of the first fifteen or else the sixteenth, busy or not: a spell then loses its
    remaining shots, or a projectile vanishes. One cast holds one queue and at most 14 slots (Earth 1/8 boosted, Brian
    with all four at 50: a queued shot spawns in the frame its timer runs out, before the slots update; 15 if its rocks
    land on their last frame); most casts hold 10 or fewer. `AnySpellActive` counts the slots, not the queues. So Brian
    can act between two shots of one cast when none is in the air (Nepty's spell leaves him such a frame, "Turns"). And
    a boosted cast whose shots are still queued as his turn ends can overlap the next enemy's cast: a path the code
    allows, not run here. The worst totals found stay within the 16 slots and the 4 queues [static];
  - rooms flagged for encounters where no battle can start: map 34's rooms 6 and 9 (one zone each, with no pack list or
    circle) and map 19's rooms 0 and 1 (the map has no encounter list: `InitEncounters` leaves the zones NULL); the
    area's monster set still loads with the room.

**A changed rule table and boss row, demonstrated**: a build from this source with two of the battle's tables changed as
data, together with an added sign row ([MAPS.md](MAPS.md)): the revealed status lasts `rand(6) + 2` turns on another
target (`gStatusDurationOther[7]`, was 3: `rand(3) + 2`), and boss row 5 (Guilty) has an arena radius of 160
(`gBossBattleRadii`, was 100) and bonuses of 100 HP and 60 MP (`gBossHpBonus`, `gBossMpBonus`, were 25 and 15). The four
values change in place, so nothing moves for them; what the sign row moved, and the checks the tools make, are in
[MAPS.md](MAPS.md).
- **The rule, in battle**: the revealed status's duration roll on an enemy ranged over 6 (the original build: 3). Made
  to return 5 mod its range (the top of ranges 3 and 6), it set the status's timer to 7 turns, which the original's rule
  cannot give (its roll returned 2 of 3: 4 turns). The three other statuses rolled and timed as in the original build
  [traced; the trace forces its way there: the warp to map 2, an encounter, Brian's spirits, HP and MP, the enemies' HP
  held at 200, each status roll made to succeed and each duration roll to return 5 mod its range].
- **The boss row, in battle**: the battle with Guilty began with an arena radius of 160.0 (the original build: 100.0).
  Its defeat (`OnBossDefeated` with row 5) raised Brian's maximum HP from 300 to 400 and his maximum MP from 15 to 75
  (the original build: to 325 and 30) [traced; the trace forces its way there: the first five bosses' story flags, the
  warp to Guilty's room, Brian's HP 300 and defence 150, the boss's HP 1 before a staff swing].

**A changed rule, demonstrated**: a build from this source with `DamageEnemy`'s pair rule changed, the same element
dealing three quarters (`damage -= damage >> 2`) and the opposed element half again (`damage += damage >> 1`).
- **What moved**: the function grew 8 bytes, so the functions after it in its unit moved 8. The unit's code grew 16 (it
  is padded to 16), so everything after it in main moved 16: code, data and .bss. The ROM grew 16 bytes, to 16,777,232.
- **The checks the tools make all passed**:
  - 1,968 symbols follow their input sections; 68 lie outside any input section and are not checked;
  - every word in the binary pieces equal to a main symbol follows;
  - the names, and the ROM offsets built in code with lui + addiu, that point after main all follow; 72 other constants
    in that range (lui + ori, or a load or store base) are not counted;
  - the boss files' table follows;
  - the ROM diff explains every changed byte.

  Words in binary data that might hold a ROM offset cannot be classified by value, as for every earlier changed build.
  The changed ROM played two traced battles normally.
- **In battle**: every same-element and opposed hit dealt what the changed rule gives, and every other hit what both
  rules give [traced]. The original rule's calculation fails on exactly the changed hits.

The byte-identical build stays the reference: a changed build has its own checks.

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- The generator and the order of its calls decide every result. Any change to what calls `getRandomNumber` changes later
  battles, the presentation's calls included (the battle intro's camera, an enemy's first animation frame at spawn) and
  the frame's drawing (above: the map's effects, the spirits' sparkles, the bursts of spells and kills, the glows within
  `EFFECT_MATRIX_LIMIT`). A port that keeps this generator, its rule that `getRandomNumber(0)` leaves the seed alone,
  and the call order, the drawing's calls included, frame for frame, reproduces the original's battles from the same
  seed. One that calls the drawing more or less often than once a step, culls otherwise, or takes the frame's matrices
  otherwise, does not. Pictures mixed between two finished steps change nothing here, as long as the game itself is
  called once a step ([VIEW.md](VIEW.md#for-a-port), "Higher frame rates").
- The arithmetic is single precision with double constants (`* 0.75`, `* 1.03`, `0.2857`, `3.846`), and u16 values wrap.
  Its rounding shows where an enemy stands between two others ([What the enemies do](#what-the-enemies-do), "An enemy
  between two others"). A port that keeps wider results between two operations, or whose compiler joins a multiplication
  and the addition after it into one operation, can have that enemy stand units away from the original's place. The sums
  of an enemy's move are restated in their order, the SDK's `sinf` and `cosf` included, in `tools/combat.py`
  (`path_in_fight`).
- `GetEnemyIndex` returns 6 for Brian. `SpellEffect_DrainMP`'s branch for a drain cast on Brian writes `gEnemies[6]`,
  past the table; the original never reaches it.
- `ENEMY_ACTION_FACE` and `STATUS_SLOT11` are never reached, and `BATTLE_NO_ENCOUNTERS` is never set.

## How this was checked

**The method**: the original ROM ran in the ares emulator with breakpoints on the battle functions. For each call the
trace recorded:
- the arguments and the values the call read;
- every random draw made while it ran, with its range, call site and the seed before and after;
- what it returned and changed.

A model of the formulas above, written independently from this source, computed each call's result from those inputs and
its own draws. Each draw's range was checked against the model's and each draw against the generator, and the result was
compared with the call's.

**The original ROM**: twelve traced runs and 1,503 calls checked, with no mismatch.
- **Not counted as checked**: 615 records, a kind with no model (the escape, a battle's end, spawning) or a run older
  than a check's context, and every frame of a hit reaction that is neither a death nor its end.
- **Forced**: 41 calls had their entry forced (a seed, a growth counter). The runs' set-ups are in each run's log:
  Brian's stats and position, an enemy's HP kept up, and a target record's element for the element pairs.
- **The runs**: random battles on two fields; a boss battle won and one lost; forced cases for the staff critical, the
  growth thresholds, every status slot that has an effect, the element pairs and the drop roll.

| Kind | Cases run (calls) |
|---|---|
| `DamageEnemy` (58) | the same element 8, the opposed element 4 (forced elements), unrelated elements 17, physical from the front 11 and from behind 1, a hit that kills 20, no damage (the reaction only) 15, a target already at 0 HP 2; each with its hit reaction |
| `DamageBrian` (96) | a spell 94 (a critical and the killing hit among them), a melee hit 2; each with his hit state |
| `RollSpellAccuracy` (182) | hit after the agility roll 142, dodged 27, hit on the caster itself 12, a miss on the hit rate 1 |
| `RollStaffHit` (70), `EnemyAgilityCheck` (116) | hits 60 and 96, misses 10 and 20 |
| `CalcStaffPower` (12) | no spirit over a quarter 6, one 2, two 1, three 3, a critical 1 |
| `CalcSpellPower`, `SpellEffect_Damage` | 125 each, Brian's spells of every element and the enemies' |
| `RollStatus` (36), `RollStatusDuration` (20) | Brian's spell 15, an enemy's 12, sure 9; on another 11, on itself 9 |
| status appliers | slots 0 to 10, each with its effect |
| `EndBattleTurn` (219) | after Brian's turn 97, after an enemy's 122, statuses running out 11, no enemy left to act 6 |
| `EnemyKnockback` (56) | a death 20 (experience, stone, the count), the reaction's end 36 |
| `PickEnemyAIOption` (103), `CommitEnemyAIOption` (95) | the enemies' choices and commits |
| others | `CountBattleAgility` 122, `SortTurnOrder` 12, `CreateEncounter` 8, `RollItemDrop` 9, the battle start 4, `SpellEffect_Heal` 2, `SpellEffect_DrainMP` 2, `OnBossDefeated` 1, growth 14 |

**The changed build**: two runs and 254 calls checked under the changed rule, with no mismatch. Under the original rule
exactly the 10 changed hits (6 same-element, 4 opposed) fail, and every unrelated hit passes.

**Not run in these traces**: what is marked [static] above, including the defeat sequence after the killing hit and the
items that heal. The observation kit has since run an item spell's sure hit, the combo swing, Water Pillar's close hit
and every one of the monsters' moves ([OBSERVING.md](OBSERVING.md): `item_spells`, `staff_swings`, `brian_spells`,
`enemy_reach`).
