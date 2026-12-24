# The world: places, people, items, and the way through

[Documentation](README.md) · World and combat data

This page documents the locations of the original game, the people and items in them, the connections between them, and
the conditions that open the route from the first room to the last. Use it to locate a place in the data, to find out
which areas a change to a door, an item or a boss would open or block, and to identify the Japanese names used in the
source.

**Where to find the rest.** [MAPS.md](MAPS.md), [MOVEMENT.md](MOVEMENT.md), [NPCS.md](NPCS.md) and
[INTERFACE.md](INTERFACE.md) explain the systems behind maps, doors, characters and items. This page covers the content
that the original game creates with them. [WORLD_INDEX.md](WORLD_INDEX.md) goes on with every room of every map and
every character by name.

**How it is known.** The tables on both pages are written by `tools/world.py` from the build's own records, so they
follow the source ("The data, for tools", below). The text around them is written by hand and describes the original
ROM.

**On this page:** [Reading this page](#reading-this-page) · [The places](#the-places) · [What opens the
way](#what-opens-the-way) · [The people](#the-people) · [Items, chests and spirits](#items-chests-and-spirits) · [What
differs from Quest 64](#what-differs-from-quest-64) · [Names](#names) · [Limits](#limits) · [The data, for
tools](#the-data-for-tools)

## Reading this page

**A room is written map.room.** The world is 36 map files, each with one or more rooms, 258 in all (the source calls a
room a submap: `gCurrentMap`, `gCurrentSubmap`). 13.17, where a new game starts, is room 17 of map 13. A map is what the
game loads at once, not a place: a town's streets are in one map and its houses in another, and one map can hold the
houses of several places. Map 16 has rooms in the town of Dondoran, in the Holy Plains and in the Dondoran Flats.

**Names** are the game's own Japanese, then the official English of the US release of Quest 64, the game this one
expands. [Square brackets] mark a label of ours, for a place neither game names ("Names", below).

**East and south** are toward larger x and larger z, as on the Map page's pictures, which have north at the top.

**Three kinds of statement** are kept apart:

| Word | What it rests on | What it leaves open |
|---|---|---|
| placed | a record in the game's data puts the thing in that room | whether Brian can get to it |
| connected | a chain of doors leads there by the game's own rules: each door's item test passes; in each room the walls leave Brian a way from where he arrives to the next door; no unbeaten boss stands in that way | the floor's slopes, some of which slide him back down; the characters and props he has to walk round; whether he can win a boss's battle, which every later step takes for granted |
| seen | the original ROM was run in an emulator and watched, by the probe named ([OBSERVING.md](OBSERVING.md)) | whatever that run did not do |

One run has walked the shortest way from a new game to Mammon, 95 doors, with the bosses' defeats supplied and random
fights held off ("What was seen running", below). No run recorded here plays the game through with its battles.

## The places

The game sorts its rooms into places itself. `gMapLocationTable` (`src/interface/start_menu.c`) lists the rooms under
ten pictures, and under marks on each picture. The Start menu's Map page uses it to choose the picture and to draw
Brian's mark where he is ([INTERFACE.md](INTERFACE.md#the-map-page)). Six pictures are maps of a region, with its towns,
forests and caves lettered on them. The other four are cards that give only a name, for places that are on no map. This
is that list:

<!-- world.py: regions -->
| Region | Name | In English | Its rooms, by mark on the picture |
|---|---|---|---|
| 0 | ホーリープレイン | Holy Plains (Quest 64: Holy Plan) | the open land: map 2; インパネス / Melrode: map 0 rooms 0-1, map 13, map 15 rooms 0-12; ダーラム / Dondoran: map 1, map 14 rooms 0-12, 14-15, map 16 rooms 0-4, 6-14; [a house]: map 16 room 5; [a house]: map 16 room 21; ジャンバットの森 / Connor Forest: map 31 |
| 1 | ダーラムフラット | Dondoran Flats | the open land: map 3 room 0; [a house]: map 16 rooms 15-20; [a ferry landing]: map 3 room 1; グレンゴーの森 / Glencoe Forest: map 32 |
| 2 | ウエストアングルス | West Carmagh | the open land: map 5 room 0; [a ferry landing]: map 5 room 1; ララプール / Larapool: map 4, map 17, map 18 rooms 0-4; ハリエル / Normoon: map 6, map 19, map 20; [a house]: map 18 room 6; [a house]: map 18 room 5; [a house]: map 18 room 7; ウィンドワードの森 / Windward Forest: map 33; タスクハザード / Cull Hazard: map 27; ブルーケイプ / Blue Cave: map 26 |
| 3 | リディーンサバーブ | East Limelin | the open land: map 7 room 0; [a ferry landing]: map 7 room 1; リディーン城 / Limelin: map 8, map 22 rooms 0-21, map 21; [a house]: map 22 room 22; [a house]: map 22 room 23; ヴェラグーントンネル / Baragoon Tunnel: map 28 |
| 4 | ディンガム砂漠 | Dindom Dries | the open land: map 9; グリノス / Greenoch: map 23 rooms 0-5; [a house]: map 23 room 19; [a house]: map 23 rooms 20-21; ボイルドホール / Boil Hole: map 29 |
| 5 | ヴェラグーンムーア | Baragoon Moor | the open land: map 11 room 2; [a house]: map 23 rooms 22-25; ブラニック / Brannoch: map 23 rooms 6-18, map 11 room 0; ブラニックの城 / Brannoch Castle: map 30, map 11 rooms 1, 3-7 |
| 6 | アクア島 | Isle of Skye | the card: map 12 rooms 0-1, map 25 rooms 0-1, map 35 |
| 7 | レノス湖 | Loch Kilderey | the card: map 25 rooms 2-5, 8-9, map 12 room 2 |
| 8 | シェルウッド | Shamwood | the card: map 10, map 24 |
| 9 | 浮かぶ精霊院 | The World of Mammon, Floating Monastery | the card: map 0 rooms 2-4, map 14 room 13, map 34, map 15 room 13, map 25 rooms 6-7 |
<!-- end -->

The list has slips that never show. It names three rooms that do not exist: 17.8 at Larapool's mark, and 25.24 and 25.25
under the last picture. Those two stand where 22.24 and 22.25 belong, which are in no list. A room in no list gets the
last picture, and that is theirs.

The maps, with the place each belongs to. *Kind* is the map's own flag (`MAP_IS_TOWN`, `MAP_IS_INTERIOR`,
`MAP_IS_FIELD`, `MAP_IS_DUNGEON`). With the flags of single rooms (`SUBMAP_NO_RETURN`, `SUBMAP_NO_EXIT`) it decides
where the Wings and the Return and Exit spells work ([GAME_FLOW.md](GAME_FLOW.md)):

