#ifndef ACTORS_BOSS_ANIMS_H
#define ACTORS_BOSS_ANIMS_H

/* The bosses' animation tables src/actors/boss_anims.c defines (in the resident bank). */

#include "common.h"

/* The data src/actors/boss_anims.c defines. */
extern AnimEntry* gBossAnimTablesCopy[8];   /* a second copy of gBossAnimTables; no code reads it */
extern u8* gBossNamesCopy[8];   /* a second copy of gBossNames; no code reads it */
extern AnimEntry* gBossAnimTables[8];   /* the boss models' animation tables by model ID (DrawBoss; gMonsterAnims during a boss battle) */

/* The bosses' names: boss_anims.c's own data, in the HUD font's encoding (gBossNames lists them), each with the
   name it reads. */
extern u8 gSolvaringName[];   /* ソルバリン (Solvaring) */
extern u8 gZelseName[];   /* ゼルス (Zelse) */
extern u8 gNeptyName[];   /* ネプティー (Nepty) */
extern u8 gSylphName[];   /* シルフ (Sylph) */
extern u8 gFargoName[];   /* ファーゴ (Fargo) */
extern u8 gGuiltyName[];   /* ギルティー (Guilty) */
extern u8 gBeigisName[];   /* ギース (Beigis) */
extern u8 gMammonName[];   /* マモン (Mammon) */
extern u8 D_803ABA78[8];   /* boss_anims.c's last 8 bytes: the start of a text that continues after the unit (raw) */

#endif
