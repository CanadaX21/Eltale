#ifndef ACTORS_ENEMY_IDS_H
#define ACTORS_ENEMY_IDS_H

/* The monsters' and the bosses' names, for the numbers the game gives them. Each line quotes the Japanese name. The
 * identifiers are the official English names, from the US release of Quest 64, where the same creature has one there. They
 * are the familiar names, not translations: where the Japanese name says something else in words, the line gives its
 * meaning in quotes. tools/world_names.tsv holds every name with its evidence, and tools/ids.py the rule and the exceptions.
 * `python3 tools/ids.py check` compares each line with the built ROM. A number that a mod adds gets its line here by hand;
 * `python3 tools/ids.py write` then fills in its name. Only #defines belong here: the generated data files and the source
 * both include this header, and a declaration would move the storage of every unit that does (include/bss_order.h). */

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
