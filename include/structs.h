#ifndef _STRUCTS_H_
#define _STRUCTS_H_

typedef struct Vec3f {
  union {
    struct {
      f32 x;
      f32 y;
      f32 z;
    };
    f32 f[3];
  };
} Vec3f;

/* The spell record: gSpellDefs[element] points at each element's first one;
   field names from vbhayden's Quest 64 scratches. Used by spells.c (the spells) and player.c (Brian casting). */
#define STATUS_SLOT_COUNT 12   /* the status slots: SpellDef.effects, and the tables a slot indexes in spells.c */

typedef struct {
    u16 minSpirits;
    u16 on_hit;         /* 0x02: SPELL_IN_BATTLE, SPELL_IN_FIELD, SPELL_PIERCES, SPELL_AIM_ALONG (below) */
    u16 presses;        /* 0x04: 1-3, the MP cost index */
    u8 path[3];         /* 0x06: the directions; path[0] = the element */
    u8 unk9;            /* 0x09: 0 in every record; never read */
    u16 lifetime;       /* 0x0A: frames, after the delay */
    u16 power;          /* 0x0C */
    u16 hit_rate;       /* 0x0E: % */
    u16 spell_type;     /* 0x10: SPELL_EFFECT_ (below) */
    u16 projectile_type;/* 0x12: SPELL_MOVE_ (below) */
    u16 groundMode;     /* 0x14: SPELL_GROUND_ (below) */
    u16 auto_hit;       /* 0x16: SPELL_TOUCH_ (below) */
    u16 target_type;    /* 0x18: SPELL_TARGET_ (below) */
    u16 unk1A;          /* 0x1A: 0 in every record; never read */
    f32 radius;         /* 0x1C: added to the target's own in the touch test (SpellCollision0); also the effects' scale */
    u16 shots;          /* 0x20: > 1 = queued extra shots */
    u16 shot_gap;       /* 0x22: frames between shots */
    u16 delay;          /* 0x24: frames it waits where it starts, before it moves or touches */
    u16 originType;     /* 0x26: where it starts: gSpellOriginHandlers' index (SpellOrigin_) */
    u16 homing;         /* 0x28: movement 0, index into its steering-strength table (gSpellHomingStrength) */
    u16 gravity;        /* 0x2A: SPELL_FALLS, SPELL_STARTS_LEVEL (below) */
    u16 spawn_pattern;  /* 0x2C: start of the offset table 0x800C1878 */
    u16 speed;          /* 0x2E: movement 0, index into its speed table (gSpellSpeeds) */
    s16 spawn_radius;   /* 0x30: index into gSpellSpawnRadii */
    u8 effects[STATUS_SLOT_COUNT];   /* 0x32: each status slot's level, 0 for none (gApplyStatusHandlers) */
    char unk3E[6];      /* 0x3E: set in five records (earth 6 and 8, water 5, wind 8 and 10); never read */
} SpellDef;             /* 0x44: the spell record (gSpellDefs[element][index]). What the settings do together, and how far each spell
                           reaches: docs/SPELLS.md */

/* SpellDef.on_hit */
#define SPELL_IN_BATTLE  0x1   /* castable in battle (GetSpellAvailability) */
#define SPELL_IN_FIELD   0x2   /* castable out of battle */
#define SPELL_PIERCES    0x4   /* keeps going after a hit (UpdateSpells); DamageEnemy and DamageBrian receive on_hit, and
                                  read it as HIT_NO_MELEE */
#define SPELL_AIM_ALONG  0x8   /* SpellTarget_Facing aims along the spell's own direction, not the caster's */
/* (0x10 is set on 13 spells and 0x20 on 7; no code reads them: they reach DamageEnemy and DamageBrian, which read
   only HIT_NO_MELEE, HIT_CRITICAL and HIT_PHYSICAL. docs/SPELLS.md lists the spells) */
/* SpellDef.spell_type: the handler gSpellEffectHandlers runs on a hit */
#define SPELL_EFFECT_DAMAGE        0
#define SPELL_EFFECT_HEAL          1
#define SPELL_EFFECT_DRAIN_MP      2
#define SPELL_EFFECT_ESCAPE        3
#define SPELL_EFFECT_RETURN        4
#define SPELL_EFFECT_STATUS_ONLY   5
#define SPELL_EFFECT_EXIT          6
#define SPELL_EFFECT_INSTANT_KILL  7
#define SPELL_EFFECT_CURE          8
#define SPELL_EFFECT_DAMAGE_CURE   9
/* SpellDef.target_type: the handler gSpellTargetHandlers picks the target with */
#define SPELL_TARGET_FACING       0   /* the enemy nearest the caster's (or the spell's) direction */
#define SPELL_TARGET_FIRST_ENEMY  1
#define SPELL_TARGET_SELF         2
/* SpellDef.projectile_type: the handler gSpellMovementHandlers moves it with, once a frame */
#define SPELL_MOVE_FLIES   0   /* SpellMovement0: keeps 0.9 of its velocity and is pushed on, steered toward the target */
#define SPELL_MOVE_STAYS   1   /* SpellMovement1: stays where it starts, but for falling; a SPELL_TARGET_FACING spell stays over its
                                  target while that is not busy */
#define SPELL_MOVE_CLINGS  2   /* the same handler; only Magnet Rock (earth 6), which starts at its target's feet */
/* SpellDef.groundMode: what the ground does to it */
#define SPELL_GROUND_NONE     0   /* nothing: it passes through */
#define SPELL_GROUND_LANDS    1   /* it stops there (SPELLSLOT_LANDED) and lives 8 frames more */
#define SPELL_GROUND_FOLLOWS  2   /* it keeps to the ground's height */
/* SpellDef.auto_hit: the handler gSpellCollisionHandlers asks whether it touches, once a frame after it has moved */
#define SPELL_TOUCH_NEAR    0   /* SpellCollision0: nearer than the two radii together, the gap in height counted at half */
#define SPELL_TOUCH_SURE    1   /* SpellCollision1: at once, wherever the target is */
#define SPELL_TOUCH_LANDED  2   /* SpellCollision2: as SPELL_TOUCH_NEAR, but only once it has landed; only Fire Bomb (fire 10) */
/* SpellDef.gravity */
#define SPELL_FALLS         0x1   /* 0.3 units a frame faster each frame */
#define SPELL_STARTS_LEVEL  0x2   /* a SPELL_MOVE_FLIES spell starts with no upward speed (SpawnSpell) */

#endif

