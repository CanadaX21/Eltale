#ifndef IDS_H
#define IDS_H

/* The names of the game's numbers: its maps, items, spells, monsters and bosses.
 *
 * The ROM gives these things numbers, and for most of them a Japanese name, which each line quotes. The identifiers are
 * the official English names, from the US release of Quest 64, where the same thing has one there. They are the familiar
 * names, not translations. Where the Japanese name says something else in words, the line gives its meaning in quotes; a
 * place or a creature that simply has another proper name there (インパネス, Melrode) has both. A few spells do something
 * else than their name lets one expect, which the line says too. tools/world_names.tsv holds every name with its evidence,
 * and tools/ids.py the rule and the exceptions.
 * `python3 tools/ids.py check` compares each line with the built ROM. A number that a mod adds gets its line here by hand;
 * `python3 tools/ids.py write` then fills in its name.
 *
 * Only #defines belong here: the generated data files and the source both include this header, and a declaration would
 * move the storage of every unit that does (include/bss_order.h). */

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

/* The items: gItemNamePtrs' rows, and up to 24 gItemData's too (the Dark Gaol Key has no record). gInventory, a chest
 * (MapObjRec.item), a door that asks for an item (MapDoor.keyItem), a drop (MonsterBaseData.itemDrop) and a gift
 * (NpcRecord.talkParam) hold these numbers. */
/* ids.py: items */
#define ITEM_SPIRIT_LIGHT   0    /* 精霊の光 */
#define ITEM_FRESH_BREAD    1    /* 焼き立てパン */
#define ITEM_HONEY_BREAD    2    /* はちみつパン */
#define ITEM_HEALING_POTION 3    /* 特効薬 */
#define ITEM_DRAGONS_POTION 4    /* 魔法の火酒, "magic liquor" */
#define ITEM_DEW_DROP       5    /* 朝つゆのしずく */
#define ITEM_MINT_LEAVES    6    /* ミントの葉 */
#define ITEM_HEROES_DRINK   7    /* 気つけぐすり, "a restorative" */
#define ITEM_SILENT_FLUTE   8    /* 沈黙の笛 */
#define ITEM_SIRENS_BELL    9    /* セイレーンのベル; Quest 64: Celine's Bell */
#define ITEM_REPLICA_DOLL   10   /* 身がわり人形, "a stand-in doll"; Quest 64: Replica */
#define ITEM_GIANTS_SHOES   11   /* 巨人のくつ */
#define ITEM_SILVER_AMULET  12   /* 銀のアミュレット */
#define ITEM_GOLDEN_AMULET  13   /* 金のアミュレット */
#define ITEM_WHITE_WINGS    14   /* 旅人の白いつばさ */
#define ITEM_YELLOW_WINGS   15   /* 旅人の黄色いつばさ */
#define ITEM_BLUE_WINGS     16   /* 旅人の青いつばさ */
#define ITEM_GREEN_WINGS    17   /* 旅人の緑のつばさ */
#define ITEM_RED_WINGS      18   /* 旅人の赤いつばさ */
#define ITEM_BLACK_WINGS    19   /* 旅人の黒いつばさ */
#define ITEM_EARTH_ORB      20   /* 大地のオーブ */
#define ITEM_WIND_JADE      21   /* ウィンドジェイド */
#define ITEM_WATER_JEWEL    22   /* ウォータージュエル */
#define ITEM_FIRE_RUBY      23   /* ファイヤールビー */
#define ITEM_ELETALE_BOOK   24   /* エーテルの書, "the book of ether"; Quest 64: Eletale's Book */
#define ITEM_DARK_GAOL_KEY  25   /* 闇の牢獄のカギ */
/* end */
#define ITEM_NONE 255   /* an empty slot of gInventory; no drop */

/* The spells: the element in bits 8 to 11 and the number within the element's table in the low byte, as
 * PlayerState.spellId, ItemData.itemArg1 (ITEM_TYPE_SPELL) and an enemy's move (EnemyAIOption.action_tag, beside
 * AI_ACTION_SPELL) hold them. The fifth table is the bosses', and the game has no names for those: the identifiers are
 * this project's readings of labels in the US release's data (tools/world_names.tsv quotes each). */
