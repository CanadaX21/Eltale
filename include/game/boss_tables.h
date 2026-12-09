#ifndef GAME_BOSS_TABLES_H
#define GAME_BOSS_TABLES_H

/* The boss tables src/game/boss_tables.c defines (the cutscene bank's data that holds them). */

#include "common.h"

/* The data src/game/boss_tables.c defines. */
extern bossFile gBossFiles[8];
extern BossPlacement gBossPlacements[BOSS_COUNT];

/* The bosses' data in the cutscene bank, typed (assets/boss_data.records.inc.c, assets/boss_texts.textrecords.inc.c,
   which src/game/boss_anims.c includes): the talk radii, the camera setups, the AI options and the base records; the
   scene names and texts, the last boss's defeat text, and the tables that name them. */
extern f32 gBossTalkRadii[8];   /* per boss placement, how near Brian must be for its scene; gBossLoaded is the placement + 1 */
extern CameraValues gBossCameraSetups[8][2];   /* per boss: two camera setups; StartBossScene passes the row to
                                                   ApplyCameraSetup, which reads the first (no code reads the second) */
extern EnemyAIOption gSolvaringAIOptions[2];   /* Solvaring's AI options (gBossBaseData[0].aiOptions) */
extern EnemyAIOption gZelseAIOptions[3];   /* Zelse's AI options (gBossBaseData[1].aiOptions) */
extern EnemyAIOption gNeptyAIOptions[2];   /* Nepty's AI options (gBossBaseData[2].aiOptions) */
extern EnemyAIOption gShilfAIOptions[2];   /* Shilf's AI options (gBossBaseData[3].aiOptions) */
extern EnemyAIOption gFargoAIOptions[2];   /* Fargo's AI options (gBossBaseData[4].aiOptions) */
extern EnemyAIOption gGuiltyAIOptions[2];   /* Guilty's AI options (gBossBaseData[5].aiOptions) */
extern EnemyAIOption gBeigisAIOptions[2];   /* Beigis's AI options (gBossBaseData[6].aiOptions) */
extern EnemyAIOption gMammonAIOptions[3];   /* Mammon's AI options (gBossBaseData[7].aiOptions) */
extern MonsterBaseData gBossBaseData[8];   /* the bosses' base records by boss */
extern MonsterBaseData D_803AB9A8;   /* Mammon's base record, gBossBaseData[7] (a link name) */
extern MonsterBaseData gMammonBaseData;   /* Mammon's base record again (= D_803AB9A8): the second test names it so */
extern u8 gBossSceneName0[];   /* boss 0's scene name (Solvaring) */
extern u8 gBossSceneName1[];   /* boss 1's scene name (Zelse) */
extern u8 gBossSceneName2[];   /* boss 2's scene name (Nepty) */
extern u8 gBossSceneName3[];   /* boss 3's scene name (Shilf) */
extern u8 gBossSceneName4[];   /* boss 4's scene name (Fargo) */
extern u8 gBossSceneName5[];   /* boss 5's scene name (Guilty) */
extern u8 gBossSceneName6[];   /* boss 6's scene name (Beigis) */
extern u8 gBossSceneName7[];   /* boss 7's scene name (Mammon) */
extern u8 gBossSceneText0[];   /* boss 0's scene text (Solvaring) */
extern u8 gBossSceneText1[];   /* boss 1's scene text (Zelse) */
extern u8 gBossSceneText2[];   /* boss 2's scene text (Nepty) */
extern u8 gBossSceneText3[];   /* boss 3's scene text (Shilf) */
extern u8 gBossSceneText4[];   /* boss 4's scene text (Fargo) */
extern u8 gBossSceneText5[];   /* boss 5's scene text (Guilty) */
extern u8 gBossSceneText6[];   /* boss 6's scene text (Beigis) */
extern u8 gBossSceneText7[];   /* boss 7's scene text (Mammon) */
extern u8 gLastBossDefeatText[];   /* the text after the last boss falls: OnBossDefeated copies MESSAGE_TEXT_SIZE
                                      (0x4B0) bytes from it, past the bank's end into the RAM that follows */
extern u8* gBossNames[8];   /* the bosses' names (src/game/boss_anims.c, the HUD font's encoding), by boss */
extern u8* gBossSceneNames[8];   /* the bosses' scene names, by boss */
extern u8* gBossSceneTexts[10];   /* the bosses' scene texts, by boss; slots 8 and 9 NULL */

#endif
