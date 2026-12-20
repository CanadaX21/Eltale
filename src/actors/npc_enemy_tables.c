/* The enemies' and the people's tables: the monster sets, the scripts of the bosses' effects, the enemies' effect stages,
 * the files of the people by area, and the opening speech. Data only: npc_enemy.c reads it. (docs/BATTLE.md, docs/NPCS.md) */
#include "common.h"
#include "actors/npc_enemy_tables.h"
#include "segment_symbols.h"
#include "actors/monster_data.h"

/* the typed sets' tables, each defined by its own set's segment (the six sets load at one RAM range) */
MonsterSet gMonsterSets[6] = {       /* each monster area's file in ROM; its table of animation tables, base records and name table in the file as LoadMonsterSet loads it to gMonsterFileBuffer (0x8020E6F0) */
    { monsters_0_ROM_START, monsters_0_ROM_END, gMonSet0AnimTables, gMonSet0BaseData, gMonSet0NameTable },
    { monsters_1_ROM_START, monsters_1_ROM_END, gMonSet1AnimTables, gMonSet1BaseData, gMonSet1NameTable },
    { monsters_2_ROM_START, monsters_2_ROM_END, gMonSet2AnimTables, gMonSet2BaseData, gMonSet2NameTable },
    { monsters_3_ROM_START, monsters_3_ROM_END, gMonSet3AnimTables, gMonSet3BaseData, gMonSet3NameTable },
    { monsters_4_ROM_START, monsters_4_ROM_END, gMonSet4AnimTables, gMonSet4BaseData, gMonSet4NameTable },
    { monsters_5_ROM_START, monsters_5_ROM_END, gMonSet5AnimTables, gMonSet5BaseData, gMonSet5NameTable },
};
/* the boss effect scripts, in gBossEffectScripts' order: frame, stage (a row of gEnemySpellEffects), flags (BOSS_FX_), x, y, z, angle */
static BossFxEntry sBossFxScript00[6] = {
    { 25, 0, 0, { 0, 0 }, 0.0f, 190.0f, 200.0f, 0.0f },
    { 26, 0, BOSS_FX_PUSH, { 0, 0 }, 0.0f, 0.0f, -2.0f, 0.0f },
    { 29, 1, 0, { 0, 0 }, 0.0f, 190.0f, 200.0f, 0.0f },
    { 33, 1, 0, { 0, 0 }, 0.0f, 190.0f, 200.0f, 0.0f },
    { 37, 1, 0, { 0, 0 }, 0.0f, 190.0f, 200.0f, 0.0f },
    { 41, 1, BOSS_FX_LAST, { 0, 0 }, 0.0f, 190.0f, 200.0f, 0.0f },
};
static BossFxEntry sBossFxScript01[1] = {
    { 32, 2, BOSS_FX_SHAKE | BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 200.0f, 0.0f },
};
static BossFxEntry sBossFxScript02[5] = {
    { 30, 16, 0, { 0, 0 }, 0.0f, 110.0f, 40.0f, 0.0f },
    { 34, 16, 0, { 0, 0 }, 0.0f, 110.0f, 40.0f, 0.0f },
    { 38, 16, 0, { 0, 0 }, 0.0f, 110.0f, 40.0f, 0.0f },
    { 42, 16, 0, { 0, 0 }, 0.0f, 110.0f, 40.0f, 0.0f },
    { 46, 16, BOSS_FX_LAST, { 0, 0 }, 0.0f, 110.0f, 40.0f, 0.0f },
};
static BossFxEntry sBossFxScript03[1] = {
    { 25, 17, BOSS_FX_LAST, { 0, 0 }, 0.0f, 200.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript05[6] = {
    { 1, 4, 0, { 0, 0 }, 0.0f, 130.0f, 0.0f, 0.0f },
    { 2, 5, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 8, 5, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 14, 5, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 20, 5, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 26, 5, BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript07[1] = {
    { 23, 14, BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript08[5] = {
    { 18, 6, 0, { 0, 0 }, 0.0f, 160.0f, 160.0f, 0.0f },
    { 19, 0, BOSS_FX_PUSH, { 0, 0 }, 0.0f, 0.0f, -1.0f, 0.0f },
    { 20, 7, 0, { 0, 0 }, 0.0f, 160.0f, 160.0f, 0.0f },
    { 26, 7, 0, { 0, 0 }, 0.0f, 160.0f, 160.0f, 0.0f },
    { 32, 7, BOSS_FX_LAST, { 0, 0 }, 0.0f, 160.0f, 160.0f, 0.0f },
};
static BossFxEntry sBossFxScript10[6] = {
    { 25, 8, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 32, 9, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 38, 9, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 44, 9, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 50, 9, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 56, 9, BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript11[4] = {
    { 0, 10, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 4, 10, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 8, 10, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 31, 15, BOSS_FX_AT_BRIAN | BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript12[4] = {
    { 1, 11, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.0f },
    { 9, 11, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 0.7853982f },
    { 17, 11, 0, { 0, 0 }, 0.0f, 0.0f, 0.0f, 15.707963f },
    { 25, 11, BOSS_FX_LAST, { 0, 0 }, 0.0f, 0.0f, 0.0f, 3.1415927f },
};
static BossFxEntry sBossFxScript13[5] = {
    { 35, 12, 0, { 0, 0 }, 0.0f, 150.0f, 150.0f, 0.0f },
    { 36, 0, BOSS_FX_PUSH, { 0, 0 }, 0.0f, 0.0f, -2.0f, 0.0f },
    { 41, 13, 0, { 0, 0 }, 0.0f, 150.0f, 150.0f, 0.0f },
    { 47, 13, 0, { 0, 0 }, 0.0f, 150.0f, 150.0f, 0.0f },
    { 53, 13, BOSS_FX_LAST, { 0, 0 }, 0.0f, 150.0f, 150.0f, 0.0f },
};
static BossFxEntry sBossFxScript14[2] = {
    { 50, 18, 0, { 0, 0 }, 0.0f, 800.0f, 0.0f, 0.0f },
    { 51, 19, BOSS_FX_LAST, { 0, 0 }, 0.0f, 800.0f, 0.0f, 0.0f },
};
static BossFxEntry sBossFxScript16[4] = {
    { 38, 21, 0, { 0, 0 }, 0.0f, 380.0f, 350.0f, 0.0f },
    { 42, 21, 0, { 0, 0 }, 0.0f, 380.0f, 350.0f, 0.0f },
    { 46, 21, 0, { 0, 0 }, 0.0f, 380.0f, 350.0f, 0.0f },
    { 50, 21, BOSS_FX_LAST, { 0, 0 }, 0.0f, 380.0f, 350.0f, 0.0f },
};
BossFxEntry* gBossEffectScripts[20] = {  /* by a boss action's low tag byte (StartBossEffectScript) */
    sBossFxScript00, sBossFxScript01, sBossFxScript02, sBossFxScript03,
    NULL, sBossFxScript05, NULL, sBossFxScript07,
    sBossFxScript08, NULL, sBossFxScript10, sBossFxScript11,
    sBossFxScript12, sBossFxScript13, sBossFxScript14, NULL,
    sBossFxScript16, NULL, NULL, NULL,
};
/* the enemies' effect stages, 16 bytes each: model (in gEffectModels), colour, flags (SpawnEffectObject's), unk6, size x, size y. The boss
   effect scripts count them flat (BossFxEntry.stage); stages 18-21 and the 8 bytes after them have the layout of one
   SpellAnimDef, the landing burst, of which SpawnEnemyLandingBurst reads the landing stage, 20, alone. */
SpellAnimStage gEnemySpellEffects[22] = {
    /*  0 */ { 70, 7, EFFECT_FLICKERS | EFFECT_CULLS_BACK, 0, 1.1f, 1.1f },
    /*  1 */ { 71, 55, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /*  2 */ { 72, 7, EFFECT_FLICKERS, 0, 11.0f, 11.0f },
    /*  3 */ { 73, 7, 0, 0, 4.0f, 4.0f },
    /*  4 */ { 79, 7, EFFECT_FLICKERS | EFFECT_FADES_IN, 0, 4.0f, 4.0f },
    /*  5 */ { 80, 7, EFFECT_FLICKERS, 0, 6.0f, 6.0f },
    /*  6 */ { 85, 6, EFFECT_FLICKERS, 0, 0.6f, 0.6f },
    /*  7 */ { 86, 50, EFFECT_FLICKERS, 0, 1.2f, 1.2f },
    /*  8 */ { 88, 7, EFFECT_FLICKERS, 0, 2.0f, 2.0f },
    /*  9 */ { 89, 7, 0, 0, 2.0f, 2.0f },
    /* 10 */ { 91, 7, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /* 11 */ { 93, 44, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /* 12 */ { 94, 4, EFFECT_FLICKERS | EFFECT_CULLS_BACK, 0, 2.0f, 2.0f },
    /* 13 */ { 95, 56, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /* 14 */ { 84, 7, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /* 15 */ { 90, 7, 0, 0, 1.0f, 1.0f },
    /* 16 */ { 75, 42, EFFECT_FLICKERS, 0, 1.0f, 1.0f },
    /* 17 */ { 76, 54, 0, 0, 6.0f, 6.0f },
    /* 18 */ { 96, 4, EFFECT_FADES_IN, 0, 1.0f, 1.0f },
    /* 19 */ { 97, 53, EFFECT_FADES_IN, 0, 1.0f, 1.0f },
    /* 20 */ { 66, 2, 0, 0, 1.0f, 1.0f },
    /* 21 */ { 71, 55, EFFECT_FLICKERS, 0, 0.5f, 0.5f },
};
static s8 sLandingBurstSounds[8] = {  /* the landing burst's sounds and delays, its SpellAnimDef's bytes 0x40-0x47: all 0, and no code reads them */
    0, 0, 0, 0, 0, 0, 0, 0,
};
RomRange gNpcBlobs[7] = {            /* each NPC area's blob in ROM: its NPCs' models and names (LoadNPCArea loads it to gNpcFileBuffer) */
    { npc_blob_0_ROM_START, npc_blob_0_ROM_END },
    { npc_blob_1_ROM_START, npc_blob_1_ROM_END },
    { npc_blob_2_ROM_START, npc_blob_2_ROM_END },
    { npc_blob_3_ROM_START, npc_blob_3_ROM_END },
    { npc_blob_4_ROM_START, npc_blob_4_ROM_END },
    { npc_blob_5_ROM_START, npc_blob_5_ROM_END },
    { npc_blob_6_ROM_START, npc_blob_6_ROM_END },
};
/* the opening speech (opening_speech.textrecords.inc.c, its text in opening_speech.strings.txt): SetupNPCs hands
   it to StartNPCTextFromRAM on a new game's first field start, the submap's first NPC speaking; then zero bytes to
   the maps' tables. StartNPCTextFromRAM copies MESSAGE_TEXT_SIZE (0x4B0) bytes, so it also reads the tables after
   it (0x1B8 bytes in the original); the text's end mark stops the drawing before them */
#include "assets/text/opening_speech.textrecords.inc.c"
