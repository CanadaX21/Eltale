#ifndef BATTLE_BATTLE_TYPES_H
#define BATTLE_BATTLE_TYPES_H

/* The types of a battle: how one starts in a room, a spell's record and its looks. (docs/BATTLE.md, docs/SPELLS.md) */

#include "game_types.h"

/* ==== A room's random encounters (docs/BATTLE.md) ==== */
typedef struct {
    s16 x;
    s16 z;
    s16 width;
    s16 depth;
    u16 encounters[8];   /* 0x08: the region's encounter table (CreateEncounter) */
} EncounterZone;

typedef struct {
    EncounterZone* zones;
    s32 count;
} EncounterZoneList;

/* A submap's random encounters (encounter.c; names from vbhayden's Quest 64 scratches). For a submap whose flags have
   SUBMAP_ENCOUNTERS, InitEncounters takes the submap's EncounterZoneList from sMapData.encounters and its
   EncounterSet from sMapData.encounterSets, one of each per submap. Walking inside a zone (FindEncounterZone) can start a
   fight: CreateEncounter picks one of the zone's packs at random, and IsInEncounterCircle the spot it is fought at. */
typedef struct {
    s16 x;
    s16 z;
} EncounterCircle;                      /* 4 bytes: a spot a fight is centred on; IsInEncounterCircle picks one of the
                                           first six that lie 50 to 90 units from Brian, at random */
typedef struct {
    s32 enemy_type;                     /* SpawnEnemy's index into the monster records (baseStats) */
    s32 base_count;
    s32 count_variance;                 /* CreateEncounter adds 0 to count_variance more, at random */
} EnemySpawnData;                       /* 0xC: one enemy type of a pack and how many of it */
typedef struct {
    EnemySpawnData* spawn_data;
    u16 num_enemy_types;
    u16 position_index;                 /* the pack's first position in the set's position list */
} EncounterPack;                        /* 8 bytes: one pack; a zone's encounter table names packs by index */
typedef struct EncounterSet {     /* a row of sMapData.encounterSets (src/world/world_types.h) */
    Vec3f** position_lists;             /* CreateEncounter reads the first list only: each enemy's offset from the
                                           fight's centre, x then z in a Vec3f's x and y */
    EncounterPack* pack_list;
    EncounterCircle* circles;
    s32 circle_count;
} EncounterSet;                         /* 0x10: a submap's fight spots and packs */

/* ==== The spell record and the values of its settings (docs/SPELLS.md) ==== */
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

/* ==== What is drawn of a spell (docs/SPELLS.md, docs/EFFECTS.md) ==== */
typedef struct {
    s16 model;
    u16 color;
    u16 flags;
    u16 unk6;       /* 0 in every stage; no code reads it. Alignment alone would leave this gap */
    f32 size_x;
    f32 size_y;
} SpellAnimStage;                    /* 0x10: one of a SpellAnimDef's stages; a boss script counts them flat across the table */

/* spell animation definition (gSpellAnimDefs[element][index], SpellSlot.anim; names from vbhayden's Quest 64 scratches) */
typedef struct {
    s16 model;      /* 0x00: index into gEffectModels, < 0 = none */
    u16 color;      /* 0x02 */
    u16 flags;   /* 0x04: SpawnEffectObject's flags argument for the effect (ProjSlot.flags) */
    u16 unk6;       /* as SpellAnimStage's, and so are unk16, unk26 and unk36 below */
    f32 size_x;     /* 0x08 */
    f32 size_y;     /* 0x0C */
    s16 trail_model;    /* 0x10: the trail stage (each stage laid out as a SpellAnimStage) */
    u16 trail_rate;     /* 0x12: its high byte the frames between two trail pieces (UpdateSpells); the
                           whole value is also the piece's colour argument (SpawnSpellTrail), whose low byte
                           SpawnEffectObject keeps */
    u16 trail_flags;    /* 0x14: its flags argument (ProjSlot.flags); 0x10 = turn by lifetime x pi / 10 */
    u16 unk16;
    f32 trail_size_x;   /* 0x18 */
    f32 trail_size_y;   /* 0x1C */
    s16 land_model;     /* 0x20: the landing stage (StartSpellLandVisual), < 0 = none */
    u16 land_color;     /* 0x22 */
    u16 land_flags;  /* 0x24: the landing effect's flags argument */
    u16 unk26;
    f32 land_size_x;    /* 0x28 */
    f32 land_size_y;    /* 0x2C */
    s16 hit_model;      /* 0x30: the hit stage (StartSpellHitVisual), < 0 = none */
    u16 hit_color;      /* 0x32 */
    u16 hit_flags;      /* 0x34: its flags argument; 0x40 = on the caster, 0x100 = at mid-body */
    u16 unk36;
    f32 hit_size_x;     /* 0x38 */
    f32 hit_size_y;     /* 0x3C */
    s8 sound;       /* 0x40: < 0 = none (on spawn) */
    u8 delay;       /* 0x41 */
    s8 hit_sound;   /* 0x42: when a hit resolves (StartSpellHitVisual) */
    u8 hit_delay;   /* 0x43 */
    s8 land_sound;  /* 0x44: on landing (StartSpellLandVisual) */
    u8 land_delay;  /* 0x45 */
    s8 trail_sound; /* 0x46: each trail piece (SpawnSpellTrail) */
    u8 trail_delay; /* 0x47 */
} SpellAnimDef;     /* 0x48: the spell's effect record */

