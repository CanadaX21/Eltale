#ifndef GAME_BOSS_ANIMS_H
#define GAME_BOSS_ANIMS_H

/* The bosses' animation tables src/game/boss_anims.c defines (in the cutscene bank). */

#include "common.h"

/* The data src/game/boss_anims.c defines. */
extern AnimEntry* D_803AB9E0[8];
extern u8* D_803ABA38[8];
extern AnimEntry* gBossAnimTables[8];   /* the boss models' animation tables by model ID (DrawBoss; gMonsterAnims during a boss battle) */

/* The bosses' names: boss_anims.c's own data, in the HUD font's encoding (D_803ABA38 lists them), each with the
   name it reads. */
extern u8 D_803ABA00[];   /* ソルバリン (Solvaring) */
extern u8 D_803ABA08[];   /* ゼルス (Zelse) */
extern u8 D_803ABA10[];   /* ネプティー (Nepty) */
extern u8 D_803ABA18[];   /* シルフ (Shilf) */
extern u8 D_803ABA1C[];   /* ファーゴ (Fargo) */
extern u8 D_803ABA24[];   /* ギルティー (Guilty) */
extern u8 D_803ABA2C[];   /* ギース (Beigis) */
extern u8 D_803ABA34[];   /* マモン (Mammon) */
extern u8 D_803ABA78[8];   /* boss_anims.c's last 8 bytes: the start of a text that continues after the unit (raw) */

#endif