#define SPELL_ELEMENT(id) (((id) >> 8) & 0xF)   /* ELEMENT_, or 4 for a boss's: the table in gSpellDefs */
#define SPELL_INDEX(id)   ((id) & 0xFF)         /* the spell's place in that table */
/* ids.py: spells */
#define SPELL_FIRE_BALL_1      0x000   /* ファイアーボール Lv1 */
#define SPELL_FIRE_BALL_2      0x001   /* ファイアーボール Lv2 */
#define SPELL_POWER_STAFF_1    0x002   /* パワーロッド Lv1 */
#define SPELL_HOMING_ARROW_1   0x003   /* ホーミングアロー Lv1 */
#define SPELL_HOT_STEAM_1      0x004   /* ホットスチーム Lv1 */
#define SPELL_FIRE_BALL_3      0x005   /* ファイアーボール Lv3 */
#define SPELL_COMPRESSION      0x006   /* コンプレッション */
#define SPELL_POWER_STAFF_2    0x007   /* パワーロッド Lv2 */
#define SPELL_FIRE_PILLAR      0x008   /* ファイアーピラー */
#define SPELL_HOMING_ARROW_2   0x009   /* ホーミングアロー Lv2 */
#define SPELL_FIRE_BOMB        0x00A   /* ファイアーボム */
#define SPELL_VAMPIRES_TOUCH   0x00B   /* バンパイアタッチ; cast on oneself: the caster's blows then heal it */
#define SPELL_MAGMA_BALL       0x00C   /* マグマボール */
#define SPELL_EXTINCTION       0x00D   /* エクスティンクション */
#define SPELL_HOT_STEAM_2      0x00E   /* ホットスチーム Lv2 */
#define SPELL_ROCK_1           0x100   /* ロック Lv1 */
#define SPELL_ROCK_2           0x101   /* ロック Lv2 */
#define SPELL_SPIRIT_ARMOR_1   0x102   /* スピリットアーマー Lv1 */
#define SPELL_ROLLING_ROCK_1   0x103   /* ローリングロック Lv1 */
#define SPELL_WEAKNESS_1       0x104   /* ウィークネス Lv1 */
#define SPELL_ROCK_3           0x105   /* ロック Lv3 */
#define SPELL_MAGNET_ROCK      0x106   /* マグネットロック */
#define SPELL_SPIRIT_ARMOR_2   0x107   /* スピリットアーマー Lv2 */
#define SPELL_AVALANCHE        0x108   /* ロックコンボ, "rock combo" */
#define SPELL_CONFUSION        0x109   /* コンフュージョンマジック; cast on oneself: damage the caster takes becomes MP */
#define SPELL_WEAKNESS_2       0x10A   /* ウィークネスス Lv2 */
#define SPELL_ROCK_SHOWER      0x10B   /* ロックシャワー */
#define SPELL_MAGIC_BARRIER    0x10C   /* マジックバリア */
#define SPELL_ROLLING_ROCK_2   0x10D   /* ローリングロック Lv2 */
#define SPELL_WEAKEN_ALL       0x10E   /* ワイドウィークネス */
#define SPELL_WATER_PILLAR_1   0x200   /* ウォーターピラー Lv1 */
#define SPELL_WATER_PILLAR_2   0x201   /* ウォーターピラー Lv2 */
#define SPELL_HEALING_1        0x202   /* ヒーリング Lv1 */
#define SPELL_SOUL_SEARCHER_1  0x203   /* ソウルサーチ Lv1 */
#define SPELL_WATER_PILLAR_3   0x204   /* ウォーターピラー Lv3 */
#define SPELL_ICE_WALL         0x205   /* アイスガス, "ice gas"; an attack, which freezes its target */
#define SPELL_ICE_KNIFE        0x206   /* アイスナイフ */
#define SPELL_EXIT             0x207   /* イグジット */
#define SPELL_ESCAPE           0x208   /* エスケープ */
#define SPELL_RETURN           0x209   /* リターン */
#define SPELL_HEALING_2        0x20A   /* ヒーリング Lv2 */
#define SPELL_SOUL_SEARCHER_2  0x20B   /* ソウルサーチ Lv2 */
#define SPELL_WALKING_WATER    0x20C   /* ウォーキングウォーター */
#define SPELL_DRAIN_MAGIC      0x20D   /* ドレインマジック */
#define SPELL_INVALIDITY       0x20E   /* インバリディティ; cast on oneself: clears the caster's statuses */
#define SPELL_WIND_CUTTER_1    0x300   /* ウインドカッター Lv1 */
#define SPELL_WIND_CUTTER_2    0x301   /* ウインドカッター Lv2 */
#define SPELL_RESTRICTION_1    0x302   /* リストリクション Lv1 */
#define SPELL_EVADE_1          0x303   /* アボイダンス Lv1 */
#define SPELL_SILENCE_1        0x304   /* サイレンス Lv1 */
#define SPELL_WIND_CUTTER_3    0x305   /* ウインドカッター Lv3 */
#define SPELL_LARGE_CUTTER     0x306   /* ラージカッター */
#define SPELL_RESTRICTION_2    0x307   /* リストリクション Lv2 */
#define SPELL_WIND_BOMB        0x308   /* ウインドボム */
#define SPELL_EVADE_2          0x309   /* アボイダンス Lv2 */
#define SPELL_CYCLONE          0x30A   /* サイクロン */
#define SPELL_SLOW_ENEMY       0x30B   /* スローエネミー */
#define SPELL_WIND_WALK        0x30C   /* ウインドウォーク */
#define SPELL_SILENCE_2        0x30D   /* サイレンス Lv2 */
#define SPELL_ULTIMATE_WIND    0x30E   /* アルティメットウィンド */
#define SPELL_SOLVARING_PUNCH  0x400
#define SPELL_SOLVARING_THORNS 0x401
#define SPELL_ZELSE_CUTTERS    0x402
#define SPELL_ZELSE_BEAM       0x403
#define SPELL_NEPTY_BALLS      0x404
#define SPELL_NEPTY_TURN       0x405
#define SPELL_FARGO_BALL       0x406
#define SPELL_FARGO_BOMB       0x407
#define SPELL_SYLPH_LASER      0x408
#define SPELL_SYLPH_CUTTERS    0x409
#define SPELL_GUILTY_PUNCH     0x40A
#define SPELL_GUILTY_CLAW      0x40B
#define SPELL_BEIGIS_CUTTER    0x40C
#define SPELL_BEIGIS_BEAM      0x40D
#define SPELL_MAMMON_LIGHT     0x40E
#define SPELL_MAMMON_WAVES     0x40F
#define SPELL_MAMMON_NEEDLES   0x410
/* end */

