#ifndef GRAPHICS_EFFECTS_H
#define GRAPHICS_EFFECTS_H

/* The effects that keep slots of their own: running dust, smoke, sparkles, damage numbers, the staff's hits, the rings
 * on the ground, the spells' models, the glow of a level gained. (docs/EFFECTS.md)
 * What src/graphics/effects.c gives the others, declared once for every file that uses it. */

#include "common.h"

typedef struct {
    s32 timer;                      /* counts down; a puff on odd frames */
    ActorTransform* actor;              /* the puff starts at its feet */
} DustEmitter;                      /* a running-dust emitter */
/* smoke sources' timers walked by UpdateSmokeTimers (0x18 each; Quest D_80087250/D_80087310) */
typedef struct {
    s32 timer;
    f32 x;
    f32 y;
    f32 z;
    f32 size;
    ModelTransform* model;
} SmokeTimer;
typedef struct {
    u16 timer;              /* frames left */
    u16 period;             /* 0x02: its start, to loop (flags 1) */
    u16 age;                /* 0x04: frames so far */
    u16 colour;             /* 0x06: into gParticleColours */
    u16 flags;              /* 0x08: EFFECT_ (battle/battle_types.h) */
    u16 unkA;               /* no code reads or writes it; alignment alone would leave this gap */
    f32 x;
    f32 y;
    f32 z;
    f32 angle;
    f32 scaleX;
    f32 scaleY;
    f32 scaleZ;
    f32 vx;
    f32 vy;
    f32 vz;
    s32 frame;              /* 0x34: the animation's frame */
    AnimEntry anim;         /* 0x38: from gProjAnims */
    ProjModelDef tex;       /* 0x44 */
} ProjSlot;                 /* 0x58: gProjSlots[32]; spells.c's SpellFx and the header's StatusFxObject are views of it */
/* gSparkleBursts seen as its 8 slots of 0x18 (ResetSparkleBursts clears them, QueueSparkleBurst fills the first free one) */
typedef struct {
    s32 frames;
    s32 kind;
    f32 x;
    f32 y;
    f32 z;
    f32 size;
} SparkleBurst;
/* 32 slots of 0x28 ending at gGlowSlots (ResetStaffHitEffects clears them); gGlowSlots: 4-byte entries (StartLevelUpEffect) */
typedef struct {
    u16 timer;               /* frames left, 0 = free */
    char unk2[2];
    f32 x;               /* start position (SpawnStaffHitEffect) */
    f32 y;
    f32 z;
    f32 vx;              /* velocity */
    f32 vy;
    f32 vz;
    f32 startX;              /* position */
    f32 startY;
    f32 startZ;
} StaffHitSlot;
typedef struct {
    u16 timer;               /* frames left, 0 = free */
    u16 unk2;                /* no code reads or writes it, and alignment does not explain it: purpose unknown */
} GlowSlot;
/* 0x194-byte effect slots right after gGlowSlots[4] (StartGroundRing starts one) */
typedef struct {
    u16 phase;
    u16 time;
    u16 duration;
    u16 type;
    f32 x;
    f32 y;
    f32 z;
    Vec3f points[16];               /* 0x14: a ground ring (SpawnBattleRing samples 16 points on a circle) */
    Vec3f normals[16];              /* 0xD4: the floor normal under each point */
} GroundRing;

void ResetEffects(void);
void UpdateEffects(mkst* dyn);
void ResetDustEmitters(void);
void StartDustEmitter(ActorTransform* actor);
void SpawnRunningDust(void);
void UpdateRunDust(Dust* dust);
void ResetSmokeTimers(void);
void UpdateSmokeSource(f32 x, f32 y, f32 z, ModelTransform* model);
void UpdateSmokeTimers(void);
void UpdateLevelUpPuff(Dust* dust);
void SpawnSparkle(f32 x, f32 y, f32 z);
void UpdateFramedPuff(Dust* dust);
void ResetDamageNumbers(void);
void SpawnDamageNumber(MonsterBattleData* target, s32 kind, s32 damage);   /* damage / heal digits */
void DrawDamageNumbers(void);
void ResetSparkleBursts(void);
void QueueSparkleBurst(s32 kind, s32 frames, f32 x, f32 y, f32 z, f32 size);
void UpdateSparkleBursts(void);
void UpdateSparkle(Dust* dust);
void SpawnSparkleBurst(s32 colour, f32 x, f32 y, f32 z, f32 size);
void UpdateBurstSparkle(Dust* dust);
void ResetStaffHitEffects(void);
void DrawStaffHitEffects(mkst* dyn);
void SpawnStaffHitEffect(f32 x, f32 y, f32 z);   /* staff hit effect */
void ResetGroundRings(void);
s32 SpawnBattleRing(u16 type, f32 x, f32 y, f32 z, f32 radius);
void StartGroundRing(s32 index, f32 x, f32 y, f32 z);
void DrawGroundRings(mkst* dyn);
void ResetProjectiles(void);
ProjSlot* AllocProjectileSlot(s32 anim, s32 model, s32 texture, s32 colour, s32 flags, f32 x, f32 y, f32 z, f32 angle, f32 scaleX, f32 scaleY, f32 scaleZ);   /* the slot it took, or none */
void DrawProjectiles(mkst* dyn);
void DrawProjectileModel(ProjSlot* slot, Mtx* mtxBuf);
void SetProjectileTexture(ProjSlot* slot);
void ResetGlows(void);
void DrawGlows(mkst* dyn);
void StartLevelUpEffect(s32 stat);   /* level-up effect */

/* The state src/graphics/effects.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gSmokeTimersAdded;   /* smoke sources given a timer this frame (UpdateSmokeSource; main.c resets it) */
extern u16 gProjFrameCounter;   /* the projectiles' frame counter (DrawProjectiles: lhu / sh only) */
extern s32 gSmokeTimersLast;   /* and the count UpdateSmokeTimers walks */
extern s32 D_800863FC;   /* unreferenced */
extern DustEmitter gDustEmitters[8];
extern SmokeTimer gSmokeTimers1[8];   /* the smoke sources' timers: two banks, swapped by gCurrentFrame */
extern SmokeTimer gSmokeTimers0[8];
extern DamageDigs gDamageNumbers[10];   /* damage numbers */
extern SparkleBurst gSparkleBursts[8];
extern ProjSlot gProjSlots[32];   /* projectile slots */
extern StaffHitSlot gStaffHitSlots[32];
extern GlowSlot gGlowSlots[4];
extern GroundRing gGroundRings[4];
extern u16 gLastProjPalette;   /* the projectile palette loaded last (DrawProjectiles resets it to 0xFFFF) */
extern s32 D_80087DFC;   /* unreferenced */
extern Coordinates2D gRotatedOffset;
extern s32 D_80087E08[2];   /* unreferenced */
extern CollisionPollingResult gBattleRingFloorPoll;

/* The data src/graphics/effects.c defines. */
extern Dust gRunDustTemplate;   /* the dust puff template (player.c's running dust uses it too) */
extern f32 gRunDustScales[12];
extern u8 gRunDustAlphas[12];
extern Dust gFadingPuffTemplate;   /* the fading puff template */
extern u8 gLevelUpPuffAlphas[48];

/* Pictures of the resident bank that the C reads by name (undefined_syms.jp.txt) */
extern u16 gDigitSheet[];   /* the digit sheet: 128 x 10, RGBA16 */

#endif
