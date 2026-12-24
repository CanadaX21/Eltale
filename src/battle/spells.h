#ifndef BATTLE_SPELLS_H
#define BATTLE_SPELLS_H

/* The spells: whether one can be cast, its flight, what it touches and does, the statuses it leaves; and the one
 * function that every effect is made with. (docs/SPELLS.md, docs/BATTLE.md)
 * What src/battle/spells.c gives the others, declared once for every file that uses it. */

#include "common.h"

/* spell update (UpdateSpells; names from vbhayden's Quest 64 scratches) */
typedef struct {
    u16 timer;          /* a view of ProjSlot (effects.c); 7 = finish */
    char unk2[6];       /* ProjSlot's period, age and colour */
    u16 flags;          /* 0x08: 1 = active */
    char unkA[2];       /* ProjSlot.unkA */
    f32 x;              /* 0x0C */
    f32 y;
    f32 z;
    char unk18[0x10];   /* ProjSlot's angle, scaleX, scaleY and scaleZ */
    f32 vx;             /* 0x28 */
    f32 vy;
    f32 vz;
} SpellFx;
typedef struct {
    u16 school;
    u16 index;
    u16 lifetime;       /* 0x04 */
    u16 trail_timer;    /* 0x06 */
    u16 delay;          /* 0x08 */
    u16 flags;          /* 0x0A: SPELLSLOT_ (below the struct) */
    f32 x;              /* 0x0C */
    f32 y;
    f32 z;
    f32 vx;             /* 0x18 */
    f32 vy;
    f32 vz;
    MonsterBattleData* caster;  /* 0x24 */
    MonsterBattleData* target;  /* 0x28 */
    SpellDef* def;              /* 0x2C */
    SpellAnimDef* anim;         /* 0x30 */
    SpellFx* fx;                /* 0x34 */
    SpellFx* hitFx;             /* 0x38 */
} SpellSlot;            /* gSpellSlots[16], 0x3C each */

/* SpellSlot.flags (SpawnSpell's flags argument, then the spell's own) */
#define SPELLSLOT_LANDED   0x01  /* it has landed: it stops moving, and collision kind 2 hits only now */
#define SPELLSLOT_HIT      0x02  /* it has hit once (a SPELL_PIERCES spell): it homes no more */
#define SPELLSLOT_SURE     0x04  /* sure to hit, its statuses sure (an item's spell) */
#define SPELLSLOT_BOOSTED  0x10  /* Brian with all four at 50: twice the extra shots, half again the lifetime */
/* GetSpellAvailability's result: what keeps the spell from being cast (0: nothing) */
#define SPELL_LOW_MP       0x1
#define SPELL_NOT_HERE     0x2   /* not castable in battle, or out of it (SpellDef.flags) */
#define SPELL_LOW_SPIRITS  0x4   /* the element's spirits below SpellDef.minSpirits */
/* PlayerState.path[]: a spell's directions, one per C button press (BrianSpellInput); the first press is the element
   (ELEMENT_FIRE .. ELEMENT_WIND) */
#define SPELL_DIR_UP     0
#define SPELL_DIR_LEFT   1
#define SPELL_DIR_DOWN   2
#define SPELL_DIR_RIGHT  3
typedef struct {
    u16 shots_left;
    u16 timer;
    u16 shot;
    u16 unk6;           /* no code reads or writes it; alignment alone would leave this gap */
    s32 spell;          /* 0x08 */
    u16 flags;
    u16 unkE;           /* as unk6 */
    SpellDef* def;          /* 0x10: the spell (shot_gap: frames between shots) */
    MonsterBattleData* caster;  /* 0x14 */
} SpellQueue;           /* gSpellQueues[4], 0x18 each */