/* The monsters. Each area has a set of its own (gMonsterSets, by Submap.area), and a number means another monster in each
 * set, so the set's number is in the name: MONSTER0_WERE_HARE is number 0 of set 0. EnemySpawnData.enemy_type and
 * MonsterBaseData.monsterID hold them. */
/* ids.py: monsters */
#define MONSTER0_WERE_HARE         0    /* ウェアラビット */
#define MONSTER0_HELL_HOUND        1    /* ヘルハウンド */
#define MONSTER0_MAN_EATER         2    /* マンイーター */
#define MONSTER0_BIG_MOUTH         3    /* ビッグマウス */
#define MONSTER0_BUMBERSHOOT       4    /* アンブレラン */
#define MONSTER0_PARASSAULT        5    /* パラソリアン */
#define MONSTER0_ORK_JR            6    /* オークジュニア */
#define MONSTER0_GREMLIN           7    /* グレムリン */
#define MONSTER0_SKELETON          8    /* スケルトン */
#define MONSTER0_GHOSTHOUND        9    /* ゴーストハウンド */
#define MONSTER0_MERROW            10   /* アンシリーコート, "the Unseelie Court" */
#define MONSTER0_WOLF_GOAT         11   /* ウルフゴート */
#define MONSTER1_GOBLIN            0    /* ゴブリン */
#define MONSTER1_FROG_KING         1    /* キングフロッグ */
#define MONSTER1_APOPHIS           2    /* アポピス */
#define MONSTER1_MAD_DOLL          3    /* マッドドール */
#define MONSTER1_DEATH_HUGGER      4    /* デスハガー */
#define MONSTER1_KOBOLD            5    /* コボルト */
#define MONSTER1_MAN_TRAP          6    /* ワンダルローズ, "a kind of rose" */
#define MONSTER1_BAT               7    /* フェイスハガー, "face hugger" */
#define MONSTER1_FROG_KNIGHT       8    /* ナイトフロッグ */
#define MONSTER1_MARIONASTY        9    /* ウッドドール, "wooden doll" */
#define MONSTER1_DARK_GOBLIN       10   /* ダークゴブリン */
#define MONSTER1_HOT_LIPS          11   /* ホットリップス */
#define MONSTER1_GHOST_STALKER     12   /* インビジブルストーカー, "invisible stalker" */
#define MONSTER1_TREANT            13   /* トレント */
#define MONSTER1_COCKATRICE        14   /* コカトリス */
#define MONSTER2_MULTI_OPTICS      0    /* サウザンドアイ, "thousand eyes" */
#define MONSTER2_MIMIC             1    /* ミミック */
#define MONSTER2_CRAWLER           2    /* クローラー */
#define MONSTER2_SCORPION          3    /* スコーピオン */
#define MONSTER2_SCARECROW         4    /* バグベア, "bugbear"; Quest 64: Scare Crow */
#define MONSTER2_WYVERN            5    /* ワイバーン */
#define MONSTER2_SKELEBAT          6    /* スカルバット */
#define MONSTER2_CRYSHELL          7    /* クライシェル */
#define MONSTER2_BLOOD_GEL         8    /* ブラッディジェル; Quest 64: Blood Jell */
#define MONSTER2_CATERPILLAR       9    /* キャタピラー */
#define MONSTER2_FISH_MAN          10   /* フィッシュマン */
#define MONSTER3_SANDMAN           0    /* サンドマン */
#define MONSTER3_WERE_CAT          1    /* サバティナ */
#define MONSTER3_NIGHTMARE         2    /* ナイトメア */
#define MONSTER3_BLUE_MAN          3    /* ブルーマン */
#define MONSTER3_WINGED_SUNFISH    4    /* ピンクマンボウ, "pink sunfish" */
#define MONSTER3_GLOOM_WING        5    /* グルームウイング */
#define MONSTER3_OGRE              6    /* オーガ */
#define MONSTER3_ROCKY             7    /* コンデンスサンド, "condensed sand" */
#define MONSTER3_RED_WYVERN        8    /* レッドワイバーン */
#define MONSTER3_FLAMED_MANE       9    /* フレイムメイン */
#define MONSTER3_MAGMA_FISH        10   /* マグママンボウ, "magma sunfish" */
#define MONSTER3_RED_ROSE_KNIGHT   11   /* レッドローズナイト */
#define MONSTER3_WHITE_ROSE_KNIGHT 12   /* ホワイトローズナイト */
#define MONSTER4_ORK               0    /* オーク */
#define MONSTER4_GHOST             1    /* ゴースト */
#define MONSTER4_WILL_O_WISP       2    /* ウィル・オー・ウィプス */
#define MONSTER4_SPRITE            3    /* スプライト */
#define MONSTER4_JACK_O_LANTERN    4    /* ジャックランタン */
#define MONSTER4_ARACHNOID         5    /* スパイダー, "spider" */
#define MONSTER4_LAMIA             6    /* バイバレラ */
#define MONSTER4_TEMPTRESS         7    /* テンプティー */
#define MONSTER4_PIXIE             8    /* ピクシー */
#define MONSTER4_GRANGACH          9    /* グランガチ */
#define MONSTER4_THUNDER_GEL       10   /* サンダージェル; Quest 64: Thunder Jell */
#define MONSTER4_TERMANT           11   /* ジャイアントアント, "giant ant" */
#define MONSTER5_JUDGMENT          0    /* ジャッジメント */
#define MONSTER5_PALE_RIDER        1    /* ペイルライダー */
#define MONSTER5_PIN_HEAD          2    /* ニドヘグ, "Nidhogg" */
#define MONSTER5_SPRIGGAN          3    /* スプリガン */
/* end */

/* The bosses: the rows of gBossPlacements and of every table a boss's number indexes. */
/* ids.py: bosses */
#define BOSS_SOLVARING 0   /* ソルバリン */
#define BOSS_ZELSE     1   /* ゼルス */
#define BOSS_NEPTY     2   /* ネプティー */
#define BOSS_SYLPH     3   /* シルフ; Quest 64: Shilf */
#define BOSS_FARGO     4   /* ファーゴ */
#define BOSS_GUILTY    5   /* ギルティー */
#define BOSS_BEIGIS    6   /* ギース */
#define BOSS_MAMMON    7   /* マモン */
/* end */

#endif