<!-- world.py: maps -->
| Map | Name | In the source | Kind | Rooms | Characters | Chests | Spirits | Rooms with fights |
|---|---|---|---|---|---|---|---|---|
| 0 | rooms of: インパネス / Melrode; 浮かぶ精霊院 / The World of Mammon | `MAP_MELRODE` | town | 5 | 12 |  | 2 |  |
| 1 | ダーラム / Dondoran | `MAP_DONDORAN` | town | 1 | 3 |  | 1 |  |
| 2 | ホーリープレイン / Holy Plains | `MAP_HOLY_PLAINS` | field | 1 |  |  | 2 | 1 |
| 3 | ダーラムフラット / Dondoran Flats | `MAP_DONDORAN_FLATS` | field | 2 | 1 |  | 3 | 1 |
| 4 | ララプール / Larapool | `MAP_LARAPOOL` | town | 3 | 3 |  | 3 |  |
| 5 | ウエストアングルス / West Carmagh | `MAP_WEST_CARMAGH` | field | 2 | 1 |  | 3 | 1 |
| 6 | ハリエル / Normoon | `MAP_NORMOON` | town | 1 | 3 |  | 3 |  |
| 7 | リディーンサバーブ / East Limelin | `MAP_EAST_LIMELIN` | field | 2 | 1 |  | 4 | 1 |
| 8 | リディーン / Limelin | `MAP_LIMELIN` | town | 2 | 5 |  | 5 |  |
| 9 | ディンガム砂漠 / Dindom Dries | `MAP_DINDOM_DRIES` | field | 1 |  | 1 | 6 | 1 |
| 10 | シェルウッド / Shamwood | `MAP_SHAMWOOD` | field | 2 |  |  | 4 |  |
| 11 | rooms of: ブラニック / Brannoch; ブラニックの城 / Brannoch Castle; ヴェラグーンムーア / Baragoon Moor | `MAP_BRANNOCH_AND_MOOR` | field | 8 | 1 |  | 5 | 2 |
| 12 | rooms of: アクア島 / Isle of Skye; レノス湖 / Loch Kilderey | `MAP_ISLE_OF_SKYE` | field | 3 | 1 |  | 4 | 1 |
| 13 | メルロード精霊院 / Melrode Monastery | `MAP_MELRODE_MONASTERY` | interior | 18 | 8 | 4 |  |  |
| 14 | ダーラム城 / Dondoran Castle; room 13: 浮かぶ精霊院 / The World of Mammon | `MAP_DONDORAN_CASTLE` | interior | 16 | 9 | 9 | 2 |  |
| 15 | rooms of: インパネス / Melrode; 浮かぶ精霊院 / The World of Mammon | `MAP_MELRODE_HOUSES` | interior | 14 | 8 | 1 |  |  |
| 16 | rooms of: ダーラム / Dondoran; ホーリープレイン / Holy Plains; ダーラムフラット / Dondoran Flats | `MAP_DONDORAN_HOUSES` | interior | 22 | 17 |  | 1 |  |
| 17 | ララプール / Larapool | `MAP_LARAPOOL_INN` | interior | 8 | 7 | 1 |  |  |
| 18 | rooms of: ララプール / Larapool; ウエストアングルス / West Carmagh | `MAP_LARAPOOL_HOUSES` | interior | 8 | 10 |  |  |  |
| 19 | ハリエル / Normoon | `MAP_NORMOON_ROOMS` | interior | 4 |  | 4 |  | 2 |
| 20 | ハリエル / Normoon | `MAP_NORMOON_HOUSES` | interior | 12 | 9 |  |  |  |
| 21 | リディーン城 / Limelin Castle | `MAP_LIMELIN_CASTLE` | interior | 13 | 10 | 6 | 3 |  |
| 22 | rooms of: リディーン城 / Limelin; リディーンサバーブ / East Limelin; 浮かぶ精霊院 / The World of Mammon | `MAP_LIMELIN_HOUSES` | interior | 26 | 15 | 4 | 3 |  |
| 23 | rooms of: グリノス / Greenoch; ブラニック / Brannoch; ディンガム砂漠 / Dindom Dries; ヴェラグーンムーア / Baragoon Moor | `MAP_GREENOCH_BRANNOCH_HOUSES` | interior | 26 | 20 | 7 | 2 |  |
| 24 | シェルウッド / Shamwood | `MAP_SHAMWOOD_ROOMS` | interior | 3 | 1 | 10 | 6 |  |
| 25 | rooms of: アクア島 / Isle of Skye; レノス湖 / Loch Kilderey; 浮かぶ精霊院 / The World of Mammon | `MAP_SKYE_AND_SHIP_ROOMS` | interior | 10 | 4 | 1 | 3 |  |
| 26 | ブルーケイプ / Blue Cave | `MAP_BLUE_CAVE` | dungeon | 5 | 2 | 5 | 7 | 1 |
| 27 | タスクハザード / Cull Hazard | `MAP_CULL_HAZARD` | dungeon | 1 |  | 5 | 2 | 1 |
| 28 | ヴェラグーントンネル / Baragoon Tunnel | `MAP_BARAGOON_TUNNEL` | dungeon | 1 |  | 7 | 5 | 1 |
| 29 | ボイルドホール / Boil Hole | `MAP_BOIL_HOLE` | dungeon | 1 |  | 5 | 2 | 1 |
| 30 | ブラニック城 / Brannoch Castle | `MAP_BRANNOCH_CASTLE` | dungeon | 16 | 3 | 11 | 2 | 6 |
| 31 | ジャンバットの森 / Connor Forest | `MAP_CONNOR_FOREST` | dungeon | 3 |  | 4 | 5 | 1 |
| 32 | グレンゴーの森 / Glencoe Forest | `MAP_GLENCOE_FOREST` | dungeon | 3 | 1 | 1 | 6 | 1 |
| 33 | ウィンドワードの森 / Windward Forest | `MAP_WINDWARD_FOREST` | dungeon | 3 |  | 2 | 4 | 1 |
| 34 | 浮かぶ精霊院 / The World of Mammon | `MAP_WORLD_OF_MAMMON` | dungeon | 11 | 2 |  |  | 8 |
| 35 | アクア島 / Isle of Skye | `MAP_NEPTYS_LAIR` | dungeon | 1 |  |  |  |  |
<!-- end -->

**How the places join.** "and" is a way in both directions, "to" a way in one only:

<!-- world.py: joins -->
| Place | Place | Doors | Test |
|---|---|---|---|
| ホーリープレイン / Holy Plains | インパネス / Melrode | 0.0 and 2.0 |  |
| ホーリープレイン / Holy Plains | ダーラム / Dondoran | 1.0 and 2.0 |  |
| ホーリープレイン / Holy Plains | ジャンバットの森 / Connor Forest | 2.0 and 31.0 |  |
| ジャンバットの森 / Connor Forest | ダーラムフラット / Dondoran Flats | 3.0 and 31.0 | needs `ITEM_EARTH_ORB` (31.0 to 3.0) |
| ダーラムフラット / Dondoran Flats | グレンゴーの森 / Glencoe Forest | 3.0 and 32.0 |  |
| ダーラムフラット / Dondoran Flats | レノス湖 / Loch Kilderey | 3.1 to 25.5, 25.9 to 3.1 |  |
| グレンゴーの森 / Glencoe Forest | ブルーケイプ / Blue Cave | 26.0 and 32.0 | needs `ITEM_WATER_JEWEL` |
| ウエストアングルス / West Carmagh | ララプール / Larapool | 4.0 and 5.0 |  |
| ウエストアングルス / West Carmagh | ウィンドワードの森 / Windward Forest | 5.0 and 33.0 | needs `ITEM_WIND_JADE` |
| ウエストアングルス / West Carmagh | タスクハザード / Cull Hazard | 5.0 and 27.0 |  |
| ウエストアングルス / West Carmagh | レノス湖 / Loch Kilderey | 5.1 to 25.8, 25.5 to 5.1 | needs `ITEM_WATER_JEWEL` (5.1 to 25.8) |
| ララプール / Larapool | ブルーケイプ / Blue Cave | 4.2 and 26.0, 26.2 to 4.0 | needs `ITEM_WATER_JEWEL` (26.2 to 4.0) |
| ハリエル / Normoon | ウィンドワードの森 / Windward Forest | 6.0 and 33.0 |  |
| ハリエル / Normoon | タスクハザード / Cull Hazard | 6.0 and 27.0 |  |
| タスクハザード / Cull Hazard | ディンガム砂漠 / Dindom Dries | 9.0 and 27.0 | needs `ITEM_FIRE_RUBY` |
| ブルーケイプ / Blue Cave | アクア島 / Isle of Skye | 25.1 and 26.4 | needs `ITEM_WATER_JEWEL` (26.4 to 25.1) |
| ブルーケイプ / Blue Cave | レノス湖 / Loch Kilderey | 26.4 to 12.2 | refuses `ITEM_WATER_JEWEL` |
| リディーンサバーブ / East Limelin | リディーン城 / Limelin | 7.0 and 8.0 |  |
| リディーンサバーブ / East Limelin | ヴェラグーントンネル / Baragoon Tunnel | 7.0 and 28.0 |  |
| リディーンサバーブ / East Limelin | レノス湖 / Loch Kilderey | 7.1 to 25.9, 25.8 to 7.1 |  |
| ヴェラグーントンネル / Baragoon Tunnel | ディンガム砂漠 / Dindom Dries | 9.0 and 28.0 |  |
| ディンガム砂漠 / Dindom Dries | グリノス / Greenoch | 9.0 and 23.5, 9.0 and 23.0 |  |
| ディンガム砂漠 / Dindom Dries | ボイルドホール / Boil Hole | 9.0 and 29.0 |  |
| ディンガム砂漠 / Dindom Dries | シェルウッド / Shamwood | 9.0 and 10.0 |  |
| ボイルドホール / Boil Hole | ヴェラグーンムーア / Baragoon Moor | 11.2 and 29.0 |  |
| ヴェラグーンムーア / Baragoon Moor | ブラニック / Brannoch | 11.0 and 11.2 |  |
| ブラニック / Brannoch | ブラニックの城 / Brannoch Castle | 11.0 and 11.1 |  |
| ブラニックの城 / Brannoch Castle | 浮かぶ精霊院 / The World of Mammon | 11.7 to 0.2 | needs `ITEM_ELETALE_BOOK` |
| アクア島 / Isle of Skye | レノス湖 / Loch Kilderey | 12.1 and 25.2 |  |
<!-- end -->

