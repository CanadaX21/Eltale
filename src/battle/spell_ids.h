#ifndef BATTLE_SPELL_IDS_H
#define BATTLE_SPELL_IDS_H

/* The spells' names, for the numbers the game gives them. Each line quotes the Japanese name. The identifiers are the
 * official English names, from the US release of Quest 64, where the same spell has one there. They are the familiar names,
 * not translations: where the Japanese name says something else in words, the line gives its meaning in quotes. A few spells
 * do something else than their name lets one expect, which the line says too. tools/world_names.tsv holds every name with
 * its evidence, and tools/ids.py the rule and the exceptions.
 * `python3 tools/ids.py check` compares each line with the built ROM. A number that a mod adds gets its line here by hand;
 * `python3 tools/ids.py write` then fills in its name. Only #defines belong here: the generated data files and the source
 * both include this header, and a declaration would move the storage of every unit that does (include/bss_order.h). */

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

#endif
