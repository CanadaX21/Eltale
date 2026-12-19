/* Brian's tables: his animations and where each lies in the ROM, his numbers in a new game, the experience each level
 * takes, and where he wakes up after a defeat. Data only: player.c reads it, and the Start menu the experience.
 * (docs/PLAYER.md, docs/BATTLE.md) */
#include "common.h"
#include "actors/player_tables.h"
#include "segment_symbols.h"
#include "world/map_ids.h"
#include "actors/player_model.h"

AnimEntry* gBrianAnims[1] = {        /* his animation table by model (one model): in his model as InitBrian loads it */
    gBrianModelAnims,
};
BrianData1 gNewGameStats = {         /* his stats at a new game (InitBrian copies them to gBrianStats) */
    BODY_ON_GROUND, 0,                  /* monsterType, modelID */
    50, 50, 15, 15, 5, 4,          /* HP, max HP, MP, max MP, agility, defence */
    0, 500,                          /* exp, stone */
    50.0f, 160.0f, 0.07f,         /* radius, height, model scale */
    { 1, 1, 1, 1 },              /* spirits: fire, earth, water, wind */
    0, 0, 0, 0,                  /* HP, MP, agility, defence XP */
    0, 0, 0, 0, 0, 0, 0, 0,  /* HP, MP, agility, defence, spirit levels; unk35-37 */
};
u32 gSpiritExpTable[100] = {         /* the EXP a spirit level needs */
    8, 10, 13, 17, 22, 28, 35, 44, 55, 69,
    86, 106, 130, 159, 193, 234, 282, 338, 404, 481,
    571, 674, 793, 929, 1085, 1263, 1464, 1691, 1947, 2235,
    2557, 2916, 3315, 3757, 4246, 4785, 5377, 6025, 6733, 7505,
    8344, 9253, 10237, 11297, 12438, 13663, 14975, 16377, 17871, 19462,
    21151, 22940, 24832, 26829, 28933, 31145, 33466, 35898, 38442, 41098,
    43866, 46747, 49740, 52846, 56063, 59390, 62826, 66371, 70022, 73778,
    77636, 81594, 85650, 89801, 94045, 98378, 102798, 107300, 111883, 116541,
    121272, 126072, 130938, 135865, 140849, 145887, 150975, 156109, 161284, 166497,
    171745, 177022, 182326, 187652, 192996, 198356, 203726, 209104, 214486, 219868,
};
u16 gXPTable[70] = {                 /* the XP a stat level needs */
    10, 11, 11, 11, 12, 12, 12, 13, 13, 13,
    13, 14, 14, 14, 15, 15, 16, 16, 16, 17,
    17, 18, 18, 18, 19, 19, 20, 20, 21, 21,
    22, 22, 23, 23, 24, 25, 25, 26, 26, 27,
    28, 28, 29, 30, 31, 31, 32, 33, 34, 35,
    35, 36, 37, 38, 39, 40, 41, 42, 43, 44,
    45, 46, 48, 49, 50, 50, 50, 50, 50, 50,
};
RomRange gBrianAnimRom[30] = {       /* his animations in ROM, by animation (LoadBrianAnimation) */
    { brian_anim_00_ROM_START, brian_anim_00_ROM_END },
    { brian_anim_01_ROM_START, brian_anim_01_ROM_END },
    { brian_anim_02_ROM_START, brian_anim_02_ROM_END },
    { brian_anim_03_ROM_START, brian_anim_03_ROM_END },
    { brian_anim_04_ROM_START, brian_anim_04_ROM_END },
    { brian_anim_05_ROM_START, brian_anim_05_ROM_END },
    { brian_anim_06_ROM_START, brian_anim_06_ROM_END },
    { brian_anim_07_ROM_START, brian_anim_07_ROM_END },
    { brian_anim_08_ROM_START, brian_anim_08_ROM_END },
    { brian_anim_09_ROM_START, brian_anim_09_ROM_END },
    { brian_anim_10_ROM_START, brian_anim_10_ROM_END },
    { brian_anim_11_ROM_START, brian_anim_11_ROM_END },
    { brian_anim_12_ROM_START, brian_anim_12_ROM_END },
    { brian_anim_13_ROM_START, brian_anim_13_ROM_END },
    { brian_anim_14_ROM_START, brian_anim_14_ROM_END },
    { brian_anim_15_ROM_START, brian_anim_15_ROM_END },
    { brian_anim_16_ROM_START, brian_anim_16_ROM_END },
    { brian_anim_17_ROM_START, brian_anim_17_ROM_END },
    { brian_anim_18_ROM_START, brian_anim_18_ROM_END },
    { brian_anim_19_ROM_START, brian_anim_19_ROM_END },
    { brian_anim_20_ROM_START, brian_anim_20_ROM_END },
    { brian_anim_21_ROM_START, brian_anim_21_ROM_END },
    { brian_anim_22_ROM_START, brian_anim_22_ROM_END },
    { brian_anim_23_ROM_START, brian_anim_23_ROM_END },
    { brian_anim_24_ROM_START, brian_anim_24_ROM_END },
    { brian_anim_25_ROM_START, brian_anim_25_ROM_END },
    { brian_anim_26_ROM_START, brian_anim_26_ROM_END },
    { brian_anim_27_ROM_START, brian_anim_27_ROM_END },
    { brian_anim_28_ROM_START, brian_anim_28_ROM_END },
    { brian_anim_29_ROM_START, brian_anim_29_ROM_END },
};
RespawnLocation gRespawnLocationTbl[17] = {   /* where Brian wakes up, by the room of the save (RespawnAtSavePoint): map, submap, x, z, yaw. Room 20 of
                                               map 23 has no inn, and the inn in its room 19 has no row (docs/SAVE.md) */
    { MAP_MELRODE_HOUSES, 5, -2.36f, 1.23f, 1.5793f },
    { MAP_DONDORAN_HOUSES, 7, -2.36f, 1.23f, 1.5793f },
    { MAP_DONDORAN_HOUSES, 15, -2.36f, 1.23f, 1.5793f },
    { MAP_LARAPOOL_HOUSES, 6, 13.31f, 16.56f, 2.43f },
    { MAP_LARAPOOL_INN, 0, -7.9f, -40.5f, -1.51f },
    { MAP_LARAPOOL_HOUSES, 7, -14.4f, 18.41f, 2.46f },
    { MAP_NORMOON_HOUSES, 5, -2.36f, 1.23f, 1.5793f },
    { MAP_LIMELIN_HOUSES, 22, 9.93f, 17.45f, 2.2467f },
    { MAP_LIMELIN_HOUSES, 14, -2.36f, 1.23f, 1.5793f },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 0, -2.36f, 1.23f, 1.5793f },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 20, -3.65f, -8.81f, 2.4174f },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 22, 2.45f, 14.41f, 2.4171f },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 8, -2.36f, 1.23f, 1.5793f },
    { MAP_BLUE_CAVE, 3, 14.15f, 0.67f, 1.97f },
    { MAP_SKYE_AND_SHIP_ROOMS, 3, 2.96f, 0.12f, -0.9817f },
    { MAP_BRANNOCH_CASTLE, 15, 1.4f, -89.5f, -0.2801f },
    { MAP_MELRODE_HOUSES, 13, 11.0f, 15.98f, 2.2914f },
};