**The three ferries** (渡し舟, as the ferryman Morague calls them) run one way round: from the Dondoran Flats to West
Carmagh, on to East Limelin, and back to the Dondoran Flats. A crossing is a room, the boat's cabin, with one door in
and one door out on the other shore.

## What opens the way

Three things decide where Brian can go from the room he is in.

**1. Doors that test an item.** Of the 538 doors, 17 let him through only while he holds a certain item and two only
while he does not (`DOOR_NEEDS_ITEM`, `DOOR_REFUSES_ITEM`, `CheckDoorKeyItem`). A door whose test fails gives no
message. The game passes over it as if it were not there, and takes the next door in the room's list that he stands in.
Six items are tested:

<!-- world.py: keys -->
| Item | Name | Quest 64 | Where it comes from | Doors that need it | Doors that refuse it |
|---|---|---|---|---|---|
| 20 | 大地のオーブ | Earth Orb | ソルバリン / Solvaring drops it (31.1) | 14.1 to 14.12, 31.0 to 3.0 |  |
| 21 | ウィンドジェイド | Wind Jade | ゼルス / Zelse drops it (33.0) | 4.1 to 17.7, 5.0 to 33.0, 14.9 to 14.15, 14.12 to 14.7, 33.0 to 5.0 |  |
| 22 | ウォータージュエル | Water Jewel | ネプティー / Nepty drops it (35.0) | 5.1 to 25.8, 25.0 to 25.1, 26.0 to 32.0, 26.2 to 4.0, 26.4 to 25.1, 32.0 to 26.0 | 17.0 to 17.6, 26.4 to 12.2 |
| 23 | ファイヤールビー | Fire Ruby | ファーゴ / Fargo drops it (29.0) | 9.0 to 27.0, 27.0 to 9.0 |  |
| 24 | エーテルの書 | Eletale Book | シャノン / Shannon gives it (11.4) | 11.7 to 0.2 |  |
| 25 | 闇の牢獄のカギ | Dark Gaol Key | シャノン / Shannon gives it (34.3) | 34.3 to 34.10 |  |
<!-- end -->