void ResetSpells(void);
s32 GetSpellFromPath(u16 presses, u8* path);
s32 GetSpellAvailability(u32 spell, u16 mp);
void SpawnSpell(MonsterBattleData* caster, u32 spell, s32 shot, u16 flags);   /* cast the spell */
void SpellOrigin_Feet(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_Middle(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_Above(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_FrontMiddle(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_FrontAbove(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_BehindAbove(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_TargetFeet(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_RandomAbove(SpellSlot* spell, MonsterBattleData* monster);
void SpellOrigin_AheadRight(SpellSlot *spell, MonsterBattleData *monster);
void SpellOrigin_HighAhead(SpellSlot* spell, MonsterBattleData* monster);
void UpdateSpells(void);
s32 AnySpellActive(void);
void SpellMove_Flies(SpellSlot* spell);
void SpellMove_Stays(SpellSlot* spell);
MonsterBattleData* SpellTouch_Sure(SpellSlot* spell, s32 slot);
MonsterBattleData* SpellTouch_Landed(SpellSlot* spell);
void SpellEffect_Damage(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_Heal(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_DrainMP(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_Escape(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_Return(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_StatusOnly(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_Exit(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_InstantKill(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_Cure(SpellSlot* spell, MonsterBattleData* hit);
void SpellEffect_DamageCure(SpellSlot* spell, MonsterBattleData* hit);
void SpellTarget_Facing(SpellSlot* spell);
void SpellTarget_FirstEnemy(SpellSlot* spell);
void SpellTarget_Self(SpellSlot* spell);
void ApplyStatus_Shrunk(s32 level, MonsterBattleData* target);
void ApplyStatus_Drain(s32 level, MonsterBattleData* target);
void ApplyStatus_AttackUp(s32 level, MonsterBattleData* target);
void ApplyStatus_Immobile(s32 level, MonsterBattleData* target);
void ApplyStatus_MoveScale(s32 level, MonsterBattleData* target);
void ApplyStatus_AgilityScale(s32 level, MonsterBattleData* target);
void ApplyStatus_Silence(s32 level, MonsterBattleData* target);
void ApplyStatus_Revealed(s32 level, MonsterBattleData* target);
void ApplyStatus_SpellBarrier(s32 level, MonsterBattleData* target);
void ApplyStatus_MpAbsorb(s32 level, MonsterBattleData* target);
void ApplyStatus_DefenceScale(s32 level, MonsterBattleData* target);
void ApplyStatus_Slot11(s32 level, MonsterBattleData* target);
u16 CalcSpellPower(SpellDef* def, MonsterBattleData* caster);
void* SpawnEffectObject(u16 colour, u16 flags, f32 x, f32 y, f32 z, f32 angle, EffectSpawnDef* model, OddVector* size, ActorTransform* actor);
void StartSpellVisual(SpellSlot* spell, MonsterBattleData* target);
void SpawnSpellTrail(SpellSlot* spell, MonsterBattleData* target);
void StartSpellHitVisual(SpellSlot* spell, MonsterBattleData* hit);
void StartSpellLandVisual(SpellSlot* spell, MonsterBattleData* target);
void CountDownStatuses(MonsterBattleData* actor);
s32 TestSpellHitMask(s32 slot, MonsterBattleData* hit);
void SetSpellHitMask(s32 slot, MonsterBattleData* hit);
void ClearHitMasks(void);
s32 RollSpellAccuracy(SpellSlot* spell, MonsterBattleData* hit);
s32 RollStatus(SpellSlot* spell, MonsterBattleData* caster, s32 effect);
void RollStatusDuration(SpellSlot* spell, MonsterBattleData* hit, s32 effect);

/* The state src/battle/spells.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s32 gSpellLightState;   /* SPELL_LIGHT_ */
#define SPELL_LIGHT_DARK     0x1  /* a cast has darkened the place, until no spell is in the air */
#define SPELL_LIGHT_RETURNS  0x2  /* the light comes back 30 frames later */
extern s32 gSpellLightTimer;
extern SpellSlot gSpellSlots[16];   /* the spell slots */
extern SpellQueue gSpellQueues[4];   /* ResetSpells clears 4 */
extern OddVector gSpellOffset;   /* an offset the spells turn (x, y as a Coordinates2D) and an effect's
                                            size (x, y and scale: the spell visuals pass it to
                                            SpawnEffectObject) */
extern EnemyAction* gLastAutoHitEnemy;   /* last enemy hit by an auto-hit spell (Quest D_800871DC) */
extern CollisionPollingResult gGroundSample;   /* the spells' ground sample (Quest D_800871E0) */

typedef struct {
    f32 v[5];
} SpellTable5;          /* a small per-index table copied to the stack (struct copy) */

/* The spell system's handlers, each table indexed by the SpellDef field that selects one. */
typedef void (*SpellOriginHandler)(SpellSlot* spell, MonsterBattleData* caster);
typedef void (*SpellTargetHandler)(SpellSlot* spell);
typedef void (*SpellMovementHandler)(SpellSlot* spell);
typedef MonsterBattleData* (*SpellTouchHandler)(SpellSlot* spell, s32 slot);
typedef void (*SpellEffectHandler)(SpellSlot* spell, MonsterBattleData* hit);
typedef void (*ApplyStatusHandler)(s32 level, MonsterBattleData* target);

/* The initialised data src/battle/spells.c defines (.data), in its storage order. */
extern SpellOriginHandler gSpellOriginHandlers[];   /* by SpellDef.originType: where the spell starts */
extern SpellTargetHandler gSpellTargetHandlers[];   /* by SpellDef.target_type */
extern SpellMovementHandler gSpellMovementHandlers[];   /* by SpellDef.projectile_type */
extern SpellTouchHandler gSpellTouchHandlers[];   /* by SpellDef.touchMode */
extern SpellEffectHandler gSpellEffectHandlers[];   /* by SpellDef.spell_type */
extern ApplyStatusHandler gApplyStatusHandlers[STATUS_SLOT_COUNT];   /* by status slot; each takes the slot's level */
extern u16 gHitMaskBits[16];   /* by spell slot (gSpellSlots): the slot's bit in an actor's hitMask */
extern SpellTable5 gSpellLaunchSpeeds;   /* a flying spell's speed as it starts, by SpellDef.launchSpeed */
extern SpellTable5 gSpellHomingStrength;   /* how hard it is steered, by SpellDef.homing */
extern SpellTable5 gSpellSpeeds;   /* the push it gets each frame, by SpellDef.speed */
extern u16 gElementPowerOrder[];   /* per element: the opposite element (counts /16), then the other two (/8 each) */
extern u32 gAccuracyResults[];   /* RollSpellAccuracy's result, by its roll's outcome */
extern u8 gStatusChances[STATUS_SLOT_COUNT];   /* by status slot: out of 32 for Brian (28 with wind at 50) or 64 for enemies */
extern u32 gStatusDurationOther[STATUS_SLOT_COUNT];   /* by status slot: turns on another target, rand(n) + 2 */
extern u32 gStatusDurationSelf[STATUS_SLOT_COUNT];   /* on the caster itself, rand(n) + 3 */

#endif