/* ProjSlot.flags, and the flags the looks hand to SpawnEffectObject (SpellAnimDef's four, StatusFxDef's, SpellAnimStage's) */
#define EFFECT_LOOPS           0x001  /* its animation repeats until its owner ends it; then it fades over the last frames */
#define EFFECT_FLICKERS        0x002  /* its opacity changes between two values on alternate frames */
#define EFFECT_ALONG_VELOCITY  0x004  /* turned along its velocity */
#define EFFECT_CULLS_BACK      0x008  /* its back faces are not drawn */
#define EFFECT_TURNS           0x010  /* a spell's trail: each piece is turned by the spell's lifetime x pi / 10 (SpawnSpellTrail) */
#define EFFECT_LIT             0x020  /* lit by the characters' lights */
#define EFFECT_ON_CASTER       0x040  /* a spell's hit: on the caster, not on the one it hit (StartSpellHitVisual) */
#define EFFECT_FADES_IN        0x080
#define EFFECT_AT_MIDDLE       0x100  /* a hit's or a status's: at the height of the actor's middle, not at its feet */
#define SPELL_TRAIL(wait, colour) ((wait) << 8 | (colour))   /* SpellAnimDef.trail_rate: the frames between two pieces of the trail, and their row of gParticleColours */
/* spell effect spawn parameters (names from vbhayden's Quest 64 scratches) */
typedef struct {
    u16 sizeModeX;   /* EFFECT_SIZE_ (below): what the size's x is multiplied by */
    u16 sizeModeY;   /* and its y */
    u16 gfx;    /* into gProjGfx */
    u16 texture; /* into gProjModelDefs */
    u16 anim;   /* into gProjAnims */
} EffectSpawnDef;

/* EffectSpawnDef.sizeModeX, sizeModeY (SpawnEffectObject) */
#define EFFECT_SIZE_BY_RADIUS  0  /* times the actor's radius x scale */
#define EFFECT_SIZE_BY_HEIGHT  1  /* times its height x scale */
#define EFFECT_SIZE_AS_IS      2  /* as it is (any value but the other three does the same) */
#define EFFECT_SIZE_BY_BASE    3  /* times OddVector.scale: a spell's radius, an enemy's collisionScale, or 1 */
typedef struct StatusFxDef {
    s16 model;      /* into gStatusFxModels */
    s16 color;
    u16 flags;      /* SpawnEffectObject's flags argument (ProjSlot.flags); 0x100 = at mid-body */
    f32 sizeX;
    f32 sizeY;
} StatusFxDef;

/* the sparkles that a spell starts (spells.c) */
typedef struct {
    u16 kind;       /* SPELL_BURST_ (below): the burst StartSpellVisual starts (on the caster, at spawn) */
    u16 color;      /* a row of gParticleColours, as the other two */
    u16 land_kind;  /* 0x04: on the target when the object lands (StartSpellLandVisual) */
    u16 land_color;
    u16 hit_kind;   /* 0x08: on the target when a hit resolves (StartSpellHitVisual) */
    u16 hit_color;
} SpellBurstDef;    /* gSpellBurstDefs[school][index], 0xC each: the per-slot effect entry */
/* SpellBurstDef.kind, land_kind, hit_kind */
#define SPELL_BURST_NONE     0
#define SPELL_BURST_STEADY   1  /* a sparkle every other frame for 30 frames (QueueSparkleBurst) */
#define SPELL_BURST_AT_ONCE  2  /* all at once (SpawnSparkleBurst) */

#endif
