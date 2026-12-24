# Spells

[Documentation](README.md) · World and combat data

Brian can learn 60 spells, 15 for each element, and the eight bosses have 17 of their own. This page describes all 77:
what casting one takes, what it does, how it travels, how far it reaches, and which enemies and items cast it.

A spell's record does not contain a range. The range results from several values, such as speed, lifetime, size and
steering, combined by the code that moves the spell. The tables on this page therefore list the stored values separately
from their calculated effect in the game.

**Where to find the rest.** [BATTLE.md](BATTLE.md) has the rules every spell shares: turns, accuracy, damage, what each
status does. [MONSTERS.md](MONSTERS.md) has the enemies: which spells each casts, and from how far.
[EFFECTS.md](EFFECTS.md) has what a spell looks like.

**Where the numbers come from.**
- **Stored values** are read from the build's own records (`gSpellDefs`, `src/battle/spell_data.h`) by
  `tools/combat.py`, which writes the tables below.
- **Distances and frames** are worked out by the same tool: it steps each spell through the rules of
  `src/battle/spells.c`, frame by frame, at a target that stands still on level ground. They are distances between the
  two actors' centres. The game has been run to check them ("How this was checked", below).
- **Names** are the game's own, then the official English of Quest 64's US release ([WORLD.md](WORLD.md), "Names"). The
  bosses' spells have no name in the game. The US release's data holds a name for each that it never shows (`SOL_PANCH`,
  `NPT_TURN`); the labels in square brackets are this project's reading of those. The source's identifiers follow these
  names: 2.2 is `SPELL_HEALING_1`, 4.5 `SPELL_NEPTY_TURN` (`src/battle/spell_ids.h`).

A frame is one step of the game's logic. The field runs at most 30 a second ([VIEW.md](VIEW.md#the-frame)). A unit is
the game's own: Brian is 3.5 units in radius and 11.2 tall, and the circle of a random battle is 100 units in radius.

