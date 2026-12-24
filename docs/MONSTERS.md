# Monsters and bosses

[Documentation](README.md) · World and combat data

The game has 67 monsters, which appear in random battles, and eight bosses. This page lists the stats, size and rewards
of each, where it appears and in which groups, its moves, and how it selects them. It also gives the distance from which
each move can hit Brian. This differs from the distance at which the enemy selects the move: 25 of the 128 moves can be
selected at a distance from which they cannot hit Brian if he stands still, although for four of them the difference is
about half a unit or less.

**To change something, start here.**

| To change | Open | Read on |
|---|---|---|
| an enemy's strength, size or rewards | its record in `assets/actors/monsters/shared/set_0/` to `set_5/` | [Changing a monster](#changing-a-monster) |
| which move it picks, and from how far | the move's record, beside it; the rule is `PickEnemyAIOption` in `src/actors/npc_enemy.c` | [How an enemy picks its move](#how-an-enemy-picks-its-move) |
| how far the move reaches | a blow: `EnemyMeleeAttack`, the same file. A spell: its record in `assets/battle/spells/`, moved by `src/battle/spells.c` | [Where a move reaches](#where-a-move-reaches) |

The distance at which a move is selected and the distance from which it can hit are stored separately, so changing one
does not change the other. `python3 tools/combat.py json` calculates both for your build. `assets/` is not in the
repository: `./configure` writes it from your ROM ([ASSETS.md](ASSETS.md)).

**Where to find the rest.** [BATTLE.md](BATTLE.md) has the rules of a battle: turns, hits, damage, statuses, what
winning gives. [SPELLS.md](SPELLS.md) has the spells the enemies cast. [WORLD.md](WORLD.md) has the places and the
items. [MAPS.md](MAPS.md) has the encounter data's format.

**Where the numbers come from.**
- **Stored values** are read from the build's own records by `tools/combat.py`, which writes the tables below:
  `MonsterBaseData` and `EnemyAIOption` (`src/actors/actor_types.h`) in the six monster sets and, for the bosses,
  `gBossBaseData`.
- **Distances** are between the centres of the enemy and Brian. From where a move is picked and from where it reaches
  are worked out by the same tool, by the rules of `src/actors/npc_enemy.c` and `src/battle/spells.c`, on level ground.
  The game has been run to check them ("How this was checked").
- **Movements** in the text (how far an animation carries an enemy, how far a walk slides or overshoots) are worked out
  the same way, from the animations and the code, unless the text says that the game was seen to do it.
- **The rules themselves** are in [BATTLE.md](BATTLE.md), "What the enemies do" (the choice of a move, the walk, the
  step, a move's phases, as pseudocode), and [PLAYER.md](PLAYER.md) (how an animation is sampled, and its root motion).
  This page says what they come to for each monster.
- **Names** are the game's own, then the English ones that this project uses: Quest 64's official names, but for a few
  ([WORLD.md](WORLD.md), "Names"). Where they differ, the first table gives Quest 64's too.

Monsters are numbered `set.number`: the monster set an area loads (`gMonsterSets`), and the record in it. Bosses are
numbered by their row in `gBossPlacements`, 0 to 7, as everywhere in the source. `src/actors/enemy_ids.h` names both:
3.6 is `MONSTER3_OGRE`, boss 1 `BOSS_ZELSE`. Rooms are numbered `map.room`, as in [WORLD_INDEX.md](WORLD_INDEX.md).

**On this page:** [What a record says](#what-a-record-says) · [The monsters](#the-monsters) · [The bosses](#the-bosses)
· [Where they are met](#where-they-are-met) · [How an enemy picks its move](#how-an-enemy-picks-its-move) · [What a move
does with the enemy](#what-a-move-does-with-the-enemy) · [The moves](#the-moves) · [Where a move
reaches](#where-a-move-reaches) · [What an enemy's first turn can do](#what-an-enemys-first-turn-can-do) · [Settings
with no known use](#settings-with-no-known-use) · [Changing a monster](#changing-a-monster) · [How this was
checked](#how-this-was-checked) · [What tools/combat.py is](#what-toolscombatpy-is) · [The data, for
tools](#the-data-for-tools)

## What a record says

- **HP, attack, agility, defence** go into the formulas of [BATTLE.md](BATTLE.md). Attack is both the strength of a
  melee hit and the level of the enemy's spells. Agility decides who goes first, how often Brian is hit or hits, and how
  far the enemy can walk in a turn.
- **Element** halves the damage of a spell of the same element and adds a quarter to the opposed one's: fire and water,
  earth and wind. It does not tie the monster to spells of that element, though 60 of the monsters' 102 spell moves are
  of their own.
- **Radius and height** are the record's own times its `modelScale`, as the touch tests use them. A flying enemy floats
  at its height above the ground, its own or Brian's, whichever is the higher (`DrawEnemies`).
- **Experience** goes to Brian when the battle is won, for every enemy beaten. An enemy removed by Extinction gives
  none.
- **The drop** is one item after a battle won. One of the enemies met is picked at random, and its item falls one time
  in four (one in three with 50 earth spirits; always, after a boss). Brian leaves it if he already holds three of that
  kind.
- **Walks** is how far the enemy can come toward Brian in one turn. The game keeps a walking enemy inside a circle round
  the place where its turn began, which this page calls its ring (`movementBoundSize`: its agility times 0.2857, plus
  17; for a boss, the square root of its agility times 3.846, plus 17.838; times its `moveScale`), and ends the walk
  after four cycles of its walking animation. The number is the ring's radius, or the length of the four cycles where
  that is less. Judgment's and the Flamed Mane's walks go nowhere.
- **`maxMP` is 0 in every record.** Enemies cast without paying. The MP they start with is their HP figure, and only
  Drain Magic ever takes it.
- **`stone`** is added up when an enemy falls and given to Brian at the end (`gBattleStone`, `BrianData1.stone`). The
  save keeps it. Nothing in the game shows it or asks for it, so the values, 0 to 350, look like a reward that was never
  finished.

## The monsters

### Set 0: the Holy Plains and West Carmagh

<!-- combat.py: monsters 0 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | ウェアラビット / Were Hare | 9 | 3 | 5 | 1 | wind | 5.6, 9.8 | 2 | Fresh Bread | 18.4 | 2.0, 5.0 |
| 0.1 | ヘルハウンド / Hell Hound | 10 | 3 | 8 | 2 | fire | 10.9, 14.3 | 3 | Dew Drop | 19.3 | 2.0 |
| 0.2 | マンイーター / Man Eater | 24 | 5 | 6 | 4 | earth | 9.7, 11.3 | 4 | nothing | 18.7 | 2.0 |
| 0.3 | ビッグマウス / Big Mouth | 28 | 2 | 4 | 2 | water | 13.6, 7.3 | 4 | Fresh Bread | 18.1 | 2.0 |
| 0.4 | アンブレラン / Bumbershoot | 9 | 3 | 6 | 2 | fire | 6.9, 11.6 | 3 | Fresh Bread | 18.7 | 2.0 |
| 0.5 | パラソリアン / Parassault | 13 | 2 | 6 | 2 | water | 6.9, 11.6 | 3 | Dew Drop | 18.7 | 2.0 |
| 0.6 | オークジュニア / Ork Jr | 63 | 12 | 16 | 14 | earth | 7.6, 11.8 | 22 | Fresh Bread | 21.6 | 5.0 |
| 0.7 | グレムリン / Gremlin | 83 | 13 | 46 | 15 | wind | 7.6, 11.3 | 24 | Silent Flute | 30.1 | 5.0 |
| 0.8 | スケルトン / Skeleton | 80 | 12 | 40 | 20 | fire | 7.6, 20 | 32 | Fresh Bread | 28.4 | 5.0 |
| 0.9 | ゴーストハウンド / Ghosthound | 99 | 12 | 43 | 16 | wind | 10.9, 14.3 | 25 | nothing | 29.3 | 5.0 |
| 0.10 | アンシリーコート / Merrow | 77 | 12 | 36 | 14 | water | 6.7, 10.5 | 24 | Replica Doll | 27.3 | 5.0 |
| 0.11 | ウルフゴート / Wolf Goat | 95 | 14 | 39 | 17 | earth | 11.8, 15.5 | 36 | Honey Bread | 28.1 | 5.0 |
<!-- end -->

### Set 1: the Dondoran Flats, Connor Forest and Glencoe Forest

<!-- combat.py: monsters 1 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.0 | ゴブリン / Goblin | 83 | 20 | 19 | 12 | fire | 6.7, 15.1 | 9 | Fresh Bread | 22.4 | 3.0 |
| 1.1 | キングフロッグ / Frog King | 108 | 9 | 18 | 11 | water | 10.5, 26.9 | 12 | Silver Amulet | 22.1 | 3.0 |
| 1.2 | アポピス / Apophis | 128 | 14 | 21 | 12 | wind | 8.4, 25.9 | 15 | Spirit Light | 23 | 3.0 |
| 1.3 | マッドドール / Mad Doll | 70 | 10 | 17 | 11 | earth | 6.7, 12.6 | 8 | Dew Drop | 21.9 | 3.0 |
| 1.4 | デスハガー / Death Hugger | 50 | 10 | 20 | 9 | wind | 9.6, 18.4 | 6 | nothing | 22.7 | 3.0 |
| 1.5 | コボルト / Kobold | 40 | 7 | 16 | 6 | wind | 5.6, 12.6 | 5 | Fresh Bread | 21.6 | 31.0 |
| 1.6 | ワンダルローズ / Man Trap | 65 | 11 | 8 | 4 | earth | 23.5, 16.8 | 8 | nothing | 19.3 | 31.0 |
| 1.7 | フェイスハガー / Bat | 24 | 5 | 11 | 3 | wind | 5.6, 10.5 | 4 | Siren's Bell | 20.1 | 31.0 |
| 1.8 | ナイトフロッグ / Frog Knight | 38 | 5 | 10 | 8 | water | 8.8, 22.4 | 6 | Silver Amulet | 19.9 | 3.0, 31.0 |
| 1.9 | ウッドドール / Marionasty | 28 | 6 | 10 | 6 | earth | 5.6, 16.1 | 4 | Fresh Bread | 19.9 | 31.0 |
| 1.10 | ダークゴブリン / Dark Goblin | 80 | 12 | 35 | 14 | wind | 6.2, 13.9 | 20 | Replica Doll | 27 | 32.0 |
| 1.11 | ホットリップス / Hot Lips | 125 | 14 | 30 | 6 | fire | 23.5, 16.8 | 24 | Siren's Bell | 25.6 | 32.0 |
| 1.12 | インビジブルストーカー / Ghost Stalker | 75 | 11 | 28 | 18 | earth | 8.4, 14.7 | 20 | nothing | 25 | 32.0 |
| 1.13 | トレント / Treant | 160 | 14 | 24 | 7 | water | 14, 24.5 | 28 | Dew Drop | 23.9 | 32.0 |
| 1.14 | コカトリス / Cockatrice | 140 | 19 | 16 | 10 | earth | 19.6, 27.4 (flies) | 30 | nothing | 21.6 | 3.0 |
<!-- end -->

### Set 2: East Limelin, the Blue Cave and the Cull Hazard

<!-- combat.py: monsters 2 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2.0 | サウザンドアイ / Multi Optics | 175 | 28 | 56 | 23 | water | 6.4, 6.4 | 72 | Dew Drop | 33 | 26.0 |
| 2.1 | ミミック / Mimic | 143 | 26 | 45 | 26 | water | 5.2, 5.9 | 65 | nothing | 12.3 | 26.0 |
| 2.2 | クローラー / Crawler | 150 | 18 | 53 | 20 | water | 6.8, 6.4 | 70 | nothing | 25.8 | 26.0 |
| 2.3 | スコーピオン / Scorpion | 175 | 28 | 62 | 19 | water | 7.3, 11.8 | 80 | Dew Drop | 22.6 | 26.0 |
| 2.4 | バグベア / Scarecrow (Quest 64: Scare Crow) | 120 | 19 | 38 | 10 | wind | 9.1, 17.5 | 42 | Honey Bread | 27.9 | 7.0, 26.0, 27.0 |
| 2.5 | ワイバーン / Wyvern | 310 | 20 | 54 | 15 | wind | 14.7, 28.3 (flies) | 62 | Healing Potion | 32.4 | 7.0, 27.0 |
| 2.6 | スカルバット / Skelebat | 79 | 15 | 46 | 9 | wind | 4.1, 5.5 (flies) | 30 | Honey Bread | 30.1 | 26.0, 27.0 |
| 2.7 | クライシェル / Cryshell | 275 | 29 | 68 | 32 | water | 7.1, 10.1 | 155 | nothing | 35 | 7.0 |
| 2.8 | ブラッディジェル / Blood Gel (Quest 64: Blood Jell) | 97 | 20 | 32 | 11 | earth | 5.5, 5.5 | 40 | nothing | 6.6 | 7.0, 26.0, 27.0 |
| 2.9 | キャタピラー / Caterpillar | 230 | 27 | 65 | 28 | fire | 6.8, 6.4 | 140 | Dew Drop | 9.7 | 7.0 |
| 2.10 | フィッシュマン / Fish Man | 275 | 35 | 27 | 27 | water | 9.1, 17.5 | 175 | Honey Bread | 24.7 | 7.0 |
<!-- end -->

### Set 3: Dindom Dries, Baragoon Moor, the Boil Hole and Brannoch Castle

<!-- combat.py: monsters 3 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 3.0 | サンドマン / Sandman | 340 | 40 | 80 | 70 | earth | 10.9, 27.3 | 420 | Honey Bread | 39.9 | 9.0 |
| 3.1 | サバティナ / Were Cat | 230 | 32 | 95 | 50 | fire | 6.7, 15.1 | 340 | Dragon's Potion | 44.1 | 9.0 |
| 3.2 | ナイトメア / Nightmare | 245 | 32 | 92 | 56 | fire | 12.6, 28.6 | 290 | Dew Drop | 43.3 | 9.0, 29.0 |
| 3.3 | ブルーマン / Blue Man | 264 | 31 | 80 | 32 | water | 7, 17.5 | 380 | Mint Leaves | 39.9 | 9.0 |
| 3.4 | ピンクマンボウ / Winged Sunfish | 320 | 34 | 95 | 70 | wind | 6.9, 9.8 (flies) | 420 | Honey Bread | 44.1 | 11.1 |
| 3.5 | グルームウイング / Gloom Wing | 320 | 34 | 100 | 68 | fire | 13.6, 30.9 | 440 | Dew Drop | 45.6 | 11.1 |
| 3.6 | オーガ / Ogre | 440 | 37 | 85 | 72 | water | 18.2, 28 | 560 | Giant's Shoes | 41.3 | 11.1, 11.2 |
| 3.7 | コンデンスサンド / Rocky | 350 | 35 | 90 | 80 | earth | 3.9, 8.4 | 450 | Honey Bread | 39.9 | 11.1, 11.2, 29.0 |
| 3.8 | レッドワイバーン / Red Wyvern | 550 | 40 | 120 | 85 | fire | 15.7, 30.8 (flies) | 650 | Healing Potion | 51.3 | 29.0 |
| 3.9 | フレイムメイン / Flamed Mane | 360 | 36 | 80 | 60 | fire | 15.8, 15.8 | 450 | nothing | 0 | 29.0 |
| 3.10 | マグママンボウ / Magma Fish | 242 | 34 | 90 | 80 | fire | 8.8, 11.3 (flies) | 320 | Mint Leaves | 42.7 | 9.0, 29.0 |
| 3.11 | レッドローズナイト / Red Rose Knight | 260 | 38 | 95 | 70 | fire | 7, 17.5 | 600 | Mint Leaves | 34.7 | 11.1, 11.2, 30.0, 30.1, 30.2, 30.3, 30.4, 30.5 |
| 3.12 | ホワイトローズナイト / White Rose Knight | 299 | 54 | 90 | 76 | fire | 7, 17.5 | 600 | Honey Bread | 34.7 | 11.1, 11.2, 30.0, 30.1, 30.2, 30.3, 30.4, 30.5 |
<!-- end -->

### Set 4: the Isle of Skye, the Baragoon Tunnel and Windward Forest

<!-- combat.py: monsters 4 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4.0 | オーク / Ork | 198 | 25 | 33 | 14 | earth | 8.2, 20.9 | 65 | Honey Bread | 26.4 | 33.0 |
| 4.1 | ゴースト / Ghost | 260 | 37 | 84 | 42 | fire | 6.7, 17.6 | 250 | Heroes Drink | 37.5 | 28.0 |
| 4.2 | ウィル・オー・ウィプス / Will-O'-Wisp | 160 | 33 | 80 | 33 | fire | 5.9, 15.5 (flies) | 190 | nothing | 30.5 | 28.0 |
| 4.3 | スプライト / Sprite | 242 | 30 | 78 | 38 | wind | 2.8, 16.8 (flies) | 220 | Spirit Light | 15 | 28.0 |
| 4.4 | ジャックランタン / Jack-O'-Lantern | 160 | 24 | 30 | 30 | earth | 6.7, 17.6 | 60 | Silver Amulet | 25.6 | 33.0 |
| 4.5 | スパイダー / Arachnoid | 148 | 22 | 36 | 17 | fire | 10, 11.8 | 60 | Siren's Bell | 27.3 | 33.0 |
| 4.6 | バイバレラ / Lamia | 220 | 24 | 34 | 17 | wind | 6.4, 21.1 | 80 | Silver Amulet | 26.7 | 33.0 |
| 4.7 | テンプティー / Temptress | 132 | 19 | 28 | 16 | water | 4.5, 27.3 (flies) | 58 | Fresh Bread | 24.4 | 33.0 |
| 4.8 | ピクシー / Pixie | 231 | 28 | 70 | 26 | wind | 4.5, 27.3 (flies) | 90 | Mint Leaves | 37 | 12.0 |
| 4.9 | グランガチ / Grangach | 230 | 30 | 75 | 30 | water | 3.7, 22 | 110 | Dew Drop | 38.4 | 12.0 |
| 4.10 | サンダージェル / Thunder Gel (Quest 64: Thunder Jell) | 198 | 26 | 25 | 15 | earth | 5.9, 8 | 80 | Honey Bread | 24.1 | 12.0, 33.0 |
| 4.11 | ジャイアントアント / Termant | 165 | 20 | 30 | 12 | water | 5.4, 6.1 | 60 | Honey Bread | 25.6 | 12.0, 28.0, 33.0 |
<!-- end -->

### Set 5: the World of Mammon

<!-- combat.py: monsters 5 -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5.0 | ジャッジメント / Judgment | 322 | 44 | 100 | 78 | earth | 10.5, 28 | 800 | Golden Amulet | 0 | 34.0, 34.2, 34.4, 34.5, 34.7, 34.8 |
| 5.1 | ペイルライダー / Pale Rider | 480 | 45 | 120 | 63 | wind | 12.6, 28 | 850 | Healing Potion | 51.3 | 34.4, 34.5, 34.7, 34.8 |
| 5.2 | ニドヘグ / Pin Head | 580 | 46 | 130 | 70 | fire | 17.5, 28 | 900 | Siren's Bell | 54.1 | 34.0, 34.2, 34.4, 34.5, 34.7, 34.8 |
| 5.3 | スプリガン / Spriggan | 462 | 46 | 110 | 62 | water | 18.2, 31.8 | 820 | Heroes Drink | 48.4 | 34.0, 34.2, 34.4, 34.5, 34.7, 34.8 |
<!-- end -->

## The bosses

<!-- combat.py: bosses -->
| Number | Name | HP | Attack | Agility | Defence | Element | Radius, height | Experience | Drops | Walks | Rooms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | ソルバリン / Solvaring | 200 | 6 | 17 | 15 | earth | 8.4, 16.1 | 100 | Earth Orb | 33.7 | 31.1 |
| 1 | ゼルス / Zelse | 680 | 22 | 60 | 30 | wind | 5.6, 15.4 | 1200 | Wind Jade | 47.6 | 33.0 |
| 2 | ネプティー / Nepty | 880 | 24 | 80 | 65 | water | 4.9, 18.2 | 2000 | Water Jewel | 48 | 35.0 |
| 3 | シルフ / Sylph (Quest 64: Shilf) | 1000 | 27 | 90 | 77 | wind | 4.9, 18.9 | 2800 | nothing | 54.3 | 28.0 |
| 4 | ファーゴ / Fargo | 1500 | 32 | 100 | 88 | fire | 7, 19.6 | 3600 | Fire Ruby | 56.3 | 29.0 |
| 5 | ギルティー / Guilty | 1800 | 34 | 120 | 88 | none | 9.5, 24.6 | 5000 | nothing | 60 | 30.10 |
| 6 | ギース / Beigis | 1900 | 36 | 140 | 100 | fire | 6.3, 18.2 | 7000 | nothing | 20.8 | 30.14 |
| 7 | マモン / Mammon | 2300 | 41 | 150 | 100 | none | 94.5, 210 | 0 | nothing | 64.9 | 34.10 |
<!-- end -->

Where each stands, how near Brian must come, and what his drop opens are in [WORLD.md](WORLD.md). Beating one also
raises Brian's maximum HP and MP ([BATTLE.md](BATTLE.md), "How a battle ends").

## Where they are met

A room's fights are drawn from packs. Where Brian stands when a battle starts gives the zone, the zone lists some of the
room's packs, and one entry of the list is taken at random, each as likely as the next. (The largest zone of room 27.0
lists one pack twice, so that one comes twice as often.) So the table says what a room can bring, not how often. Two
numbers are the least and the most, every number between them equally likely.

<!-- combat.py: fights -->
| Room | Where | Set | What a fight there can bring |
|---|---|---|---|
| 2.0 | ホーリープレイン / Holy Plains | 0 | 1 to 3 Were Hare; 1 to 2 Hell Hound; 1 Big Mouth; 3 to 4 Hell Hound; 2 to 3 Man Eater; 1 Parassault and 1 Bumbershoot; 1 to 2 Were Hare and 1 Man Eater |
| 3.0 | ダーラムフラット / Dondoran Flats | 1 | 1 to 2 Apophis; 3 to 5 Death Hugger; 1 to 2 Mad Doll; 1 Mad Doll and 2 to 3 Death Hugger; 2 to 4 Goblin; 2 Goblin and 3 Death Hugger; 1 Frog King; 1 Frog King and 2 Frog Knight; 2 to 3 Goblin and 1 Frog Knight; 1 to 2 Cockatrice |
| 5.0 | ウエストアングルス / West Carmagh | 0 | 3 to 5 Were Hare; 1 to 3 Ork Jr; 2 to 4 Gremlin; 1 to 3 Skeleton; 1 to 3 Ghosthound; 2 to 4 Merrow; 1 to 3 Wolf Goat; 2 to 3 Were Hare and 1 to 2 Ork Jr; 1 to 2 Gremlin and 1 to 3 Ork Jr; 1 Wolf Goat and 1 to 2 Ghosthound; 1 Were Hare and 1 Merrow and 1 Ork Jr; 1 to 2 Ghosthound and 1 to 2 Skeleton |
| 7.0 | リディーンサバーブ / East Limelin | 2 | 1 to 3 Cryshell; 2 to 6 Blood Gel; 2 to 5 Caterpillar; 1 to 4 Fish Man; 1 to 3 Scarecrow; 1 to 2 Wyvern; 1 Scarecrow and 1 to 2 Blood Gel; 1 Wyvern and 1 to 2 Blood Gel; 1 Cryshell and 1 Wyvern; 2 Fish Man and 1 Cryshell; 1 to 2 Fish Man and 1 Cryshell and 1 Scarecrow |
| 9.0 | ディンガム砂漠 / Dindom Dries | 3 | 2 to 3 Sandman; 1 to 2 Blue Man; 3 to 4 Blue Man; 2 to 5 Magma Fish; 1 to 3 Were Cat; 1 to 5 Nightmare; 1 to 2 Were Cat and 1 to 3 Nightmare; 1 Sandman and 1 to 3 Blue Man; 1 to 3 Nightmare and 1 to 3 Blue Man; 1 Blue Man and 1 Magma Fish; 1 to 2 Magma Fish and 1 to 2 Nightmare |
| 11.1 | ブラニックの城 / Brannoch Castle | 3 | 2 to 4 Rocky; 2 to 3 Red Rose Knight; 2 to 3 White Rose Knight; 1 Ogre and 1 to 2 Gloom Wing; 2 to 3 Winged Sunfish and 1 to 2 Gloom Wing |
| 11.2 | ヴェラグーンムーア / Baragoon Moor | 3 | 2 to 4 Rocky; 2 to 3 Red Rose Knight; 1 to 2 Red Rose Knight and 1 to 2 White Rose Knight; 1 Ogre and 1 to 2 Rocky |
| 12.0 | アクア島 / Isle of Skye | 4 | 1 to 3 Grangach; 1 to 3 Pixie; 2 to 3 Thunder Gel; 2 to 3 Termant; 1 Thunder Gel and 1 Grangach and 1 Termant; 1 Pixie and 1 Thunder Gel and 1 to 2 Termant |
| 26.0 | ブルーケイプ / Blue Cave | 2 | 2 to 4 Multi Optics; 1 Mimic; 2 to 4 Crawler; 2 to 4 Scorpion; 2 to 4 Skelebat; 1 to 3 Blood Gel; 1 to 2 Crawler and 2 to 3 Scorpion; 1 to 2 Multi Optics and 1 to 2 Crawler; 2 to 3 Multi Optics and 1 Blood Gel; 1 Scarecrow |
| 27.0 | タスクハザード / Cull Hazard | 2 | 2 to 4 Blood Gel; 1 Wyvern; 1 to 2 Skelebat; 1 to 2 Blood Gel and 1 to 2 Scarecrow; 1 Wyvern and 2 Skelebat |
| 28.0 | ヴェラグーントンネル / Baragoon Tunnel | 4 | 1 to 3 Termant; 1 to 3 Ghost; 2 to 3 Sprite; 1 to 3 Will-O'-Wisp; 1 Ghost and 1 to 3 Will-O'-Wisp; 1 to 2 Sprite and 1 to 2 Will-O'-Wisp; 1 to 2 Termant and 1 Ghost |
| 29.0 | ボイルドホール / Boil Hole | 3 | 2 to 4 Nightmare; 1 to 2 Rocky; 1 Flamed Mane; 2 to 4 Magma Fish; 1 to 2 Nightmare and 1 to 2 Magma Fish; 1 Red Wyvern and 1 to 2 Magma Fish |
| 30.0 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 30.1 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 30.2 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 30.3 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 30.4 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 30.5 | ブラニック城 / Brannoch Castle | 3 | 1 to 3 Red Rose Knight; 1 to 3 White Rose Knight; 1 Red Rose Knight and 1 to 2 White Rose Knight |
| 31.0 | ジャンバットの森 / Connor Forest | 1 | 1 to 3 Kobold; 1 to 2 Man Trap; 3 to 6 Bat; 1 to 2 Frog Knight; 1 to 2 Marionasty; 1 to 2 Bat and 1 Kobold; 1 Kobold and 1 Marionasty; 1 Frog Knight and 1 Kobold and 1 Marionasty; 1 Man Trap and 1 to 2 Bat |
| 32.0 | グレンゴーの森 / Glencoe Forest | 1 | 2 to 6 Dark Goblin; 1 to 2 Hot Lips; 2 to 4 Ghost Stalker; 1 to 2 Treant; 1 Treant and 1 to 3 Ghost Stalker; 2 to 3 Dark Goblin and 1 to 2 Ghost Stalker |
| 33.0 | ウィンドワードの森 / Windward Forest | 4 | 1 to 4 Jack-O'-Lantern; 2 to 5 Arachnoid; 1 to 2 Lamia; 2 to 4 Temptress; 3 to 6 Thunder Gel; 3 to 6 Termant; 2 to 3 Termant and 1 to 3 Arachnoid; 1 to 2 Jack-O'-Lantern and 2 to 3 Temptress; 1 Thunder Gel and 1 to 2 Termant and 1 Arachnoid and 1 Temptress; 1 to 2 Ork; 1 Ork and 1 Jack-O'-Lantern |
| 34.0 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 1 to 4 Pin Head; 1 to 2 Spriggan |
| 34.2 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 1 to 4 Pin Head; 1 to 2 Spriggan; 1 Judgment and 1 to 2 Pin Head |
| 34.4 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 2 to 3 Pale Rider; 1 to 4 Pin Head; 1 to 2 Spriggan; 1 Judgment and 1 to 2 Pin Head |
| 34.5 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 2 to 3 Pale Rider; 1 to 4 Pin Head; 1 to 2 Spriggan; 1 Judgment and 1 to 2 Pin Head |
| 34.7 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 2 to 3 Pale Rider; 1 to 4 Pin Head; 1 to 2 Spriggan |
| 34.8 | 浮かぶ精霊院 / The World of Mammon | 5 | 2 to 3 Judgment; 2 to 3 Pale Rider; 1 to 4 Pin Head; 1 to 2 Spriggan; 1 Judgment and 1 to 2 Pin Head |
<!-- end -->

## How an enemy picks its move

At the start of its turn an enemy looks once at how far Brian is (`PickEnemyAIOption`). Each move has a range:
`max_range` times the enemy's scale, measured from the enemy's centre to Brian's edge. (The tables measure from centre
to centre, so his radius of 3.5 units is already added there.) The moves are tried from the shortest range to the
longest:

1. **Brian is within a move's range:** that move. A move with a longer range is only picked where no shorter one
   reaches.
2. **He is not, but a turn's walk would bring him into it, and the next move does reach him:** one of the two, with even
   chances.
3. **Only a walk would bring him into the longest range:** the move with that range.
4. **Not even that:** nothing.

([BATTLE.md](BATTLE.md), "What the enemies do", has these rules, the walk and the step as pseudocode.)

What was picked within its range begins at once. Otherwise the enemy walks toward Brian, for up to four cycles of its
walking animation and to the edge of its ring at the most (`SelectEnemyAction`). The animation itself is what moves it.
An animation shifts the part of the model that all its other parts hang from, the root, and the game moves a monster
over the ground by as much as the root has shifted since the last frame (`ApplyRootMotion`, `GetRootMotionOffset`). The
same happens while a monster stands or strikes, so some sway as they wait and some leap as they attack. As it walks it
turns to him by a twentieth of the angle in each frame (`TurnActorToward`), so one whose walk swings from side to side,
such as the Pixie, comes on crookedly. It looks again only as each cycle ends:

- **With a move picked,** it begins the move once Brian is within the move's range, so it stops anywhere up to one
  cycle's length inside it. After the fourth cycle, or at the edge of its ring, it begins the move in any case. Enemies
  with short strides, such as the Mimic, the Caterpillar and Judgment, then begin moves from beyond their range.
- **With nothing picked,** it picks again by the same rules, and begins whatever it gets. The walk that rule 2 or 3
  would ask for is not made a second time: the code marks such a move as out of range (`ENEMY_FLAG_OUT_OF_RANGE`), and
  here nothing looks at the mark. So any enemy that starts its turn far away can begin a move from up to a whole turn's
  walk beyond its range.

**A walk does not always end in one place.** Four things shift it, and the tables take in the places that come of them:
- **Where the enemy stood.** The standing animation moves some monsters while they wait (the Temptress by 14 units from
  side to side, worked out from its animation), and the walk's first step starts from wherever it had them.
- **Which way it faced.** A fight gives every enemy of a pack the same heading, the way from the fight's middle to Brian
  (`CreateEncounter`), and an enemy that waits does not turn (`EnemyIdle`). So on its first turn one at the side of the
  pack faces up to 34 degrees past him. It comes on in a curve and, worked out, gets less far: by about half a unit at
  the most for half of the monsters, by 3 units for the Wyvern. For one that sways, such as the Spriggan, it can decide
  between two ends far apart. Once an enemy has begun a move it faces him (`CommitEnemyAIOption`).
- **The edge of the ring.** In each frame `MoveEnemy` asks whether the enemy's last step, taken once more, would carry
  it over the edge of its ring. If so, it puts the enemy on the edge instead of moving it by its animation. What follows
  depends on how the enemy comes there:
  - *At a slant,* it still has some speed along the edge, so the same happens in every frame that follows: it slides
    along the edge at that speed until the cycle ends. Worked out, the Pixie can slide about 200 units, most of the way
    round its ring; in the game, one set up to slide ended where a slide of 192 units leaves it ("How this was
    checked"). Where a slide ends can change by two units with a tenth of a unit in the start. For the Spriggan, the
    worst case, a walk can therefore end up to a unit outside the distances given here (by a comparison with a second
    model of the walk, written independently and not part of this repository).
  - *Head on,* it stops on the edge with no speed left. A rounding then decides in each frame whether it is over: it is
    held to the end of the cycle, or not at all, or for a while (all three have been seen). When it is let go, its
    animation moves it again: past the edge (worked out: by up to 4.5 units where the walk ends with that, 5.8 in the
    middle of one), or back, where its walk goes back for a part of each cycle.
  - *Creeping* along the edge, with almost no speed left, it is over the edge by less than `MoveEnemy`'s sums can show,
    and the rounding decides as for one that came head on. A step of v units along a ring of radius R is over by v²/R.
    The sums are in single precision and in the map's own places: they can lose one and a half units in the last place
    of each coordinate, and two and a quarter where the ring crosses a power of two (`lost` in `tools/combat.py` has the
    reckoning). That is 0.0002 units about 1,700 units from a map's origin and 0.0015 at the original's farthest fights,
    or, for a Hell Hound, steps of less than 0.06 and 0.17 units a frame. Seen: one that its neighbour had pushed half a
    unit aside crept back along the edge by 0.045 units a frame, was let go for one frame, and was put back.
- **The limit of a range.** A boss walks a round 0.4 units a frame, so a cycle can end exactly on a range. Zelse, 37
  units off, comes to 21.0 units, the range of its Large Cutter: it was seen to strike from there and to walk on.

One more thing can shift it, and the tables leave it out: **what stands in the way.** `PushEnemyOut` keeps an enemy off
Brian, the other enemies and the props of the field, by the sum of the two radii (a prop's is twice its scale). So one
that walks into another is stopped by it or goes round, and begins its move from there. Two more limits are left out,
and matter only near them. One is the battle's own circle of 100 units, inside which `MoveEnemy` keeps every enemy. The
other is the walls. They hold an enemy on the ground only while it acts, so one that waited where a wall reaches into
its radius is put clear of the wall in the first frame of its walk: by up to 6 units, in fights arranged with three
Flamed Manes in a row. And where a wall leaves too narrow a gap, an enemy cannot go round another one: a Nightmare in an
ordinary fight crept along the wall for the whole of its walk and began its move 70 units from Brian, where without the
wall the tool has it come to 43 ([BATTLE.md](BATTLE.md#what-the-enemies-do)). In the ordinary fights followed below
("Seen in play"), 7 of 41 walks ended elsewhere than they would have alone, by as much as 14 units, because another
enemy stood in the way.

Given where the others stood and the room's walls, `tools/combat.py` (`Combat.walk`) has the end of every walk to about
a quarter of a unit in such fights (42 walks in ten fields), and the enemy's place in every frame to about one. In new
games, where Hell Hounds and Were Hares walked, it had their places to a thousandth of a unit in every frame of 108
walks.

Mammon's record has `MONSTER_AI_RANDOM`: his three moves are equally likely at any distance. He fills the middle of his
circle, 94.5 units in radius, and every one of his ranges covers the rest of it, so he never walks: Brian is always
between 98 and 190 units from him.

## What a move does with the enemy

Once a move begins, the enemy turns to Brian, winds up for the move's `cast_delay` frames, and then strikes or casts
(`EnemyMeleeAttack`, `EnemyCastAttack`; the phases frame by frame: [BATTLE.md](BATTLE.md), "A move"). Meanwhile its
animation can carry it along, as `move_flags` says: `MOVE_WITH_ANIM_WINDUP` for the wind-up and what follows it,
`MOVE_WITH_ANIM_AFTER` for what follows it alone. Worked out from their animations, the Ogre comes 21 to 23 units
forward before its Fire Bomb and the Ork 17 before its Hot Steam; in the arranged fights every frame of these moves was
where the tool has it. A spell ends the enemy's turn in the frame it leaves, so Brian can walk while it flies.

The tables follow each move frame by frame, because three things about this decide whether it reaches:
- **The moment it begins in.** A move's first step is counted from where the standing animation had the root at that
  moment. So an enemy that sways as it waits begins the same move from a little nearer or farther: worked out from their
  standing animations, the Lamia by up to 6.5 units, the Mad Doll by 3.2, the Spriggan by 2.9. Where that makes the
  difference, the tables say "only at times".
- **The animation can end before the move does.** A blow can land during `hold` frames, and a spell of several shots
  goes on starting them, while the next animation already runs and carries the enemy on. That is the standing one as a
  rule. Worked out, the Mad Doll's blow begins from up to 28.2 units off (in the game it was seen to begin it from 27.8
  to 28.1). Its own animation would leave it a little short there, and the standing animation brings it 3 units nearer
  before its time to hit is over.
- **Each shot starts from where the enemy then is.** Worked out from its animation, the Wolf Goat leaps 7 units forward
  and comes back while its ten rocks start, so the seventh can come down 4 units nearer to Brian than the first.

## The moves

- **Picked at once from** is where the turn's first look picks the move, within its range. Where the column is empty,
  another move with the same range always comes first.
- **Begun after a walk from** is where a walk can leave the enemy as it begins the move.
- **Wind-up** is in frames. **Power** is the move's for this enemy's attack, before Brian's defence.
- **Touches a Brian who stands still from** says which of all those distances are any use. "Any distance" is a spell
  that makes no test of distance. "Only at times" marks distances from which it depends on the frame the move begins in,
  and "by chance" a spell whose shots fall at random places.

### Set 0

<!-- combat.py: moves 0 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Were Hare | Wind Cutter Lv1 | 9.1 to 56 | 37.5 to 74.4 | 24 | 3 | 9.1 to 59.2 |
| Hell Hound | Fire Ball Lv1 | 14.4 to 53.9 | 33.9 to 73.2 | 32 | 7 | 14.4 to 67 |
| Man Eater | Rock Lv1 | 13.2 to 66.5 | 47.5 to 85.2 | 23 | 11 | 27.6 to 73.9, 74.3 to 77.5 |
| Big Mouth | Water Pillar Lv2 | 17.1 to 24.5 | 17.1 to 24.5, 26.4 to 28.7, 34.8 to 42.6 | 23 | 10 | 17.1 to 24.5, 26.4 to 28.7, 34.8 to 36.9 |
| Bumbershoot | Fire Ball Lv1 | 18.9 to 80.5 | 59.5 to 99.2 | 52 | 7 | 18.9 to 68.1 |
| Bumbershoot | Hot Steam Lv1 | 10.4 to 18.9 | 10.3 to 18.8 | 20 | 10 | 10.3 to 18.3 |
| Parassault | Ice Knife | 10.4 to 65.1 | 44.1 to 61.7, 78.2 to 80.5 | 24 | 5 | any distance |
| Parassault | Healing Lv1 | 65.1 to 80.5 | 59.5 to 99.2 | 20 | heals 2% | on itself |
| Ork Jr | Rock Lv2 | 11.1 to 66.5 | 58.7 to 66.5 | 34 | 23 | 23 to 66.5 |
| Ork Jr | Spirit Armor Lv1 | 66.5 to 87.5 | 79.7 to 87.5, 101.3 to 109.1 | 34 |  | on itself |
| Gremlin | Ice Wall | 11.1 to 24.5 | 11 to 25.2 | 29 | 23 | 11 to 18.3 |
| Gremlin | Wind Cutter Lv2 | 24.5 to 87.5 | 57.4 to 117.6 | 20 | 8 | 24.5 to 59.2, 97.1 to 100, 103.1 to 117.6 |
| Skeleton | Large Cutter | 11.1 to 45.5 | 15.7 to 45.6 | 30 | 32 | all of them |
| Skeleton | Wind Cutter Lv2 | 45.5 to 87.5 | 57.7 to 115.9 | 34 | 7 | 45.5 to 59.8, 103.6 to 110.1, 110.4 to 115.9, only at times from 58.7 to 59.8 |
| Ghosthound | Fire Ball Lv2 | 14.4 to 66.5 | 36.5 to 95.8 | 35 | 14 | 14.4 to 73.7 |
| Merrow | Ice Knife | 10.2 to 66.5 | 59.6 to 66.5 | 23 | 15 | any distance |
| Merrow | Weakness Lv1 | 66.5 to 87.5 | 80.7 to 87.9, 107.9 to 114.8 | 23 |  | any distance |
| Wolf Goat | Avalanche | 15.3 to 71.7 | 54.5 to 72.3, 82.6 to 99.9 | 32 | 40 | 15.3 to 59.5, by chance |
<!-- end -->

### Set 1

<!-- combat.py: moves 1 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Goblin | Homing Arrow Lv1 | 10.2 to 66.5 | 50.1 to 66.7, 72.6 to 88.9 | 14 | 6 | all of them |
| Frog King | Large Cutter | 14 to 45.5 | 30.4 to 48.3, 52.5 to 67.6 | 33 | 25 | 14 to 48.3, 52.5 to 65.8 |
| Apophis | Wind Cutter Lv2 | 11.9 to 59.5 | 36.6 to 82.5 | 28 | 8 | 11.9 to 59.1 |
| Mad Doll | Rock Lv2 | 24.5 to 66.5 | 49.7 to 68.9, 71.6 to 88.4 | 30 | 20 | 24.5 to 68.9, 71.6 to 88.4, only at times from 24.5 to 25.3 |
| Mad Doll | a melee hit | 10.2 to 24.5 | 10.1 to 28.2 | 25 | 10 | all of them |
| Death Hugger | a melee hit | 13.1 to 31.4 | 13 to 34.8 | 21 | 10 | all of them |
| Death Hugger | Ice Knife | 31.4 to 150.5 | 130.8 to 173.2 | 37 | 13 | any distance |
| Kobold | Fire Ball Lv1 | 24.5 to 38.5 | 24.9 to 39.5, 46.4 to 60.1 | 30 | 12 | all of them |
| Kobold | Cyclone | 9.1 to 24.5 | 10.9 to 24.5 | 16 | 12 | all of them |
| Man Trap | Healing Lv2 | 45.5 to 87.5 | 68.5 to 106.8 | 45 | heals 16% | on itself |
| Man Trap | a melee hit | 27 to 45.5 | 26.9 to 45.5 | 46 | 11 | all of them |
| Bat | Wind Cutter Lv1 | 14 to 73.5 | 64.2 to 74.3, 84.3 to 93.7 | 15 | 4 | 14 to 65.1, only at times from 64.9 to 65.1 |
| Bat | Water Pillar Lv1 | 9.1 to 14 | 9 to 15.4 | 1 | 15 | all of them |
| Frog Knight | Wind Cutter Lv2 | 38.5 to 73.5 | 60.7 to 73.5, 80.6 to 93.4 | 28 | 4 | 38.5 to 59.3 |
| Frog Knight | Cyclone | 12.2 to 38.5 | 25.7 to 38.6 | 30 | 10 | all of them |
| Marionasty | Wind Cutter Lv2 | 21 to 56 | 41.5 to 57.1, 61.3 to 75.9 | 24 | 4 | 21 to 57.1 |
| Marionasty | a melee hit | 9.1 to 21 | 9 to 21.9 | 25 | 6 | all of them |
| Dark Goblin | Wind Cutter Lv2 | 9.7 to 53.5 | 38.4 to 53.8 | 30 | 7 | all of them |
| Dark Goblin | Evade Lv1 | 53.5 to 80.5 | 65.2 to 80.5, 92.2 to 107.5 | 40 |  | on itself |
| Hot Lips | Fire Pillar | 27 to 45.5 | 26.9 to 45.7, 52 to 71.1 | 45 | 34 | 26.9 to 42.7 |
| Ghost Stalker | Rock Lv2 | 29.7 to 87.5 | 66.5 to 87.7, 91.4 to 112.5 | 37 | 22 | 29.7 to 87.7, 91.4 to 92.4 |
| Ghost Stalker | a melee hit | 11.9 to 29.7 | 11.8 to 30 | 25 | 11 | all of them |
| Treant | Wind Cutter Lv2 | 17.5 to 73.5 | 63.6 to 73.9, 87.4 to 97.4 | 13 | 8 | 17.5 to 54 |
| Cockatrice | Rock Shower | 23.1 to 32.9 | 23 to 31.8, 51.3 to 52.5 | 5 | 18 | all of them |
| Cockatrice | Avalanche | 32.9 to 52.5 | 29.7 to 74.1 | 5 | 55 | 29.7 to 52.5, by chance |
<!-- end -->

### Set 2

<!-- combat.py: moves 2 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Multi Optics | Homing Arrow Lv1 | 9.9 to 77 | 64.7 to 77 | 10 | 9 | all of them |
| Multi Optics | Healing Lv2 | 77 to 101.5 | 89.2 to 101.5, 122.2 to 134.5 | 35 | heals 16% | on itself |
| Mimic | Walking Water | 8.8 to 56 | 52.9 to 61.1 | 22 | 43 | all of them |
| Mimic | Ice Knife | 56 to 73.5 | 70.4 to 91, 100.3 to 103.4 | 22 | 34 | any distance |
| Crawler | Water Pillar Lv2 | 10.3 to 26.2 | 19.8 to 32.5 | 45 | 42 | 10.3 to 30 |
| Crawler | Ice Knife | 26.2 to 94.5 | 88 to 100.8, 120.2 to 126.6 | 30 | 22 | any distance |
| Scorpion | Walking Water | 10.8 to 26.2 | 20.6 to 38.4 | 15 | 47 | all of them |
| Scorpion | Homing Arrow Lv2 | 26.2 to 71.7 | 66.1 to 83.8, 100.8 to 106.5 | 35 | 9 | all of them |
| Scarecrow | Wind Cutter Lv2 | 12.6 to 38.5 | 26.7 to 38.5, 54.6 to 66.4 | 25 | 12 | 12.6 to 38.5, 54.6 to 59.2 |
| Wyvern | Fire Ball Lv2 | 21.9 to 35 | 18.1 to 35.4, 37.3 to 67.4 | 29 | 24 | 31.6 to 35.4, 37.3 to 67.4 |
| Wyvern | Fire Pillar | 18.2 to 21.9 | 18.1 to 18.3 | 29 | 49 | all of them |
| Skelebat | Wind Cutter Lv2 | 7.6 to 71.7 | 55.5 to 71.8, 85.7 to 101.9 | 1 | 9 | 7.6 to 59.2, 96.9 to 100.3 |
| Cryshell | Ice Wall | 10.6 to 18.6 | 10.5 to 20.7, 46.3 to 55.1 | 45 | 56 | 10.5 to 18.3 |
| Blood Gel | Homing Arrow Lv2 | 9 to 87.5 | 85.8 to 106.9, 112 to 113.7 | 45 | 6 | all of them |
| Caterpillar | Fire Pillar | 10.3 to 26.2 | 23.9 to 52.2 | 22 | 71 | 10.3 to 26 |
| Caterpillar | Homing Arrow Lv2 | 26.2 to 94.5 | 92.1 to 120.3, 127.7 to 130.1 | 30 | 9 | all of them |
| Fish Man | Walking Water | 12.6 to 38.5 | 26.7 to 38.6, 51.5 to 63.2 | 25 | 65 | all of them |
<!-- end -->

### Set 3

<!-- combat.py: moves 3 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Sandman | a melee hit | 14.4 to 30.8 | 14.3 to 30.8 | 30 | 40 | all of them |
| Sandman | Magnet Rock | 30.8 to 94.5 | 62.1 to 94.5, 102 to 134.4 | 60 | 77 | all of them |
| Were Cat | Fire Bomb | 45.5 to 87.5 | 73.3 to 87.7, 117.8 to 131.7 | 60 | 73 | 45.5 to 79.9 |
| Were Cat | Fire Ball Lv2 | 10.2 to 45.5 | 31.8 to 45.5 | 60 | 43 | all of them |
| Nightmare | Fire Ball Lv2 | 16.1 to 45.5 | 28.6 to 45.5 | 6 | 43 | all of them |
| Nightmare | Silence Lv1 | 45.5 to 87.5 | 70.6 to 87.5, 113.9 to 130.7 | 6 |  | any distance |
| Blue Man | Fire Ball Lv2 | 10.5 to 38.5 | 14.4 to 38.5 | 35 | 41 | all of them |
| Blue Man | Fire Ball Lv2 | 38.5 to 73.5 | 49.5 to 73.5, 89.2 to 113.4 | 25 | 41 | 38.5 to 73.5 |
| Winged Sunfish | Walking Water | 10.4 to 101.5 | 78 to 101.4, 122.1 to 145.6 | 1 | 62 | all of them |
| Gloom Wing | Fire Pillar | 17.1 to 30.8 | 17.1 to 30.8 | 6 | 97 | all of them |
| Gloom Wing | Weakness Lv2 | 30.8 to 76.3 | 58.1 to 76.3, 103.6 to 121.9 | 6 |  | any distance |
| Ogre | Fire Ball Lv3 | 21.7 to 59.5 | 21.6 to 59.5 | 34 | 47 | all of them |
| Ogre | Fire Bomb | 59.5 to 108.5 | 69.4 to 108.5, 110.7 to 149.8 | 39 | 91 | 76.6 to 108.5, 110.7 to 120.7, only at times from 76.6 to 78.5 |
| Rocky | Rock Lv3 | 17.5 to 24.5 | 14.5 to 27.4, 57.2 to 67.2 | 29 | 83 | all of them |
| Rocky | Rock Shower | 7.4 to 17.5 | 7.5 to 14.4 | 52 | 39 | all of them |
| Red Wyvern | Homing Arrow Lv2 | 19.2 to 20.3 | 19.1 to 19.3 | 29 | 16 | all of them |
| Red Wyvern | Fire Ball Lv3 | 20.3 to 31.5 | 19.1 to 31.5, 50.7 to 82.8 | 29 | 54 | 50.7 to 82.8 |
| Flamed Mane | Hot Steam Lv2 | 19.2 to 45.5 | 45.5 to 85.3 | 38 | 90 | 19.2 to 33.4 |
| Flamed Mane | Fire Bomb | 45.5 to 108.5 | 108.5 to 148.3 | 34 | 87 | 54.8 to 97.1 |
| Magma Fish | Magma Ball | 12.3 to 66.5 |  | 23 | 45 | all of them |
| Magma Fish | Spirit Armor Lv2 |  | 36.3 to 66.5, 79 to 109.2 | 1 |  | on itself |
| Red Rose Knight | Large Cutter | 10.5 to 38.5 | 29.8 to 39.2 | 23 | 124 | all of them |
| Red Rose Knight | Evade Lv2 | 38.5 to 73.5 | 64.8 to 82.9, 109 to 117.7 | 23 |  | on itself |
| White Rose Knight | Homing Arrow Lv1 | 10.5 to 56 | 47.3 to 56 | 23 | 27 | all of them |
| White Rose Knight | Spirit Armor Lv2 | 56 to 73.5 | 64.8 to 81.5, 107.5 to 116.2 | 23 |  | on itself |
<!-- end -->

### Set 4

<!-- combat.py: moves 4 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Ork | Hot Steam Lv2 | 11.7 to 30.8 | 11.6 to 57.2 | 19 | 54 | 11.6 to 50.6 |
| Ghost | Homing Arrow Lv2 | 10.2 to 62.3 | 52.9 to 62.3 | 37 | 14 | all of them |
| Ghost | Weakness Lv2 | 62.3 to 87.5 | 78.1 to 91, 119.1 to 128.5 | 37 |  | any distance |
| Will-O'-Wisp | Fire Ball Lv2 | 9.4 to 35 | 25.7 to 46.8, 65.1 to 74.9 | 20 | 45 | 9.4 to 46.8, 65.1 to 72.2 |
| Sprite | Hot Steam Lv2 | 6.3 to 17.5 | 13.7 to 42.6, 53 to 56.8 | 11 | 69 | 6.3 to 33.4 |
| Jack-O'-Lantern | Homing Arrow Lv2 | 10.2 to 66.5 | 57.1 to 66.5 | 28 | 7 | all of them |
| Jack-O'-Lantern | Weakness Lv1 | 66.5 to 87.5 | 78.2 to 87.5, 103.7 to 113.1 | 32 |  | any distance |
| Arachnoid | Magma Ball | 13.5 to 71.7 | 61.1 to 71.8, 88.4 to 99 | 19 | 25 | all of them |
| Lamia | Wind Cutter Lv3 | 9.9 to 52.5 | 25.9 to 79.2 | 34 | 12 | all of them |
| Temptress | Hot Steam Lv2 | 8 to 26.2 | 20.1 to 31.7 | 11 | 39 | all of them |
| Temptress | Homing Arrow Lv1 | 26.2 to 76.3 | 68.5 to 78.7, 94.7 to 101.3 | 11 | 6 | all of them |
| Pixie | Walking Water | 8 to 76.3 | 60.9 to 76.3, 90.3 to 94.5, 97.3 to 113.2 | 15 | 47 | all of them |
| Grangach | Walking Water | 7.2 to 56 | 25.3 to 56, 63.7 to 94.4 | 17 | 52 | all of them |
| Thunder Gel | Homing Arrow Lv2 | 9.4 to 66.5 | 42.4 to 63.7, 87.5 | 1 | 8 | all of them |
| Thunder Gel | Healing Lv1 | 66.5 to 87.5 | 63.4 to 111.6 | 46 | heals 2% | on itself |
| Termant | Wind Cutter Lv2 | 8.9 to 40.2 | 32.6 to 40.3, 58.2 to 65.8 | 1 | 12 | 8.9 to 40.3, 58.2 to 59.1 |
<!-- end -->

### Set 5

<!-- combat.py: moves 5 -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Judgment | Rock Shower | 56 to 73.5 | 73.6 to 119 | 1 | 56 | all of them |
| Judgment | Rock Lv3 | 24.5 to 56 | 56.1 to 73.5 | 1 | 120 | 42.2 to 56, 56.1 to 73.5 |
| Judgment | Fire Pillar | 14 to 24.5 | 24.6 to 56 | 1 | 146 | 14 to 24.5, 24.6 to 29.6 |
| Pale Rider | Cyclone | 16.1 to 56 |  | 37 | 97 | all of them |
| Pale Rider | Large Cutter |  | 25.6 to 55.9, 76.9 to 107.2 | 40 | 164 | 25.6 to 55.9 |
| Pin Head | a melee hit | 21 to 28 | 20.9 to 28 | 30 | 46 | 20.9 to 24.5 |
| Pin Head | Fire Ball Lv3 | 28 to 45.5 | 29.6 to 45.5, 83.7 to 99.7 | 30 | 68 | 28 to 45.5, 83.7 to 91.6 |
| Spriggan | a melee hit | 21.7 to 35.3 | 21.7 to 26, 29.3 to 32.5, 40.7 to 52.4 | 32 | 46 | 21.7 to 34.8, only at times from 31.9 to 34.8 |
| Spriggan | Silence Lv1 | 35.3 to 71.7 | 23.4 to 120.2 | 25 |  | any distance |
<!-- end -->

### The bosses

<!-- combat.py: moves bosses -->
| Enemy | Move | Picked at once from | Begun after a walk from | Wind-up | Power | Touches a Brian who stands still from |
|---|---|---|---|---|---|---|
| Solvaring | [Solvaring: punch] | 21 to 73.5 | 57.5 to 73.5, 91.2 to 107.2 | 21 | 20 | all of them |
| Solvaring | [Solvaring: thorns] | 11.9 to 21 | 11.8 to 21 | 1 | 27 | any distance |
| Zelse | [Zelse: cutters] | 38.5 to 73.5 | 57.5 to 73.5, 105.2 to 121.1 | 28 | 7 | all of them |
| Zelse | [Zelse: beam] | 21 to 38.5 | 22.5 to 38.5 | 12 | 71 | all of them |
| Zelse | Large Cutter | 9.1 to 21 | 9 to 21 | 28 | 59 | all of them |
| Nepty | [Nepty: balls] | 21 to 59.5 | 47.5 to 63.7, 99.8 to 111.7 | 16 | 31 | 21 to 63.7 |
| Nepty | [Nepty: turn] | 8.4 to 21 | 9 to 21 | 5 | 78 | all of them |
| Sylph | [Sylph: laser] | 8.4 to 52.5 | 36.5 to 52.5 | 30 | 91 | all of them |
| Sylph | [Sylph: cutters] | 52.5 to 300 |  | 23 | 18 | all of them |
| Fargo | [Fargo: ball] | 31.5 to 59.5 | 43.5 to 59.5, 99.8 to 115.8 | 26 | 64 | all of them |
| Fargo | [Fargo: bomb] | 10.5 to 31.5 | 15.5 to 31.5 | 23 | 87 | all of them |
| Guilty | [Guilty: punch] | 13 to 25.9 | 12.9 to 25.9 | 33 | 150 | any distance |
| Guilty | [Guilty: claw] | 25.9 to 48.3 | 26.7 to 48.3, 86.7 to 108.2 | 60 | 75 | any distance |
| Beigis | [Beigis: cutter] | 9.8 to 24.5 | 19.3 to 52.7 | 35 | 136 | all of them |
| Beigis | [Beigis: beam] | 24.5 to 73.5 | 68.3 to 116, 131.7 to 136.8 | 34 | 163 | any distance |
| Mammon | [Mammon: light] | 98 to 190 |  | 60 | 107 | any distance |
| Mammon | [Mammon: waves] | 98 to 190 |  | 14 | 160 | all of them |
| Mammon | [Mammon: needles] | 98 to 190 |  | 39 | 16 | all of them |
<!-- end -->

## Where a move reaches

The range that picks a move and the distance its spell can cover are stored apart, and nothing in the data or the code
ties them together. Compared, the 128 moves fall out like this:

<!-- combat.py: outcomes -->
| Class | Moves | What it means |
|---|---|---|
| reaches | 58 | from every distance it can begin at, it touches a Brian who stands still |
| depends on where or when it begins | 20 | it can touch him from wherever it is picked at once, but a walk can leave the enemy where it cannot, or the moment decides, or its shots fall at random places |
| its range and its reach differ | 25 | within its own range, it can be picked from a distance at which it cannot touch him |
| distance does not matter | 25 | 16 spells that touch from any distance, and 9 on the enemy itself |
<!-- end -->

Each of the 128 falls into one of the four; none had to be left open.

These are the moves that can be picked from a distance at which they cannot touch Brian where he stands, whatever the
moment. Each was also tried in the game: in arranged fights it was begun from such a distance, 74 turns in all, and none
touched him. The last two columns say how many units of distance that is, and by how much the nearest shot misses him at
the most. The shortfall is about half a unit or less for four: the Apophis's Wind Cutter Lv2, the Cryshell's Ice Wall,
the Caterpillar's Fire Pillar and the Spriggan's blow. The least of the others is the Bumbershoot's Hot Steam, with 0.6.

<!-- combat.py: short of him -->
| Enemy | Move | Picked at once from | Can touch him from | That is | Cannot from, units in all | There it passes him by, at the most |
|---|---|---|---|---|---|---|
| Man Eater | Rock Lv1 | 13.2 to 66.5 | 27.6 to 66.5 | 73% | 14.4 | 3.3 |
| Bumbershoot | Fire Ball Lv1 | 18.9 to 80.5 | 18.9 to 68.1 | 80% | 12.4 | 12 |
| Bumbershoot | Hot Steam Lv1 | 10.4 to 18.9 | 10.4 to 18.3 | 93% | 0.6 | 0.6 |
| Ork Jr | Rock Lv2 | 11.1 to 66.5 | 23 to 66.5 | 78% | 12 | 3.1 |
| Gremlin | Ice Wall | 11.1 to 24.5 | 11.1 to 18.3 | 54% | 6.2 | 6.2 |
| Gremlin | Wind Cutter Lv2 | 24.5 to 87.5 | 24.5 to 59.2 | 55% | 28.3 | 0.5 |
| Skeleton | Wind Cutter Lv2 | 45.5 to 87.5 | 45.5 to 59.8, only at times from 58.7 to 59.8 | 34% | 27.7 | 0.6 |
| Wolf Goat | Avalanche | 15.3 to 71.7 | 15.3 to 59.5, by chance | 78% | 12.3 |  |
| Apophis | Wind Cutter Lv2 | 11.9 to 59.5 | 11.9 to 59.1 | 99% | 0.4 | 0.1 |
| Bat | Wind Cutter Lv1 | 14 to 73.5 | 14 to 65.1, only at times from 65 to 65.1 | 86% | 8.4 | 0.5 |
| Frog Knight | Wind Cutter Lv2 | 38.5 to 73.5 | 38.5 to 59.3 | 59% | 14.2 | 0.7 |
| Hot Lips | Fire Pillar | 27 to 45.5 | 27 to 42.7 | 85% | 2.8 | 2.7 |
| Treant | Wind Cutter Lv2 | 17.5 to 73.5 | 17.5 to 54 | 65% | 19.5 | 0.7 |
| Wyvern | Fire Ball Lv2 | 21.9 to 35 | 31.6 to 35 | 26% | 9.8 | 2 |
| Skelebat | Wind Cutter Lv2 | 7.6 to 71.7 | 7.6 to 59.2 | 80% | 12.6 | 0.5 |
| Cryshell | Ice Wall | 10.6 to 18.6 | 10.6 to 18.3 | 95% | 0.4 | 0.3 |
| Caterpillar | Fire Pillar | 10.3 to 26.2 | 10.3 to 26 | 98% | 0.3 | 0.3 |
| Were Cat | Fire Bomb | 45.5 to 87.5 | 45.5 to 79.9 | 82% | 7.6 | 7.5 |
| Ogre | Fire Bomb | 59.5 to 108.5 | 76.6 to 108.5, only at times from 76.6 to 78.5 | 65% | 17.1 | 18.7 |
| Red Wyvern | Fire Ball Lv3 | 20.3 to 31.5 | nowhere | 0% | 11.2 | 2.4 |
| Flamed Mane | Hot Steam Lv2 | 19.2 to 45.5 | 19.2 to 33.4 | 54% | 12.1 | 12.1 |
| Flamed Mane | Fire Bomb | 45.5 to 108.5 | 54.8 to 97.1 | 67% | 20.7 | 11.3 |
| Judgment | Rock Lv3 | 24.5 to 56 | 42.2 to 56 | 44% | 17.7 | 8.9 |
| Pin Head | a melee hit | 21 to 28 | 21 to 24.5 | 50% | 3.5 |  |
| Spriggan | a melee hit | 21.7 to 35.3 | 21.7 to 34.8, only at times from 31.9 to 34.8 | 96% | 0.5 |  |
<!-- end -->

They miss in six different ways:
- **It swings wide** (Wind Cutter). The shot starts upwards and to the side, steers hard, passes over Brian and runs out
  of time on its way back ([SPELLS.md](SPELLS.md), "How a spell travels"). It misses by less than a unit, so a step to
  the side can be enough to be hit after all.
- **It goes over his head** (Rock, and Fire Bomb thrown from too near). The rock starts above its thrower and comes down
  too far out.
- **It comes from the air and passes him** (the two Wyverns' Fire Balls). They start 28 to 31 units up and steer too
  weakly to come down on someone so near. The Red Wyvern's Fire Ball Lv3 never reaches a standing Brian from where it is
  picked at once. After a walk it can be begun from farther off, and then it does.
- **It falls short** (the Bumbershoot's Fire Ball, the Wolf Goat's Avalanche, and the Were Cat's and the Flamed Mane's
  Fire Bomb from the far end of their range).
- **It stands, and is too small** (Ice Wall, Hot Steam, Fire Pillar).
- **The blow is shorter than its range** (the Pin Head's and the Spriggan's melee hits). `hit_range` is less than
  `max_range`, and the enemy does not make up for it: the Pin Head strikes from where it stands, and the Spriggan comes
  1.3 to 4.2 units forward, which falls just short at the best of moments.

## What an enemy's first turn can do

A random battle starts with Brian 50 to 90 units from the fight's middle and the enemies at the pack's places round it.
So most first turns are taken from 40 units or more, where the ranges above, the walk and the spells' reach all matter
at once. This table puts them together, turn by turn, for a Brian who stays where he is, on level ground and with
nothing in the enemy's way: from which distances nothing the enemy can begin will touch him, and from which it only
walks and ends its turn. For eight monsters a part of the first kind has a column of its own: all they can begin from
there is a spell on themselves, so they heal or guard themselves and he is safe. Enemies not listed can touch him from
wherever a fight puts them. (Stretches shorter than one unit, of one kind inside the other, are left out.)

The last column is the share of the enemy's first turns that start from such a distance. It follows the game's own
draws: the fight's spot, the pack and the number of each kind (`RollRandomEncounter`, `CreateEncounter`), with Brian at
every point of the rooms' fight areas alike. A player does not walk them like that, so read it as a comparison between
monsters and not as the odds in your own game. Where he walks, the ground's slope and the other enemies all change it.

<!-- combat.py: first turns -->
| Enemy | A fight puts it at | Nothing it begins can touch him from | Of that, all it can begin is a spell on itself from | It ends its turn without a move from | Share of its first turns |
|---|---|---|---|---|---|
| 0.3, Big Mouth | 50 to 90 | 44.7 to 50.5, 52.5 to 58.3 |  | beyond 58.3 | 97% |
| 4.3, Sprite | 43 to 90.2 | 48.4 to 71.8 |  | beyond 71.8 | 96% |
| 2.7, Cryshell | 50 to 90 | 53.1 to 89.9 |  | beyond 89.9 | 96% |
| 1.13, Treant | 50 to 90 | 54 to 121.2 |  | beyond 121.2 | 93% |
| 1.8, Frog Knight | 43.3 to 118.2 | 59.3 to 114.2 |  | beyond 114.2 | 79% |
| 0.7, Gremlin | 43.3 to 118.2 | 18.3 to 24.5, 59.2 to 87.5, 89.3 to 127.2, 130.2 to 133.2 |  | beyond 147.8 | 71% |
| 3.10, Magma Fish | 32 to 118.2 | 66.5 to 152.7 | 66.5 to 152.7 | beyond 152.7 | 71% |
| 1.6, Man Trap | 51.3 to 87.6 | 64.8 to 126.8 | 64.8 to 126.8 | beyond 126.8 | 69% |
| 1.7, Bat | 20 to 118.2 | 65.2 to 73.5, 74.3 to 82.7, 83.5 to 114.2 |  | beyond 114.2 | 68% |
| 1.11, Hot Lips | 51.3 to 87.6 | 42.8 to 45.5, 61.8 to 63.8, 69 to 97.3 |  | beyond 97.3 | 62% |
| 2.6, Skelebat | 31 to 106 | 59.2 to 71.7, 75.5 to 87.7, 91.7 to 113.1, 116.5 to 129.3, 132.8 to 134.3, 134.9 to 136.5 |  | beyond 136.5 | 61% |
| 0.11, Wolf Goat | 43.3 to 90 | 59.5 to 71.7, 76.8 to 128 |  | beyond 128 | 58% |
| 3.11, Red Rose Knight | 38.1 to 90.8 | 73.5 to 152.4 | 73.5 to 152.4 | beyond 152.4 | 45% |
| 4.11, Termant | 20 to 118.2 | 66.7 to 70.3, 74.3 to 77.8, 81.9 to 92 |  | beyond 92 | 45% |
| 3.12, White Rose Knight | 38.1 to 118.2 | 73.5 to 151 | 73.5 to 151 | beyond 151 | 42% |
| 2.4, Scarecrow | 31 to 118.2 | 71 to 77.6, 82.4 to 94.6 |  | beyond 94.6 | 41% |
| 1.9, Marionasty | 50 to 90 | 75.8 to 96.6 |  | beyond 96.6 | 39% |
| 0.4, Bumbershoot | 43.3 to 79.7 | 68.2 to 80.5, 89.2 to 120.3 |  | beyond 120.3 | 37% |
| 4.0, Ork | 50 to 90 | 77.3 to 83.8 |  | beyond 83.8 | 37% |
| 1.10, Dark Goblin | 20 to 118.2 | 80.5 to 135.8 | 80.5 to 135.8 | beyond 135.8 | 35% |
| 0.8, Skeleton | 43.3 to 118.2 | 73.9 to 87.5, 89.7 to 132 |  | beyond 145.8 | 31% |
| 3.8, Red Wyvern | 68 to 108 | 31.5 to 82.8 |  | beyond 135.3 | 28% |
| 0.0, Were Hare | 43.3 to 118.2 | 77.8 to 93 |  | beyond 93 | 27% |
| 0.6, Ork Jr | 43.3 to 118.2 | 11.1 to 23, 87.5 to 130.7 | 87.5 to 130.7 | beyond 130.7 | 25% |
| 1.1, Frog King | 50 to 90 | 81 to 82.8, 85.3 to 87.2 |  | beyond 87.2 | 21% |
| 2.5, Wyvern | 49.6 to 88 | 35 to 59.7 |  | beyond 101 | 19% |
| 1.5, Kobold | 50 to 90 |  |  | beyond 82.8 | 18% |
| 4.10, Thunder Gel | 20 to 118.2 | 87.5 to 135.8 | 87.5 to 135.8 | beyond 135.8 | 17% |
| 1.2, Apophis | 43.3 to 90 | 82.1 to 105.5 |  | beyond 105.5 | 16% |
| 1.14, Cockatrice | 43.3 to 79.7 | 75.3 to 96.9 |  | beyond 96.9 | 15% |
| 0.1, Hell Hound | 43.3 to 118.2 | 87.1 to 93.3 |  | beyond 93.3 | 10% |
| 2.10, Fish Man | 50 to 118.2 |  |  | beyond 88.3 | 6% |
| 5.0, Judgment | 25 to 93.4 | 29.7 to 42.2 |  | beyond 119 | 4% |
| 3.9, Flamed Mane | 52.8 to 91.6 | 33.4 to 54.8, 97.2 to 148.4 |  | beyond 148.4 | 4% |
| 3.3, Blue Man | 20 to 118.2 | 113.3 to 153.7 |  | beyond 153.7 | 3% |
| 5.2, Pin Head | 25 to 115 | 24.5 to 28, 107.5 to 115.5, 123.4 to 131.5, 139.3 to 155.3 |  | beyond 155.3 | 3% |
| 1.12, Ghost Stalker | 50 to 118.2 | 113.5 to 139.5 |  | beyond 139.5 | 3% |
| 1.0, Goblin | 43.3 to 118.2 |  |  | beyond 112.8 | 1% |
| 3.7, Rocky | 50 to 118.2 |  |  | beyond 107.1 | 1% |
| 2.0, Multi Optics | 31 to 102.5 | 101.5 to 167.6 | 101.5 to 167.6 | beyond 167.6 | under 1% |
<!-- end -->

**Seen in play.** Three new games were walked, by the controller alone, to the first field with fights, the Holy Plains.
Brian stood still in each of 28 battles there, and 62 turns of Hell Hounds and Were Hares were followed. Five of them
began where this table says that nothing can touch him, and none did. 46 began where it says that he can be touched, and
all did. (The other 11 began within a unit and a half of the edge between the two.)

In 30 ordinary fights in the Holy Plains and nine other fields, with 26 kinds of monsters, 15 of 74 first turns began
where nothing can touch him, and none did (in 2 of them the enemy cast a spell on itself, which was all that it could
begin). Of the 54 that began where something can, 51 touched him and in 1 the enemy cast a spell on itself, which it can
pick there as well.

Two of the 54 missed: a Wyvern's Fire Ball Lv2, begun 33.5 units off, which touches from there on level ground and here
went by a Brian who stood 4.4 units lower; a Will-O'-Wisp's Fire Ball Lv2, begun 71.9 units off, which touches from
there on level ground and here went by a Brian who stood 1.3 units lower. (The other 5 began near the edge between the
two.) Given the heights the two really had, `tools/combat.py` has these misses as well, and is right about each of the
69 blows and spells aimed at him in these fights.

(The first numbers are `first_field`'s, where nothing was written to the game; the others `first_turns`', where Brian's
starting place, the odds of a fight and his HP were.)

**Is it a fault?** Nothing shows that it was not meant. The US release of Quest 64, the earlier game, has the same 128
ranges and the same rules of flight ([WORLD.md](WORLD.md), "What differs from Quest 64"), so it is not something that
went wrong in making this version. There the Gloom Wing falls short as well: it is less than half the size in that game,
and its Fire Pillar, picked from up to 30.8 units off, reaches 25.5. Four round numbers, 1,000, 750, 500 and 250, make
up 89 of the 128 ranges, for spells that cover very different distances and monsters of very different sizes, so the
ranges look as if they were set by hand and not worked out from the spells. That is a reading of the numbers, not
something the code says. In every case the game does what its code says.

## Settings with no known use

Two fields hold bits that no code tests. Each was looked for in four ways: in the C of every function of the game; in
reads through another type (Brian's record shares the first 0x24 bytes' layout, and `aiFlags` is where his spirits are);
in copies of a whole record; and in the seven functions kept as assembly. In the machine code, every test of a halfword
at those two places is accounted for. The US release of Quest 64 tests the same bits and no others.

| Bits | Where set | What can be said |
|---|---|---|
| `EnemyAIOption.move_flags` 0x1 | 90 of the 128 moves | the code tests 0x2 (the enemy moves with its animation in the wind-up) and 0xA (the same while it holds). 0x1 comes with 0x2 on 71 spells and on seven of the eight melee hits, and without it on 12 spells. The Mimic's two moves have 0x1 alone here and 0x3 in Quest 64's US release, so the two were set apart |
| `EnemyAIOption.move_flags` 0x4 | 3 moves: the Man Eater's, the Cryshell's, Mammon's light | always with 0x1. With 0x2 and 0x8 it would make two pairs, one for the wind-up and one for the hold; that is a guess |
| `MonsterBaseData.aiFlags` 0x1 | 38 of the 67 monsters, no boss | the code tests 0x4 only, which Mammon alone has. No other field of the record goes with it |

`hit_range` and `hold` are set on some spell moves too, where nothing reads them: `EnemyCastAttack` never looks at
`hit_range`, and looks at `hold` only when the move has a second animation. `currHP` and `currMP` are read by nothing
for an enemy, whose HP and MP start from `maxHP`. `unk2E`, `unk35` and `unk36` are 0 in every record.

<details><summary>The values every field takes</summary>

<!-- combat.py: monster settings -->
| Field | Different values | Which, and in how many records |
|---|---|---|
| `monsterType` | 3 | 0: 64, 1: 10, 2: 1 |
| `monsterID` | 15 | 0 to 14 |
| `currHP` | 60 | 9 to 2300 |
| `maxHP` | 60 | 9 to 2300 |
| `currMP` | 1 | 0: 75 |
| `maxMP` | 1 | 0: 75 |
| `agi` | 50 | 4 to 150 |
| `def` | 43 | 1 to 100 |
| `expValue` | 56 | 0 to 7000 |
| `stone` | 39 | 0 to 350 |
| `radius` | 25 | 35 to 1500 |
| `height` | 37 | 60 to 1500 |
| `modelScale` | 16 | 0.0105 to 0.21 |
| `aiFlags` | 3 | 0: 36, 1: 38, 4: 1 |
| `element` | 5 | 0: 20, 1: 16, 2: 19, 3: 18, 4: 2 |
| `hitAnim` | 3 | 2: 10, 3: 64, 6: 1 |
| `atk` | 37 | 2 to 54 |
| `aiOptionCount` | 3 | 1: 25, 2: 47, 3: 3 |
| `unk2E` | 1 | 0: 75 |
| `itemDrop` | 19 | 0 to 255 |
| `unk35` | 1 | 0: 75 |
| `unk36` | 1 | 0: 75 |
<!-- end -->

<!-- combat.py: move settings -->
| Field | Different values | Which, and in how many records |
|---|---|---|
| `action_tag` | 53 | 0 to 33808 |
| `move_flags` | 8 | 0: 13, 1: 11, 2: 24, 3: 76, 7: 1, 10: 1, 13: 1, 15: 1 |
| `cast_delay` | 35 | 0 to 60 |
| `hold` | 11 | 0: 3, 1: 106, 25: 1, 30: 3, 32: 2, 34: 3, 39: 3, 40: 4, 49: 1, 55: 1, 60: 1 |
| `anim` | 8 | 0: 14, 2: 1, 3: 13, 4: 10, 5: 56, 6: 30, 7: 1, 9: 3 |
| `next_anim` | 4 | -1: 123, 4: 2, 5: 1, 6: 2 |
| `recover_anim` | 3 | -1: 123, 5: 2, 8: 3 |
| `max_range` | 19 | 150 to 10000 |
| `hit_range` | 9 | 0: 112, 15: 1, 25: 1, 50: 2, 100: 5, 190: 1, 300: 4, 500: 1, 700: 1 |
<!-- end -->

</details>

## Changing a monster

- **The records** are in `assets/actors/monsters/shared/set_0/` to `set_5/` (`monster_data.records.inc.c`), and the
  bosses' in `assets/actors/bosses/boss_data.records.inc.c`, which `./configure` writes from your ROM; keep an edit with
  `tools/asset_patches.py` ([ASSETS.md](ASSETS.md)).
- **See what it does before playing it:** build, then `python3 tools/combat.py json` writes every enemy's distances and
  outcomes for the changed build: changed data, that is, not changed code ("What `tools/combat.py` is"). To make a spell
  reach wherever it is picked, lower the move's `max_range`, or give the spell a longer `lifetime` or a larger `radius`,
  which changes it for every caster.
- **An enemy can have up to five moves:** `PickEnemyAIOption` sorts them in a list of five.
- **A pack can bring up to six enemies** in all: `gEnemies` has six places, and nothing checks the sum.
- The other limits of a battle's data are in [BATTLE.md](BATTLE.md), "Limits a change must respect".

<a id="what-each-field-of-its-record-moves"></a>

### What each field of a monster's record affects

The rest of the battle reads the same record, so a field usually decides more than its name says. A length below is the
record's number times the enemy's scale. The same table holds for a boss, whose record is in `gBossBaseData`, except
where it says otherwise.

| Field | What it decides | What follows from it | What it leaves alone |
|---|---|---|---|
| `modelScale` | the size it is drawn at, and the number every length here is multiplied by | most of what depends on distance: "A larger or a smaller enemy", below | HP, attack, defence, agility, the ring it may walk in, every timer |
| `radius` | how near anything can come to it: Brian, the other enemies, the field's props, the walls (`PushEnemyOut`, `PushBrianOutOfEnemies`, `MoveEnemy`) | its shadow; how near a spell or the staff must come to touch it, since both add the two radii (`SpellTouch_Near`, `FindStaffTarget`); how far ahead of it its own spells start; the width of effects drawn on it; the ring drawn for its turn | the distance at which it picks a move, which is measured from its centre |
| `height` | where its middle is, at which spells aim; how high a flying monster floats | how high its own spells start; where its icons, its marker and the damage numbers stand; whether the staff reaches up to it | how near anything can come to it on the ground |
| the larger of the two | how far back the cameras stand: twice that length and 15 units more when a random battle opens on it, 40 more as it strikes or casts (`BattleStartCamera`, `SnapSpellCamera`; the last boss's stands at his height once and 40) | | |
| `monsterType` | `BODY_ON_GROUND`; `BODY_FLYING`: it floats at its height above its own ground or Brian's, whichever is higher, needs no floor, and is aimed at, marked and touched at that altitude, and for the staff twice its radius stands in for its height; `BODY_LAST_BOSS`: no shadow, neither spells nor the staff ask how high Brian or the shot is, and the numbers, the MISS and the marker over it stand at fixed heights, 600 and 350 times the scale | what stops it: walls hold only one that is `BODY_ON_GROUND`, and only while it acts or reels (`MoveEnemy`). One that waits can stand in a wall, and the other two kinds go through them | the last boss's own camera, and how deep he stands in the ground: they go by his record, not by the type (`SpawnBoss`) |
| `maxHP` | its HP | the MP it starts with, because `maxMP` is 0 in every record and `SpawnEnemy` copies `maxHP` instead; how much a healing move gives back, which is a share of it (`SpellEffect_Heal`); how much MP Brian's Drain Magic takes | its own casting, which costs nothing |
| `atk` | the strength of its blows, and the level its spells are cast at (`CalcSpellPower`) | the share of every hit that passes Brian's defence, `atk / (atk + defence)`: a higher attack counts twice (`DamageBrian`). There is a limit: a spell's strength is kept in 16 bits, so with the strongest spell (`power` 600) an attack of 227 comes round to almost nothing. The highest in the game is 54 | what its healing gives. A status that raises its attack raises its blows and not its spells |
| `def` | the share of Brian's hits that passes it, `his attack / (his attack + def)`, for the staff and for spells (`DamageEnemy`) | | |
| `agi` | who goes first: it against Brian (a boss never does), and it against its pack (`RollRandomEncounter`, `SortTurnOrder`); how often it hits him and he hits it, spells included (`EnemyAgilityCheck`, `RollStaffHit`) | how far it may walk in a turn: a ring of `agi` x 0.2857 + 17 units, a boss the square root of `agi` x 3.846 + 17.838. A wider ring also lets it pick a move it would have to walk for ("How an enemy picks its move") | how fast it walks, which is its animation's; how often it acts: after each of Brian's turns one enemy acts, the next in the order |
| `element` | a spell of the same element does half, the opposed one's a quarter more (`DamageEnemy`); the sign on its card | | the staff; the element and power of its own spells |
| `hitAnim` | the animation it plays when hit | how long it is busy: the animation's length, a tenth of it for a monster; how far it is thrown back, by the animation's root (`EnemyKnockback`). **And what it gives:** its experience and stone are added as the animation ends, and the end of a battle waits only for the enemy whose turn was last, or for the last in the order if none has had one (`StepBattleRound`). Another one felled by the same cast is cleared away at once, and if its reaction goes on longer it gives nothing (read from the code). The monsters' reactions take 3 to 60 frames to play, their animations being 37 to 600 frames long | |
| `monsterID` | its model with its animations, and its name: one number for both (`gMonsterAnims`, `gEnemyNames`) | `hitAnim` and its moves' `anim` fields count in that model's animations, so a record given another model needs them checked | |
| `expValue`, `stone` | added when it falls by damage (`EnemyKnockback`) | | an enemy that Extinction removes gives neither |
| `itemDrop` | the item it may leave, 255 for none | one enemy is drawn from all that began the fight, so in a mixed pack a drop is rarer (`RollItemDrop`). A boss always leaves his: 20, 21, 22 and 23 are the key items that open the way on ([WORLD.md](WORLD.md)) | |
| `aiOptionCount`, `aiOptions` | its moves, and how many: five at most, at least one | the two go together: the count is not checked against the list | |
| `aiFlags` | only `MONSTER_AI_RANDOM` is read: it takes its moves at random, whatever the distance | the ranges then decide only how long it walks first | |

`currHP`, `currMP`, `maxMP` and the fields named `unk` are 0 or a copy in every record. Nothing reads an enemy's but
`maxMP`, the limit for any MP it is given.

### A larger or a smaller enemy

`modelScale` is the one number that reaches nearly every system of a battle. Made half as large again (0.07 to 0.105),
the Were Hare (0.0) changes like this (worked out with `tools/combat.py` on the changed record, not played):

| | 0.07 | 0.105 |
|---|---|---|
| Radius, height | 5.6, 9.8 | 8.4, 14.7 |
| One cycle of its walk | 26.7 units | 40.0 |
| The ring it may walk in | 18.4 | 18.4 |
| It picks Wind Cutter when Brian is nearer than | 56.0 | 82.3 |
| The spell touches him from | 9.1 to 59.2 | 11.9 to 59.2 |

It now casts from places the spell cannot reach. Three rules explain the table, and hold for any enemy.

**What grows with the scale.**
- Its body, and with it everything in the rows for `radius` and `height` above.
- Every step, sway, leap and recoil, because the movement of an animation's root is multiplied by the scale
  (`GetRootMotionOffset`).
- The distance at which it picks a move and the reach of a blow: `max_range` and `hit_range` are both multiplied by it
  (`PickEnemyAIOption`, `SelectEnemyAction`, `EnemyMeleeAttack`).
- For a boss, the places his effect scripts draw at (`UpdateBossEffectScript`).

**What does not.**
- How its spells fly. A spell's speed and lifetime do not depend on its caster. The scale only moves the point where the
  spell starts, farther out and higher, and the effect depends on where that point is (`originType`,
  [SPELLS.md](SPELLS.md#how-a-spell-travels)). For every enemy made half as large again, and a Brian who stands still,
  the same calculation gives:
  - **At the caster's middle or feet,** as for Wind Cutter: the spell's range ends less than 2 units from where it did.
  - **In front of the caster:** 34 of the 36 moves that cast such a spell reach 1 to 15 units farther. The other two are
    the Fire Balls of the Wyvern (2.5) and the Red Wyvern (3.8), which never touch him. Both monsters fly, and the spell
    starts so high that it ends before it has come down to him.
  - **Behind the caster,** as for Homing Arrow Lv1: the spell reaches 4 to 11 units less far.

  (The pictures of 17 spells take their size from the caster, and do grow.)
- The ring it may walk in, which comes from its agility. One with a longer stride therefore meets the edge of its ring
  sooner.
- Time: the wind-up, the hold, the length of an animation.
- A boss's walk, a fixed 0.4 units a frame, and the distance at which his scene begins (`gBossTalkRadii`).
- The places the room gives its pack, the battle's circle of 100 units, the walls. Two that overlap are pushed apart in
  the first frames, because an enemy that waits is moved every frame too (`EnemyIdle`). Walls hold one that is too wide
  out of a passage only while it acts. They may then also keep it from going round another enemy, so that it begins its
  move from farther off ([BATTLE.md](BATTLE.md#what-the-enemies-do), "An enemy between another one and a wall").

**What to change with it.** For a spell, divide the move's `max_range` by the factor: 750 to 500 brings the Were Hare's
pick back to 56 units. To let the spell reach as far as it is now picked instead, change the spell, for everyone who
casts it ([SPELLS.md](SPELLS.md)), or give the enemy another. For a blow, leave `max_range` and `hit_range` alone: the
larger body keeps Brian farther away, so a reach that does not grow with it falls short. At half as large again, five of
the game's eight blows could no longer touch him if theirs were divided.

**An enemy that has a blow and a lobbed spell needs one thing more.** A lobbed spell starts above its caster. From a
taller one it comes down farther away, and passes over Brian when he is near. The Mad Doll (1.3) strikes while he is
within 24.5 units and throws its Rock from there on, which is just where the Rock begins to touch him. Made half as
large again, with the Rock's range divided as above, it strikes to 35.0, and from there to 37 units the Rock flies over
his head. The blow's `max_range` has to close the gap: 270 in place of 250. `python3 tools/combat.py json` shows such a
gap as `at_times`, the distances from which a move touches only at times (worked out on the changed builds, not played).

One spell changes the scale in play: Compression (0.6) halves an enemy's, and all of the first list with it; its
distance from walls and the burst of a spell that hits it keep the record's full size (`MoveEnemy`,
`StartSpellHitVisual`). **Only the status running out gives the scale back** (`CountDownStatuses`). Two things end the
status and leave the scale:
- **a cure.** An enemy that Brian has shrunk and then hits with Magma Ball (0.12), which also cures, stays half its size
  to the end of the fight ([BATTLE.md](BATTLE.md));
- **the end of a battle,** for Brian himself. He would stay small, but no enemy, boss or item of the game casts
  Compression at him, so only a modification that lets one do so meets this.

<a id="what-each-field-of-a-move-moves"></a>

### What each field of a move affects

A move is one `EnemyAIOption` in the list `aiOptions` points to.

| Field | What it decides | What follows from it, and what to mind |
|---|---|---|
| `action_tag` | with `AI_ACTION_SPELL`, the spell: its element and index below; without it, a blow | in a boss battle the low byte also starts the effect script of that number (`gBossEffectScripts`, 20 rows), so a boss given another spell gets another script, or none. A blow's tag is 0, which is Solvaring's script: give it the number of an empty row (4, 6, 9, 15, 17 to 19). One spell is Brian's alone: Drain Magic (2.13), cast at him, writes past the table of enemies |
| `max_range` | from how near it is picked, times the scale, from the enemy's centre to Brian's edge | nothing about how far it reaches. The moves are tried from the shortest range up, so changing one can change when the others are used |
| `hit_range` | how far a blow reaches, times the scale | it has to be greater than the enemy's `radius`, because the two bodies keep each other that far apart. Not read for a spell, though eight spell moves have one |
| `cast_delay` | the frames before it strikes or casts, at least one | how long its recovery is, where no animation follows: the animation's length less this. The camera stays on it 15 frames longer. A boss's effect script keeps its own frame numbers, which count from the start of the move: move them with it |
| `hold` | the frames in which a blow can land | **0 stops the fight.** `EnemyMeleeAttack` counts down before it looks, so the count runs round 65,536 frames. No move of the game has a blow with 0. For a spell it is read only with a `next_anim`, and 0 is made 15 |
| `move_flags` | whether its animation's root carries it: `MOVE_WITH_ANIM_WINDUP` in the wind-up and after it, `MOVE_WITH_ANIM_AFTER` after it | where its shots start and where a blow lands: they leave from where it has got to. The recovery after a blow always moves it. Nothing reads the bits 0x1 (set on 90 of the 128 moves) and 0x4 (on 3) |
| `anim`, `next_anim`, `recover_anim` | the animations it plays, counted in its model's table | their roots' movement and their lengths, as above. `recover_anim` is read only where `next_anim` is not -1, and must then name an animation: -1 there reads what lies before the table |

A boss needs one thing more. `SpawnEnemy` sets the scale of an enemy's blows (`atkScale`, 16 for the normal strength)
and `SpawnBoss` does not. All 18 of the bosses' moves are spells, so the game never reads it. A boss given a blow would
strike with whatever an earlier battle left there, or with nothing, until `SpawnBoss` (`src/actors/boss.c`) sets it to
16 too, which is code. And three statuses miss everyone in a boss battle, Brian included: shrinking, standing still and
silence (slots 0, 3 and 6 of a spell's `effects`).

### Its animations

An animation is drawn, but the game also takes its steps and its time from it ([PLAYER.md](PLAYER.md), "Playing", "Root
motion").

- **The root's keys are movement over the ground.** A longer step in animation 1 is a longer walk; a deeper lunge brings
  a blow nearer and starts a spell from farther forward. One cycle carries the enemy as far as the root's last key,
  whatever its first one is. The other parts' keys are only seen.
- **Its length is a clock.** A monster's walk (animation 1) and its hit reaction are played ten frames at a time, and
  the code counts a tenth of their length. **Under ten frames that count is 0, and the fight stops for 65,536 frames.**
  The shortest walk in the game is 60 frames, the shortest reaction 37. A boss plays both one frame at a time.
- **A monster's walk must be a multiple of ten frames long,** as all 67 are. The move that follows measures its first
  step from where the walk left the root, which is at 0 only when a cycle has just ended. With another length the enemy
  jumps back as it begins to act.
- **A part's keys must begin at frame 0 and end at the part's `frames`.** Two searches have no other end:
  `SampleSpline`'s, for the next key, and `ApplyRootMotion`'s, for the root's key at exactly the last frame each time an
  animation loops. Every part of the game's animations keeps this, but for four of the effects' that have a single key
  and never move.

### A new monster

A monster is a row in four tables of its set, and an id. They must agree:
1. its record in the set's base records (`gMonSet<n>BaseData`), whose `monsterID` is its row in the next two;
2. its animation table in the set's table of them (`gMonSet<n>AnimTables`), with its model;
3. its name in the set's name table (`gMonSet<n>NameTable`), in the HUD font's encoding ([TEXT.md](TEXT.md));
4. the packs that bring it: `EnemySpawnData.enemy_type` is the row of its record ([MAPS.md](MAPS.md));
5. its id in `src/actors/enemy_ids.h`, which is that row's number, with an empty comment behind it (`/* */`):
   `python3 tools/ids.py write` fills in the name from the build.

Each new array (its moves, its name, its animations) also needs its declaration in `src/actors/monster_data.h`, beside
those of its neighbours. Nearly every extracted records file includes these two headers, so the next `ninja` compiles
them all again.

**Which set.** A room loads the set numbered by its `area`, the same number that picks its file of people, and only if
the room is marked for encounters (`ResetEnemies`, `LoadMonsterSet`). So a monster can be met only in the rooms of its
set's area.

**Room.** A set must end below `gShannonActorData` (0x802A0000); the link refuses one that does not. The largest, set 1,
leaves 42,320 bytes, the others 122,688 or more.

### Moving a boss, or adding one

A boss's row number ties together more than his record. The same number, 0 to 7, indexes:
- his place and file (`gBossPlacements`), his record, his talk radius, his scene's camera, name and words (the resident
  bank's tables);
- his arena's radius and what his defeat gives (`gBossBattleRadii`, `gBossHpBonus`, `gBossMpBonus`);
- the story flag his defeat sets (`gStoryFlags`), which people's words ask for (`NPC_TALK_BOSS_FLAG`) and a save keeps.

His file (`gBossFiles`), his animations (`gBossAnimTables`) and his name on the card (`gBossNames`) go by `bossNumber`
and `monsterID`, which equal the row in every record of the game.

**To move one,** change his placement's map, room, place and facing. Then look at what depends on the spot:
- **One boss a room.** `LoadMapBoss` stops at the first row that names the room, beaten or not, so a second boss there
  never appears.
- **The arena.** The battle is centred on him, with his row's radius (`gBossBattleRadii`), and Brian cannot leave it.
  Two things count:
  - **It has to reach the place where his scene begins** (`gBossTalkRadii`). Otherwise the fight starts with Brian
    outside, and `MoveBrian` sets him on the arena's edge in one frame as his turn comes (read from the code). For seven
    bosses the arena is simply the wider of the two.
  - **It needs enough floor inside** to fight on. It need not fit between the walls, which go on holding Brian, and the
    boss while he acts. Of the game's eight arenas only Nepty's fits: the nearest wall is 27 units from Solvaring, whose
    arena is 85, and 24 from Sylph, whose is 150.
- **Beigis (row 6) is set down again as his fight begins.** `StartScriptedBattle` centres his battle on the room's
  origin instead of on him, and then places the boss at the battle's centre. In his own room he goes from (1.5, 42.8) to
  (0, 0). That is also why an arena of 100 is enough although his scene begins 140 units from him: Brian comes in about
  97 units from the origin. In another room he would be set down at that room's origin and Brian drawn after him, so
  moving him takes a change to that function as well. No tool here shows it: `tools/world.py` works out what a boss bars
  from his placement and his talk radius alone.
- **Random fights,** in a room that has them. Keep the fight spots away from the place where his scene begins. The stick
  is dead from the scene's first frame, but Brian coasts on, and `RollRandomEncounter` still counts his steps: with a
  spot 50 to 90 units away a random fight could start while the boss speaks (read from the code). The game's data keeps
  clear of that. In its three rooms with both (28.0, 29.0 and 33.0) none of the 383 spots lies so near such a place
  (counted).
- **Where things lie.** `python3 tools/world.py plan 30.5` draws the room with its walls, its floor, its doors and its
  fight spots ([WORLD.md](WORLD.md), "A room's plan").
- **The last boss's scene** looks at a point written in the code, in his own room (`StartBossScene`), and his camera in
  battle is his alone.
- **The way through the story.** What he guards, the key item he leaves, and the doors that ask for it decide the order
  of the game. `python3 tools/world.py json` on the changed build shows what it cuts off ([WORLD.md](WORLD.md)).
- **The music** is the same for every row but the last, and `LAST_BOSS` (row 7) leads to the ending.

**An example, built and played:** Beigis in 30.5, the last hall before his throne room. He stands at the foot of the
steps to its door, where his circle of 95 units bars the whole width of the hall.

```c
/* src/actors/boss_tables.c, gBossPlacements: room 5 and (600, 130), where it had room 14 and (1.5, 42.8) */
    { MAP_BRANNOCH_CASTLE, 5, BOSS_BEIGIS, 0, gBeigisAnims, 600.0f, 130.0f, 3.1f },

/* src/battle/encounter.c, StartScriptedBattle: the case of BOSS_BEIGIS goes, and these two lines serve every boss */
    gBattleCenterX = gBoss.battleData.transform.pos.x;
    gBattleCenterZ = gBoss.battleData.transform.pos.z;

/* assets/actors/bosses/boss_data.records.inc.c, gBossTalkRadii: 95, inside his arena of 100, where it had 140 */
    /* BOSS_BEIGIS    */ 95.0f,
```

- **Worked out:** `tools/world.py json` on the build has him in 30.5, barring the door to 30.14. The last boss can still
  be reached, by way of the same bosses and items as before.
- **Seen in ares:** 30.14 loads no boss, and Brian walks over the old place with nothing happening. In 30.5 the scene
  begins by itself as he comes within 95 units. The ring is drawn round (600, 130), the boss stays where he stood, and
  his beam strikes. Forced were the two jumps into the rooms and one within 30.5, to a place near the hall. The rest was
  the stick's and the game's.

**To add a ninth,** each of those tables needs a row. Four more things stand in the way:
- `gBossSceneTexts` has ten rows, but 8 and 9 hold NULL, and `StartBossScene` copies 0x4B0 bytes from the address in the
  row: a ninth boss without words of his own copies them from address 0.
- A save keeps one byte of story flags, the eight rows ([BATTLE.md](BATTLE.md), "Limits a change must respect"), so his
  defeat would be forgotten. A new game clears that one byte alone (`ResetStoryFlags`), so one beaten once would still
  count as beaten in the next game of the same session.
- `SpawnBoss` knows Mammon by the address of his record, the eighth: it sinks him into the ground and marks him for his
  own cameras. With a row put before his, another boss gets both.
- `tools/world.py` and `tools/combat.py` read exactly eight.

## How this was checked

Five probes of the observation kit ([OBSERVING.md](OBSERVING.md)) ran the original ROM for this page. The first changed
nothing in the game. The second forced only where Brian starts, the odds of a fight and his HP. In the rest the fights
are arranged: the probe puts the two at a chosen distance and the enemy's standing animation at a chosen frame, and from
there everything is the game's.

| Probe | What was run | What came of it |
|---|---|---|
| `first_field` | 28 battles in the first field of three new games, Brian standing still | as told under "What an enemy's first turn can do" |
| `first_turns` | 30 battles in the Holy Plains and nine other fields, with monsters of all six sets, Brian standing still | the same. For the heights the two had, all 50 blows and spells that do not ask for the ground touched him or not as worked out, and so did the 19 spells that land or roll. Each of the 41 walks kept within 0.92 units of one of the ways worked out for it, frame by frame, from how the enemy faced (up to 25 degrees past him) and what stood about it. In every frame of its move each enemy was within 0.002 units of the place worked out. In another run, for which the tool did the game's own sums (`path_in_fight`), all of the 75 moves, by 29 kinds of monsters, were the game's to the last bit in every frame |
| `enemy_reach` | every move of the 67 monsters on level ground, begun 0.4 units to each side of every limit between where it touches and where it cannot, near both ends of the distances it is picked from, and after walks, some of them set to end beside such a limit: 569 turns | every move was one that the rules above allow from there. In every frame, from its beginning to its last shot or the end of its swing, the enemy was within 0.001 units of the place worked out. Every shot and blow touched a Brian who stood still in the frame worked out for it, or not at all. And every move touched him or not as the tables have it: 354 from where they say it does, 135 from where it cannot, and 24 from where it does at times. Of these last 11 did, each as worked out for its frame. Five moves gave both results from one and the same distance: the Ogre's Fire Bomb touched him from 77.0 units and, begun in another frame, missed him from there. 292 moves came after a walk, whose end was never more than 0.30 units from one worked out |
| `boss_reach` | the same for the eight bosses' 18 moves: 76 turns | the same, within 0.001 units in every frame; 30 moves came after a walk, with its end never more than 0.02 units off. Mammon stood where he was after every move |
| `unread_settings` | two ordinary monsters' battles and Solvaring's, from the enemy's appearance to its defeat, with every load of the fields in question stopped | 1,531 loads of the fields that the code tests, all from the functions named here, and none of `unk2E`, `unk35`, `unk36` or `unkE` |

Two claims of this page that those cases do not come to were tried in a run of their own, which is not one of the kit's
probes:
- **The Mad Doll's blow from its farthest.** It was set 46.2 units off, facing 31 degrees past Brian, as one at the side
  of a pack does, and with its standing animation at a frame from which its walk ends far out. All three were forced;
  the walk and the blow are the game's. It began the blow 19 times from 27.8 to 28.1 units off, and each landed.
- **The Wolf Goat's later rocks.** Only the distance was forced (the goat does not sway, so the frame makes no
  difference). From 55.7 and 55.8 units off, where its first rock can no longer reach and only the later ones can, 7 of
  125 casts touched him.

**What this does not show.** The runs had Brian stand still: they say nothing of one who walks while a shot is in the
air. The arranged fights were on level ground, with no wall and no other enemy between the two; only the ordinary fights
had slopes and packs. Those brought 27 of the 67 monsters, while the table of first turns is worked out for all. No two
runs bring the same fights, so one of your own will give other numbers. Whether a touch then hits is the accuracy roll's
matter ([BATTLE.md](BATTLE.md)).

## What `tools/combat.py` is

The tables on this page and on [SPELLS.md](SPELLS.md) come from `tools/combat.py`. It is a predictive analysis tool,
built to establish and to check what the original game does. It is not a second implementation of the game, and its
figures go no further than what it models:
- **The data is the build's; the rules are a copy of the original's.** It reads every record from the build it is run
  on, so a changed monster, move, pack or spell is taken in. What the records then do it works out by its own
  restatement of the original code, function by function (its first lines name each). A change to the code itself, such
  as another steering rule, another walk or a new kind of movement, is not seen. Until the matching rule in the tool is
  changed too, its figures for such a build are what the original executable would do with the new data, and they may be
  wrong.
- **A simplified battle.** Brian stands still, the ground is level, and there are no walls. For the tables nothing else
  stands in the way and the battle's circle is never reached. The observation kit's probes can tell the tool more:
  `walk` and `path_in_fight` what stands about the enemy and the room's walls, `Actor.raised` how high the two stand.
  The tables give a spell's first touch: not the recoil of a struck enemy, nor the accuracy roll.
- **Sampled, not exhaustive.** For the moment a move begins it tries every frame of the standing animation; for the
  heading, the ones a pack can give; walks start in steps of a tenth to a quarter of a unit; at the edge of the ring
  both outcomes of the rounding are kept; Avalanche's random rocks are sampled. Limits are closed in on to a fiftieth of
  a unit. A shortfall of less than a tenth of a unit is not counted, and the table of first turns leaves out stretches
  of less than one unit. Its shares of first turns use the game's own draws over a grid of Brian's places 4 units apart.
- **How close it came.** Against the original ROM ("How this was checked"), the enemy's place in every frame of every
  move, from its beginning to its last shot or the end of its swing, was within 0.001 units of the path behind the
  tables (`path`) where nothing stood about the two. In ordinary fights other enemies and walls come into it, and which
  of two others pushes an enemy can hang on the last bit of a sum ([BATTLE.md](BATTLE.md#what-the-enemies-do)). There
  the tool does the game's own single-precision sums from the move's start, given where the others stood
  (`path_in_fight`), and had the place to the last bit. The walk is a model of its own, and less exact: walks ended
  within 0.30 units of an end the tool has, and on the way nearly all kept to about one unit of one of its ways (the
  farthest seen was 3.2 units off for a moment, and ended where the tool has it); those of Hell Hounds and Were Hares in
  new games, to a thousandth. Ten recorded walks that a wall moved or held came out within 0.13 units in every frame.
  Without the room's walls the tool had one of them 33 units off. At the edge of the ring a rounding in the game's sums
  decides, so the tool keeps both outcomes where the sums can go either way. Against a second model, written
  independently and not part of this repository, the 128 moves fall in the same classes, and a Spriggan's walk can end
  up to a unit outside the distances given.

So it is a tool for trying a change to the data before playing it, and for a port to test itself against. What the game
does is decided by its code; these pages explain that code, and the tool restates it.

## The data, for tools

`python3 tools/combat.py json` writes `build/eltail.jp.combat.json`: each enemy's stored record and moves by field name,
its size, its rooms, the distances above, and every room's zones and packs, beside the spells of [SPELLS.md](SPELLS.md).
Monsters are numbered `set.number`, bosses `boss.number`, and rooms `map.room`, as in `tools/world.py`'s data, so the
two files join.