The doors test the item, not the story: whoever holds it can pass, whether or not the boss that drops it was beaten.
Nothing in the game takes a key item away
([GAME_FLOW.md](GAME_FLOW.md#the-storys-progress-the-bosses-flags-and-the-key-items)).

The people explain most of them (the strings are in `assets/text/npc.dialogue.txt`):
- **Earth Orb.** In thanks for Solvaring's defeat, King Scottfort opens the hidden door behind the throne, to the
  treasure room (`DLG_NPC_3080`); the door there asks for the Orb (14.1 to 14.12). Until then, the king says, the
  thieves have closed the way to Loch Kilderey (`DLG_NPC_2E70`): Connor Forest's door to the Dondoran Flats, 31.0 to
  3.0.
- **Wind Jade.** When the wind is back, Leila asks Brian to come to the room of the Crystal Well, outside the inn (4.1
  to 17.7; `DLG_NPC_40A0`). There the guarding water is drawn off (`DLG_NPC_4278`), which opens the way to the Blue
  Cave.
- **Water Jewel.** Kelly, in Glencoe Forest, says that it should open the way to the Blue Cave (32.0 to 26.0;
  `DLG_NPC_7BC0`). At West Carmagh, Morague's boat to Limelin cannot leave because of strange currents in the lake,
  until Nepty is beaten (5.1 to 25.8; `DLG_NPC_84E0`).
- **Fire Ruby.** Zonne, in Greenoch, says that it opens the way from the desert through Cull Hazard to the town of
  Normoon (9.0 to 27.0; `DLG_NPC_76B8`).
- **The Eletale Book.** Shannon, who gives it, sends Brian with it to the stone circle ahead (11.7 to 0.2;
  `DLG_NPC_0858`).

**2. Bosses.** A boss bars the way without any door saying so. The fight starts when Brian comes within a certain
distance of the boss (`IsNearBoss`, `gBossTalkRadii`). While it lasts the game tests no door (`CheckDoorTriggers`), and
a boss's battle cannot be escaped ([BATTLE.md](BATTLE.md)). In six rooms the circle lies right across the way to a door,
so only beating the boss opens it:

<!-- world.py: bosses -->
| Boss | Name | In English | Room | Where | The fight starts within | Bars the way | Drop |
|---|---|---|---|---|---|---|---|
| 0 | ソルバリン | Solvaring | 31.1 | ジャンバットの砦 / Connor Fortress | 75 units | no: the one door is the one Brian came in by | 20, Earth Orb |
| 1 | ゼルス | Zelse | 33.0 | ウィンドワードの森 / Windward Forest | 130 units | between 6.0 or 33.1 and 5.0 | 21, Wind Jade |
| 2 | ネプティー | Nepty | 35.0 | アクア島 / Isle of Skye | 65 units | no: the one door is the one Brian came in by | 22, Water Jewel |
| 3 | シルフ | Sylph (Quest 64: Shilf) | 28.0 | ヴェラグーントンネル / Baragoon Tunnel | 140 units | between 7.0 and 9.0 | none |
| 4 | ファーゴ | Fargo | 29.0 | ボイルドホール / Boil Hole | 120 units | between 9.0 and 11.2 | 23, Fire Ruby |
| 5 | ギルティー | Guilty | 30.10 | ブラニック城 / Brannoch Castle | 80 units | between 30.3 and 30.2 | none |
| 6 | ギース | Beigis | 30.14 | ブラニック城 / Brannoch Castle | 140 units | to 30.6 | none |
| 7 | マモン | Mammon | 34.10 | 浮かぶ精霊院 / The World of Mammon | 160 units | to 34.1 | none |
<!-- end -->

That the circle leaves no way round is worked out from the room's walls, for a mover half as wide as Brian: where not
even that one gets past, Brian does not either. What can be reached in a boss's room while he stands is worked out with
this mover. Everything else about walls on this page is worked out with one 0.8 times as wide as Brian. The two widths
differ on purpose ("Two widths for the walls", under [The data, for tools](#the-data-for-tools)). A beaten boss is not
loaded again (`LoadMapBoss`).

**3. Walls inside a room.** In nine rooms the walls part some doors from others: 4.1, 11.4, 14.5, 14.6, 14.7, 21.5,
25.2, 26.0 and 26.1. To cross such a room he has to leave it by one door and come back by another. In the Blue Cave the
way from Larapool's side to the Crystal Valley goes 26.0, 26.1, 26.0, 26.1, 26.0, 26.2. A list of doors alone does not
show this, and a new door placed in the wrong part would change the story's order.

### The order this makes

From a new game, each step does the one thing that opens something new. The counts are of what is connected by then:

<!-- world.py: steps -->
| Step | What is done | Rooms connected | Of them new | Where the new ones are | Spirits so far | Chests so far |
|---|---|---|---|---|---|---|
| 0 | a new game | 65 | 65 | インパネス / Melrode (31), ダーラム / Dondoran (28), ホーリープレイン / Holy Plains (3), ジャンバットの森 / Connor Forest (3) | 11 | 15 |
| 1 | Solvaring is beaten in 31.1 and drops item 20, Earth Orb | 114 | 49 | ララプール / Larapool (14), ハリエル / Normoon (13), ダーラムフラット / Dondoran Flats (8), ウエストアングルス / West Carmagh (5), グレンゴーの森 / Glencoe Forest (3), ウィンドワードの森 / Windward Forest (3), ダーラム / Dondoran (1), レノス湖 / Loch Kilderey (1), タスクハザード / Cull Hazard (1) | 32 | 30 |
| 2 | Zelse is beaten in 33.0 and drops item 21, Wind Jade | 130 | 16 | ブルーケイプ / Blue Cave (5), アクア島 / Isle of Skye (4), レノス湖 / Loch Kilderey (4), ララプール / Larapool (2), ダーラム / Dondoran (1) | 49 | 37 |
| 3 | Nepty is beaten in 35.0 and drops item 22, Water Jewel | 173 | 45 | リディーン城 / Limelin (37), リディーンサバーブ / East Limelin (4), レノス湖 / Loch Kilderey (2), アクア島 / Isle of Skye (1), ヴェラグーントンネル / Baragoon Tunnel (1); no longer connected: 12.2, 17.6 | 70 | 52 |
| 4 | Sylph is beaten in 28.0 | 189 | 16 | グリノス / Greenoch (6), シェルウッド / Shamwood (5), ディンガム砂漠 / Dindom Dries (4), ボイルドホール / Boil Hole (1) | 89 | 70 |
| 5 | Fargo is beaten in 29.0 and drops item 23, Fire Ruby | 216 | 27 | ブラニック / Brannoch (14), ブラニックの城 / Brannoch Castle (8), ヴェラグーンムーア / Baragoon Moor (5) | 97 | 78 |
| 6 | Guilty is beaten in 30.10 | 223 | 7 | ブラニックの城 / Brannoch Castle (7) | 98 | 88 |
| 7 | Beigis is beaten in 30.14 | 229 | 6 | ブラニックの城 / Brannoch Castle (6) | 98 | 88 |
| 8 | Shannon gives item 24, Eletale Book, in 11.4 | 246 | 17 | 浮かぶ精霊院 / The World of Mammon (17) | 98 | 88 |
| 9 | Shannon gives item 25, Dark Gaol Key, in 34.3 | 247 | 1 | 浮かぶ精霊院 / The World of Mammon (1) | 98 | 88 |
<!-- end -->

At every step there is exactly one such thing, so the doors, the walls and the bosses fix the order of the story. Seven
bosses and five of the six key items are needed: with any one of them left out, no chain of doors leads to Mammon. The
sixth, the Fire Ruby, opens a second way between two places that are both connected already. The Wings and the Return
and Exit spells change nothing in this: each pair of Wings is given in the very town it leads to, and the spells lead
only to places Brian has already been.

The shortest chain of doors from a new game to Mammon, 95 in all (the shortest, not the way the story leads a player):

<!-- world.py: route -->
| Step | What is done | Doors | The rooms on the way |
|---|---|---|---|
| 1 | Solvaring is beaten in 31.1 | 10 | 13.17 13.14 13.15 13.12 13.9 13.0 0.1 0.0 2.0 31.0 31.1 |
| 2 | Zelse is beaten in 33.0 | 9 | 31.1 31.0 3.0 3.1 25.5 5.1 5.0 27.0 6.0 33.0 |
| 3 | Nepty is beaten in 35.0 | 22 | 33.0 5.0 4.0 17.0 17.1 4.1 17.7 4.2 26.0 26.1 26.0 26.1 26.0 26.2 26.3 26.4 12.2 25.2 25.3 25.2 12.1 12.0 35.0 |
| 4 | Sylph is beaten in 28.0 | 13 | 35.0 12.0 25.0 25.1 26.4 26.3 26.2 4.0 5.0 5.1 25.8 7.1 7.0 28.0 |
| 5 | Fargo is beaten in 29.0 | 2 | 28.0 9.0 29.0 |
| 6 | Guilty is beaten in 30.10 | 9 | 29.0 11.2 11.0 11.1 30.0 30.7 30.1 30.9 30.2 30.10 |
| 7 | Beigis is beaten in 30.14 | 6 | 30.10 30.3 30.12 30.4 30.13 30.5 30.14 |
| 8 | Shannon gives item 24, Eletale Book, in 11.4 | 5 | 30.14 30.6 11.3 11.4 11.5 11.4 |
| 9 | Shannon gives item 25, Dark Gaol Key, in 34.3 | 18 | 11.4 11.6 11.7 0.2 34.0 34.6 14.13 34.7 34.4 22.24 34.2 34.5 25.6 25.7 34.9 15.13 0.3 34.8 34.3 |
| 10 | Mammon is reached in 34.10 | 1 | 34.3 34.10 |
<!-- end -->

**What closes behind him.** Four ways are shut again, or cannot be walked back:
- **Into Beigis's part of the castle.** From 30.4 a door leads to 30.13, where Shannon and Bart are, and from there the
  way goes only on: to Beigis, the top of the castle and the World of Mammon. No chain of doors leads back from any of
  those 27 rooms, and neither the Wings nor the Return and Exit spells work in them. Once Brian goes through, the other
  220 rooms are closed to him, and only a defeat can open them again. It takes him to the inn where he last rested
  (`gSavedMap`, `gSavedSubmap`), so it depends on where that was. If he last rested before that door (the nearest inn is
  30.15, beside it), he is back in the rest of the world. If he has rested since, at 15.13, the one inn beyond the door,
  a defeat takes him to 15.13, and the 220 rooms stay closed.
- **The two doors that refuse the Water Jewel.** He never loses it, so from step 3 on two rooms cannot be entered: 17.6
  in Larapool, where Leila stands, and 12.2, the pirate ship's deck out on the lake, where Kiliac stands. Neither has a
  chest or a spirit, and both people are placed a second time, in 17.7 and 25.0. What is lost is what they say in the
  first room.
- **Epona's circle to the pirate ship, until Nepty is beaten.** From the ship and the Isle of Skye (12.0 to 12.2, 25.0,
  25.2 to 25.4, 35.0) neither doors nor Wings nor spells lead back, until the Water Jewel opens the back room of
  Colleen's house (25.0 to 25.1).
- **The ferry to West Carmagh, until the same step.** No chain of doors leads back from the far shore to the Dondoran
  Flats before the Water Jewel lets the next ferry leave. From the land there the White and the Yellow Wings do, and so
  does the Return spell, until Brian leaves Larapool for the open land or enters Normoon, which moves the spell's point.

**One spot, two places.** The game has no way to change where a door leads, so it puts two doors in one spot with
opposite tests. In 26.4, the back room of Epona's cottage, the spot is a magic circle (魔法陣). Epona sends Brian through
it to the Isle of Skye (`DLG_NPC_8970`). Without the Water Jewel it drops him on the pirates' ship instead (12.2), whose
captain complains of a spirit tamer falling out of the sky (`DLG_NPC_8150`). With it, he comes out in Colleen's house on
the island (25.1).

**One place, two rooms.** A room cannot change either, so a place that changes is two rooms. 4.1 and 4.2 are the same
corner of Larapool before and after the water is drawn off: the door to the Blue Cave works only in 4.2, which the
Crystal Well's one door leads out to. 12.1 and 12.2 are the same ship's deck, lying at the Isle of Skye and out on the
lake. People move in the same way. A character is always in the room the record names, so Leila is in 17.6 and in 17.7,
and Kiliac in 12.2 and in 25.0.

**The stone circles** (ストーンサークル) are doors too. The people name three: the one on the Isle of Skye's hill, to the lake
bed where Nepty waits (12.0 to 35.0; `DLG_NPC_7EA8`); the one outside Epona's cottage, back to Larapool (26.2 to 4.0,
with the Water Jewel; `DLG_NPC_8B68`); and the one on the roof of Brannoch Castle, to the World of Mammon (11.7 to 0.2,
with the Eletale Book; `DLG_NPC_0858`, `gEndingScene4Page2Text`).

### Places worth knowing

**A desert with no edge.** In the Dindom Dries (9.0) ten doors along the east and south sides lead back into the same
room, about 1,500 units back the way he came and facing the same way. Walking on, he crosses the same stretch again and
again, so the desert seems endless. The way into Shamwood lies inside that stretch, at x 3600, z 3000. The castles'
books call it a phantom town (まぼろしの町; 14.9, `DLG_SIGN_0780`) and a vanished one (消えた町; 21.6, `DLG_SIGN_0A68`).

**A spirit behind a gap exactly as wide as Brian.** By step 6 all 98 spirits and all 88 chests are connected. That is
worked out from the doors, the bosses and the walls. For the chests and for 97 of the spirits it rests on that alone:
none of the runs on this page took them. The other spirit is connected only just, so its way was tried on the original
ROM.

It stands in Shamwood's first room (10.0), at x -82, z 1038, outside the corridor's west wall. An unmarked channel leads
to it round the outside of the building, from a crack at the corridor's south-east corner (x 25, z 1020 to 1027). The
crack is 7.0 units wide, and the walls push Brian away only when he is nearer to them than 3.5 (`PushOutOfWallSegment`),
so he fits with nothing to spare. In the `hidden_spirit` probe, set down in the corridor and moved with the stick alone,
he slid through, held by the two walls in the middle of the crack, walked round the building and took the spirit.

**The last stretch.** The World of Mammon, the floating monastery (浮かぶ精霊院), is 20 rooms from six maps: 0, 14, 15, 22, 25
and 34. Of its 25 doors 21 lead one way only, and some of them back to a room already passed. From the stone circle
(11.7) the shortest way to Mammon goes through 17 of the 18 rooms that are connected. Several are drawn as places from
earlier in the story: 15.13 with the models of a house in Melrode (15.0), 22.24 and 22.25 with those of two rooms in
Limelin (22.2, 22.3), 25.6 and 25.7 with the pirate ship's (25.2, 25.3), each under a light of its own
(`Submap.modelSet`, `.light`). 0.3 is laid out as Melrode's street. Nine of the town's doors stand in their places and
do not open; the tenth leads on.

**Rooms no one enters.** No chain of doors brings Brian to eight rooms:
- 0.4, 19.0, 19.1, 20.3, 20.4 and 30.11, which no working door leads to (eight doors have a box of no size and never
  trigger). The same is true in Quest 64;
- 13.13 and 13.16, two empty corridors of the monastery that can be entered only from each other. In Quest 64 the way
  out leads through them ("What differs from Quest 64", below).

34.1, behind Mammon, has a door that leads to it but is never entered. The door stands inside Mammon's circle, and
Mammon's defeat starts the ending, whose seven scenes play in other rooms
([GAME_FLOW.md](GAME_FLOW.md#the-opening-and-the-ending)). A Shannon stands there whose line is an empty string
(`DLG_NPC_0C90`), and the music table gives the room the ending's song (`gMapBgmTable`, `SONG_ENDING`): what is left, it
seems, of a scene that was once to play there. It could not be entered as it is. The door names the room's entrance 2,
and the room has only entrance 0. It is the only door in the game that names an entrance its room does not have. Brian's
place is then read from the data that follows: z comes out as 1.1e-44, a number too small for the console's
floating-point unit to take. Entered that way in ares, by force, the room stopped the game at the first poll of the
floor (a single run, not one of the kit's probes).

### What was seen running

Three probes of the observation kit show parts of this on the original ROM, in an emulator:
- **The way to Mammon can be walked (`story_route`).** From a new game, Brian goes through the 95 doors of the table
  above, in 82 rooms, by the stick alone, along paths found on each room's walls. He is never set down anywhere. Each
  door the game took him through was the one in the table, and the run ended as Mammon's scene began: 162,000 units, 50
  minutes after power-on. It is a walk, not a play-through. The probe marks the seven bosses on the way as beaten, hands
  Brian the items they drop, and keeps random fights from starting. Only the Book and the Key he gets as a player does,
  from Shannon, by talking. So on this route no slope, gap in the floor or prop holds him, and there is room to pass the
  people, whom his paths went round.
- **The doors test the items as listed (`key_doors`).** Brian is set down in each of the 19 doors that test an item,
  once without it and once with it. In all 38 visits the game did what the tables say: 17 times it left the door shut,
  and 21 times it took him into the room named here (in the spot with two doors, by the one whose test passed).
- **The spirit behind the narrow gap can be taken (`hidden_spirit`).** Set down in the corridor in Shamwood, Brian slips
  through the crack and takes it, by the stick alone. It is the only one of the 98 that these runs took.

They do not show the battles, the ending, the rooms off the route, that a way is easy to find, or that the game can be
finished. What no probe is named for is read from the data and the code.

## The people

157 records place people, under 139 names, in 102 rooms. A record names a room and a place in it, and nothing else: no
story flag, item or time of day decides who is there ([NPCS.md](NPCS.md)). What changes is what they say and what they
give:

| What talking to them does | Records |
|---|---|
| they say the same thing each time (`NPC_TALK_MESSAGE`) | 72 |
| they say something else once a certain boss is beaten (`NPC_TALK_BOSS_FLAG`) | 52: 19 after Solvaring, 12 after Zelse, 10 after Nepty, 3 after Sylph, 8 after Fargo |
| they let Brian rest and save (`NPC_TALK_INN`) | 17 |
| they give an item whenever he holds none of it (`NPC_TALK_ITEM`) | 16 |

Some have several records. Shannon has twelve: at eight of the inns along the way, where the Eletale Book and the Dark
Gaol Key are given, and in two more rooms. The ferryman Morague has three, one at each landing. Kiliac, Epona, Leila and
Leonardo have two each, and so do the sheep. All but one, the Shannon of 34.1, are within reach at some step. The
ending's seven scenes place twelve more records of their own ([PRESENTATION.md](PRESENTATION.md#the-endings-scenes)),
which are not counted here.

**Where the game is saved.** The game saves only at its 17 inns, and each save is listed under the place's name
(`gSavePlaceNames`, `DrawSaveList`):

<!-- world.py: inns -->
| Row of `gSavePlaceNames` | Name | In English | Room | Innkeeper |
|---|---|---|---|---|
| 0 | インパネスの宿屋 | Melrode Inn | 15.5 | フォンダ / Agnes |
| 1 | ダーラムの宿屋 | Dondoran Inn | 16.7 | グラーバ / Gilbert |
| 2 | ダーラムフラットの宿屋 | Dondoran Flats Inn | 16.15 | テルマ / Teruma |
| 3 | ウェストアングルスの宿屋 | West Carmagh Inn | 18.6 | エフネ / Efna |
| 4 | ララプールの宿屋 | Larapool Inn | 17.0 | パブル / Alexandir |
| 5 | タスクハザードの家 | Cull Hazard Cottage | 18.7 | ドロージェ / Dorothy |
| 6 | ハリエルの宿屋 | Normoon Inn | 20.5 | ライシャ / Rysha |
| 7 | リディーンサバーブの船着き場 | Limelin Wharf | 22.22 | バスチオン / Sabastian |
| 8 | リディーンの宿屋 | Limelin Inn | 22.14 | クラウン / Canny |
| 9 | グリノスの宿屋 | Greenoch Inn | 23.0 | ダーザ / Edward |
| 10 | ディンガム砂漠の家 | Dindom Dries Hut | 23.19 | ギャリソン / Gelson |
| 11 | ヴェラグーンムーアの家 | Baragoon Moor House | 23.22 | パシオン / Bation |
| 12 | ブラニックの宿屋 | Brannoch Inn | 23.8 | ブフ / Stewart |
| 13 | エポナの家 | Epona's Cottage | 26.3 | チャッピー / Chappy |
| 14 | 海賊船 | Pirate Ship (Quest 64: Seagoing Ship) | 25.3 | ビヨルン / Boren |
| 15 | ブラニック城 | Brannoch Castle | 30.15 | リオン / Leonardo |
| 16 | 浮かぶ精霊院 | Floating Monastery | 15.13 | エポナ / Epona |
<!-- end -->

**Who gives something.** Each asks nothing for it, and gives it again when he has used it up:

<!-- world.py: givers -->
| Item | Given by | Room | Where |
|---|---|---|---|
| 2, Honey Bread | マギー / Maggie | 16.13 | ダーラム / Dondoran |
| 2, Honey Bread | ヘクト / Hector | 20.2 | ハリエル / Normoon |
| 3, Healing Potion | ブロンズ / Bronze | 23.5 | グリノス / Greenoch |
| 5, Dew Drop | マーブル / Mable | 16.13 | ダーラム / Dondoran |
| 6, Mint Leaves | プルーデ / Pat | 13.7 | メルロード精霊院 / Melrode Monastery |
| 6, Mint Leaves | ガリータ / Galita | 17.0 | ララプールの宿屋 / Larapool Inn |
| 7, Heroes Drink | レット / Rhett | 22.20 | リディーン城 / Limelin |
| 7, Heroes Drink | ファッケル / Morris | 23.18 | ブラニック / Brannoch |
| 14, White Wings | ギャラント / Ingram | 15.11 | インパネス / Melrode |
| 15, Yellow Wings | キスリング / Thom | 16.14 | ダーラム / Dondoran |
| 16, Blue Wings | ジーリョ / Jiryo | 18.4 | ララプール / Larapool |
| 17, Green Wings | アネット / Anette | 20.11 | ハリエル / Normoon |
| 18, Red Wings | リング / Ring | 22.21 | リディーン城 / Limelin |
| 19, Black Wings | トーム / Tom | 23.14 | ブラニック / Brannoch |
| 24, Eletale Book | シャノン / Shannon | 11.4 | ブラニックの城 / Brannoch Castle |
| 25, Dark Gaol Key | シャノン / Shannon | 34.3 | 浮かぶ精霊院 / The World of Mammon |
<!-- end -->

## Items, chests and spirits

There are 26 items. 20 to 25 are the key items. The rest can be used: the food and medicine anywhere, the Wings in the
open, the six battle items in a battle.

<!-- world.py: items -->
| Item | Name | In English | Usable | Effect | Chests, by room | Given in room | Dropped by |
|---|---|---|---|---|---|---|---|
| 0 | 精霊の光 | Spirit Light | field, battle | restores all HP | 23.24, 24.2, 29.0, 30.13, 30.15 |  | アポピス / Apophis, スプライト / Sprite |
| 1 | 焼き立てパン | Fresh Bread | field, battle | restores 50 HP | 13.7, 13.11 (2), 14.10 (2), 14.14, 15.12, 19.2 (2), 19.3 |  | アンブレラン / Bumbershoot, ウェアラビット / Were Hare, ウッドドール / Marionasty, オークジュニア / Ork Jr, コボルト / Kobold, ゴブリン / Goblin, スケルトン / Skeleton, テンプティー / Temptress, ビッグマウス / Big Mouth |
| 2 | はちみつパン | Honey Bread | field, battle | restores 100 HP | 21.2, 22.7, 27.0, 31.1, 33.2 | 16.13, 20.2 | ウルフゴート / Wolf Goat, オーク / Ork, コンデンスサンド / Rocky, サンダージェル / Thunder Gel, サンドマン / Sandman, ジャイアントアント / Termant, スカルバット / Skelebat, バグベア / Scarecrow, ピンクマンボウ / Winged Sunfish, フィッシュマン / Fish Man, ホワイトローズナイト / White Rose Knight |
| 3 | 特効薬 | Healing Potion | field, battle | restores 150 HP | 14.12, 21.2, 21.12, 22.3, 24.2, 26.0 (2), 27.0 (2), 28.0 (3), 29.0, 30.12, 30.15, 33.0 | 23.5 | ペイルライダー / Pale Rider, レッドワイバーン / Red Wyvern, ワイバーン / Wyvern |
| 4 | 魔法の火酒 | Dragon's Potion (translation: Dragon Drink) | field, battle | restores all MP | 23.25, 24.2, 25.4, 29.0, 30.1, 30.15 |  | サバティナ / Were Cat |
| 5 | 朝つゆのしずく | Dew Drop | field, battle | restores 10 MP | 13.10, 14.10, 14.14 (2), 22.10, 24.2, 26.0, 28.0, 31.0 | 16.13 | キャタピラー / Caterpillar, グランガチ / Grangach, グルームウイング / Gloom Wing, サウザンドアイ / Multi Optics, スコーピオン / Scorpion, トレント / Treant, ナイトメア / Nightmare, パラソリアン / Parassault, ヘルハウンド / Hell Hound, マッドドール / Mad Doll |
| 6 | ミントの葉 | Mint Leaves | field, battle | restores 20 MP | 21.2, 22.3, 26.0, 30.4, 31.1 | 13.7, 17.0 | ピクシー / Pixie, ブルーマン / Blue Man, マグママンボウ / Magma Fish, レッドローズナイト / Red Rose Knight |
| 7 | 気つけぐすり | Heroes Drink | field, battle | restores 40 MP | 14.12, 19.3, 26.0, 27.0, 28.0, 30.12 | 22.20, 23.18 | ゴースト / Ghost, スプリガン / Spriggan |
| 8 | 沈黙の笛 | Silent Flute | battle, not against a boss | casts wind 13 (`gSpellName3_13`) | 24.2, 27.0, 32.1 |  | グレムリン / Gremlin |
| 9 | セイレーンのベル | Siren's Bell (Quest 64: Celine's Bell) | battle, not against a boss | casts wind 7 (`gSpellName3_07`) | 21.12, 23.25, 24.2, 30.15 |  | スパイダー / Arachnoid, ニドヘグ / Pin Head, フェイスハガー / Bat, ホットリップス / Hot Lips |
| 10 | 身がわり人形 | Replica Doll (Quest 64: Replica) | battle, not against a boss | casts water 8 (`gSpellName2_08`) | 14.12, 23.25, 24.2, 28.0, 29.0, 9.0 |  | アンシリーコート / Merrow, ダークゴブリン / Dark Goblin |
| 11 | 巨人のくつ | Giant's Shoes | battle | casts wind 12 (`gSpellName3_12`) | 23.21, 23.24, 24.2, 29.0, 31.2 |  | オーガ / Ogre |
| 12 | 銀のアミュレット | Silver Amulet | battle | casts earth 2 (`gSpellName1_02`) | 17.7, 21.12, 23.24, 24.2, 28.0, 30.15 |  | キングフロッグ / Frog King, ジャックランタン / Jack-O'-Lantern, ナイトフロッグ / Frog Knight, バイバレラ / Lamia |
| 13 | 金のアミュレット | Golden Amulet | battle | casts earth 7 (`gSpellName1_07`) | 24.0, 30.13 |  | ジャッジメント / Judgment |
| 14 | 旅人の白いつばさ | White Wings | field | takes Brian to 0.0 (インパネス / Melrode) |  | 15.11 |  |
| 15 | 旅人の黄色いつばさ | Yellow Wings | field | takes Brian to 1.0 (ダーラム / Dondoran) |  | 16.14 |  |
| 16 | 旅人の青いつばさ | Blue Wings | field | takes Brian to 4.0 (ララプール / Larapool) |  | 18.4 |  |
| 17 | 旅人の緑のつばさ | Green Wings | field | takes Brian to 6.0 (ハリエル / Normoon) |  | 20.11 |  |
| 18 | 旅人の赤いつばさ | Red Wings | field | takes Brian to 8.0 (リディーン / Limelin) |  | 22.21 |  |
| 19 | 旅人の黒いつばさ | Black Wings | field | takes Brian to 11.0 (ブラニック / Brannoch) |  | 23.14 |  |
| 20 | 大地のオーブ | Earth Orb | never | none: a key item |  |  | a boss, in 31.1 |
| 21 | ウィンドジェイド | Wind Jade | never | none: a key item |  |  | a boss, in 33.0 |
| 22 | ウォータージュエル | Water Jewel | never | none: a key item |  |  | a boss, in 35.0 |
| 23 | ファイヤールビー | Fire Ruby | never | none: a key item |  |  | a boss, in 29.0 |
| 24 | エーテルの書 | Eletale Book (Quest 64: Eletale's Book) | never | none: a key item |  | 11.4 |  |
| 25 | 闇の牢獄のカギ | Dark Gaol Key | never | none: a key item |  | 34.3 |  |
<!-- end -->

The six battle items cast a spell ([SPELLS.md](SPELLS.md)). The game's own descriptions (`gItemDescription08` to `13`)
say what each does:
- **Silent Flute:** no enemy can cast a spell;
- **Siren's Bell:** no enemy can move;
- **Replica Doll:** Brian leaves the battle;
- **Giant's Shoes:** he can move twice as far in the battle;
- **Silver Amulet:** his defence is 1.5 times as high in the battle;
- **Golden Amulet:** his defence is twice as high in the battle.

**Chests.** 88 chests hold one item each, in 37 rooms. Each can be opened once: it has a flag of its own (0 to 87),
which a save keeps. None holds a key item or Wings.

**Spirits.** 98 spirits, each with its own flag (0 to 97), stand in 43 rooms. Each adds one to the element the player
chooses. No room has more than six; the game has space for eight ([MAPS.md](MAPS.md#rows-in-mains-map-tables)).

**Things to read.** Brian can examine 38 signposts, bookshelves and shut doors, in 15 rooms (`gSigns`;
[MAPS.md](MAPS.md#rows-in-mains-map-tables)). Nine of them are 0.3's shut doors, each "a door that does not exist"
(そんざいしない扉).

**Monsters.** 31 rooms are marked for random fights, and in 27 of them one can start. All 67 kinds of monster in the
game's six sets are met somewhere; [MONSTERS.md](MONSTERS.md) has each one, and what each room's fights can bring. A
beaten monster may leave the item named in its record ([BATTLE.md](BATTLE.md)), the table's last column.

## What differs from Quest 64

`tools/world.py quest64` reads the same tables from the US release of Quest 64 and compares them with this game's,
record by record. The two worlds are nearly the same:

| Records | Compared | Differ |
|---|---|---|
| rooms: which model set, light and character file they name, and their flags | 258 | 1 |
| the models placed in them: which, where, how large | 7,107 | 1 |
| their light and fog | 97 | 2 |
| rooms' walls for Brian | 258 | 0 |
| rooms' camera setups | 330 | 19 |
| doors | 538 | 2 |
| entrances | 542 | 0 |
| characters: their place and what talking to them does | 157 | 2 |
| chests | 88 | 5 |
| spirits | 98 | 0 |
| items: their use and effect | 25 | 0 |
| the Wings' destinations, the places a save returns to, the bosses' places and the bosses' own records | 6, 17, 8, 8 | 0 |
| monsters: their own records, and the moves they choose from | 67, 67 | 2, 1 |
| the bosses' moves | 18 | 0 |
| spells, the bosses' among them | 77 | 3 |
| random fights: the zones they start in, and the packs of enemies | 74, 134 | 0 |
| random fights: the spots they start near | 2,222 here, 2,263 in Quest 64 | in 7 rooms |
| the rooms' music | 72 rows here, 70 in Quest 64 | 2 |
| the rooms' places on the Map page (`gMapLocationTable`) | 298 rows | 0 |

What differs:
- **The monastery's way out is shorter.** The doors between 13.14 and 13.15 lead straight into each other. In Quest 64
  they lead through 13.16 and 13.13, two empty corridors that are still in the data here.
- **Five chests hold something else:** Fresh Bread in 13.7 for Quest 64's Honey Bread, in 13.11 (both chests) for Dew
  Drops and in 14.14 for Mint Leaves; Spirit Light in 29.0 for Dragon's Potion.
- **Two people give something else:** Pat (13.7) Mint Leaves and Maggie (16.13) Honey Bread, where both give Fresh Bread
  in Quest 64.
- **Fewer spots for random fights:** 85 for 107 in the Baragoon Tunnel (28.0), and in Brannoch Castle 18 for 23 in 30.2,
  13 for 16 in 30.3, 20 for 26 in 30.4 and 6 for 11 in 30.5. Most of those left are where they were. Some have moved, in
  30.0 and 30.1 too. A fight starts only when Brian is 50 to 90 units from a spot, so there are stretches where none
  can.
- **Three monsters.** Gloom Wing (グルームウイング, in 11.1) and Will-O'-Wisp (ウィル・オー・ウィプス, in 28.0) are larger: their height,
  and the radius that collisions use. Mimic (ミミック, in 26.0) stands still while it casts, where Quest 64's keeps moving
  (`EnemyAIOption.move_flags`).
- **Three spells.** Healing Lv2 restores 16% of the maximum HP, where Quest 64's restores 8%, and Solvaring's two
  attacks are weaker: a power of 450 for 550, and of 600 for 850 ([SPELLS.md](SPELLS.md)).
- **Two rooms of Limelin,** 22.0 and 22.1, play Connor Forest's music, where Quest 64 plays the other houses' song.
- **The cameras of the monastery** (map 13) and of 0.2 draw less far: 1,000 and 1,400 units where Quest 64's draw 2,400.
  13.14's also stands a little elsewhere.
- **The fog** of the World of Mammon's rooms 0.2, 0.3 and 0.4, and **one model** in 11.2 (at x -450, z 500), which
  stands 20 units higher.
- **26.2 loads another character file** (`Submap.area` 6 for 0). It matters for the ending, which plays its scene with
  Epona in that room: Epona's model is in that file.
- **The signs are this game's own.** None of the 38 rows of `gSigns` is found in the US ROM.

**How far this goes.** Only the US release was compared, and only these tables, with the addresses in them left out. The
code that reads them was not, and the same record can behave differently. Nor were the dialogue, the menus, the ending,
the models' shapes, the animations and the textures. A comparison of the two ROMs' bytes shows that some of those differ
too: the models of one character file (`npc_blob_6`), three of Brian's animations, the animations of two monsters, Frog
Knight (ナイトフロッグ) and Will-O'-Wisp (ウィル・オー・ウィプス), and 43 display lists. What those differences do has not been looked
into.

## Names

Most things in the game have several names, and these pages never mix them up:

- **The game's own, in Japanese.** Items, characters, monsters, spells, bosses and inns have theirs as text in the ROM,
  and the tools read it from the build. Regions, towns, forests and caves are only lettered on the Map page's pictures
  and spoken of in dialogue and on signs.
- **Quest 64's,** from its US release: the official English. Its tables line up with this game's one to one, so each
  name is the one that the same record has there. They are not always translations: ハリエル is Normoon there, and フォンダ is
  Agnes.
- **The English translation's.** Where the English translation of Eltale uses another name, it is marked (translation).
- **This project's.** The pages and the source use Quest 64's name, with eleven exceptions, below. For a place that
  neither game names there is a label of ours in [square brackets].

All of them are in `tools/world_names.tsv`, each with its source and the evidence for it. If the original has no name
for something, no Japanese is made up for it.

**Where this project departs from Quest 64.** An English name here should tell an English-speaking reader what the thing
is. Most of Quest 64's do, or are proper names of their own, and they stay. These do not, for a reason of one of two
kinds. *Compared* is a difference that can be looked up: the Japanese tells two things apart, or Quest 64 has the name
in two forms. *Read* is our reading of the Japanese word, or of English usage, and others may read it differently. Why
Quest 64 has the name it has is not known.

<!-- world.py: names -->
| The game | Quest 64 | This project | Reason |
|---|---|---|---|
| ホーリープレイン | Holy Plan | Holy Plains | compared: Quest 64 has the name in one picture alone, lettered "Holy Plan"; read: プレイン is "plain", and English mostly names such a region in the plural |
| ジャンバットの砦 | no name of its own | Connor Fortress | compared: the sign in the forest points to ジャンバットの砦, the fortress, the one outside it to ジャンバットの森, the forest; Quest 64's map picture letters "Connor Fortress" beside the forest, which its dialogue calls Connor Forest |
| 海賊船 | Seagoing Ship | Pirate Ship | compared: 海賊船 is "pirate ship", and Quest 64's dialogue says so too; only its list of saves has "Seagoing Ship" |
| セイレーンのベル | Celine's Bell | Siren's Bell | read: セイレーン is the Siren of Greek myth, whose song held sailors; the bell holds every enemy in place |
| 身がわり人形 | Replica | Replica Doll | read: 身がわり人形 is a doll that stands in for someone, here for Brian; "Replica" does not say that it is a doll |
| エーテルの書 | Eletale's Book | Eletale Book | compared: Quest 64 has "Eletale's Book" in its table of items, and "Eletale Book" in its dialogue, eleven times |
| シルフ | Shilf | Sylph | compared: Quest 64 has "Shilf" throughout; read: シルフ is how Japanese writes "sylph", a spirit of the air, and this boss is of the wind element |
| バグベア | Scare Crow | Scarecrow | read: Quest 64's own name, written as the one word that it is in English |
| ブラッディジェル | Blood Jell | Blood Gel | read: ジェル is how Japanese writes "gel" |
| サンダージェル | Thunder Jell | Thunder Gel | read: ジェル is how Japanese writes "gel" |
| 精霊王 | Grand Abbott | Grand Abbot | read: he is the head of the monastery, in English an abbot; the game calls him 精霊王 and 精霊皇, "king" and "emperor of the spirits" |
<!-- end -->

Quest 64's spelling is still given wherever a table introduces the thing, so that it can be searched for.

**Two names that can mislead.** Melrode is two places in the Japanese: the town is インパネス, and the monastery beside it
メルロード. And ブルーケイプ, "Blue Cape", is a cave. So it is lettered on the Map page and called in one of Kelly's lines; in
another of them it is 青のどうくつ, the blue cave (`DLG_NPC_7B08`), as Quest 64 and the translation have it too.

**In the source** the maps, the items, the spells, the monsters and the bosses go by the same English names
(`src/world/map_ids.h`, `src/interface/item_ids.h`, `src/battle/spell_ids.h`, `src/actors/enemy_ids.h`):
`MAP_MELRODE_MONASTERY`, `ITEM_EARTH_ORB`, `SPELL_HEALING_1`, `MONSTER3_OGRE`, `BOSS_ZELSE`. They are familiar names,
not descriptions. Each line of these files quotes the game's own name, and says what that means where the English one
says something else: `SPELL_ICE_WALL` is アイスガス, "ice gas". A name that is not Quest 64's has Quest 64's beside it. For
the few spells that do something else than their name lets one expect, the line says what (`SPELL_CONFUSION`). A map
with rooms in several places is named for the one it was drawn for, or for two (`MAP_DONDORAN_HOUSES`), and its line
lists them all. `python3 tools/ids.py check` compares the header with the build. Symbols that carry a number keep it
(`gMap13Npcs`). The songs go by the places that play them (`SONG_GLENCOE_FOREST`).

## Limits

- The floor off the story's route: its slopes and gaps, and people and props in the way. The tables count the walls
  only.
- What the people say, beyond the lines named here.
- The European release, Holy Magic Century, which was not compared.

## The data, for tools

```sh
ninja -f catalogue.ninja build/eltail.jp.catalogue.json    # once per build (docs/CATALOGUE.md)
python3 tools/world.py json                                # build/eltail.jp.world.json
```

The JSON holds everything these two pages show and more:
- the regions and marks, the maps, and the rooms with their doors, characters, chests, spirits, signs and monsters;
- what the walls leave a way to from each entrance (`ways`);
- the items with every source, the bosses and what each bars (`bars`), and the save places;
- the story's steps and its route (`progress`);
- for every name its sources and evidence.

A room's `id` is the map.room used here, and `rom_sha1` and `original` say which build it describes.

- `python3 tools/world.py check` fails if a string that a name cites no longer holds it, if something has no name, or if
  these pages' tables are not what the original build gives. What a picture letters it cannot read, so every Japanese
  name read from a picture cites a string that has it as well.
- `python3 tools/world.py docs` writes the tables, from the original build only.
- `python3 tools/world.py plan MAP.ROOM` draws one room (below).
- `python3 tools/world.py quest64 ROM` compares the data, and checks the official names, with your own US Quest 64 ROM.

**A room's plan.** `python3 tools/world.py plan 30.5` draws a room from above, with x to the right and z downwards as
the records have them, and lists what stands in it, each with its place and the height of the floor there. For example,
the last hall before Beigis's throne room:

<!-- world.py: plan -->
```
30.5, ブラニック城 / Brannoch Castle: a column is 10 units of x, from -60; a line is 20 of z. # wall, . floor
    -60   ####################################################################
    -40   #....................o...o.....o...o.....o...o.....................#
    -20   #................####......####......####......####......####......#
      0   #....#############  ########  ########  ########  ########  ###....#
     20   ##D###                                                      ###....####
     40                                                               #.........#
     60                                                               #.........#
     80                                                               #.........#
    100                                                               #.........#
    120                                                               #.........#
    140                                                               #.........#
    160                                                               #.........#
    180                                                               #.........#
    200                                                               #...ED....#
    220                                                               ###########
D (-25, 23), floor at 0: door 0 to 30.13, entrance 1: DOOR_THROUGH, angle 0.0000
D (600, 218), floor at 10: door 1 to 30.14, entrance 0: DOOR_SWINGS, angle 0.0000
E (-25, 21), floor at 0: entrance 0
E (594, 216.5), floor at 10: entrance 1
o (164, -24), floor at 0: fight spot 0
o (203, -22), floor at 0: fight spot 1
o (266, -22), floor at 0: fight spot 2
o (302, -25), floor at 0: fight spot 3
o (367, -25), floor at 0: fight spot 4
o (406, -26), floor at 0: fight spot 5
  a random fight can start while Brian is in a fight zone and 50 to 90 units from a fight spot
  fight zone 0 from (-67, -68), 738 wide and 306 deep: packs 0, 1, 2
  door 0 sets him down at (3.3, -113.6) in 30.13
  door 1 sets him down at (0.0, -270.0) in 30.14
```
<!-- end -->

`#` is a wall, `.` is floor that Brian can stand on, and the letters are the list's. Where two fall on one spot the plan
shows the one that is listed first. A number after the room sets how many units one column stands for; without it the
plan is fitted to a page's width. It shows the records of the build: the walls, the floor and the things. What is drawn
in the room is another mesh ([MAPS.md](MAPS.md)).

**A changed build: a model of connections.** Run on a modified build, `json` describes that build, and `progress`
follows the story through it by the same rules: the doors and their item tests, the bosses' circles and what they drop,
the key items people give, and the walls. `last_boss_connected` says whether these still lead from a new game to the
last boss, and `needed` lists the bosses and key items without which they would not. If they do not lead there, `route`
ends with the last thing that can be done, and `needed` has no meaning. With the door from Connor Forest to the Dondoran
Flats (31.0 to 3.0) asking for the Water Jewel instead of the Earth Orb, for example, the route ends with Solvaring. A
break in the story's data shows this way before anyone plays it.

**It does not show that a changed game can be finished.** The model leaves out:
- **the battles:** a boss counts as beaten as soon as Brian can get to him;
- **the floor,** and the characters and props in the way;
- **changed code:** the tool restates the original's rules (listed at the top of `tools/world.py`) and goes on using
  them when the source no longer does;
- **other ways to come by a key item:** it counts a boss's drop and a person's gift, the only two the original uses, not
  a chest or a monster;
- **the Wings and the Return and Exit spells.** In the original they open nothing new. In a changed build they may;
- **every order but one.** Where several things can be done next, it takes the bosses first, by number, then the gifts,
  by item. The original never offers that choice. A changed build may, and another order can then open or close other
  ways.

So a changed game still has to be played through.

**Two widths for the walls.** The tool puts two questions to a room's walls, on a grid of 1 unit, each for a mover of
its own. They are two calculations, and the widths differ on purpose:
- **Is there a way from one place to another?** This is asked of every room, for a mover 0.8 times as wide as Brian.
  Between two walls Brian needs 7 units. On the grid, a mover of his full width could miss a gap of exactly that, such
  as the crack in Shamwood. At 0.8 there are 1.4 units left to move in, more than the grid's step, so the gap is found.
- **Does a boss's circle leave a way round it?** This is asked of a boss's room while he stands, for a mover half as
  wide as Brian. Beside the circle only one wall holds Brian off, because the circle is measured to his middle
  (`IsNearBoss`). So he needs 3.5 units there, not 7. The wider mover would have 0.7 units left, less than the grid's
  step, and a way round could be missed. This one has 1.75. "Bars the way" is therefore the stronger statement: not even
  a mover half his width gets past.

Both are narrower than Brian, so that no way he can take is missed. In return, a gap a little too narrow for him can be
called open. In the original that changes nothing. A separate, exact test of all 258 rooms for his full width, without a
grid, gave the same answers, and in the eight bosses' rooms all three widths reach the same doors, chests and spirits.
In a changed build it can matter. A gap of 5.6 to 7 units between two walls would be called open though he does not fit.
In a boss's room, while he stands, so would one of 3.5 to 7 units between two walls, or of 1.75 to 3.5 units between a
wall and the circle.
