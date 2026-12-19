#ifndef ACTORS_BOSS_H
#define ACTORS_BOSS_H

/* The bosses: loading one, the scene before its fight, what its defeat sets off; and the story flags, which remember
 * the bosses beaten. (docs/BATTLE.md, docs/GAME_FLOW.md)
 * What src/actors/boss.c gives the others, declared once for every file that uses it. */

#include "common.h"

void ResetStoryFlags(void);
void LoadMapBoss(void);
void DrawBoss(Mtx* mtxList);
s32 IsNearBoss(void);
void SpawnBoss(s32 id, f32 x, f32 z, f32 yrot, EnemyAction* e);
u32 IsStoryFlagSet(u32 flag);
void SetStoryFlag(u16 flag);
void StartBossScene(s32 boss);
void OnBossDefeated(s32 boss);

#define LAST_BOSS  7  /* BOSS_MAMMON, the last boss's row in gBossPlacements: its defeat leads to the ending (OnBossDefeated:
                         FIELD_MODE_LAST_BOSS). The story flags are the bosses beaten, one bit per placement row: LoadMapBoss
                         tests the row, StepBattleRound sets it (SetStoryFlag(gBattleBoss - 1); gBattleBoss is the row + 1) */

typedef struct {
    ActorTransform transform;
    ActorStats* stats;
} BossSpawnTransform;               /* 0x6C: the head of a MonsterBattleData, the boss's as StartBossScene copies it */

/* The state src/actors/boss.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern CollisionPollingResult gBossFloorPoll;   /* the boss spawn's floor poll (SpawnBoss) */
extern s32 D_8007C0CC;   /* unreferenced */
extern BossSpawnTransform gBossSpawnTransform;   /* the boss's spawn transform */
extern u8 gStoryFlags[4];   /* bosses beaten, one bit each (SetStoryFlag) */
extern s32 gBossLoaded;   /* a boss is loaded */
extern s32 D_8007C144;   /* unreferenced */
extern EnemyAction gBoss;   /* the boss (an EnemyAction: battleData at 0x2C) */
extern s32 D_8007C278[2];   /* unreferenced */

/* The initialised data src/actors/boss.c defines (.data), in its storage order. */
extern u16 gBossHpBonus[BOSS_COUNT];   /* by placement row: added to Brian's maximum HP when the boss falls (OnBossDefeated) */
extern u16 gBossMpBonus[BOSS_COUNT];   /* and to his maximum MP */

/* Storage at an address that the linker gives, not a C file (undefined_syms.jp.txt, tools/memory_layout.tsv) */
extern void* gBossVAddr;   /* the boss buffer, after Shannon's block (tools/memory_layout.tsv; 0x802A7BC0 in the original) */

#endif
