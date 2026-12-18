#ifndef _STRUCTS_H_
#define _STRUCTS_H_

/* The vector, and the spell record with the values of its settings (docs/SPELLS.md). The other shared types are in
 * game_types.h. */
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
    u16 flags;          /* 0x02: SPELL_IN_BATTLE, SPELL_IN_FIELD, SPELL_PIERCES, SPELL_AIM_ALONG (below) */
    u16 presses;        /* 0x04: 1-3, the MP cost index */
    u8 path[3];         /* 0x06: the buttons, SPELL_DIR_. The first is the spell's element too (CalcSpellPower, SpellEffect_Damage) */
    u8 unk9;            /* 0x09: 0 in every record; never read */
    u16 lifetime;       /* 0x0A: frames, after the delay */
    u16 power;          /* 0x0C */
    u16 hit_rate;       /* 0x0E: % */
    u16 spell_type;     /* 0x10: SPELL_EFFECT_ (below) */
    u16 projectile_type;/* 0x12: SPELL_MOVE_ (below) */
    u16 groundMode;     /* 0x14: SPELL_GROUND_ (below) */
    u16 touchMode;      /* 0x16: SPELL_TOUCH_ (below) */
    u16 target_type;    /* 0x18: SPELL_TARGET_ (below) */
    u16 unk1A;          /* 0x1A: 0 in every record; never read */
    f32 radius;         /* 0x1C: added to the target's own in the touch test (SpellTouch_Near); also the effects' scale */
    u16 shots;          /* 0x20: > 1 = queued extra shots */
    u16 shot_gap;       /* 0x22: frames between shots */
    u16 delay;          /* 0x24: frames it waits where it starts, before it moves or touches */
    u16 originType;     /* 0x26: SPELL_ORIGIN_ (below): where it starts */
    /* homing, launchDirection, speed and launchSpeed are read for SPELL_MOVE_FLIES alone. The others hold numbers there too */
    u16 homing;         /* 0x28: how hard it is steered toward its target: a row of gSpellHomingStrength */
    u16 gravity;        /* 0x2A: SPELL_FALLS, SPELL_STARTS_LEVEL (below) */
    u16 launchDirection;/* 0x2C: the way the first shot is thrown: a row of gSpellLaunchDirections. The next shots take the rows after it */
    u16 speed;          /* 0x2E: the push it gets each frame: a row of gSpellSpeeds */
    s16 launchSpeed;    /* 0x30: how fast it is thrown: a row of gSpellLaunchSpeeds */
    u8 effects[STATUS_SLOT_COUNT];   /* 0x32: what it does to each status, by slot (gApplyStatusHandlers): 0 nothing, or a level (STATUS_ON and the
                           rest, below) */
    char unk3E[6];      /* 0x3E: set in five records (earth 6 and 8, water 5, wind 8 and 10); never read */
} SpellDef;             /* 0x44: the spell record (gSpellDefs[element][index]). What the settings do together, and how far each spell
                           reaches: docs/SPELLS.md */

/* SpellDef.flags */
#define SPELL_IN_BATTLE  0x1   /* castable in battle (GetSpellAvailability) */
#define SPELL_IN_FIELD   0x2   /* castable out of battle */
#define SPELL_PIERCES    0x4   /* keeps going after a hit (UpdateSpells). DamageEnemy and DamageBrian receive the whole word and
                                  read this bit as HIT_NO_MELEE */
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
#define SPELL_MOVE_FLIES   0   /* SpellMove_Flies: keeps 0.9 of its velocity and is pushed on, steered toward the target */
#define SPELL_MOVE_STAYS   1   /* SpellMove_Stays: stays where it starts, but for falling; a SPELL_TARGET_FACING spell stays over its
                                  target while that is not busy */
