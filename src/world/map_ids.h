#ifndef WORLD_MAP_IDS_H
#define WORLD_MAP_IDS_H

/* The maps' names, for the numbers the game gives them. A line quotes the Japanese name of the place and gives the official
 * English one, from the US release of Quest 64. tools/world_names.tsv holds every name with its evidence, and tools/ids.py
 * the rule and the exceptions.
 * `python3 tools/ids.py check` compares each line with the built ROM. A number that a mod adds gets its line here by hand;
 * `python3 tools/ids.py write` then fills in its name. Only #defines belong here: the generated data files and the source
 * both include this header, and a declaration would move the storage of every unit that does (include/bss_order.h). */

/* The maps: gMapTable's rows (src/world/map_tables.c). A map is one block of the ROM with its own rooms, numbered from 0, so a place
 * in the game is a map and a room (MapRef, MapDoor.dest). The ROM names places, not maps: a line gives the places whose
 * rooms the map holds, read from the Map page's list (gMapLocationTable). A map with rooms in several places is named for
 * the one it was drawn for, or for two, and tools/ids.py has the reason for each (MAPS): the last dungeon, the World of
 * Mammon, has rooms in five maps besides its own, some of them houses of Melrode and Limelin seen again. _HOUSES are a
 * town's buildings, with houses near it in some, and _ROOMS are other rooms. docs/WORLD_INDEX.md describes each room. */
/* ids.py: maps */
#define MAP_MELRODE                  0    /* インパネス / Melrode (rooms 0-1), 浮かぶ精霊院, "the floating monastery" / The World of Mammon (2-4) */
#define MAP_DONDORAN                 1    /* ダーラム / Dondoran */
#define MAP_HOLY_PLAINS              2    /* ホーリープレイン / Holy Plains */
#define MAP_DONDORAN_FLATS           3    /* ダーラムフラット / Dondoran Flats */
#define MAP_LARAPOOL                 4    /* ララプール / Larapool */
#define MAP_WEST_CARMAGH             5    /* ウエストアングルス / West Carmagh */
#define MAP_NORMOON                  6    /* ハリエル / Normoon */
#define MAP_EAST_LIMELIN             7    /* リディーンサバーブ, "Limelin Suburb" / East Limelin */
#define MAP_LIMELIN                  8    /* リディーン / Limelin */
#define MAP_DINDOM_DRIES             9    /* ディンガム砂漠, "the Dingam Desert" / Dindom Dries */
#define MAP_SHAMWOOD                 10   /* シェルウッド / Shamwood */
#define MAP_BRANNOCH_AND_MOOR        11   /* ブラニック / Brannoch (room 0), ブラニックの城 / Brannoch Castle (1, 3-7), ヴェラグーンムーア / Baragoon Moor (2) */
#define MAP_ISLE_OF_SKYE             12   /* アクア島, "Aqua Island" / Isle of Skye (rooms 0-1), レノス湖 / Loch Kilderey (2) */
#define MAP_MELRODE_MONASTERY        13   /* メルロード精霊院 / Melrode Monastery */
#define MAP_DONDORAN_CASTLE          14   /* ダーラム城 / Dondoran Castle (rooms 0-12, 14-15), 浮かぶ精霊院, "the floating monastery" / The World of Mammon (13) */
#define MAP_MELRODE_HOUSES           15   /* インパネス / Melrode (rooms 0-12), 浮かぶ精霊院, "the floating monastery" / The World of Mammon (13) */
#define MAP_DONDORAN_HOUSES          16   /* ダーラム / Dondoran (rooms 0-4, 6-14), ホーリープレイン / Holy Plains (5, 21), ダーラムフラット / Dondoran Flats (15-20) */
#define MAP_LARAPOOL_INN             17   /* ララプール / Larapool; the inn, and the Crystal Well (room 7) */
#define MAP_LARAPOOL_HOUSES          18   /* ララプール / Larapool (rooms 0-4), ウエストアングルス / West Carmagh (5-7) */
#define MAP_NORMOON_ROOMS            19   /* ハリエル / Normoon; rooms off the town; no working door leads to rooms 0 and 1 */
#define MAP_NORMOON_HOUSES           20   /* ハリエル / Normoon */
#define MAP_LIMELIN_CASTLE           21   /* リディーン城 / Limelin Castle */
#define MAP_LIMELIN_HOUSES           22   /* リディーン城, "Limelin Castle" / Limelin (rooms 0-21), リディーンサバーブ, "Limelin Suburb" / East Limelin (22-23), 浮かぶ精霊院, "the floating monastery" / The World of Mammon (24-25); rooms 24 and 25 are in no pair of the list: the last dungeon is their only way in */
#define MAP_GREENOCH_BRANNOCH_HOUSES 23   /* グリノス / Greenoch (rooms 0-5), ブラニック / Brannoch (6-18), ディンガム砂漠, "the Dingam Desert" / Dindom Dries (19-21), ヴェラグーンムーア / Baragoon Moor (22-25) */
#define MAP_SHAMWOOD_ROOMS           24   /* シェルウッド / Shamwood */
#define MAP_SKYE_AND_SHIP_ROOMS      25   /* アクア島, "Aqua Island" / Isle of Skye (rooms 0-1), レノス湖 / Loch Kilderey (2-5, 8-9), 浮かぶ精霊院, "the floating monastery" / The World of Mammon (6-7) */
#define MAP_BLUE_CAVE                26   /* ブルーケイプ, "Blue Cape" / Blue Cave */
#define MAP_CULL_HAZARD              27   /* タスクハザード / Cull Hazard */
#define MAP_BARAGOON_TUNNEL          28   /* ヴェラグーントンネル / Baragoon Tunnel */
#define MAP_BOIL_HOLE                29   /* ボイルドホール / Boil Hole */
#define MAP_BRANNOCH_CASTLE          30   /* ブラニック城 / Brannoch Castle */
#define MAP_CONNOR_FOREST            31   /* ジャンバットの森 / Connor Forest */
#define MAP_GLENCOE_FOREST           32   /* グレンゴーの森 / Glencoe Forest */
#define MAP_WINDWARD_FOREST          33   /* ウィンドワードの森 / Windward Forest */
#define MAP_WORLD_OF_MAMMON          34   /* 浮かぶ精霊院, "the floating monastery" / The World of Mammon */
#define MAP_NEPTYS_LAIR              35   /* アクア島, "Aqua Island" / Isle of Skye; the boss Nepty's room, its only one */
/* end */

#endif