**On this page:** [How a spell travels](#how-a-spell-travels) · [Brian's spells](#brians-spells) · [How far each
reaches](#how-far-each-reaches) · [The bosses' spells](#the-bosses-spells) · [Who else casts Brian's
spells](#who-else-casts-brians-spells) · [Items that cast a spell](#items-that-cast-a-spell) · [Settings with no known
use](#settings-with-no-known-use) · [Changing a spell](#changing-a-spell) · [For a port](#for-a-port) · [How this was
checked](#how-this-was-checked) · [The data, for tools](#the-data-for-tools)

## How a spell travels

A spell in flight is a projectile: a position, a velocity, a collision radius and a lifetime in frames. `SpawnSpell`
creates it and `UpdateSpells` steps it once a frame, after the enemies and Brian have acted ([BATTLE.md](BATTLE.md),
"One frame"), so a shot is first updated in the frame it is cast: it moves then, or, if its record gives it a `delay`,
starts its wait. The record (`SpellDef`) chooses each part; the names of its values are in `src/battle/battle_types.h`.
What follows is read from `src/battle/spells.c`; the runs compared each shot's path and the frame it touches in with it
(`brian_spells`, `enemy_reach`, `boss_reach`: "How this was checked").

Positions are x and z on the ground and y up. An actor with yaw θ faces (sin θ, cos θ). An offset given in its own
frame, across and ahead, comes into the world through `rotateCoordinatesByAngle`: x = ahead · sin θ − across · cos θ, z
= ahead · cos θ + across · sin θ. Below, `rotate(θ, (across, ahead))` means that.

**Creating a shot** (`SpawnSpell(caster, spell, shot, flags)`):

```
slot = the first of the 16 slots not in use, or the last if all are       # gSpellSlots
slot.lifetime = def.lifetime;  slot.delay = def.delay
clear this slot's bit in every actor's hit mask                            # ClearHitMaskBit
if def.projectile_type == SPELL_MOVE_FLIES:                                # the starting velocity
    o = gSpellLaunchDirections[(def.launchDirection + shot) & 7]
    r = gSpellLaunchSpeeds[def.launchSpeed]                                 # 2, 3, 4, 6 or 7
    (vx, vz) = rotate(caster.yaw, (o.x * r, o.z * r))
    vy = 0 if def.gravity has SPELL_STARTS_LEVEL, else o.y * r             # o.y is 0.5 in every entry
    if the cast is boosted (SPELLSLOT_BOOSTED): lifetime += lifetime / 2
else:
    v = (0, 0, 0)
target = by def.target_type (below); if there is none, the slot is freed again
position = by def.originType (below)
if def.groundMode == SPELL_GROUND_FOLLOWS: y = the floor's height there
```

The eight entries of `gSpellLaunchDirections` point straight ahead, ahead at 45 degrees to either side, square to either
side, behind at 45 degrees to either side and straight behind, each about one unit long on the ground and half a unit
up. So a spell that flies leaves at about 1.1 times its launch speed (2, 3, 4, 6 or 7 units a frame), climbing, and the
shots of one spell fan out, each from the next entry.

**More shots.** The first shot of a spell with two `shots` or more opens one of four queues (`gSpellQueues`): `shots` −
1 more (twice as many when boosted), one every `shot_gap` + 1 frames. The queue's timer is counted down at the start of
`UpdateSpells`, so the second shot comes one frame sooner, in the frame of the cast itself when `shot_gap` is 0. Each
later shot is a whole `SpawnSpell` with the next `shot` number: it starts from where the caster is in that frame, turned
by its yaw in that frame.

**The target** (`target_type`, `gSpellTargetHandlers`), chosen as each shot is created:
- `SPELL_TARGET_FACING`: Brian, when an enemy casts it. Cast by Brian, the enemy whose bearing is nearest his yaw (or,
  with `SPELL_AIM_ALONG` in `SpellDef.flags`, nearest the spell's own starting direction).
- `SPELL_TARGET_FIRST_ENEMY`: Brian, when an enemy casts it; cast by Brian, the first enemy present in slot order.
- `SPELL_TARGET_SELF`: the caster.

**The starting place** (`originType`, `gSpellOriginHandlers`). Radius and height are the actor's record's, times its
scale. For a flying actor the heights count from the height it flies at (`flyY`) in place of its feet:

| `originType` | Handler | On the ground | Height |
|---|---|---|---|
| `SPELL_ORIGIN_FEET` | `SpellOrigin_Feet` | the caster's place | its feet (flying: `flyY` − its radius) |
| `SPELL_ORIGIN_MIDDLE` | `SpellOrigin_Middle` | the caster's place | its feet + half its height (flying: `flyY`) |
| `SPELL_ORIGIN_ABOVE` | `SpellOrigin_Above` | the caster's place | its feet + twice its height + the spell's radius (flying: `flyY` + its radius + the spell's) |
| `SPELL_ORIGIN_FRONT_MIDDLE` | `SpellOrigin_FrontMiddle` | its radius + the spell's radius ahead | as `_MIDDLE` |
| `SPELL_ORIGIN_FRONT_ABOVE` | `SpellOrigin_FrontAbove` | the same | as `_ABOVE` |
| `SPELL_ORIGIN_BEHIND_ABOVE` | `SpellOrigin_BehindAbove` | the spell's radius less its own ahead | as `_ABOVE` |
| `SPELL_ORIGIN_TARGET_FEET` | `SpellOrigin_TargetFeet` | the target's place | the target's feet (flying: `flyY` − its radius; Mammon: 100 × his scale up) |
| `SPELL_ORIGIN_RANDOM_ABOVE` | `SpellOrigin_RandomAbove` | 20 to 39 units away, in one of 16 directions, at random | as `_ABOVE` |
| `SPELL_ORIGIN_AHEAD_RIGHT` | `SpellOrigin_AheadRight` | D ahead and 1.5 D to its right, D being the distance to the target for an enemy and ten times the caster's radius for Brian | its feet (flying: `flyY` − its radius) |
| `SPELL_ORIGIN_HIGH_AHEAD` | `SpellOrigin_HighAhead` | 380 × its scale ahead | its feet + 380 × its scale |

**Each frame** (`UpdateSpells`):

```
for each queue with shots left: timer -= 1; if timer == 0: SpawnSpell(the next shot); timer = shot_gap + 1
for each slot in use:
    if delay > 0: delay -= 1; go on to the next slot          # waiting: no move, no test, no lifetime spent
    lifetime -= 1
    move it, by def.projectile_type                           # below
    actor = test it, by def.touchMode                          # below
    if actor:
        set this slot's bit in the actor's hit mask
        resolve the hit: the barrier, accuracy, the effect, statuses (BATTLE.md, "Spells in flight and their effects")
        if def.flags has SPELL_PIERCES: slot.flags |= SPELLSLOT_HIT     # it flies on, and steers no more
        else: lifetime = 0                                               # the spell ends
# a slot whose lifetime is 0 is free
```

**Moving: `SPELL_MOVE_FLIES`** (`SpellMove_Flies`), until it has landed:

```
if the spell has a target:
    if SPELLSLOT_HIT is set, or the target has gone: h = (0, 0, 0)
    else:
        aim = the target's middle: its feet + half its height (flying: its flyY)
        h = k * normalize(aim - p)              # k = gSpellHomingStrength[homing]: 0, 1, 2, 10, 10
    d = h + normalize(v)                        # the second term only while v is not zero
    v = 0.9 * v + s * normalize(d)              # s = gSpellSpeeds[speed]: 0.4, 0.5, 0.7, 1.0, 1.2
if def.gravity has SPELL_FALLS: v.y -= 0.3
p += v
if def.groundMode == SPELL_GROUND_LANDS and p.y < the floor's height:
    landed (SPELLSLOT_LANDED); lifetime = 8; v = (0, 0, 0)
if def.groundMode == SPELL_GROUND_FOLLOWS: p.y = the floor's height
```

So in each frame the velocity is damped by a tenth and an acceleration of fixed length s is added. Its direction blends
where the spell is going (weight 1) with where its target is (weight k, the steering strength). Without steering the
speed tends to s / (1 − 0.9), ten times the acceleration: 4 to 12 units a frame, whatever the spell started at. k = 0
flies straight on, 1 turns it half of the way, 10 nearly all of the way. But only the acceleration turns the spell,
while the velocity it turns can be ten times as long, so a fast spell comes round slowly and overshoots. Gravity takes
0.3 a frame from the vertical speed, after the acceleration. A spell that lands stops at the height it has. The floor's
height is `PollWorldCollision`'s alone, so walls are never met.

**Moving: `SPELL_MOVE_STAYS` and `SPELL_MOVE_STAYS_2`** (`SpellMove_Stays`, the same function for both). The spell
starts still and moves only up and down:

```
if def.gravity has SPELL_FALLS: v.y -= 0.3
p.y += v.y
if def.groundMode == SPELL_GROUND_LANDS and p.y < the floor's height:
    p.y = the floor's height; landed; lifetime = 8; v = (0, 0, 0)
if def.target_type == SPELL_TARGET_FACING and the target is not busy: p.x, p.z = the target's x, z
```

**Touching** (`touchMode`, `gSpellTouchHandlers`), once a frame after the move, at the place the frame ends at:
- **`SPELL_TOUCH_NEAR`** (`SpellTouch_Near`): a sphere test with the difference in height halved. Aimed at Brian (an
  enemy's spell), it touches him when length(dx, dy / 2, dz) is no more than its radius and his together, dy measured to
  his middle. Aimed at the enemies (Brian's spell), it tries every enemy present that this slot has not touched, in slot
  order, and touches the first for which that length is less than the two radii together: dy is measured to a ground
  enemy's middle and to a flying one's `flyY`, and is 0 for Mammon. One actor a frame at the most.
- **`SPELL_TOUCH_SURE`** (`SpellTouch_Sure`): no test of distance. It touches its target (Brian, or the enemy it was
  aimed at) unless this slot already has; after that, the last enemy in slot order that it has not touched. So a sure
  spell that pierces touches one more enemy each frame: the spells that "strike all".
- **`SPELL_TOUCH_LANDED`** (`SpellTouch_Landed`): `SPELL_TOUCH_NEAR`, once the spell has landed.

**One touch per shot.** Each slot owns one bit of every actor's hit mask (`gHitMaskBits`; `TestSpellHitMask`,
`SetSpellHitMask`). Taking the slot clears the bit for everyone, and a touch sets it on the actor touched. So a shot
touches an actor at most once; the shots of one spell are separate slots, and each can touch; and a shot that pierces
passes on, straight, and can touch others.

Five consequences are easy to miss:
- **Only the places at the ends of frames are tested.** There is no swept test, so a spell at 12 units a frame can pass
  over a small target between two of them (tunnelling).
- **A fast spell that steers hard swings wide.** Wind Cutter starts upwards and to the side. At a target more than about
  60 units off it has picked up so much speed that it goes past over the target's head, turns, and runs out of its 30
  frames on the way back. It can miss at 70 units what it hits at 50 and at 110. Where the gap lies depends on the
  target's size. For Brian it begins 54 to 65 units off, depending on who casts. A Goblin is nearly twice as wide, and
  its gap goes from 135 to 178.
- **A hit moves an enemy, so the rest of the cast meets it somewhere else.** `DamageEnemy` starts the enemy's hit
  animation, and the animation's root carries the enemy with it, frame by frame (`EnemyKnockback`, `MoveEnemy`). A
  Goblin goes back as much as 4.5 units in nine frames and most of the way forward again in the next ten (worked out
  from the animation, and measured in arranged fights). A later shot then touches a frame sooner or later than it would
  have. It can also go by where it would have touched, or touch where it would have gone by; both are about as common.
  From 71 units Fire Ball Lv3 hits a Goblin once, where all three shots would hit one that stood still. The tables below
  give the first touch, which this does not change. Brian is not moved by a hit (`BrianState_KnockedDown` holds him
  still), so all the shots of an enemy's cast meet him in one place.
- **A slope shifts the distances.** The tables are for level ground. A shot starts at its caster's height, so it comes
  to a target farther down from higher up, and can pass over it. The Wyvern's Fire Ball Lv2 touches a standing Brian
  from 31.6 units on; 33.6 units off it was seen to pass over one who stood 4.4 units lower.
- **Walls do not stop a spell.** Only the height of the ground is asked for.

The tables say how each spell gets to its target in one of these words:

| Word | What it means | In the record |
|---|---|---|
| flies | through the air, from near the caster | `SPELL_MOVE_FLIES`, `SPELL_GROUND_NONE` |
| lobbed | through the air, falling; it ends where it lands | `SPELL_MOVE_FLIES`, `SPELL_GROUND_LANDS` |
| rolls | over the ground | `SPELL_MOVE_FLIES`, `SPELL_GROUND_FOLLOWS` |
| stands | it stays where it started, for as long as it lives | `SPELL_MOVE_STAYS`, `SPELL_TOUCH_NEAR` |
| rains | it falls from above, round the caster | `SPELL_MOVE_STAYS`, `SPELL_GROUND_LANDS` |
| clings | it starts at the target's feet and stays there | `SPELL_MOVE_STAYS_2` |
| strikes | it touches its target at any distance | `SPELL_TOUCH_SURE` |
| strikes all | the same, for every enemy, one a frame | `SPELL_TOUCH_SURE`, `SPELL_PIERCES`, 8 frames to live |
| self | on the caster | `SPELL_TARGET_SELF` |

## Brian's spells

- **Buttons** are the C buttons in order; the first gives the element. The order of the second and third does not
  matter.
- **Spirits** is how many of the element's spirits he needs. **MP** follows from the number of presses.
- **Hit rate** is the record's `hit_rate`. A spell that touches still has to pass two rolls (`RollSpellAccuracy`): this
  one, out of a hundred, and then the target's agility, unless the target is the caster ([BATTLE.md](BATTLE.md)).
- **Power** is the stored value and, in brackets, what `CalcSpellPower` makes of it with just the spirits the spell
  needs and with 50 of its element, his other elements at 0. The target's defence, elements and a roll come after that
  ([BATTLE.md](BATTLE.md)). A healing spell gives that share of his maximum HP, and half his water spirits on top.

Silence stops him from casting any of them. The spells that shrink, hold, silence or remove an enemy always miss a boss.

### Fire

<!-- combat.py: fire -->
| Spell | Name | Buttons | Spirits | MP | Used in | What it does | Power | Hit rate | How it gets there |
|---|---|---|---|---|---|---|---|---|---|
| 0.0 | ファイアーボール Lv1 / Fire Ball Lv1 | ↑ | 1 | 1 | battle | damage | 240 (5, 113) | 100% | flies, turning |
| 0.1 | ファイアーボール Lv2 / Fire Ball Lv2 | ↑↑ | 4 | 2 | battle | damage | 190 (6, 89) | 100% | flies, turning |
| 0.2 | パワーロッド Lv1 / Power Staff Lv1 | ↑← | 7 | 2 | battle | attack x1.5 |  | 100% | self |
| 0.3 | ホーミングアロー Lv1 / Homing Arrow Lv1 | ↑→ | 10 | 2 | battle | damage | 50 (3, 23) | 100% | flies, turning hard |
| 0.4 | ホットスチーム Lv1 / Hot Steam Lv1 | ↑↓ | 13 | 2 | battle | damage | 320 (26, 150) | 100% | stands |
| 0.5 | ファイアーボール Lv3 / Fire Ball Lv3 | ↑↑↑ | 16 | 3 | battle | damage | 168 (16, 79) | 100% | flies, turning |
| 0.6 | コンプレッション / Compression | ↑↑→ | 19 | 3 | battle | half size |  | 75% | strikes |
| 0.7 | パワーロッド Lv2 / Power Staff Lv2 | ↑←← | 22 | 3 | battle | attack x2 |  | 100% | self |
| 0.8 | ファイアーピラー / Fire Pillar | ↑↑↓ | 24 | 3 | battle | damage | 390 (61, 183) | 100% | stands |
| 0.9 | ホーミングアロー Lv2 / Homing Arrow Lv2 | ↑→→ | 28 | 3 | battle | damage | 50 (9, 23) | 100% | flies, turning hard |
| 0.10 | ファイアーボム / Fire Bomb | ↑↑← | 30 | 3 | battle | damage | 320 (67, 150) | 100% | lobbed, touches only once landed |
| 0.11 | バンパイアタッチ / Vampire's Touch | ↑←↓ | 32 | 3 | battle | drains |  | 100% | self |
| 0.12 | マグマボール / Magma Ball | ↑←→ | 36 | 3 | battle | damage, then clears every status | 180 (49, 84) | 100% | rolls |
| 0.13 | エクスティンクション / Extinction | ↑↓→ | 40 | 3 | battle | removes the enemy |  | 60% | strikes |
| 0.14 | ホットスチーム Lv2 / Hot Steam Lv2 | ↑↓↓ | 44 | 3 | battle | damage | 330 (124, 155) | 100% | stands |
<!-- end -->

### Earth

<!-- combat.py: earth -->
| Spell | Name | Buttons | Spirits | MP | Used in | What it does | Power | Hit rate | How it gets there |
|---|---|---|---|---|---|---|---|---|---|
| 1.0 | ロック Lv1 / Rock Lv1 | ← | 1 | 1 | battle | damage | 290 (6, 136) | 100% | lobbed |
| 1.1 | ロック Lv2 / Rock Lv2 | ←← | 4 | 2 | battle | damage | 310 (11, 146) | 100% | lobbed |
| 1.2 | スピリットアーマー Lv1 / Spirit Armor Lv1 | ←↓ | 7 | 2 | battle | defence x1.5 |  | 90% | self |
| 1.3 | ローリングロック Lv1 / Rolling Rock Lv1 | ←↑ | 10 | 2 | battle | damage | 280 (18, 131) | 100% | rolls |
| 1.4 | ウィークネス Lv1 / Weakness Lv1 | ←→ | 13 | 2 | battle | defence x0.75 |  | 90% | strikes |
| 1.5 | ロック Lv3 / Rock Lv3 | ←←← | 16 | 3 | battle | damage | 320 (32, 150) | 100% | lobbed |
| 1.6 | マグネットロック / Magnet Rock | ←←↓ | 19 | 3 | battle | damage | 240 (28, 113) | 100% | clings |
| 1.7 | スピリットアーマー Lv2 / Spirit Armor Lv2 | ←↓↓ | 21 | 3 | battle | defence x2 |  | 90% | self |
| 1.8 | ロックコンボ / Avalanche | ←↑← | 24 | 3 | battle | damage | 460 (72, 216) | 100% | rains |
| 1.9 | コンフュージョンマジック / Confusion | ←↑↓ | 27 | 3 | battle | damage becomes MP |  | 90% | self |
| 1.10 | ウィークネスス Lv2 / Weakness Lv2 | ←↓→ | 31 | 3 | battle | defence halved |  | 90% | strikes |
| 1.11 | ロックシャワー / Rock Shower | ←←→ | 34 | 3 | battle | damage | 150 (37, 70) | 100% | stands |
| 1.12 | マジックバリア / Magic Barrier | ←↑→ | 36 | 3 | battle | spell barrier |  | 90% | self |
| 1.13 | ローリングロック Lv2 / Rolling Rock Lv2 | ←↑↑ | 39 | 3 | battle | damage | 280 (86, 131) | 100% | rolls |
| 1.14 | ワイドウィークネス / Weaken All | ←→→ | 43 | 3 | battle | defence x0.75 |  | 90% | strikes all |
<!-- end -->

### Water

<!-- combat.py: water -->
| Spell | Name | Buttons | Spirits | MP | Used in | What it does | Power | Hit rate | How it gets there |
|---|---|---|---|---|---|---|---|---|---|
| 2.0 | ウォーターピラー Lv1 / Water Pillar Lv1 | ↓ | 1 | 1 | battle | damage | 365 (8, 171) | 100% | stands |
| 2.1 | ウォーターピラー Lv2 / Water Pillar Lv2 | ↓↓ | 4 | 2 | battle | damage | 374 (13, 176) | 100% | stands |
| 2.2 | ヒーリング Lv1 / Healing Lv1 | ↓← | 7 | 2 | battle, field | heals | 2% | 100% | self |
| 2.3 | ソウルサーチ Lv1 / Soul Searcher Lv1 | ↓↑ | 10 | 2 | battle | shows its card in full |  | 100% | strikes |
| 2.4 | ウォーターピラー Lv3 / Water Pillar Lv3 | ↓↓↓ | 13 | 3 | battle | damage | 382 (31, 179) | 100% | stands |
| 2.5 | アイスガス / Ice Wall | ↓←↓ | 15 | 3 | battle | damage, immobile | 280 (26, 131) | 100% | stands |
| 2.6 | アイスナイフ / Ice Knife | ↓↓→ | 17 | 3 | battle | damage, immobile | 200 (21, 94) | 100% | strikes |
| 2.7 | イグジット / Exit | ↓→ | 19 | 2 | field | the Exit warp |  | 100% | self |
| 2.8 | エスケープ / Escape | ↓←→ | 23 | 3 | battle | ends the fight |  | 55% | self |
| 2.9 | リターン / Return | ↓→→ | 24 | 3 | field | the Return warp |  | 100% | self |
| 2.10 | ヒーリング Lv2 / Healing Lv2 | ↓←← | 25 | 3 | battle, field | heals | 16% | 100% | self |
| 2.11 | ソウルサーチ Lv2 / Soul Searcher Lv2 | ↓↑↑ | 33 | 3 | battle | shows its card in full |  | 100% | strikes all |
| 2.12 | ウォーキングウォーター / Walking Water | ↓↑↓ | 35 | 3 | battle | damage | 250 (65, 117) | 100% | rolls |
| 2.13 | ドレインマジック / Drain Magic | ↓↑← | 40 | 3 | battle | takes MP |  | 70% | strikes |
| 2.14 | インバリディティ / Invalidity | ↓↑→ | 46 | 3 | battle | clears every status |  | 95% | self |
<!-- end -->

Exit and Return are cast in the field only. Exit leaves a dungeon by its way in, where the map and the room allow it,
and not in Brannoch Castle or the World of Mammon (`SpellEffect_Exit`). Return goes back to the last place it is set
for, from a field map whose room allows it (`SpellEffect_Return`). Escape ends a battle, but not with a boss.

### Wind

<!-- combat.py: wind -->
| Spell | Name | Buttons | Spirits | MP | Used in | What it does | Power | Hit rate | How it gets there |
|---|---|---|---|---|---|---|---|---|---|
| 3.0 | ウインドカッター Lv1 / Wind Cutter Lv1 | → | 1 | 1 | battle | damage | 120 (2, 56) | 100% | flies, turning hard |
| 3.1 | ウインドカッター Lv2 / Wind Cutter Lv2 | →→ | 4 | 2 | battle | damage | 100 (3, 47) | 100% | flies, turning hard |
| 3.2 | リストリクション Lv1 / Restriction Lv1 | →↑ | 6 | 2 | battle | immobile |  | 80% | strikes |
| 3.3 | アボイダンス Lv1 / Evade Lv1 | →↓ | 8 | 2 | battle | agility x2 |  | 90% | self |
| 3.4 | サイレンス Lv1 / Silence Lv1 | →← | 10 | 2 | battle | silence |  | 80% | strikes |
| 3.5 | ウインドカッター Lv3 / Wind Cutter Lv3 | →→→ | 12 | 3 | battle | damage | 80 (6, 37) | 100% | flies, turning hard |
| 3.6 | ラージカッター / Large Cutter | →↑→ | 13 | 3 | battle | damage | 420 (34, 197) | 100% | flies, straight |
| 3.7 | リストリクション Lv2 / Restriction Lv2 | →↑↑ | 16 | 3 | battle | immobile |  | 80% | strikes all |
| 3.8 | ウインドボム / Wind Bomb | →↓→ | 20 | 3 | battle | damage, agility halved | 180 (22, 84) | 100% | stands |
| 3.9 | アボイダンス Lv2 / Evade Lv2 | →↓↓ | 24 | 3 | battle | agility x4 |  | 90% | self |
| 3.10 | サイクロン / Cyclone | →←→ | 28 | 3 | battle | damage | 250 (47, 117) | 100% | rolls |
| 3.11 | スローエネミー / Slow Enemy | →↑← | 32 | 3 | battle | movement halved |  | 90% | strikes |
| 3.12 | ウインドウォーク / Wind Walk | →←↓ | 37 | 3 | battle | movement doubled |  | 90% | self |
| 3.13 | サイレンス Lv2 / Silence Lv2 | →←← | 42 | 3 | battle | silence |  | 80% | strikes all |
| 3.14 | アルティメットウィンド / Ultimate Wind | →↑↓ | 47 | 3 | battle | damage | 100 (42, 47) | 100% | strikes all |
<!-- end -->

## How far each reaches

These are Brian's spells that depend on distance, cast straight at a Goblin that stands still: 6.7 units in radius and
15 tall, about the middle of the monsters' sizes. The nearest distance is where the two touch each other. The last
column counts the frames from the first shot's start to the first touch; Brian's cast itself takes 17 frames before
that.

With 50 spirits of every element, a spell that flies, is lobbed or rolls lives half as long again, and a spell of
several shots has twice as many extra ones.

<!-- combat.py: flights -->
| Spell | Name | Shots | Waits | Lives | Touches from | With all elements at 50 | After frames |
|---|---|---|---|---|---|---|---|
| 0.0 | Fire Ball Lv1 | 1 | 0 | 9 | 10.2 to 67.6 | 10.2 to 97.7 | 0 to 8 |
| 0.1 | Fire Ball Lv2 | 2 | 0 | 10 | 10.2 to 74.7 | 10.2 to 114.1 | 0 to 9 |
| 0.3 | Homing Arrow Lv1 | 3 | 3 | 25 | 10.2 to 121.1 | 10.2 to beyond 200 | 15 to 30 |
| 0.4 | Hot Steam Lv1 | 1 | 0 | 8 | 10.2 to 21.4 | 10.2 to 21.4 | 0 to 0 |
| 0.5 | Fire Ball Lv3 | 3 | 0 | 11 | 10.2 to 82.1 | 10.2 to 122.6 | 0 to 10 |
| 0.8 | Fire Pillar | 1 | 3 | 8 | 10.2 to 25.7 | 10.2 to 25.7 | 3 to 3 |
| 0.9 | Homing Arrow Lv2 | 5 | 3 | 30 | 10.2 to beyond 200 | 10.2 to beyond 200 | 13 to 51 |
| 0.10 | Fire Bomb | 1 | 0 | 35 | 28 to 76.6 | 28 to 76.6 | 10 to 10 |
| 0.12 | Magma Ball | 3 | 0 | 20 | 10.2 to 104.7 | 10.2 to 164.3 | 0 to 19 |
| 0.14 | Hot Steam Lv2 | 1 | 0 | 8 | 10.2 to 36.5 | 10.2 to 36.5 | 0 to 0 |
| 1.0 | Rock Lv1 | 1 | 10 | 40 | 10.2 to 75.3 | 10.2 to 75.3 | 10 to 25 |
| 1.1 | Rock Lv2 | 1 | 16 | 40 | 10.2 to 89.6 | 10.2 to 89.6 | 16 to 32 |
| 1.3 | Rolling Rock Lv1 | 1 | 0 | 50 | 22.9 to 47.1 | 22.9 to 47.1 | 10 to 12 |
| 1.5 | Rock Lv3 | 1 | 20 | 40 | 10.2 to 103.7 | 10.2 to 103.7 | 20 to 37 |
| 1.6 | Magnet Rock | 1 | 18 | 40 | 10.2 to beyond 200 | 10.2 to beyond 200 | 18 to 18 |
| 1.8 | Avalanche | 10 | 5 | 60 | 10.2 to 55.7 | 10.2 to 55.7 | 5 to 16 |
| 1.11 | Rock Shower | 1 | 0 | 20 | 10.2 to beyond 200 | 10.2 to beyond 200 | 0 to 0 |
| 1.13 | Rolling Rock Lv2 | 1 | 0 | 50 | 16.7 to 53.3 | 16.7 to 53.3 | 9 to 12 |
| 2.0 | Water Pillar Lv1 | 1 | 0 | 30 | 10.2 to 19.6 | 10.2 to 19.6 | 0 to 0 |
| 2.1 | Water Pillar Lv2 | 1 | 0 | 30 | 10.2 to 29.8 | 10.2 to 29.8 | 0 to 0 |
| 2.4 | Water Pillar Lv3 | 1 | 0 | 30 | 10.2 to 40.2 | 10.2 to 40.2 | 0 to 0 |
| 2.5 | Ice Wall | 1 | 0 | 8 | 10.2 to 21.4 | 10.2 to 21.4 | 0 to 0 |
| 2.12 | Walking Water | 1 | 6 | 50 | 10.2 to beyond 200 | 10.2 to beyond 200 | 6 to 44 |
| 3.0 | Wind Cutter Lv1 | 1 | 0 | 30 | 10.2 to 134.9, 177.5 to 180.9, 185.9 to 195.3, 195.8 to beyond 200 | 10.2 to beyond 200 | 0 to 29 |
| 3.1 | Wind Cutter Lv2 | 3 | 0 | 30 | 10.2 to 134.9, 177.5 to 180.9, 185.9 to beyond 200 | 10.2 to beyond 200 | 0 to 29 |
| 3.5 | Wind Cutter Lv3 | 6 | 0 | 30 | 10.2 to beyond 200 | 10.2 to beyond 200 | 0 to 37 |
| 3.6 | Large Cutter | 1 | 0 | 6 | 10.2 to 69.6 | 10.2 to 99.1 | 0 to 5 |
| 3.8 | Wind Bomb | 1 | 0 | 8 | 10.2 to 21.4 | 10.2 to 21.4 | 0 to 0 |
| 3.10 | Cyclone | 1 | 0 | 45 | 10.2 to 124.6 | 10.2 to 140.7 | 0 to 44 |
<!-- end -->

What the table shows:
- **Some spells have a nearest distance too.** Fire Bomb touches only where it lands, so nothing nearer than 28 units;
  Rolling Rock starts 35 units ahead and 52 to the side, and crosses in front of Brian.
- **Wind Cutter Lv1 and Lv2 have a gap** from 135 to 178 units, where they swing over the Goblin ("How a spell
  travels"), and one or two narrow ones beyond it. The six shots of Lv3 leave none.
- **The spells that stand reach only what is beside Brian:** Hot Steam, Fire Pillar, Water Pillar, Ice Wall and Wind
  Bomb.
- **Avalanche's ten rocks fall at random places** 20 to 39 units from Brian, whatever he aims at. Its distances say
  where any of them can touch, not that one will.
- **Rock Shower's radius is 1,000 units,** so it touches everywhere, though it makes the test.

A larger target is reached from farther off, and a few enemies cannot be touched at all by some spells. The ones below
stand or fly so high that a spell on the ground passes under them; the Grangach is too tall for its width, so that
Magnet Rock, at its feet, is too far from its middle.

<!-- combat.py: out of reach -->
| Spell | Name | Enemies it touches from no distance |
|---|---|---|
| 0.8 | Fire Pillar | Temptress, Pixie |
| 0.12 | Magma Ball | Temptress, Pixie |
| 1.3 | Rolling Rock Lv1 | Temptress, Pixie |
| 1.6 | Magnet Rock | Grangach |
| 2.0 | Water Pillar Lv1 | Sprite, Temptress, Pixie |
<!-- end -->

## The bosses' spells

These 17 are in a table of their own (`gSpellDefs[4]`), which Brian's C buttons cannot reach. The power in brackets is
for the boss's own attack.

<!-- combat.py: bosses spells -->
| Spell | Label | Cast by | What it does | Power | Hit rate | How it gets there | Shots | Lives |
|---|---|---|---|---|---|---|---|---|
| 4.0 | [Solvaring: punch] | Solvaring | damage | 450 (20) | 100% | rolls | 1 | 50 |
| 4.1 | [Solvaring: thorns] | Solvaring | damage | 600 (27) | 100% | strikes | 1 | 50 |
| 4.2 | [Zelse: cutters] | Zelse | damage, then clears every status | 50 (7) | 90% | flies, turning hard | 5 | 50 |
| 4.3 | [Zelse: beam] | Zelse | damage | 500 (71) | 100% | rolls | 1 | 50 |
| 4.4 | [Nepty: balls] | Nepty | damage | 200 (31) | 90% | flies, turning | 3 | 15 |
| 4.5 | [Nepty: turn] | Nepty | damage, then clears every status | 500 (78) | 100% | flies, straight | 1 | 60 |
| 4.6 | [Fargo: ball] | Fargo | damage | 280 (64) | 100% | lobbed | 1 | 35 |
| 4.7 | [Fargo: bomb] | Fargo | damage, then clears every status | 380 (87) | 100% | stands | 1 | 40 |
| 4.8 | [Sylph: laser] | Sylph | damage, then clears every status | 500 (91) | 100% | flies, straight | 1 | 40 |
| 4.9 | [Sylph: cutters] | Sylph | damage, then clears every status | 100 (18) | 90% | flies, turning hard | 5 | 40 |
| 4.10 | [Guilty: punch] | Guilty | damage, then clears every status | 600 (150) | 100% | strikes | 1 | 40 |
| 4.11 | [Guilty: claw] | Guilty | damage, immobile | 300 (75) | 85% | strikes | 1 | 40 |
| 4.12 | [Beigis: cutter] | Beigis | damage, then clears every status | 500 (136) | 90% | flies, straight | 1 | 20 |
| 4.13 | [Beigis: beam] | Beigis | damage | 600 (163) | 100% | strikes | 1 | 60 |
| 4.14 | [Mammon: light] | Mammon | damage, then clears every status | 320 (107) | 85% | strikes | 1 | 40 |
| 4.15 | [Mammon: waves] | Mammon | damage | 480 (160) | 100% | rolls | 3 | 60 |
| 4.16 | [Mammon: needles] | Mammon | damage | 50 (16) | 100% | flies, turning hard | 8 | 60 |
<!-- end -->

An effect script runs beside 13 of the 17 and draws most of what is seen (`StartBossEffectScript`); it can also push the
boss about ([EFFECTS.md](EFFECTS.md#what-a-bosss-move-draws)). The other four (4.4, 4.6, 4.9, 4.15), and the second
boss's 3.6, are drawn by their own records, like any spell.

## Who else casts Brian's spells

<!-- combat.py: casters -->
| Spell | Name | Enemies that cast it | Items |
|---|---|---|---|
| 0.0 | Fire Ball Lv1 | Hell Hound, Bumbershoot, Kobold |  |
| 0.1 | Fire Ball Lv2 | Ghosthound, Wyvern, Were Cat, Nightmare, Blue Man (2 moves), Will-O'-Wisp |  |
| 0.3 | Homing Arrow Lv1 | Goblin, Multi Optics, White Rose Knight, Temptress |  |
| 0.4 | Hot Steam Lv1 | Bumbershoot |  |
| 0.5 | Fire Ball Lv3 | Ogre, Red Wyvern, Pin Head |  |
| 0.8 | Fire Pillar | Hot Lips, Wyvern, Caterpillar, Gloom Wing, Judgment |  |
| 0.9 | Homing Arrow Lv2 | Scorpion, Blood Gel, Caterpillar, Red Wyvern, Ghost, Jack-O'-Lantern, Thunder Gel |  |
| 0.10 | Fire Bomb | Were Cat, Ogre, Flamed Mane |  |
| 0.12 | Magma Ball | Magma Fish, Arachnoid |  |
| 0.14 | Hot Steam Lv2 | Flamed Mane, Ork, Sprite, Temptress |  |
| 1.0 | Rock Lv1 | Man Eater |  |
| 1.1 | Rock Lv2 | Ork Jr, Mad Doll, Ghost Stalker |  |
| 1.2 | Spirit Armor Lv1 | Ork Jr | 12, Silver Amulet |
| 1.4 | Weakness Lv1 | Merrow, Jack-O'-Lantern |  |
| 1.5 | Rock Lv3 | Rocky, Judgment |  |
| 1.6 | Magnet Rock | Sandman |  |
| 1.7 | Spirit Armor Lv2 | Magma Fish, White Rose Knight | 13, Golden Amulet |
| 1.8 | Avalanche | Wolf Goat, Cockatrice |  |
| 1.10 | Weakness Lv2 | Gloom Wing, Ghost |  |
| 1.11 | Rock Shower | Cockatrice, Rocky, Judgment |  |
| 2.0 | Water Pillar Lv1 | Bat |  |
| 2.1 | Water Pillar Lv2 | Big Mouth, Crawler |  |
| 2.2 | Healing Lv1 | Parassault, Thunder Gel |  |
| 2.5 | Ice Wall | Gremlin, Cryshell |  |
| 2.6 | Ice Knife | Parassault, Merrow, Death Hugger, Mimic, Crawler |  |
| 2.8 | Escape |  | 10, Replica Doll |
| 2.10 | Healing Lv2 | Man Trap, Multi Optics |  |
| 2.12 | Walking Water | Mimic, Scorpion, Fish Man, Winged Sunfish, Pixie, Grangach |  |
| 3.0 | Wind Cutter Lv1 | Were Hare, Bat |  |
| 3.1 | Wind Cutter Lv2 | Gremlin, Skeleton, Apophis, Frog Knight, Marionasty, Dark Goblin, Treant, Scarecrow, Skelebat, Termant |  |
| 3.3 | Evade Lv1 | Dark Goblin |  |
| 3.4 | Silence Lv1 | Nightmare, Spriggan |  |
| 3.5 | Wind Cutter Lv3 | Lamia |  |
| 3.6 | Large Cutter | Skeleton, Frog King, Red Rose Knight, Pale Rider, Zelse |  |
| 3.7 | Restriction Lv2 |  | 9, Siren's Bell |
| 3.9 | Evade Lv2 | Red Rose Knight |  |
| 3.10 | Cyclone | Kobold, Frog Knight, Pale Rider |  |
| 3.12 | Wind Walk |  | 11, Giant's Shoes |
| 3.13 | Silence Lv2 |  | 8, Silent Flute |
<!-- end -->

An enemy's spells are the same records. The target rules work the same way from the other side: where they would give
Brian an enemy, they give an enemy Brian (`SPELL_TARGET_FACING`, `SPELL_TARGET_FIRST_ENEMY`), and a spell with
`SPELL_TARGET_SELF` acts on the enemy itself, as the healing, guarding and evading moves "on itself" in
[MONSTERS.md](MONSTERS.md) do. Their power comes from the enemy's attack in place of spirits. An enemy pays no MP and
needs no spirits.

## Items that cast a spell

Six items cast a spell when used, with `SPELLSLOT_SURE`: it cannot miss, and its statuses always take. The same spell
cast by Brian rolls for both. None can be used in the field.

<!-- combat.py: items -->
| Item | Name | Casts | What it does | How it gets there | Against a boss |
|---|---|---|---|---|---|
| 8 | 沈黙の笛 / Silent Flute | 3.13, Silence Lv2 | silence | strikes all | not usable |
| 9 | セイレーンのベル / Siren's Bell | 3.7, Restriction Lv2 | immobile | strikes all | not usable |
| 10 | 身がわり人形 / Replica Doll | 2.8, Escape | ends the fight | self | not usable |
| 11 | 巨人のくつ / Giant's Shoes | 3.12, Wind Walk | movement doubled | self | usable |
| 12 | 銀のアミュレット / Silver Amulet | 1.2, Spirit Armor Lv1 | defence x1.5 | self | usable |
| 13 | 金のアミュレット / Golden Amulet | 1.7, Spirit Armor Lv2 | defence x2 | self | usable |
<!-- end -->

## Settings with no known use

Each of these was looked for in every place that handles a spell's record: the C of every function of the game by field
name, reads of the record through another type, copies of a whole record, the seven functions kept as assembly, and the
machine code's own tests. None reads them.

| Field or bits | Values | What can be said |
|---|---|---|
| `SpellDef.flags` 0x10 | set on 13 spells: Compression, Extinction, Weakness (both), Weaken All, Spirit Armor Lv2, Exit, Escape, Return, Drain Magic, Silence (both), Slow Enemy | none of them deals damage, but the same is true of others without it (Restriction, Soul Searcher) |
| `SpellDef.flags` 0x20 | set on 7 spells: Hot Steam (both), Rolling Rock (both), Ice Wall, Large Cutter, Wind Bomb | all of them wide or low to the ground. It reaches `DamageEnemy` with the rest of `SpellDef.flags`, and nothing tests it there |
| `unk9`, `unk1A` | 0 in every record | padding, or never used |
| `unk3E` (6 bytes) | set on Magnet Rock, Avalanche, Ice Wall, Wind Bomb and Cyclone | small numbers, one or two bytes of the six |

<details><summary>The values every field takes</summary>

<!-- combat.py: spell settings -->
| Field | Different values | Which, and in how many records |
|---|---|---|
| `minSpirits` | 36 | 0 to 47 |
| `flags` | 10 | 1: 16, 3: 2, 5: 29, 9: 4, 13: 6, 17: 8, 18: 2, 21: 3, 37: 6, 45: 1 |
| `presses` | 3 | 1: 4, 2: 16, 3: 57 |
| `path` | 52 | all 0 in 20, not in 57 |
| `unk9` | 1 | 0: 77 |
| `lifetime` | 15 | 1 to 60 |
| `power` | 32 | 0 to 600 |
| `hit_rate` | 9 | 55: 1, 60: 1, 70: 1, 75: 1, 80: 4, 85: 2, 90: 15, 95: 1, 100: 51 |
| `spell_type` | 10 | 0: 39, 1: 2, 2: 1, 3: 1, 4: 1, 5: 21, 6: 1, 7: 1, 8: 1, 9: 9 |
| `projectile_type` | 3 | 0: 33, 1: 43, 2: 1 |
| `groundMode` | 3 | 0: 53, 1: 6, 2: 18 |
| `touchMode` | 3 | 0: 40, 1: 36, 2: 1 |
| `target_type` | 3 | 0: 32, 1: 29, 2: 16 |
| `unk1A` | 1 | 0: 77 |
| `radius` | 19 | 1 to 1000 |
| `shots` | 7 | 1: 64, 2: 1, 3: 6, 5: 3, 6: 1, 8: 1, 10: 1 |
| `shot_gap` | 8 | 0: 63, 3: 4, 4: 3, 5: 2, 7: 2, 13: 1, 14: 1, 23: 1 |
| `delay` | 12 | 0: 58, 3: 4, 5: 2, 6: 1, 10: 2, 13: 1, 16: 1, 18: 1, 20: 3, 28: 1, 30: 1, 45: 2 |
| `originType` | 9 | 0: 31, 1: 10, 3: 9, 4: 3, 5: 1, 6: 18, 7: 1, 8: 3, 9: 1 |
| `homing` | 4 | 0: 61, 1: 3, 2: 4, 3: 9 |
| `gravity` | 3 | 0: 65, 1: 9, 2: 3 |
| `launchDirection` | 5 | 0: 66, 2: 3, 3: 1, 4: 6, 5: 1 |
| `speed` | 5 | 0: 12, 1: 8, 2: 5, 3: 42, 4: 10 |
| `launchSpeed` | 5 | 0: 29, 1: 1, 2: 2, 3: 41, 4: 4 |
| `effects` | 20 | all 0 in 52, not in 25 |
| `unk3E` | 5 | all 0 in 72, not in 5 |
<!-- end -->

</details>

## Changing a spell

- **The records** are in `assets/battle/spells/`, which `./configure` writes from your ROM; keep an edit with
  `tools/asset_patches.py` ([ASSETS.md](ASSETS.md)).
- **See what an edit does before playing it:** build, then `python3 tools/combat.py flight 0.0 brian 70` steps a spell
  at a distance, frame by frame, and `python3 tools/combat.py json` writes every distance, and every enemy's move, for
  the changed build. The tool reads the changed records, but steps them by its own copy of the original's rules (its
  first lines name each function it follows). A change to the code itself, of `src/battle/spells.c` say, is not seen
  until the matching rule in the tool is changed too; until then its figures are what the original executable would do
  with the new data ([MONSTERS.md](MONSTERS.md), "What `tools/combat.py` is").
- **A longer `lifetime` or a larger `radius`** lets a spell touch from farther off. **A higher `speed` is not the same
  thing.** The shot covers more ground a frame and its top speed rises with it, but a spell that steers then turns more
  slowly for its speed, overshoots, and can open a gap where it used to touch, or move one, as Wind Cutter's ("How a
  spell travels"). Step it with `flight` before relying on it.
- **More shots need free places.** Sixteen spells can be in the air at once and four casts can have shots waiting.
  Beyond that `SpawnSpell` takes the last place, used or not.

<a id="what-each-field-of-its-record-moves"></a>

### What each field of a spell's record affects

One record serves everyone who casts the spell: 39 of Brian's 60 are also cast by an enemy or an item, so a change made
for one is a change for all.

| Field | What it decides | What follows from it, and what to mind |
|---|---|---|
| `minSpirits` | the spirits of its element Brian needs | the spells its path begins. Every press is checked as it is made (`BrianSpellInput`), so while a short spell is out of reach, so are the longer ones behind it. In the game a short spell needs fewer, with one exception: Exit (2.7) needs 19 and Ice Knife (2.6) 17, so with 17 or 18 Ice Knife has to be entered without passing through Exit's path. Enemies and items need none |
| `presses`, `path` | the buttons, as `SPELL_DIR_` numbers: one to three, which nothing checks | the MP it costs, which goes by the presses alone (`gSpellMpCosts`: 1, 2, 3). The first button is also the element the damage counts as and the spirits that give its power (`CalcSpellPower`, `DamageEnemy`), so it has to be the element of the table the record is in. **The third number must not be smaller than the second:** `GetSpellFromPath` sorts what is pressed, not what is stored, and never finds a record that breaks this |
| `SpellDef.flags` | where Brian may cast it (`SPELL_IN_BATTLE`, `SPELL_IN_FIELD`), whether it goes on after a touch (`SPELL_PIERCES`), what it aims along | a spell that pierces does not end at its first touch: its picture and the wait for it go on for its whole `lifetime`. The same bit protects Brian: while he reacts to such a spell, no blow can land on him (`HIT_NO_MELEE`). On an enemy it is set and never asked |
| `lifetime` | how long it is in the air after its delay, and so how far it gets: at least 1, and half as long again for a flying spell that Brian casts with all four spirits at 50 | **Brian's next action.** He cannot strike, cast or use an item while any spell is in the air, his own or an enemy's (`CanBrianAct`, `AnySpellActive`), though he can walk while an enemy's flies. A sure spell that pierces touches one enemy in each frame it lives: 1 frame is one enemy, 8 are all six. Its picture lasts as long only if its look has `EFFECT_LOOPS`; the others play once |
| `delay` | the frames it waits where it starts | its picture and sound do not wait. The wait comes before the lifetime, so it lengthens the turn |
| `power` | the strength of its damage, which grows with the caster's level; for a healing spell the share of the target's maximum HP, in percent | an enemy's level is its attack, Brian's his spirits. For Brian a healing spell adds half his spirits of that element. The strength is kept in 16 bits ([MONSTERS.md](MONSTERS.md), `atk`) |
| `hit_rate` | the first of two rolls | the second is agility against agility, unless it is cast on oneself. An item's spell skips both |
| `spell_type`, `effects` | what a touch does: one effect, and for each of the twelve status slots a level (0 for none) | the numbers are codes, not strengths: a larger one is not always more. Four slots tell levels apart: attack (`ATTACK_UP_X1_5`, `_X2`), movement (`MOVE_SCALE_X0_5`, `_X2`), agility (`AGILITY_SCALE_X2`, `_X4`, `_X0_5`) and defence (`DEFENCE_SCALE_X0_5`, `_X0_75`, `_X1_5`, `_X2`). In slot 3 the level only chooses between two pictures (`IMMOBILE_BOUND`, `IMMOBILE_FROZEN`). In the others any number but 0 is the same (`STATUS_ON`). Slots 0, 3 and 6 (shrinking, standing still, silence) miss everyone in a boss battle, Brian included |
| `target_type` | whom it seeks | on himself (`SPELL_TARGET_SELF`), Brian plays the animation of using an item instead of casting, and his turn lasts as long as that one (`BrianStartCast`) |
| `radius` | how near it must come: its own radius and the target's together | where it starts, for the spells that start in front of or above the caster; and the size of the picture where the model says so, which is so for 35 of the 67 spells that draw one (`EFFECT_SIZE_BY_BASE`, [EFFECTS.md](EFFECTS.md#what-a-spell-spawns)); 17 take the size of whoever casts them. For a boss's spell, also the size of what his effect script draws |
| `shots`, `shot_gap` | how many shots, and the frames between them | each shot takes a place of its own and tests for itself, so one cast can hit several times. Brian's turn waits while a shot is in the air, not for one still to come: with a `shot_gap` longer than a shot lives, it ends before the last |
| `projectile_type`, `speed`, `homing`, `gravity`, `launchSpeed`, `launchDirection` | how it flies ("How a spell travels") | they only mean something together, and `speed`, `homing`, `launchSpeed` and `launchDirection` only for a spell that flies (`SPELL_MOVE_FLIES`). `speed`, `homing` and `launchSpeed` are rows of tables of five, `originType` of ten, and nothing checks them: a larger number reads past the table |
| `groundMode`, `touchMode` | what the ground does to it, and how it touches | `SPELL_TOUCH_LANDED` needs a spell that lands. `SPELL_GROUND_LANDS` also shakes the camera, and gives the spell 8 frames more from where it lands |

**What none of them moves:** from how far an enemy picks the spell. That is the `max_range` of its move ([What each
field of a move affects](MONSTERS.md#what-each-field-of-a-move-affects)). A spell given a longer reach is not cast from
farther off until the move says so, and one given a shorter reach is still cast from where it can no longer touch.
`python3 tools/combat.py json` on the changed build lists both for every enemy.

**Its look** is in two records of its own, by the same element and index (`gSpellAnimDefs`, `gSpellBurstDefs`). It
decides nothing but what is seen and heard, with two side effects: its sparkles draw from the game's random numbers, so
every later roll shifts ([BATTLE.md](BATTLE.md#the-random-numbers)), and its pictures share 32 places with all the
others. Twenty of the 37 pictures the spells draw serve more than one spell, and one, `gProjTex05`, fourteen. To
recolour a single spell, change the `color` numbers of its look: each is a row of `gParticleColours`. What that does to
the picture depends on its kind ([EFFECTS.md](EFFECTS.md#how-an-effect-gets-its-colour)). The trail's is the low byte of
`trail_rate`, whose high byte is the frames between two pieces. Changing the row itself, the picture or its palette
changes every effect that uses it, and not only spells': statuses, item lights and the particles draw on the same ones.

### A new spell

Four tables are read by the same element and index. Each has an array for every element, all in
`assets/battle/spells/spells.spellrecords.inc.c`, and the new spell needs a row at the end of its element's (0 fire, 1
earth, 2 water, 3 wind, 4 the bosses'):
1. `gSpellDefGroup0` to `gSpellDefGroup4` (read through `gSpellDefs`): its rules, above;
2. `gSpellAnimDefGroup0` to `gSpellAnimDefGroup4` (`gSpellAnimDefs`): its pictures and sounds;
3. `gSpellBurstDefGroup0` to `gSpellBurstDefGroup4` (`gSpellBurstDefs`): its sparkles;
4. `gSpellNamePtrs0` to `gSpellNamePtrs3` (`gSpellNames`): its name, in the HUD font's encoding ([TEXT.md](TEXT.md)).
   The bosses' spells have none.

With a row missing the game reads what lies after the array. `tools/combat.py` counts the rows in the build, so it lists
the new spell too.

**An enemy** can have it at once: name it in a move's `action_tag`. A boss's spell needs a number below 20, the rows of
the effect scripts its number also starts ([What each field of a move
affects](MONSTERS.md#what-each-field-of-a-move-affects)). **An item** can too: `itemArg1` of an `ITEM_TYPE_SPELL` item
is the same number. Both take element x 0x100 + index.

**Brian** has no free place for a sixteenth. The four buttons give each element 15 paths of one to three presses (the
order of the second and third does not matter), and its 15 spells take all of them. `GetSpellFromPath` looks at 15
records and no more, and takes a path it cannot find for the element's first spell. So a new spell of his replaces one,
or comes with a new way to enter it, which is code.

**Another spell in place of one of his** is data alone. A spell is its row in the four tables, so copy the other spell's
contents into all four rows of the one that goes. Three things decide whether it works:
- **Keep the old row's `minSpirits`, `presses` and `path`.** They belong to the buttons. With the other spell's path
  nothing is found at the old buttons any more, and `GetSpellFromPath` then gives the element's first spell. Nothing
  says that a row is wrong.
- **It becomes a spell of the old one's element.** The first button of the path is the element its damage counts as, and
  its power comes from the spirits of the table it stands in. Cyclone copied into Compression's row is a fire spell.
- **Look up who else casts the spell that goes** ("Who else casts Brian's spells", above): they cast the new one too.

Nothing in `src/` names one of Brian's spells, and a save holds spirits and no spells, so neither has to change.

## For a port

A spell's path is a chain of sums, one a frame: the nine tenths, the pushes and the fall are all per frame. A port that
steps the logic at another rate therefore changes every distance on this page, unless it works them out anew. The
precision matters far less: with the same sums in double precision, none of 31,097 flights tried touched in another
frame or missed where it had touched. (An enemy's walk is another matter: at the edge of its ring the last bit of a sum
can decide where it ends, [MONSTERS.md](MONSTERS.md).) `tools/combat.py` has the rules in one place, to try a change on.

## How this was checked

Five probes of the observation kit ([OBSERVING.md](OBSERVING.md)) ran the original ROM for this page, in arranged
fights: the probe puts Brian and an enemy at a chosen distance on level ground, and for an enemy's move its standing
animation at a chosen frame, and from there everything is the game's.

| Probe | What was run | What came of it |
|---|---|---|
| `brian_spells` | each of Brian's 58 battle spells, cast with its own buttons at a Goblin from 0.4 units to each side of every limit given here up to 180 units, and from between; 6 of them again with 50 spirits of each element; and 20 casts at the enemies listed as out of reach: 231 casts in all | every shot touched in the frame worked out for it (183 touches in 132 casts), or not at all where this page says so. Each spell cost what its presses say, had the power given here, and did what its record says. After a hit the Goblin went back as its hit animation's root does, to within a hundredth of a unit in every frame (78 casts with one touch) |
| `enemy_reach`, `boss_reach` | every enemy's and every boss's spells, from the distances on [MONSTERS.md](MONSTERS.md) | each shot touched a Brian who stood still in the frame worked out for it, or not at all: 534 and 147 touches |
| `item_spells` | the six items, used 21 times in a battle and once each as if against a boss | each casts its spell, and none ever missed or failed to take. Against a boss the menu refused the three marked so: Silent Flute, Siren's Bell, Replica Doll |
| `unread_settings` | two ordinary battles and a boss's, with every load of the fields above stopped | 1,531 loads of the fields that the code tests, none of `unk9`, `unk1A` or `unk3E` |

The frames were compared with the target where it really stood in each frame, since a hit moves an enemy. A spell that
rests on a roll (a status, a hit) was cast until it had been seen to work.

**What this does not show.** Several enemies at once were not tried: the spells that strike them all were seen to strike
one. Exit and Return, which are cast in the field, were read from the code only. Nor do these runs cover a target that
walks, or Brian's spells on uneven ground or at an enemy of every size: those distances are worked out by the same
rules.

## The data, for tools

`python3 tools/combat.py json` writes `build/eltail.jp.combat.json`: each spell's stored record by field name, its names
with their sources, how it gets to its target, its distances, and the enemies and items that cast it, beside everything
on [MONSTERS.md](MONSTERS.md). Spells are numbered as in the source, `element.index` (0 fire, 1 earth, 2 water, 3 wind,
4 the bosses'). What the tool assumes and leaves out is under "What `tools/combat.py` is" on [MONSTERS.md](MONSTERS.md).