#define SPELL_MOVE_STAYS_2 2   /* the same handler, and no code tells the two apart; only Magnet Rock (earth 6), which starts at its target's feet */
/* SpellDef.groundMode: what the ground does to it */
#define SPELL_GROUND_NONE     0   /* nothing: it passes through */
#define SPELL_GROUND_LANDS    1   /* it stops there (SPELLSLOT_LANDED) and lives 8 frames more */
#define SPELL_GROUND_FOLLOWS  2   /* it keeps to the ground's height */
/* SpellDef.touchMode: the handler gSpellTouchHandlers asks whether it touches, once a frame after it has moved */
#define SPELL_TOUCH_NEAR    0   /* SpellTouch_Near: nearer than the two radii together, the gap in height counted at half */
#define SPELL_TOUCH_SURE    1   /* SpellTouch_Sure: at once, wherever the target is */
#define SPELL_TOUCH_LANDED  2   /* SpellTouch_Landed: as SPELL_TOUCH_NEAR, but only once it has landed; only Fire Bomb (fire 10) */
/* SpellDef.originType: the handler gSpellOriginHandlers places it with. A flying actor's middle is its flying height (ActorStats.flyY),
   and its radius stands for half its height; "above" and "in front" also leave room for the spell's own radius */
#define SPELL_ORIGIN_FEET          0   /* at the caster's feet */
#define SPELL_ORIGIN_MIDDLE        1   /* at half its height */
#define SPELL_ORIGIN_ABOVE         2   /* at twice its height */
#define SPELL_ORIGIN_FRONT_MIDDLE  3   /* at the edge of its radius, the way it faces, at half its height */
#define SPELL_ORIGIN_FRONT_ABOVE   4   /* there, at twice its height */
#define SPELL_ORIGIN_BEHIND_ABOVE  5   /* behind it by its radius less the spell's own, at twice its height */
#define SPELL_ORIGIN_TARGET_FEET   6   /* at the target's feet (the last boss's: 100 units up, times his scale); with no target the caster's */
#define SPELL_ORIGIN_RANDOM_ABOVE  7   /* 20 to 39 units from the caster in one of 16 directions, at twice its height */
#define SPELL_ORIGIN_AHEAD_RIGHT   8   /* ahead, and to the caster's right by half as much again, at the feet's height: an enemy's as far ahead as its target is, Brian's
                                          by ten times his radius */
#define SPELL_ORIGIN_HIGH_AHEAD    9   /* 380 units ahead and 380 up, times the caster's scale */
/* SpellDef.effects: the levels, by slot. In most slots any number but 0 is the same (STATUS_ON, which is what the spells hold); in five the
   handler (ApplyStatus_) tells levels apart, and a larger one is not always more */
#define STATUS_ON            1
#define ATTACK_UP_X1_5       1   /* slot 2 (STATUS_ATTACK_UP) */
#define ATTACK_UP_X2         2
#define IMMOBILE_BOUND       1   /* slot 3 (STATUS_IMMOBILE): the two differ in the picture on the target alone (gStatusFxDefs): a ring of light */
#define IMMOBILE_FROZEN      2   /* a block of ice */
#define MOVE_SCALE_X0_5      1   /* slot 4 (STATUS_MOVE_SCALE) */
#define MOVE_SCALE_X2        2
#define AGILITY_SCALE_X2     1   /* slot 5 (STATUS_AGILITY_SCALE) */
#define AGILITY_SCALE_X4     2
#define AGILITY_SCALE_X0_5   3
#define DEFENCE_SCALE_X0_5   1   /* slot 10 (STATUS_DEFENCE_SCALE) */
#define DEFENCE_SCALE_X0_75  2
#define DEFENCE_SCALE_X1_5   3
#define DEFENCE_SCALE_X2     4
/* SpellDef.gravity */
#define SPELL_FALLS         0x1   /* 0.3 units a frame faster each frame */
#define SPELL_STARTS_LEVEL  0x2   /* a SPELL_MOVE_FLIES spell starts with no upward speed (SpawnSpell) */

#endif

