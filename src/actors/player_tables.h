#ifndef ACTORS_PLAYER_TABLES_H
#define ACTORS_PLAYER_TABLES_H

/* Brian's tables: his animations, the new game's numbers, experience, where he wakes up. (docs/PLAYER.md, docs/BATTLE.md)
 * What src/actors/player_tables.c gives the others, declared once for every file that uses it. */

#include "common.h"

extern AnimEntry* gBrianAnims[1];   /* Brian's animation table per model */
extern BrianData1 gNewGameStats;   /* his stats at a new game */
extern u32 gSpiritExpTable[100];   /* exp needed per level */
extern u16 gXPTable[70];   /* XP needed per stat level */
extern RomRange gBrianAnimRom[30];   /* Brian's animations in ROM */
extern RespawnLocation gRespawnLocationTbl[17];

#endif
