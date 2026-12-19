#ifndef INTERFACE_ITEM_IDS_H
#define INTERFACE_ITEM_IDS_H

/* The items' names, for the numbers the game gives them. Each line quotes the Japanese name. The identifiers are the
 * official English names, from the US release of Quest 64, where the same item has one there. They are the familiar names,
 * not translations: where the Japanese name says something else in words, the line gives its meaning in quotes.
 * tools/world_names.tsv holds every name with its evidence, and tools/ids.py the rule and the exceptions.
 * `python3 tools/ids.py check` compares each line with the built ROM. A number that a mod adds gets its line here by hand;
 * `python3 tools/ids.py write` then fills in its name. Only #defines belong here: the generated data files and the source
 * both include this header, and a declaration would move the storage of every unit that does (include/bss_order.h). */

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

#endif
