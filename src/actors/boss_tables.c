/* The bosses' files and places: where each boss's file lies in the ROM, and the room and the spot where each stands.
 * (docs/BATTLE.md, docs/MONSTERS.md)
 * LoadMapBoss DMAs gBossFiles[bossNumber] to the boss buffer when its room loads; each pair is that boss segment's own
 * bounds, so a boss file is found wherever the ROM's layout puts it. The tables are part of the resident bank (ROM
 * 0xD74AC0, at 0x8039ADB0 from boot). */
#include "common.h"
#include "actors/boss_tables.h"
#include "segment_symbols.h"
#include "world/map_ids.h"
#include "actors/enemy_ids.h"
#include "actors/boss_data.h"

bossFile gBossFiles[8] = {
    { (s32)boss_solvaring_ROM_START, (s32)boss_solvaring_ROM_END },/* 0 */
    { (s32)boss_zelse_ROM_START, (s32)boss_zelse_ROM_END },    /* 1 */
    { (s32)boss_nepty_ROM_START, (s32)boss_nepty_ROM_END },    /* 2 */
    { (s32)boss_sylph_ROM_START, (s32)boss_sylph_ROM_END },    /* 3 */
    { (s32)boss_fargo_ROM_START, (s32)boss_fargo_ROM_END },    /* 4 */
    { (s32)boss_guilty_ROM_START, (s32)boss_guilty_ROM_END },   /* 5 */
    { (s32)boss_beigis_ROM_START, (s32)boss_beigis_ROM_END },   /* 6 */
    { (s32)boss_mammon_ROM_START, (s32)boss_mammon_ROM_END },   /* 7 */
};


/* Each boss placement: its room (map, submap), its boss file (gBossFiles[]), its model's animation table (the
 * same as its gBossAnimTables entry; no code reads this copy) and where it stands. */
BossPlacement gBossPlacements[] = {
    { MAP_CONNOR_FOREST, 1, BOSS_SOLVARING, 0, gSolvaringAnims, -3.0f, -17.5f, 0.0f },
    { MAP_WINDWARD_FOREST, 0, BOSS_ZELSE, 0, gZelseAnims, 375.0f, -260.0f, -2.8f },
    { MAP_NEPTYS_LAIR, 0, BOSS_NEPTY, 0, gNeptyAnims, 420.0f, -173.0f, -1.77f },
    { MAP_BARAGOON_TUNNEL, 0, BOSS_SYLPH, 0, gSylphAnims, 3974.0f, -1800.0f, -1.5706f },
    { MAP_BOIL_HOLE, 0, BOSS_FARGO, 0, gFargoAnims, 7044.0f, 1158.0f, -1.79f },
    { MAP_BRANNOCH_CASTLE, 10, BOSS_GUILTY, 0, gGuiltyAnims, 0.0f, 0.0f, 3.14f },
    { MAP_BRANNOCH_CASTLE, 14, BOSS_BEIGIS, 0, gBeigisAnims, 1.5f, 42.8f, 3.1f },
    { MAP_WORLD_OF_MAMMON, 10, BOSS_MAMMON, 0, gMammonAnims, -20.0f, -350.0f, -0.2f },
};
