/* The types and constants that the game's modules share, sorted by subject. A type that one module alone uses is in that
 * module's header (beside its C file in src/), and the records of the extracted data are declared in include/maps.h, npcs.h,
 * monster_sets.h and their like (docs/DECLARATIONS.md). There is no prototype and no extern here.
 *
 * Many of these types began as those of the Quest 64 decompilations (Mallos31/Quest, revision 401fe0e, and vbhayden's
 * scratches) and were checked and completed against this game's code (CREDITS.md). Names, sizes and comments are this
 * game's; where Quest 64's record differs, the comment says so.
 *
 * A member called unk... is one whose use was not found: no code reads it, though some are cleared or copied along
 * with the rest. In the records of the game's data it is 0 everywhere, but for SpellDef.unk3E (docs/SPELLS.md). */
#ifndef _GAME_TYPES_H_
#define _GAME_TYPES_H_
#include <ultra64.h>
#include <os_internal.h>

/* ==== Numbers, vectors and colours ==== */
typedef float MtxF_t[4][4];
typedef float Matrix[4][4];
typedef union {
    MtxF_t mf;
    struct {
        float xx, yx, zx, wx,
              xy, yy, zy, wy,
              xz, yz, zz, wz,
              xw, yw, zw, ww;
    };
} MtxF;

typedef struct {
    f32 x;
    f32 y;
} Coordinates2D;

typedef struct {
    f32 x;          /* width: times the actor's radius or height, or times scale, or as is (EffectSpawnDef's modes) */
    f32 y;          /* height, the same way */
    f32 scale;      /* the base size for mode 3 (a spell's radius, an enemy's collisionScale, 1.0) */
} OddVector;        /* an effect's size for SpawnEffectObject (vbhayden's Quest 64 name) */

typedef struct {
    s32 r;
    s32 g;
    s32 b;
} Rgb32;

typedef short int16_t;
typedef int16_t   qs510_t;
#define qs510(n)                      ((qs510_t)((n)*0x0400))

/* ==== Models and their animations (docs/PLAYER.md, docs/NPCS.md) ==== */
typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 yrot;                       /* 0x0C: the ModelKey channels, which SampleSpline samples channel for channel,
                                       in this order: the position; the rotations about y, x and z, in degrees (yrot,
                                       xrot, zrot, as ModelKey names them: DrawModelPart's BuildSRTMatrix and the
                                       credits' StepCameraPath read them so); the scale */
    f32 xrot;
    f32 zrot;
    f32 sx;                         /* 0x18 */
    f32 sy;
    f32 sz;
    f32 tension;                    /* 0x24: Kochanek-Bartels spline parameters (SampleSpline) */
    f32 continuity;
    f32 bias;
    u16 linear;                     /* 0x30: nonzero = straight interpolation into this key (SampleSpline); 0 in every
                                       key of the boss files, the monster sets and the NPC blobs */
    u16 frame;                      /* 0x32: where the key sits; a part's keys run in increasing frame from 0 to
                                       the part's frames (SampleSpline) */
} ModelKeyFrame;                    /* 0x34: one stored key of a part's animation */

typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 yrot;
    f32 xrot;
    f32 zrot;
    f32 scaleX;
    f32 scaleY;
    f32 scaleZ;
} ModelKey;                         /* a part's sampled key (SampleSpline) */

typedef struct {
    ModelKeyFrame* keys;            /* 0x00 */
    u16 keyCount;                   /* 0x04: keys' length; 1 = a still pose (SampleSpline) */
    u16 frames;                     /* 0x06: key frames (SampleSpline samples them) */
    Vec3f pivot;                    /* 0x08: subtracted after the part's rotation (ApplyPivotOffset) */
    s8 parent;                      /* 0x14: parent part + 1, 0 = a root part */
    s8 dlist;                       /* 0x15: display list index, -1 = none */
    u8 flags;                       /* 0x16: PART_ (below) */
    char unk17;                     /* 0x17: no code reads it; 0 in every boss part */
    s32* dlistFrames;               /* 0x18: per-frame display list indices, or NULL */
    u16 dlistFrameCount;            /* 0x1C: dlistFrames' length (DrawModelPart) */
    char unk1E[2];                  /* 0x1E: no code reads them; 0 in every boss part */
} ModelPart;                        /* 0x20: one part of a model's animation (also a camera path, staff_credits.c) (the Quest recomp's Unk8) */

/* ModelPart.flags (DrawModelPart) */
#define PART_FACES_CAMERA   0x1  /* it turns toward the camera */
#define PART_RECORDS_PLACE  0x2  /* its place goes into gPartPositions (four at most, unchecked) */
typedef struct {                    /* 0xC: one animation of a model's table (Brian's: ApplyBrianMovement's anims; an enemy's: gMonsterAnims[model]) (Quest's StrangeAnimPair; the recomp's Unk9) */
    s16 count;                      /* parts' length (DrawModel) */
    s16 frames;                     /* 0x02: its length, which a state takes as its timer */
    ModelPart* parts;
    Gfx** dlists;                   /* 0x08: the model's display-list table, which a part's dlist indexes */
} AnimEntry;

/* ==== Actors: anything placed and animated; and what the ones that fight have besides (docs/BATTLE.md, docs/MONSTERS.md) ==== */
typedef struct {            /* one move an enemy's AI can pick (names from vbhayden's Quest 64 scratches) */
    u16 action_tag;         /* 0x00: AI_ACTION_SPELL, and below it the spell (element << 8 | index: gSpellDefs[element][index]);
                               in a boss battle the low byte also names the boss effect script (StartBossEffectScript) */
    u16 move_flags;         /* 0x02: MOVE_WITH_ANIM_ (below the struct) */
    u16 cast_delay;         /* 0x04: frames before it acts */
    u16 hold;               /* 0x06: a melee hit's: the frames in which it can hit (EnemyMeleeAttack). A spell's: frames held after the cast,
                               read only when next_anim is set (EnemyCastAttack) */
    s16 anim;               /* 0x08 */
    s16 next_anim;          /* 0x0A: -1 = back to animation 0 */
    s16 recover_anim;       /* 0x0C: played after the hold (EnemyCastAttack) */
    char unkE[2];           /* 0 in every option; never read */
    f32 max_range;          /* 0x10: times the enemy's scale, the distance to Brian's edge within which it is picked (PickEnemyAIOption).
                               How far its spell then reaches is another matter: docs/MONSTERS.md */
    f32 hit_range;          /* 0x14: a melee hit's reach, times the attacker's scale (EnemyMeleeAttack); set on 8 spell moves too, where
                               nothing reads it */
} EnemyAIOption;            /* 0x18: MonsterBaseData.aiOptions points at aiOptionCount of these (PickEnemyAIOption) */

#define AI_ACTION_SPELL 0x8000  /* action_tag: the option casts the spell in the bits below (SPELL_, include/ids.h) */
#define AI_ACTION_MELEE 0       /* no spell: a blow within hit_range (EnemyMeleeAttack) */
/* EnemyAIOption.move_flags: when the enemy moves with its animation's root (GetRootMotionOffset) */
#define MOVE_WITH_ANIM_WINDUP  0x2   /* in the wind-up, and after it */
#define MOVE_WITH_ANIM_AFTER   0x8   /* after the wind-up, with or without the bit above */
/* (0x1 is set on 90 of the 128 options and 0x4 on 3; no code tests them: docs/MONSTERS.md) */
typedef struct {
    u16 monsterType;
    s16 monsterID;  /* the record's own index in its table: the model (gMonsterAnims[]) and name (gEnemyNames[])
                       index; loaded signed everywhere (SpawnEnemy, SpawnBoss, the battle card) */
    u16 currHP;     /* equal to maxHP in every record */
    u16 maxHP;
    u16 currMP;     /* 0x08: 0 in every record (the MP drain spell SpellEffect_DrainMP reads both as u16) */
    u16 maxMP;      /* 0x0A: 0 in every record; SpawnEnemy and SpawnBoss start an enemy's MP from maxHP */
    u16 agi;
    u16 def;
    s32 expValue;
    s32 stone;      /* 0x14: the stone it gives when defeated (EnemyKnockback: gBattleStone) */
    f32 radius;     /* 0x18: horizontal hit radius in model units: distance tests, floor polls, 2x = effect size
                       (Mallos31's Quest decomp: hitboxHeight; vbhayden's scratches: hitboxWidth) */
    f32 height;     /* 0x1C: hit height: 0.5x mid-body, 1x the over-enemy icon, 2x where effects start above
                       (Quest decomp: hitboxWidth) */
    f32 modelScale;        /* the model's size; radius, height, the root's movement, max_range and hit_range are
                              multiplied by it too (docs/MONSTERS.md, "What each field of its record moves") */
    u16 aiFlags;           /* MONSTER_AI_RANDOM (below the struct); 0x1 is set on 38 of the 67 monsters and tested by no code */
    u16 element;
    s16 hitAnim;           /* the animation it plays when hit (DamageEnemy) */
    u16 atk;
    u16 aiOptionCount;
    u16 unk2E;             /* 0 in every record; never read */
    EnemyAIOption* aiOptions;
    u8 itemDrop;
    u8 unk35;              /* 0 in every record; never read */
    u16 unk36;             /* 0 in every record; never read */
} MonsterBaseData;

/* The elements (MonsterBaseData.element, BrianData1.spirits[], a spell's path[0], gElementMasks): the order of the C
   buttons that start a spell (BrianSpellInput), and the game's own names on its spell banner */
#define ELEMENT_FIRE   0   /* C up: Fire Ball */
#define ELEMENT_EARTH  1   /* C left: Rock */
#define ELEMENT_WATER  2   /* C down: Water Pillar */
#define ELEMENT_WIND   3   /* C right: Wind Cutter */
#define ELEMENT_NONE   4   /* no element: no icon on the monster card, and no pair rule in DamageEnemy */

#define MONSTER_AI_RANDOM  0x4  /* MonsterBaseData.aiFlags: PickEnemyAIOption takes a move at random */
typedef struct {
    u16 monsterType;       /* 0, BODY_ON_GROUND, and has to stay so: code that takes any actor reads it as MonsterBaseData's */
    s16 modelID;
    u16 currHP;
    u16 maxHP;
    u16 currMP;
    u16 maxMP;
    u16 agi;
    u16 def;
    s32 exp;
    s32 stone;             /* 0x14: every battle won adds to it, and nothing spends or shows it: it looks like a reward that was never finished ("stone" is the Quest 64 community's name) */
    f32 radius;            /* 0x18: Brian's collision radius (copied to ActorTransform.collisionScale) */
    f32 height;            /* 0x1C: as MonsterBaseData's: effects start at fractions of height x scale */
    f32 modelScale;        /* 0x20: InitBrian copies it into his transform's scale (MonsterBaseData's modelScale) */
    u8 spirits[4];         /* 0x24: by element (ELEMENT_FIRE .. ELEMENT_WIND) */
    u16 HPXP;
    u16 MPXP;
    u16 agiXP;
    u16 defXP;
    u8 HPLevel;
    u8 MPLevel;
    u8 agiLevel;
    u8 defLevel;
    u8 spiritLevel;
    u8 unk35;
    u8 unk36;
    u8 unk37;
} BrianData1;    /* 0x38 in Eltale: Brian's state block (PlayerState, gPlayerState) follows it at gBrianStats + 0x38, and the save
                   slot record copies exactly these 0x38 bytes (WriteSaveRecord). Quest's version ran on to 0x4C. */

typedef struct {
    s16 timer;              /* a view of ProjSlot (effects.c) */
    s16 unk2;
    s16 unk4;
    s16 unk6;
    u16 flags;
    char unkA[2];
    f32 x;                  /* 0x0C: kept on the monster (DrawMonsterStatusIcons) */
    f32 y;
    f32 z;
} StatusFxObject;

typedef struct {                /* an actor's place, motion, model and animation (vbhayden's Quest 64 scratches:
                                  ActorTransform): the head of MonsterBattleData (Brian, enemies),
                                  and the whole transform of an NPC or a map object */
    Vec3f pos;             /* 0x00 */
    f32 xrot;
    f32 yrot;
    f32 zrot;
    f32 xspeed;
    f32 yspeed;
    f32 zspeed;
    f32 scale;             /* 0x24 */
    f32 collisionScale;    /* 0x28: entity-to-entity collision size (times scale; npc_enemy.c), also the shadow size */
    f32 floorNormalX;
    f32 floorNormalY;
    f32 floorNormalZ;
    f32 rootX;             /* 0x38: the root part's key position this frame, times the scale (ApplyRootMotion) */
    f32 rootY;
    f32 rootZ;
    f32 rootMoveX;         /* 0x44: the root part's move since the last frame (ApplyRootMotion; GetRootMotionOffset
                              turns it into the actor's step). A map object keeps its use point's x / z in
                              rootMoveX / rootMoveZ instead (SpawnMapObjects; FindMapObjectInFront) */
    f32 rootMoveY;
    f32 rootMoveZ;
    s16 modelID;           /* 0x50 */
    s16 animID;
    u16 animFrame;
    u16 totalAnimFrames;
    u16 animFramerate;      /* 0x58 */
    s16 afterAnim;          /* 0x5A: the animation to play when this one ends (SetAnimation) */
    u16 afterFramerate;     /* 0x5C: its framerate (AdvanceAnimation reads it unsigned) */
    u16 actorFlags;         /* 0x5E: ACTOR_IS_ENEMY, ACTOR_IS_LAST_BOSS (below the struct) */
    u16 stateFlags;         /* 0x60: the actor's state bits (ACTOR_, ANIM_ and NPC_, below); a map object keeps its
                               opening countdown here instead (MAPOBJ_OPENING) */
    u16 floorFlags;         /* 0x62: the floor poll's flags (Brian, enemies): the face's FACE_ flags, or
                               POLL_NO_FLOOR; a map object
                               keeps its opened-flag id here (IsMapObjectOpened) */
    union {
        MonsterBaseData* monster;   /* an enemy's: its entry in the monster table */
        BrianData1* player;         /* Brian's: gBrianStats (InitBrian) */
    } base;                 /* 0x64: the actor's base data. The two layouts agree up to 0x24 (HP, MP, agility,
                               defence, exp, radius, height, modelScale), and code that runs for any actor reads
                               that part through base.monster */
} ActorTransform;           /* 0x68 */

/* EndingScene.flags and SceneEntry.flags: Brian is in the scene (else GAME_STATE_HIDE_BRIAN) */
#define SCENE_SHOWS_BRIAN   0x1
/* ActorTransform.actorFlags */
#define ACTOR_IS_ENEMY      0x1  /* an enemy's (SpawnEnemy, SpawnBoss); clear on Brian */
#define ACTOR_IS_LAST_BOSS  0x4  /* the last boss's, beside the one above (SpawnBoss): his own cameras (SnapSpellCamera) */
/* ActorTransform.stateFlags */
#define ACTOR_BUSY          0x0001  /* in an action: input, the battle turn and the Start menu wait for its end */
#define ACTOR_NO_MELEE_HIT  0x0002  /* a melee attack can't land (EnemyMeleeAttack): a dodge, or a hit with damage
                                       flag 4 (DamageBrian, DamageEnemy) */
#define ANIM_LOOPED         0x0200  /* the animation wrapped round this frame (AdvanceAnimation; ApplyRootMotion) */
#define ANIM_CHANGED        0x0400  /* a new animation started this frame (SetAnimation, AdvanceAnimation) */
#define NPC_WIDE_TALK       0x1000  /* an NPC Brian can talk to from 25 units, not 15 (its record's flag bit 0) */
#define MAPOBJ_OPENING      0x8000  /* a map object opening: the low bits count its frames down (OpenMapObject,
                                       DrawMapObjects) */
typedef struct {
 u16  statusFlags;    /* 0x00: the STATUS_ bits (below the struct) */
 u8 statusTimers[0x10];       /* 0x02: per-status counters (CountDownStatuses counts them down) */
 u8 status[7];
 char unk19[0x9];
 s8 statusTimer[7];   /* 0x22: frames left per status, 0 = no limit (DrawMonsterStatusIcons counts them down) */
 char unk29[0x9];
 s8 statusFxTimer[0x12];
 StatusFxObject* statusFx[4];
 char unk54[0x30];
 u16 atk;      /* 0x84: times atkScale >> 4 = an enemy's hit (CalcEnemyMeleeDamage); Brian's is the four
                  spirit levels' total, his staff power (SetupBrianForBattle, CalcStaffPower) */
 u16 agi;
 u16 def;      /* 0x88; Brian's agi / def are copied from his stats at battle start */
 u16 atkScale; /* 0x8A: attack scale in 16ths: 0x10 at battle start (SetupBrianForBattle), 0x18 /
                  0x20 from a spell (spells.c), back to 0x10 when it ends */
 u16 hitMask;    /* 0x8C: spell hit mask (gHitMaskBits bits: TestSpellHitMask / SetSpellHitMask;
                  ClearHitMasks clears Brian's and every enemy's) */
 char unk8E[2];
 f32 moveScale; /* 0x90: movement scale, 1.0; 0.5 / 2.0 from a spell (spells.c); Brian's battle
                   movement radius is PlayerState.moveRadius times this */
 f32 flyY;
} ActorStats;

/* ActorStats.statusFlags: one bit per status slot (the bit is 1 << slot). gApplyStatusHandlers[slot] sets it, and
   CountDownStatuses clears it when the slot's turns (statusTimers[slot]) run out. The effects are the handlers' and
   the readers'. */
#define STATUS_SHRUNK          0x0001  /* half size; its staff, melee and spell damage halved (slot 0; in a boss battle it
                                          misses everyone) */
#define STATUS_DRAIN           0x0002  /* its staff and melee hits heal it a quarter of the damage, plus one (slot 1) */
#define STATUS_ATTACK_UP       0x0004  /* atkScale 0x18 (ATTACK_UP_X1_5) or 0x20 (ATTACK_UP_X2) (slot 2) */
#define STATUS_IMMOBILE        0x0008  /* an enemy's turns end at once (EnemyIdle); Brian cannot move (BrianFieldMovement
                                          zeroes his stick) but can still act. Its handler also sets ACTOR_BUSY, which
                                          the end of the hit reaction the spell starts clears (EnemyKnockback, or
                                          BrianState_KnockedDown for Brian, whom UpdateBrianGrowth then keeps clear
                                          while he stands or walks) (slot 3; in a boss battle it misses everyone) */
#define STATUS_MOVE_SCALE      0x0010  /* moveScale 0.5 (MOVE_SCALE_X0_5) or 2.0 (MOVE_SCALE_X2) (slot 4) */
#define STATUS_AGILITY_SCALE   0x0020  /* agi x2, x4 or /2 (AGILITY_SCALE_) (slot 5) */
#define STATUS_SILENCE         0x0040  /* cannot cast (slot 6; in a boss battle it misses everyone) */
#define STATUS_REVEALED        0x0080  /* the monster card shows its stats and element (slot 7) */
#define STATUS_SPELL_BARRIER   0x0100  /* another's spell makes no roll and has no effect on it, though one that does not
                                          pierce still ends there; a self-target spell is not stopped (UpdateSpells)
                                          (slot 8) */
#define STATUS_MP_ABSORB       0x0200  /* the damage it takes is added to its MP (slot 9) */
#define STATUS_DEFENCE_SCALE   0x0400  /* def /2, x0.75, x1.5 or x2 (DEFENCE_SCALE_) (slot 10) */
#define STATUS_SLOT11          0x0800  /* set by its handler; no code reads it, and no spell's effects name the slot
                                          (slot 11) */

/* The flags DamageEnemy and DamageBrian take. A staff swing and an enemy's melee hit pass HIT_PHYSICAL | HIT_NO_MELEE,
   and HIT_CRITICAL with them for a critical; a spell passes its SpellDef.flags, with HIT_CRITICAL for a critical, so
   flags's SPELL_PIERCES (4) arrives here as HIT_NO_MELEE. */
#define HIT_NO_MELEE   0x0004  /* the target is ACTOR_NO_MELEE_HIT while it reacts */
#define HIT_CRITICAL   0x4000  /* shown in the critical number style (SpawnDamageNumber) */
#define HIT_PHYSICAL   0x8000  /* no element; from behind (over 135 degrees off the target's facing) x1.5; the hit
                                  sound */
typedef struct {
    ActorTransform transform;     /* 0x00: place, model, animation, base data */
    ActorStats* stats;            /* 0x68: points at statsBuf (SpawnEnemy; InitBrian for Brian) */
    ActorStats statsBuf;          /* 0x6C */
} MonsterBattleData;               /* 0x104: an actor in battle, an enemy's (EnemyAction.battleData) or Brian's
                                      (gPlayerState.brian); the name is the Quest 64 decomps' */

typedef struct {
    u16 actionID;   /* 0x00: the handler gEnemyActionHandlers runs: ENEMY_ACTION_ (below the struct) */
    s16 actionTimer;
    u16 tries;      /* 0x04: AI attempts left */
    u16 phase;      /* 0x06: the attack's step (EnemyMeleeAttack / EnemyCastAttack switch on it) */
    u16 flags;      /* 0x08: ENEMY_FLAG_ (below the struct) */
    u16 currHP;     /* 0x0A */
    u16 currMP;     /* 0x0C (drained by SpellEffect_DrainMP, capped by the base data's maxMP) */
    u16 unkE;
    f32 movementBoundSize;
    s32 unk14;
    s32 unk18;
    EnemyAIOption* defaultOption;   /* 0x1C */
    f32 pushX;      /* 0x20: a push the boss effect script gives (flag 8); MoveEnemy adds it and decays it by 0.9 */
    f32 pushZ;      /* 0x24; battleData is at 0x2C and the struct is 0x130 (enemy table gEnemies) */
    MonsterBaseData* monBaseData;
    MonsterBattleData battleData;
} EnemyAction;

/* EnemyAction.actionID: the handler gEnemyActionHandlers runs for the enemy each frame (UpdateEnemies) */
#define ENEMY_ACTION_IDLE       0  /* EnemyIdle: idle; at its turn the card, and the choice of a move */
#define ENEMY_ACTION_APPROACH   1  /* SelectEnemyAction: walks toward Brian, then a move or the turn's end */
#define ENEMY_ACTION_HIT        2  /* EnemyKnockback: hit (DamageEnemy); at 0 HP it dies */
#define ENEMY_ACTION_FACE       3  /* EnemyFaceBrian: no code sets it */
#define ENEMY_ACTION_MELEE      4  /* EnemyMeleeAttack */
#define ENEMY_ACTION_CAST       5  /* EnemyCastAttack */

/* EnemyAction.flags */
#define ENEMY_FLAG_TURN          0x01  /* its turn has come (FlagTurnEnemy); EnemyIdle starts the turn and clears it */
#define ENEMY_FLAG_AT_LEASH      0x02  /* it reached its turn's movement limit (MoveEnemy): the approach ends */
#define ENEMY_FLAG_SUNK          0x04  /* placed 30 units lower (MoveEnemy; SpawnBoss sets it for Mammon) */
#define ENEMY_FLAG_HIT_RESOLVED  0x08  /* this melee swing has hit or missed (EnemyMeleeAttack) */
#define ENEMY_FLAG_OUT_OF_RANGE  0x10  /* PickEnemyAIOption chose a move out of reach: it approaches first */
#define ENEMY_FLAG_CRITICAL      0x20  /* its melee hit is critical (CalcEnemyMeleeDamage) */
typedef struct {
    u8* fileStart;
    u8* fileEnd;
    AnimEntry** anims;
    MonsterBaseData* baseStats;
    u8** namePtr;           /* the set's enemy names, by monsterID (LoadMonsterSet makes it gEnemyNames) */
} MonsterSet;

/* ==== Brian (docs/PLAYER.md, docs/MOVEMENT.md) ==== */
typedef struct PlayerState {        /* Brian's state block (gPlayerState; Quest's BrianRoot) */
    u16 state;                      /* 0x00 (DrawBrian reads it with lhu) */
    u16 staffTarget;                       /* 0x02: the enemy targeted by the staff, 1-based (BrianState_StaffSwing) */
    u16 timer;                      /* 0x04: frames left in the state */
    u16 animCue;                       /* 0x06: an animation cue (SetAnimation plays it; the Exit / Return spells
                                       clear it; Quest names this offset doorSide) */
    s32 flags;                      /* 0x08: PLAYER_ (below) */
    f32 moveRadius;                       /* times brian.statsBuf.moveScale: Brian's battle movement radius */
    s32 comboWindow;                      /* 0x10: battle start: spirit total less each element's excess over total / 4,
                                       then / 10 + 1, at most 16 (SetupBrianForBattle) */
    BrianData1* stats;              /* 0x14: gBrianStats */
    MonsterBattleData brian;        /* 0x18: Brian in battle and in the field (gPlayerState.brian): his
                                       stats pointer at 0x80 points at the statsBuf at 0x84 */
    u8 itemId;
    u8 path[3];                     /* 0x11D: the spell's directions so far, 0-3 (BrianSpellInput) */
    u16 spellPresses;               /* 0x120: 1-3 button presses: the MP cost index (gSpellMpCosts) */
    u16 spellId;                    /* 0x122: the spell being cast: element << 8 | index into gSpellDefs */
    u16 subTimer;
    char unk126[2];
    u16 floorTimer;                 /* 0x128: frames to the next hit from a damaging floor (FLOOR_KIND_DAMAGE;
                                       ApplyFloorEffect) */
    char unk12A[2];
    f32 stepX;
    f32 stepZ;
    f32 savedYRot;                  /* 0x134 */
    f32 endYaw;
} PlayerState;

/* PlayerState.flags */
#define PLAYER_BOSS_SCENE      0x0001  /* a boss's scene is on: its battle starts when the message closes */
#define PLAYER_PICKUP_MESSAGE  0x0002  /* the battle drop's message is on (UpdateBrianGrowth sets it only when it gives
                                          the drop): GAME_STATE_MESSAGE ends with it */
#define PLAYER_CAST_ON_SELF    0x0004  /* the spell being cast is on himself (BrianStartCast, BrianState_Cast) */
#define PLAYER_OUTSIDE_CIRCLE  0x0020  /* outside the battle circle: he escapes at the next turn (StepBattleRound) */
#define PLAYER_COMBO_INPUT     0x0100  /* A or Z in the staff swing's window: a second swing follows */
#define PLAYER_SIGN_NO_POSE    0x0200  /* reading a SIGN_NO_POSE sign: no BRIAN_ANIM_SIGN_END when its message closes
                                          (UpdateBrian sets it, BrianState_FaceAndMessage clears it) */
#define PLAYER_STAFF_CRITICAL  0x0400  /* the staff swing is critical (CalcStaffPower) */
#define PLAYER_AT_50(element)  (0x1000 << (element))   /* that element's spirits reached 50 (SpiritGainWindow,
                                                     gSpiritMaxBits) */
#define PLAYER_AT_50_BITS      0xF000   /* the four together */
#define PLAYER_ALL_AT_50       0x10000  /* set with the fourth (SpiritGainWindow) */
#define PLAYER_MESSAGE_HOLD    0x0010  /* a message the game opened keeps GAME_STATE_MESSAGE until every message window
                                          has closed (BrianFieldMovement), and no one can be talked to meanwhile
                                          (FindTalkTarget): set when Brian is put down away from an entrance
                                          (SpawnBrian at entrance -1: a new game, the Wings, a respawn at a listed place, the ending's
                                          and the staff credits' scenes)
                                          and by the last boss's last words
                                          (OnBossDefeated) */
#define PLAYER_ITEM_GIVEN      0x0040  /* an NPC gave an item (NPC_TALK_ITEM): its sound plays when the talk ends
                                          (BrianState_TalkEnd) */
#define U_CBUTTONS	CONT_E
#define L_CBUTTONS	CONT_C
#define R_CBUTTONS	CONT_F
#define D_CBUTTONS	CONT_D
typedef struct {
    u16 map;
    u16 submap;
    f32 x;
    f32 z;
    f32 yrot;
} RespawnLocation;

/* ==== Bosses and their scenes (docs/BATTLE.md) ==== */
typedef struct {
    s32 fileStart;
    s32 fileEnd;
} bossFile;

typedef struct {
    u16 bossMap;
    u16 bossSubmap;
    u16 bossNumber;         /* its boss file (gBossFiles[]) */
    u16 unk6;               /* 0 in every placement */
    AnimEntry* anims;       /* the boss model's animation table, the same as its gBossAnimTables entry; no code reads it */
    f32 x;
    f32 z;
    f32 yrot;               /* the boss's facing (SpawnBoss's yrot) */
} BossPlacement;                   /* 0x18: one boss placement (gBossPlacements, LoadMapBoss) */

#define BOSS_COUNT 8   /* the bosses' placement rows: gBossPlacements and the tables a placement row indexes
                          (gBossHpBonus, gBossMpBonus, gBossBattleRadii; the resident bank's gBossBaseData,
                          gBossTalkRadii, gBossCameraSetups and gBossSceneNames, generated records the records
                          writer declares with 8) */
typedef struct {
    u16 frame;          /* fires once the script's frame counter passes this */
    u16 stage;          /* index of a 16-byte effect stage in gEnemySpellEffects */
    u16 flags;          /* BOSS_FX_ (below) */
    char unk6[2];
    f32 x;              /* offset, rotated by the boss's yaw + angle and scaled by its scale */
    f32 y;
    f32 z;
    f32 angle;
} BossFxEntry;          /* 0x18: one step of a boss effect script (UpdateBossEffectScript) */

/* BossFxEntry.flags */
#define BOSS_FX_LAST      0x1  /* the script ends here */
#define BOSS_FX_AT_BRIAN  0x2  /* the effect stands at Brian's place, not at the boss's */
#define BOSS_FX_SHAKE     0x4  /* the camera shakes (StartCameraShake) */
#define BOSS_FX_PUSH      0x8  /* no effect: x and z push the boss (EnemyAction.pushX, pushZ) */
typedef struct {
    u16 frame;                      /* frames since the boss effect script started (UpdateBossEffectScript) */
    s16 unk2;
    BossFxEntry* entry;             /* the current entry (from gBossEffectScripts[n]); NULL = stopped */
    EnemyAction* enemy;             /* the boss running it (its default option's tag picks the effect radius) */
    MonsterBattleData* battleData;  /* gEnemies[0].battleData: where the effects spawn */
} BossEffectScript;         /* gBossEffectScript: a boss's effect script player (StartBossEffectScript / UpdateBossEffectScript) */

/* ==== Spells, and what is drawn of them (docs/SPELLS.md, docs/EFFECTS.md) ==== */
typedef struct {
    s16 model;
    u16 color;
    u16 flags;
    u16 unk6;
    f32 size_x;
    f32 size_y;
} SpellAnimStage;                    /* 0x10: one of a SpellAnimDef's stages; a boss script counts them flat across the table */

/* spell animation definition (gSpellAnimDefs[element][index], SpellSlot.anim; names from vbhayden's Quest 64 scratches) */
typedef struct {
    s16 model;      /* 0x00: index into gEffectModels, < 0 = none */
    u16 color;      /* 0x02 */
    u16 flags;   /* 0x04: SpawnEffectObject's flags argument for the effect (ProjSlot.flags) */
    u16 unk6;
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

typedef struct {
    s16 healLightModel;
    u16 healLightColour;
    u16 healLightFlags;
    char unk6[2];
    f32 healItemLightWidth;
    f32 healItemLightHeight;
    s16 wingLightModel;
    u16 wingLightColour;
    u16 wingLightFlags;
    char unk16[2];
    f32 wingLightWidth;
    f32 wingLightHeight;
} BaseItemLightRingData;           /* the item lights (UseHealingItem, UseWings): each an effect model
                                     (gItemEffectModels), the colour and the flags SpawnEffectObject takes, and
                                     its size */

/* ==== Small effects: dust, shadows, damage (docs/EFFECTS.md) ==== */
typedef struct {
/*0x00*/ u16 frames;                /* frames left: counted down before each update. An update that looks a size or an opacity up by it has a
                                      table as long as its template says (gRunDustScales, gLevelUpPuffAlphas), which a longer life would overrun */
/*0x02*/ u8 flags;                 /* DUST_ALONG_VELOCITY */
/*0x03*/ char pad;
/*0x04*/ void* update;
/*0x08*/ u8 texFmt;                /* DUST_TEX_ (below): how LoadDustTexture loads dustTexture */
/*0x09*/ u8 texWidth;
/*0x0A*/ u8 texHeight;
/*0x0B*/ u8 texCms;
/*0x0C*/ u8 texCmt;
/*0x0D*/ char unkD[3];
/*0x10*/ u8* dustTexture;
/*0x14*/ Gfx* dustDL;
/*0x18*/ f32 x;
/*0x1C*/ f32 y;
/*0x20*/ f32 z;
/*0x24*/ f32 roll;
/*0x28*/ f32 scaleX;
/*0x2C*/ f32 scaleY;
/*0x30*/ f32 vx;
/*0x34*/ f32 vy;
/*0x38*/ f32 vz;
/*0x3C*/ u8 colour;     /* index into the colour table gParticleColours (RGBA) */
/*0x3D*/ char unk3D[3];
} Dust;

/* Dust.texFmt */
#define DUST_TEX_RGBA16  0
#define DUST_TEX_RGBA32  1
#define DUST_TEX_I8      2
#define DUST_TEX_IA8     3
#define DUST_TEX_I4      4
#define DUST_TEX_IA4     5
#define DUST_TEX_CI4     6
#define DUST_TEX_CI8     7
#define DUST_ALONG_VELOCITY  0x1  /* Dust.flags: turned along its velocity, not toward the camera (DrawDust) */
typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 normalX;
    f32 normalY;
    f32 normalZ;
    f32 size;
} ShadowRec;

typedef struct {
 MonsterBattleData* target;   /* the actor the digits float over (DrawDamageNumbers reads its stats->flyY) */
 u8 damageDigits[8];
 u16 damageDisplayTimer;
 char unkE[2];
 s32 kind;
 s32 numDigits;
 s32 stackIndex;
} DamageDigs;

/* DamageDigs.kind: the number's colour (gDigitColours' row), and its size */
#define DIGITS_DAMAGE    0
#define DIGITS_HP        1       /* HP given back, and the MP that SpellEffect_DrainMP takes */
#define DIGITS_MP        2       /* MP given back */
#define DIGITS_CRITICAL  3
#define DIGITS_LARGE     0x8000  /* 12 x 16 pixels a digit, not 8 x 10 */
typedef struct {
    u16 displayTimer;
    s16 unk2;
    Vec3f* pos;
    f32 offsetX;
    f32 offsetY;
    f32 offsetZ;
    u16 texS;       /* where the icon is on the status symbols image */
    u16 texT;
    u16 width;
    u16 height;
} MissIcon;

/* ==== A map: its header and its rooms (docs/MAPS.md) ==== */
typedef struct {
    u8* start;              /* ROM */
    u8* end;
} RomRange;                 /* a block of ROM to DMA (dma_write(start, ram, end - start)) */

typedef struct {
    f32 x;
    f32 z;
    f32 angle;
    f32 halfWidth;
    f32 halfDepth;
    u16 flags;          /* DOOR_ (below the struct) */
    u16 keyItem;        /* the item DOOR_NEEDS_ITEM / DOOR_REFUSES_ITEM test */
    char unk18[2];
    u16 model;          /* the door's model (index into gMapModels), copied to gPendingWarp.door when used. A DOOR_PASSAGE has none to move:
                           the number it holds is copied and not used */
    char unk1C[2];      /* set on 89 of the 538 doors; no code reads it */
    u16 dest[3];        /* 0x1E: map, submap and entrance the door leads to (SetDoorWarp) */
} MapDoor;              /* a door / warp trigger, 0x24 (gSubmapHeader->doors[]): a box of half size
                          halfWidth x halfDepth at (x, z), turned by angle (the way Brian must face) */

/* MapDoor.flags; gPendingWarp.doorFlags takes them when Brian walks into the door, then gArrivalFlags on the other side: the door he left
   by also says how he comes in. Bits 8-11 are the door's kind: what he does at it (StartBrianDeparture) and how he comes in (SpawnBrian).
   It is one of the four below, or none, on two doors that both have DOOR_LEAVE_STANDING: without it no countdown would start */
#define DOOR_KIND_OF(flags)   (((flags) >> 8) & 0xF)   /* the kind's number, as the code switches on it. SpawnBrian reads three bits of it */
#define DOOR_PASSAGE          0x100  /* an open way, no door moves: he walks on, and walks in on the other side */
#define DOOR_THROUGH          0x200  /* he opens a hinged door and walks through it, and comes out through the one that the other side's
                                        entrance names (MapEntrance.doorModel) */
#define DOOR_SWINGS           0x300  /* the door swings open, away from him, while he stays before it. On the other side he walks in (the door
                                        was meant to move there too, and does not: the BUG in SpawnBrian) */
#define DOOR_SLIDES           0x400  /* the model (a rock, a wall, a bookcase) slides 12 units aside while he stands, and he walks in */
#define DOOR_PULL             0x01   /* with DOOR_THROUGH: the leaf opens toward Brian, and he pulls it (BRIAN_ANIM_DOOR_PULL, gDoorAnimPull);
                                        without it he pushes. A leaf always turns to the same side of its model, so the bit says from which
                                        side he comes: on the 177 doors that have it the trigger's angle is the model's own, on the other 178
                                        the opposite */
#define DOOR_ANY_FACING       0x02   /* the trigger works whichever way Brian faces (CheckDoorTriggers) */
#define DOOR_LEAVE_STANDING   0x04   /* Brian stands instead of leaving by the kind (StartBrianDeparture); the place changes after 19 frames
                                        (gModeCountdown), before his state's 30 run out */
#define DOOR_ARRIVE_STANDING  0x08   /* Brian stands 15 frames instead of arriving by the kind (SpawnBrian) */
#define DOOR_NEEDS_ITEM       0x10   /* opens only with keyItem in the inventory (CheckDoorKeyItem) */
#define DOOR_REFUSES_ITEM     0x20   /* opens only without keyItem in the inventory (CheckDoorKeyItem) */
#define WARP_ARRIVAL          (DOOR_PASSAGE | DOOR_ARRIVE_STANDING)   /* how a warp sets Brian down (gArrivalFlags: the Wings, Return, Exit, a
                                        defeat, a new game, the ending's scenes) */
typedef struct {
    f32 x;
    f32 z;
    f32 yrot;
    char unkC[2];                /* { 2, 1 } in 436 entrances, { 2, 0 } in the other 106; no code reads it */
    u16 doorModel;               /* copied to gEntranceDoorModel */
    char unk10[4];
} MapEntrance;              /* 0x14: where Brian appears when he enters a submap (gSubmapHeader->entrances[gPendingWarp.entrance]) */

typedef struct {
    u16 modelSet;               /* this submap's model set (gMapHeader->modelSets[]) */
    u16 light;               /* its light record (gMapHeader->lights[]) */
    MapDoor* doors;
    s32 doorCount;          /* doors[] */
    MapEntrance* entrances;      /* entrances */
    u16 entranceCount;      /* how many entrances it has. No code reads it: a door's dest is not checked against it */
    u16 area;               /* the area: its NPC blob (LoadNPCArea) and its monster set (LoadMonsterSet) */
    u16 flags;              /* SUBMAP_ (below the struct); copied to gSubmapFlags */
} Submap;                 /* a submap, 0x18 (gMapHeader->submaps[], gSubmapHeader) */

/* Submap.flags (gSubmapFlags) */
#define SUBMAP_ENCOUNTERS     0x1  /* random encounters (FieldLoop, InitEncounters) and the area's monster set
                                      (ResetEnemies: LoadMonsterSet); no NPCs are set up (SetupNPCs); the walking that trains agility counts
                                      800 units, not 1500 (UpdateBrianGrowth) */
#define SUBMAP_FLOOR_CAMERAS  0x2  /* the camera setup follows the floor Brian stands on (its floor flags' bits 1-3), and
                                      L does not cycle the setups (UpdateCamera) */
#define SUBMAP_NO_RETURN      0x4  /* the Return spell and the Wings do nothing here (SpellEffect_Return,
                                      CheckIfTeleportPossible) */
#define SUBMAP_NO_EXIT        0x8  /* the Exit spell does nothing here, and the compass is not drawn (SpellEffect_Exit,
                                      DrawHUD) */
typedef struct {
    s32 map;
    s32 submap;
    s32 entrance;
    u16 doorFlags;           /* the door's flags (MapDoor.flags, DOOR_): how Brian leaves (StartBrianDeparture, read
                                with lhu); SpawnBrian reads them again from gArrivalFlags for his arrival */
    char unkE[2];
    s32 door;          /* the door: index into gMapModels */
    f32 yaw;          /* the door's angle (SetDoorWarp): the way Brian faces as he leaves through it */
} PendingWarp;

typedef struct {
    u16 mapID;
    u16 submapID;
    f32 xpos;
    f32 zpos;
    f32 yrot;
} WingDest;                /* a Wings destination (gWingData[itemArg1], UseWings): the map, the submap and Brian's place */

#define MATRIX_POOL_SIZE     550  /* the frame's matrices after list[3]: (0x8A40 - 0xC0) / sizeof(Mtx) */
#define EFFECT_MATRIX_LIMIT  486  /* the staff's hit effects, the glows and the dust take no matrix at or past
                                     this count; a projectile's model is tested once, then takes one matrix per
                                     part; every other draw (the map, the props, the models, the shadows, the
                                     ground rings, the HUD, the fade, the camera's shake) takes its matrices
                                     unchecked */
typedef struct {
    s32 timer;
    s32 state;
    s32 frame;
    s32 doorFlags;
    void* model;     /* the door's model (its ModelTransform: StartDoorAnimation; FindDoorAnim matches it) */
    f32 xSlideOffset;
    f32 yRotation;
} DoorAnimData;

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

/* ==== What stands in a room: the placed models (docs/MAPS.md) ==== */
/* ModelTransform.flags: a placed model's kind and roles. The map file holds the records and the game writes into
   them: LoadMap (the floor drop, a prop's angle, the timers), SortMapModels (the water surfaces' places),
   DrawMapFrame (a path model's frame), the flames and the dust (their counters in index). */
#define MODEL_KIND         0x00FF  /* the kind (MODEL_KIND_, below); for a path model its current frame instead,
                                      which LoadMap and PollModelInstance still read as a kind (in the shipped
                                      data to no effect: no path model has faces, and at frame 16, taken for a
                                      prop at a room load, its angle and row are 0 or its map has one room) */
#define MODEL_ARG          0x0F00  /* bits 8-11: with MODEL_PATH the path (gMapModelPaths), with MODEL_SOUND the
                                      sound (gMusicSourceSounds); otherwise only bit 8 is read (MODEL_DOOR). No code
                                      reads 0x400, which 113 models carry: the houses, towers, halls and ships with
                                      a doorway cut in them (by their pictures), every one that has their 43 shapes */
#define MODEL_ARG_SHIFT    8
#define MODEL_DOOR         0x0100  /* without MODEL_PATH: a door's model, which DrawMapFrame moves and turns by the
                                      door's running animation (FindDoorAnim; in the first list only) */
#define MODEL_SOUND        0x1000  /* a looping sound source: SortMapModels finds the nearest within 600 units of
                                      Brian and DrawMapFrame plays it (PlaySoundNow, full within 200, fading
                                      out to 600), or stops slot 4 when none is left; its sound in MODEL_ARG */
#define MODEL_PATH         0x2000  /* follows a path (MODEL_ARG) in each frame it is in the first list, and counts as
                                      kind 0 there; MODEL_KIND holds the path's current frame */
#define MODEL_ON_PATH(path)        (MODEL_PATH | (path) << MODEL_ARG_SHIFT)     /* with the path's row in gMapModelPaths */
#define MODEL_SOUND_SOURCE(sound)  (MODEL_SOUND | (sound) << MODEL_ARG_SHIFT)   /* with the sound's row in gMusicSourceSounds */
#define MODEL_LATE         0x4000  /* drawn in the second list, after the first */
#define MODEL_ON_FLOOR     0x8000  /* set onto the floor at each room load (y from the objects' poll) */
/* the kinds (flags & MODEL_KIND; SortMapModels sorts by them). PollModelInstance takes a floor only from a kind
   below MODEL_KIND_PROP; kinds 4-7 and 9-0x0F collide but no list draws them. */
#define MODEL_KIND_DRAWN        0x00  /* drawn (the first list, or the late one) */
#define MODEL_KIND_WATER        0x01  /* 1-3: a water surface, swaying about a rest place (gWaterRests) by the first, second or third
                                           of the sway tables' sets (gWaterSwaySpeeds); drawn in the translucent list */
#define MODEL_KIND_WATER_2      0x02
#define MODEL_KIND_WATER_3      0x03
#define MODEL_KIND_DRAWN_8      0x08  /* drawn as kind 0 */
#define MODEL_KIND_PROP         0x10  /* a prop: solid to the movers (gPropsNear), drawn facing the camera by
                                           DrawMapProps; index is its prop type (gMapHeader->propGfx), and its
                                           angle becomes its row of gPropFloorNormals at the load */
#define MODEL_KIND_FLAME_0      0x11  /* a flame of look 0, drawn facing the camera (DrawFlames: kind - 0x11 picks
                                           the look); index is its frame counter */
#define MODEL_KIND_FLAME_1      0x12  /* a flame of look 1 */
#define MODEL_KIND_SCROLLING    0x40  /* 0x40-0x45: a translucent scrolling texture, kind - 0x40 its texture
                                           (DrawMapTranslucent' five: a 0x45 passes SortMapModels' test and
                                           reads past them) */
#define MODEL_KIND_SCROLLING_1  0x41
#define MODEL_KIND_SCROLLING_2  0x42
#define MODEL_KIND_SCROLLING_3  0x43
#define MODEL_KIND_SCROLLING_4  0x44
#define MODEL_KIND_TRANSLUCENT   0x7F  /* drawn at its own angle in DrawMapTranslucent's translucent pass (the map's
                                           gPropAlpha), in the list the kinds of water share; the list's models
                                           set their own render mode, translucent without depth write in all but
                                           three of the data's */
#define MODEL_KIND_TRANSLUCENT_80 0x80 /* as 0x7F; no shipped model has it */
#define MODEL_KIND_SMOKE        0x81  /* a source of smoke, with no picture of its own (UpdateSmokeSource) */
#define MODEL_KIND_SPINNING     0x82  /* a spinning prop (AddSpinningProp) */
#define MODEL_KIND_DUST_PUFFS   0x83  /* puffs of dust, eight frames then a pause of 60 to 120 (UpdateDustEmitter;
                                           index its counter; its angle used as radians); no shipped model
                                           has it */
#define MODEL_KIND_DUST_TIMER   0x84  /* one dust every 150 to 299 frames (TickDustEmitter; index its countdown);
                                           no shipped model has it */
typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 angle;        /* degrees; a prop's (MODEL_KIND_PROP) is replaced at the load by its gPropFloorNormals row;
                         a dust emitter's (MODEL_KIND_DUST_PUFFS) is used as radians */
    f32 model_scale;
    s16 index;        /* 0x14: the geometry (gMapGeometry[index]) of the kinds drawn from it; a prop's type
                         (gMapHeader->propGfx); a flame's frame counter; the dust kinds' counters; not read for
                         a source of smoke */
    u16 flags;        /* 0x16: MODEL_ (above) */
} ModelTransform;                   /* 0x18: a placed map model (gMapModels[]; doors use x/z/angle, BrianWalkThroughDoor) */

typedef struct {
    u16 transform_count;    /* placed models at 0x18 */
    u16 model_count;        /* 0x02: untiled models, indices at non_tiled */
    s16 tile_columns;       /* 0x04 */
    s16 tile_rows;          /* 0x06 */
    f32 min_x;              /* 0x08 */
    f32 min_z;              /* 0x0C */
    f32 tile_w;             /* 0x10 (Quest: aabb_max_x) */
    f32 tile_d;             /* 0x14 (Quest: aabb_max_z) */
    ModelTransform* transforms;  /* 0x18 (Quest: x18_vertices); gMapModels */
    u16* tile_offsets;      /* 0x1C (Quest: vertex_pairs) */
    u16* wall_defs;         /* 0x20 */
    u16* non_tiled;         /* 0x24 */
    u16 tileRange;         /* 0x28: TILES_ (below) */
    u16 unk2A;
} MapModelData;             /* names from vbhayden's Quest 64 scratches */

/* MapModelData.tileRange: whether the set's models lie in tiles, and how many tiles round the camera's DrawMapFrame draws (gTileOffsets0 to 4) */
#define TILES_NONE  0   /* not divided: every model of the set's one list */
#define TILES_157   1
#define TILES_89    2
#define TILES_9     3   /* no shipped set */
#define TILES_21    4
typedef struct {
    s32 active;             /* 0 = free; copied from the same prop last frame, else 1 */
    f32 x;
    f32 y;
    f32 z;
    f32 angle;              /* the model's placed angle, degrees (ModelTransform.angle) */
    f32 spin;               /* radians: a random multiple of pi / 4 at first, minus pi / 200 a frame */
    ModelTransform* prop;   /* matched against the previous frame's records */
} SpinningProp;              /* a spinning prop: gSpinningProps1 / gSpinningProps0, one per frame (AddSpinningProp) */

typedef struct {
    Gfx* setup;             /* drawn once before the first visible prop of this type */
    Gfx* model;             /* drawn for each visible prop */
} MapPropGfx;               /* per prop type (DrawMapProps) */

/* ==== Floors and walls (docs/MOVEMENT.md) ==== */
typedef struct {
    s16 a;                          /* vertex indices */
    s16 b;
    s16 c;
    u16 flags;                      /* FACE_ (below): which polls see the face, its camera setup and floor kind;
                                       returned in CollisionPollingResult.flags */
    f32 nx;                         /* the face's plane normal */
    f32 ny;
    f32 nz;
} GeometryFace;                     /* 0x14 */

/* GeometryFace.flags. A poll's mask (its flags, src/world/collision.h) is tested against the whole value: the face
   counts if they share a bit. The first face whose triangle holds the sample's x and z wins (PollModelFaces); its
   flags become the poll's result and, for Brian and the enemies, their ActorTransform.floorFlags. */
#define FACE_FOR_MOVEMENT   0x0001   /* seen only by the movement polls (POLL_MASK_MOVE: the steps of Brian, the
                                       NPCs and the acting ground enemies); shadows, objects and the camera ignore
                                       them. In the data: steep banks between floor levels, flat tops, and vertical
                                       faces with no area in x and z (taken only at a vertex) */
#define FACE_CAMERA_SETUP(setup)    ((setup) << 1)         /* a face's camera setup and its floor kind, as its flags hold them */
#define FACE_FLOOR_KIND(kind)       ((kind) << 6)
#define FACE_CAMERA_SETUP_OF(flags) (((flags) >> 1) & 7)   /* bits 1-3: an index into the submap's camera setups
                                       (gCameraSetups), taken from Brian's floor when he arrives (InitRoomCamera)
                                       and, in a submap flagged SUBMAP_FLOOR_CAMERAS, while he walks (outside
                                       battle, the camera not scripted); not checked against the setup count. Bit 1
                                       is also COLLISION_CAMERA_WALLS: the camera's poll sees an odd setup's face */
#define FACE_FLOOR_KIND_OF(flags)   (((flags) >> 6) & 7)   /* bits 6-8: the floor's effect on Brian (ApplyFloorEffect,
                                       FLOOR_KIND_); no face in the original's data has one */
#define FACE_FOR_ALL        0x0200   /* seen by every poll: actors, objects, shadows and the camera */
#define FACE_FOR_CAMERA     0x0400   /* seen by the camera's poll only */
#define FACE_FOR_ACTORS     0x0800   /* seen by the actors' and objects' polls, not the camera's */
/* the floor kinds: what ApplyFloorEffect does while Brian stands on the face */
#define FLOOR_KIND_NONE      0
#define FLOOR_KIND_DAMAGE    1   /* DamageBrian(1, 4, Brian) when PlayerState.floorTimer is 0, then the timer counts
                                    down from 0xFFFF; it is reset only when Brian is placed, so the floor hits on his
                                    first frame on it, then only after 65,536 frames there. ApplyFloorEffect runs in
                                    states 0-2 only (BrianFieldMovement) */
#define FLOOR_KIND_DOWNHILL  2   /* each frame Brian's position and speed move by twice the floor normal's x and z:
                                    down the slope (after MoveBrian: the walls check it in the next frame's step) */
typedef struct {
    s16 x;
    s16 y;
    s16 z;
    u16 unk6;
} GeometryVertex;                   /* 8 bytes */

typedef struct {
    s16 x_min;              /* x_min to z_max: the faces' extent. PollModelFaces looks at no face for a point outside
                               x_min..x_max, z_min..z_max, so a moved vertex needs them moved too */
    s16 x_max;
    s16 y_min;
    s16 y_max;
    s16 z_min;
    s16 z_max;
    s32 unkC;
    Gfx* dl;                /* 0x10: the model's display list */
    GeometryFace* faces;
    u16 face_count;
    u16 unk1A;
    GeometryVertex* vertices;
} ModelGeometry;                    /* 0x20: gMapGeometry[ModelTransform.index] (names from vbhayden's Quest 64 scratches) */

typedef struct {
    f32 x;
    f32 z;
} VertexData;

typedef struct {
    s32 index;  /* first wall index in NavMeshData.indices */
    s32 count;  /* number of walls */
} VertexGroup;

typedef struct {
    VertexData* vertices;
    s32* indices;
    VertexGroup* groups;
    s32 group_count;
} NavMeshData;

typedef struct {
    f32 x;     /* in: the mover's radius, which only the walls use (gCollisionRadius); out: the place's x, pushed out
                  of the walls */
    f32 y;
    f32 z;
    f32 sn_x;  /* surface normal */
    f32 sn_y;
    f32 sn_z;
    u16 flags;  /* 0x18 */
} CollisionPollingResult;

/* ==== People (docs/NPCS.md) ==== */
typedef struct {
    u16 submap;               /* the submap it appears in */
    u16 talkType;               /* NPC_TALK_ (below the struct): what talking to it does (StartNPCTalk) */
    u8 kind;                 /* NPC_KIND_WANDERS, or a value no code tells apart */
    u8 flags;                /* NPC_REC_ (below the struct) */
    u16 talkParam;               /* NPC_TALK_BOSS_FLAG: the boss whose flag IsStoryFlagSet tests; NPC_TALK_ITEM: the
                                    item, in its low byte (StartNPCTalk) */
    u16 message;               /* the text when talked to (StartNPCText) */
    u16 altMessage;               /* the other text: item already taken / flag set (StartNPCTalk) */
    s32 unkC;
    AnimEntry* anims;
    u8* name;
    u16 talkAnim;              /* the animation it plays when talked to (UpdateNPCs) */
    char unk1A[2];
    f32 x;                  /* 0x1C */
    f32 z;
    f32 yrot;
    f32 scale;              /* 0x28 */
} NpcRecord;                 /* an NPC's record, 0x2C (the map header's NPC list, SpawnNPCs) */

/* NpcRecord.talkType: what talking to the NPC does (StartNPCTalk). The 169 records use 1, 2, 5 and 6 */
#define NPC_TALK_MESSAGE    1  /* its message (a value the switch does not name does the same) */
#define NPC_TALK_ITEM       2  /* gives the item talkParam each time Brian holds none of it (CountItem): message
                                  then, altMessage while he holds one; PLAYER_ITEM_GIVEN plays its sound when the talk ends */
#define NPC_TALK_BOSS_FLAG  5  /* message until the boss talkParam is beaten (IsStoryFlagSet), altMessage after; with
                                  LAST_BOSS it would also restart the game (GAME_STATE_RESTART), but no record has it */
#define NPC_TALK_INN        6  /* the inn: its message with a Yes / No (GAME_STATE_INN_CHOICE); Yes rests Brian and opens
                                  the save (BrianState_TalkEnd) */
/* NpcRecord.flags */
#define NPC_REC_WIDE_TALK   0x1  /* can be talked to from 25 units, not 15 (NPC_WIDE_TALK at spawn) */
#define NPC_REC_NO_TURN     0x2  /* does not turn to face Brian when talked to */
/* NpcRecord.kind */
#define NPC_KIND_WANDERS    2  /* walks about between stands (UpdateNPCs, ResumeNpcAfterTalk); no code tells the other
                                  values (0, 1, 3) apart */
typedef struct {
    u16 state;               /* NPC_STATE_ (below the struct) */
    u16 timer;               /* frames left in the state */
    f32 spawnX;               /* the record's x, z and yrot at spawn */
    f32 spawnZ;
    f32 spawnYaw;
    f32 turnLeft;              /* the whole turn toward Brian when talked to (StartNPCTalk), made in 15 equal steps */
    ActorTransform transform;   /* 0x14 */
    char unk7C[4];
    NpcRecord* record;       /* its record */
} Npc;                  /* an NPC, 0x84 (gNpcs[]) */

/* Npc.state (UpdateNPCs) */
#define NPC_STATE_STAND      0  /* stands; a NPC_KIND_WANDERS one sets off when its timer runs out */
#define NPC_STATE_WALK       1  /* walks, then stands again */
#define NPC_STATE_TALK       2  /* talked to: turns to Brian (StartNPCTalk) and holds until the talk ends */
#define NPC_STATE_TURN_BACK  3  /* turns back to its own facing (ResumeNpcAfterTalk), then stands */
typedef struct {
    u16 count;
    NpcRecord* list;
} sMapList;                 /* a map's NPC records: SetupNPCs hands them to SpawnNPCs */

/* ==== Things to find: chests, spirits, signs (docs/MAPS.md) ==== */
typedef struct {
    ActorTransform transform;
    s32 unk68;
} MapObject;                     /* 0x6C: a map object drawn by DrawMapObjects */

typedef struct {
    f32 x;                          /* 0x00 */
    f32 z;
    f32 yrot;
    f32 useX;                       /* -> transform.rootMoveX: the use point (FindMapObjectInFront: Brian within 300 of it, squared) */
    f32 useZ;                      /* -> transform.rootMoveZ */
    f32 useYaw;                      /* -> transform.yspeed: the facing Brian needs, meant within 45 degrees (FindMapObjectInFront's
                                       test wraps by pi: unless it is 0 a band facing away passes too, its BUG), and the use box's angle */
    f32 useHalfWidth;                      /* -> transform.xspeed: the use box's half width; zspeed its half depth */
    f32 useHalfDepth;                      /* -> transform.zspeed */
    u8 openedFlagId;                       /* 0x20: -> transform.floorFlags, the id of its opened flag; IsMapObjectOpened picks the animation
                                       from it */
    u8 item;                       /* -> transform.modelID: the item Brian takes when he opens it (UpdateBrian) */
    char unk22[2];
} MapObjRec;                        /* 0x24: one placed object of a submap (SpawnMapObjects) */

typedef struct {
    u16 count;
    MapObjRec* recs;
} MapObjList;                       /* per submap */

typedef struct {
    s32 map;
    MapObjList* submaps;
} MapObjTable;                      /* a row of gMapObjectTable: the maps that place these objects */

typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 randomOffset;
    u16 pickedUp;
    s16 animTimer;
    u8 flag;                        /* 0x14: its found flag (SetSpiritFound) */
    char unk15[0x3];
} Spirit;

typedef struct {
    f32 x;
    f32 z;                          /* stored negated: the spirit's z is -z */
    u8 flag;                        /* its collected flag (IsSpiritFound) */
} SpiritSpot;                     /* 0xC: one spirit spot */

typedef struct {
    u16 map;
    u16 submap;
    u16 count;
    SpiritSpot* spots;
} SubmapSpirits;                      /* 0xC: the spirit spots of one submap (43 at gSubmapSpiritTable) */

typedef struct {
    u16 frames;                     /* the particle's frames left (Dust.frames): DrawDust counts it down before
                                       DrawSpiritSparkle runs, so bit 0, which picks the colour from
                                       gSparkleEnvColors, alternates each frame */
    char unk2[0x16];
    f32 x;                          /* 0x18 */
    f32 y;
    f32 z;
    char unk24[0xC];
    f32 velX;                       /* 0x30 */
    f32 velY;
    f32 velZ;
    u8 phase;                       /* 0x3C: wobble angle, 64 steps per turn */
} SpiritSparkle;                 /* a spirit's sparkle: its Dust particle as DrawSpiritSparkle, the update
                                     UpdateSpiritSparkles' template names, reads it */

typedef struct {
    s32 map;
    s32 submap;
    f32 x;
    f32 z;
    f32 yaw;                        /* 0x10 */
    f32 radius;                     /* 0x14: talk range */
    s32 flags;                      /* 0x18: SIGN_ */
    u16 name;                       /* 0x1C: its name, an offset from gDialogueSignsRom (LoadSignText: 0x20 bytes) */
    u16 text;                       /* 0x1E: its text, an offset from gDialogueSignsRom (0x200 bytes; SignText reads both) */
} SignObject;                   /* 0x20; 38 of them at gSigns */

/* SignObject.flags */
#define SIGN_ANY_SIDE  0x1  /* can be read from any side, not only from its front (FindSignTarget); no sign has it */
#define SIGN_NO_POSE   0x2  /* Brian does not take the reading pose: BRIAN_ANIM_NO_TARGET instead of SIGN_START, and no
                               SIGN_END after the message (UpdateBrian, PLAYER_SIGN_NO_POSE); one sign has it, a
                               signpost on map 28 */
typedef struct {
    SignObject* sign;
    f32 angle;                      /* Brian's yaw minus the direction to the sign, set when found (SignRef.readYaw) */
    s32 unk8;
} SignSlot;                     /* 0xC: a sign in the room (gRoomSigns); LoadSignText reads it as a SignRef */

typedef struct {
    char unk0[0x1C];
    u16 nameOffset;                      /* offset into gDialogueSignsRom of the 0x20 bytes for gSpeakerName */
    u16 textOffset;                      /* offset of the 0x200 bytes for gTextBuffer */
} SignText;                       /* a SignObject as LoadSignText reads it: its name and text offsets */

typedef struct {
    SignText* text;
    f32 readYaw;
} SignRef;                        /* a SignSlot as LoadSignText reads it (UpdateBrian passes gSignTarget): text is
                                     SignSlot.sign seen as a SignText, readYaw is SignSlot.angle */

/* ==== The camera, the lights, the sky and the time of day (docs/VIEW.md) ==== */
typedef struct {
    s32 type;                       /* the camera mode it sets: CAMERA_FOLLOW and CAMERA_FOLLOW_BEHIND keep the
                                       camera's position, CAMERA_FIXED puts the eye at x, y, z */
    f32 x;
    f32 y;
    f32 z;
    f32 local_focus_height;         /* 0x10 */
    f32 local_camera_height;        /* 0x14 */
    f32 ideal_planar_distance;      /* 0x18 */
    f32 min_angle_x;                /* 0x1C: the limits in radians, the pitch's and the yaw's (both of a pair 0: no limit) */
    f32 max_angle_x;
    f32 min_angle_y;                /* 0x24 */
    f32 max_angle_y;
    f32 fieldOfView;                /* 0x2C: degrees (gFieldOfView) */
    f32 nearPlane;
    f32 farPlane;                   /* 0x34 */
} CameraSetup;                      /* 0x38: a room's camera (gMapCameras' lists: LoadCameraSetup), or a boss's scene's (gBossCameraSetups: ApplyCameraSetup, which
                                       reads it as far as ideal_planar_distance and leaves the limits 0 and the room's view) */

typedef struct {
    s32 mode;                       /* 0x00: the camera mode, gCameraModeHandlers' index: CAMERA_FOLLOW ...
                                       CAMERA_AFTER_BATTLE (graphics/camera.h) */
    s32 timer;                      /* 0x04: frames left of the action camera's override (SnapSpellCamera, CAMERA_OVERRIDE) */
    u16 flags;                      /* 0x08: CAMERA_TURN, CAMERA_TURN_KEEP, CAMERA_BEHIND, CAMERA_OVERRIDE
                                       (graphics/camera.h); bit 0, set by InitRoomCamera, is tested by nothing */
    s16 unkA;                       /* 0x0A: nothing reads or writes it */
    f32 cam_x;                      /* 0x0C: the camera position (vbhayden: cam_x) */
    f32 cam_y;
    f32 cam_z;
    f32 focus_x;                    /* 0x18: the point it looks at */
    f32 focus_y;
    f32 focus_z;
    f32 pitch;                      /* 0x24 */
    f32 target_yaw;                 /* 0x28: the yaw the mode wants: CameraMode_Field copies yaw into it unless the
                                       target is within 25, CameraMode_Fixed aims it at the target within the yaw
                                       limits, AimFixedCamera at the scene's focus; ClampCameraToTarget reads it for
                                       arrivalYaw */
    f32 yaw;                        /* 0x2C: the camera's yaw, radians (DrawMapProps culls around it) */
    f32 unk30;                      /* 0x30: zeroed by InitRoomCamera; nothing reads it */
    f32 focus_speed_y;              /* 0x34: the focus height's speed (CameraFollowHeight) */
    f32 unk38;                      /* 0x38: zeroed by InitRoomCamera; nothing reads it */
    f32 orbit_speed;                /* 0x3C: (CameraTurnToAngle) */
    f32 cam_speed_x;  /* 0x40 */
    f32 cam_speed_y;  /* 0x44 */
    f32 cam_speed_z;  /* 0x48 */
    f32 ideal_planar_distance; /* 0x4C */
    f32 unk50;                      /* 0x50: zeroed by InitRoomCamera; nothing reads it */
    f32 orbit_yaw;                  /* 0x54: the angle the camera offset is turned by around the target */
    f32 local_camera_height;   /* 0x58 */
    f32 local_focus_height;    /* 0x5C */
    f32 min_angle_x;  /* 0x60: the pitch limits, radians (CameraMode_Fixed; both 0: no limit) */
    f32 max_angle_x;  /* 0x64 */
    f32 min_angle_y;  /* 0x68: the yaw limits (CameraMode_Fixed; min above max wraps through pi) */
    f32 max_angle_y;  /* 0x6C */
    f32 pull;                  /* 0x70: towards the wanted position */
    f32 drag;                  /* 0x74: the share of its speed it keeps per frame */
    f32 orbit_pull;            /* 0x78 */
    f32 orbit_drag;            /* 0x7C */
    ActorTransform* target_transform;    /* 0x80 */
    f32 arrivalYaw;                 /* the camera's yaw from Brian's facing for the next submap's start (InitRoomCamera):
                                  ClampCameraToTarget keeps it as Brian leaves through a door (within 45
                                  degrees of behind him); behind him (pi) after a warp */
} Camera; /* camera state, 0x88 (camera.c's gCamera); field names from vbhayden's Quest 64 scratches, each checked
                   against this game's camera code (src/graphics/camera.c).
                   Quest's camera goes on to 0x120; Eltale keeps those parts as separate variables (camera.c's
                   gProjectionMtxF ... gCameraSetups, each with its own lui in LoadCameraSetup). */
/* MonsterBaseData.monsterType, and gBrianStats' (0): where an actor's body is, for its shadow, the effects on it and what can touch it */
#define BODY_ON_GROUND  0
#define BODY_FLYING     1    /* its place is its floor; its middle is ActorStats.flyY */
#define BODY_LAST_BOSS  2    /* the last boss's alone */
typedef struct {
    s32 phase;                  /* CameraMode_AfterBattle: 0 = waiting, 1 = easing back */
    s32 timer;                  /* frames left in the phase */
    s32 savedMode;              /* the camera mode to restore */
    u16 savedFlags;             /* the camera flags to restore (lhu) */
    s16 unkE;
    f32 orbitYaw;               /* the camera's orbit yaw for the transition (the yaw when the battle began) */
    f32 orbitPull;
    f32 orbitDrag;
} CameraTransition;
    typedef unsigned            uintptr_t;
typedef struct {
    s32 near;
    s32 far;
} FogRange;

typedef struct {
    s32 time;               /* the key applies from this time of day */
    Rgb32 colours[4];       /* the ambient, the directional light, the camera's light, the fog's
                               (SetupLights, StepLightAnim) */
    FogRange fog;
} LightKey;                 /* 0x3C */

typedef struct {
    LightKey* keys;         /* 0x00: the day's light keys */
    s32 count;              /* 0x04 */
    s32 hasDirection;       /* 0x08: the record sets the light direction */
    s32 direction[3];       /* 0x0C */
    u16 flags;              /* LIGHT_CYCLE, LIGHT_WORLD_CLOCK, LIGHT_SKY (gLightRecordFlags) */
    char unk1A[2];
    s32 skyRecord;              /* sky record (gSkyRecords[]) */
} MapLight;                 /* 0x20: a submap's light record (gSubmapLight) */

/* MapLight.flags (gLightRecordFlags) */
#define LIGHT_CYCLE        0x1   /* the directional light is a sun that turns with the light time
                                    (UpdateLightDirections); outside towns and fields gLightTime would also run
                                    (UpdateTimeOfDay), but only the towns' and fields' records have this flag */
#define LIGHT_WORLD_CLOCK  0x2   /* at a submap's start the light time is the world's (gTimeOfDay) and its cycle the
                                    day (gDayLength); otherwise 0 and the last key's time (InitDayPalette). In towns
                                    and fields gLightTime follows gTimeOfDay whatever the flags */
#define LIGHT_SKY          0x4   /* draw the sky (BuildFrame), stepping the map's light animation once more */
typedef struct {
    s32 mode;                       /* 0 free, 1 used, 2 used with brightened lights (StepLightAnim) */
    s32 colourMode;                 /* the env colour channel: 0 off, 1 once, 2 hold the last key, 3 loop */
    s32 colourCount;                /* steps left */
    s32 colourLoopCount;            /* the step count a loop restarts with */
    s32* colourKey;                 /* the current step: r, g, b (3 s32 per step) */
    s32* colourLoop;                /* where a loop restarts */
    s32 lightMode;                  /* the light channel: same modes */
    s32 lightLoopCount;
    s32 lightCount;
    s32* lightKey;                  /* 6 s32 per step: ambient scale r, g, b, light scale r, g, b (0x100 = 1) */
    s32* lightLoop;
    s32* dirs;      /* 0x2C: the light directions StepLightAnim gives SetupLights; NULL = gLightDirections */
} LightAnim;

typedef struct {
    u8* rom;                         /* 0x800 bytes to gSkyPalettes, then 0x4000 to gSkyTexture */
    Gfx* dl;
} SkyRecord;                         /* gSkyRecords[], picked by MapLight.skyRecord */

typedef struct {
    s32 time;                       /* the period starts at this time of day */
    s32 palette;                    /* index into gSkyPalettes */
    s32 fadeFrames;
} DayPeriod;                     /* 0xC: one period of the day (4 at gDayPalettePeriods) */

/* ==== The game's modes (docs/GAME_FLOW.md) ==== */
/* gGameMode: which loop mainproc runs. Quest64-Decomp names modes 1 to 5 MODE_GAMEPLAY, MODE_PAUSED, MODE_TITLE,
   MODE_SPLASH and MODE_CREDITS and defines no 0, 6 or 7; this decomp keeps MODE_GAMEPLAY, MODE_TITLE and
   MODE_SPLASH, names 2 MODE_MENU and 5 MODE_EPILOGUE for what each mode does and shows, and names 0, 6 and 7
   itself */
#define MODE_NONE          0  /* none yet: mainproc starts the field loop again (FieldLoop's countdown to a new
                                 place, EndSequenceScene) */
#define MODE_GAMEPLAY      1
#define MODE_MENU          2  /* the Start menu, and its save pages for the inn's save and the title's load and
                                 delete (EnterSaveMode); MenuLoop */
#define MODE_TITLE         3
#define MODE_SPLASH        4
#define MODE_EPILOGUE      5  /* the epilogue: a narration scrolls over a painting of the castle in the clouds, with no
                                 credits (EpilogueLoop; the overlay's segment keeps the historical name
                                 credits_overlay); it starts the credits' song; then MODE_STAFF_CREDITS (BuildFrame) */
#define MODE_ENDING        6  /* the ending's seven scenes (EndingLoop, gEndingScenes); then MODE_EPILOGUE */
#define MODE_STAFF_CREDITS 7  /* the staff credits: fourteen scenes of the world with their credit images, then End
                                 (StaffCreditsLoop, gSceneSequence); then a new game (EndSequenceScene) */

/* ==== The map header, which holds all of these (docs/MAPS.md) ==== */
typedef struct map_data_s{
    u16 flags;               /* MAP_ (below the struct); copied to gMapFlags */
    char unk2[2];
    u8* romStart;               /* the map's ROM block */
    u8* romEnd;               /* its end */
    void* ram;             /* the RAM it loads to */
    ModelGeometry* geometry;   /* geometry table (gMapGeometry) */
    MapModelData* modelSets;    /* model sets (gMapModelData) */
    Submap* submaps;       /* submaps (gSubmapHeader) */
    MapLight* lights;        /* light records (gSubmapLight) */
    MapPropGfx* propGfx;      /* prop display lists by type */
    struct MapCameras* cameras; /* the submaps' camera setups, one MapCameras each (include/map_format.h;
                                 InitRoomCamera); NULL = none */
    NavMeshData* cameraNavmesh;              /* wall navmesh, camera (gWallNavmeshCamera) */
    NavMeshData* actorNavmesh;              /* wall navmesh, actors (gWallNavmeshActors) */
    EncounterZoneList* encounters; /* the submaps' encounter zones, one EncounterZoneList (8 bytes) each */
    struct EncounterSet* encounterSets; /* the submaps' encounter sets, one EncounterSet each (include/map_format.h) */
    sMapList* npcList;      /* the NPC records and their count (SetupNPCs) */
    s32 regionBlock;        /* the region block loaded with the map (gRegionBlocks[]) */
    char unk40[4];          /* the last byte is the number of submaps the data gives the map; no code reads it */
} sMapData;                  /* 0x44: a map's header (gMapTable[map]; the current one is gMapHeader) */

#define MAP_COUNT 36   /* the maps: gMapTable and the tables a map number indexes (gBattleCameraMapAdjust,
                          gPropAlpha) */
/* sMapData.flags (gMapFlags): the kind of place. gMapTable gives 0x1 to maps 0, 1, 4, 6 and 8, 0x2 to maps 13 to 25,
   0x4 to maps 2, 3, 5, 7 and 9 to 12, 0x8 to maps 26 to 35; the names say what each holds and what the code does
   with it */
#define MAP_IS_TOWN       0x01  /* a town: time passes (UpdateTimeOfDay); leaving it for a MAP_IS_FIELD sets the Return
                                point (LoadMap); the compass is drawn */
#define MAP_IS_INTERIOR   0x02  /* buildings and rooms: LoadMap also loads the interiors' shared block; the Wings do
                                nothing here */
#define MAP_IS_FIELD      0x04  /* the open land: time passes, the Return spell works only where the flags are exactly
                                MAP_IS_FIELD, the compass is drawn */
#define MAP_IS_DUNGEON    0x08  /* entering it sets the Exit point (LoadMap); the Exit spell works here (but in maps 30
                                and 34), the Wings do not; the compass is drawn */
#define MAP_FOG_SKY    0x80  /* the screen behind the scene takes the fog colour, not black (StepLightAnim): map 0,
                                maps 26 to 29 and map 35 */

/* ==== Items, messages and the HUD (docs/INTERFACE.md) ==== */
typedef struct {
    u16 canBeUsed;      /* ITEM_USE_ and ITEM_NOT_BOSS (below the struct) */
    u16 type;           /* ITEM_TYPE_ */
    s16 itemArg1;
    s16 itemArg2;
    u16 unk8;           /* 0 in every item record; never read */
    u16 unkA;           /* the same */
} ItemData;

/* The inventory (gInventory, src/interface/hud_items.c): its slots, each an ITEM_ id or ITEM_NONE. The array has one byte more, which
 * stays ITEM_NONE: where a walk of the list ends. The save's copy has a length of its own (SaveData.inventory). */
#define INVENTORY_SIZE        150
/* A defeated monster's drop is refused (UpdateBrian) while Brian holds this many of the item, or this many items in all. */
#define DROP_SAME_ITEM_LIMIT  3
#define DROP_INVENTORY_LIMIT  141

/* ItemData.canBeUsed (items 20-24 also carry 4, which no code reads) */
#define ITEM_USE_FIELD   0x1
#define ITEM_USE_BATTLE  0x2
#define ITEM_NOT_BOSS    0x8   /* not in a boss battle (CheckIfSpellItemUsable) */
/* ItemData.type: the handlers gItemCheckHandlers and gItemUseHandlers */
#define ITEM_TYPE_NONE   0     /* NoEffectItem: never usable (the key items, 20-24, among them) */
#define ITEM_TYPE_HEAL   1     /* itemArg1 HP, itemArg2 MP */
#define ITEM_TYPE_WINGS  2     /* itemArg1 the destination (gWingData) */
#define ITEM_TYPE_SPELL  3     /* itemArg1 the spell, cast SPELLSLOT_SURE */
#define ITEM_TYPE_UNUSED_F 0xF /* no item record has it: RemoveKeyItem, which nothing calls, takes out the first
                                 item of this type whose itemArg1 is the id it is given */
/* The bytes of text a message holds: Message.text and .page, and gTextBuffer (npc_enemy.c). StartNPCText reads this
   many from the dialogue bank, the ending and the boss scenes copy this many into gTextBuffer, and
   text/encoding.json's NPC part gives the same limit (tools/text_build.py stops the build if the two differ). */
#define MESSAGE_TEXT_SIZE 0x4B0
/* The bytes of a speaker's name: gSpeakerName (npc_enemy.c) and Message.name hold this many. StartNPCText,
   StartNPCTextFromRAM, LoadSignText, the boss scenes and the ending copy this many into gSpeakerName, and
   OpenMessageWindow this many out of it, whatever the name's length (the window draws a name to its 0xFF).
   text/encoding.json's NPC name pools and sign names give the same limit (tools/text_build.py stops the build if
   they differ). */
#define SPEAKER_NAME_SIZE 0x20
/* Message.flags: a message window's state. src/interface/message.c is its only reader and writer, and every step after the
   open runs in DrawDialogueBox, in the frame's drawing. A window opens (MESSAGE_OPENING, 10 drawn frames), is open
   (MESSAGE_OPEN) as the front window (MESSAGE_FRONT) with text left (MESSAGE_TEXT_LEFT), types, waits at each full
   page (MESSAGE_PAGE_FULL), reaches its last page (MESSAGE_LAST_PAGE) and closes (MESSAGE_CLOSING, 8 drawn
   frames); its word is then 0. A text that asks (TEXT_CHOICE) opens a choice box (MESSAGE_CHOICE) in front of
   its window. Four windows at most: an open with all four open still moves each back a place (none past 1), and
   opens none. */
#define MESSAGE_PLACE              0x00000007  /* the window's place in the drawing order (not on screen): 1 to 4,
                                                 4 the front (drawn last); 0 a free slot. An open puts the new
                                                 window at 4 and moves each open one back a place (none past 1;
                                                 one that moves loses MESSAGE_FRONT); a close moves every other
                                                 placed window forward one */
#define MESSAGE_PLACE_FRONT        4
#define MESSAGE_CLOSE_AFTER_CHOICE 0x00040000  /* its text asked (TEXT_CHOICE): it closes by itself once it is the
                                                 front again, on its last page */
#define MESSAGE_SAVE_MENU_CHOICE   0x00080000  /* the save menu's window: OpenMessageWindow(-2) a text window whose
                                                 question would open a -3, (-3) a choice box whose answer goes to
                                                 gSavePromptChoice; the open skips the name, text, lines, type,
                                                 position, size and typing delay (it still sets the place). No call
                                                 passes -2, and -3 is passed only for a window that has it already,
                                                 so nothing in the game sets it */
#define MESSAGE_SKIP               0x00100000  /* A or Z while typing (always at message speed 0): the rest of the
                                                 page shows at once */
#define MESSAGE_BEHIND             0x00400000  /* a newer window is in front: set at each open and at TEXT_CHOICE,
                                                 cleared back in front; nothing reads it */
#define MESSAGE_CLOSING            0x01000000  /* the closing animation */
#define MESSAGE_LAST_PAGE          0x02000000  /* the text has ended: A or Z closes the window */
#define MESSAGE_PAGE_FULL          0x04000000  /* a full page waits for A or Z (the quill moves): PageMessage sets it
                                                 when the page's rows fill or at TEXT_PAGE, the skip at a full page
                                                 or a TEXT_PAGE */
#define MESSAGE_TEXT_LEFT          0x08000000  /* text is left to show: typing, or a full page waiting */
#define MESSAGE_OPENING            0x10000000  /* the opening animation */
#define MESSAGE_OPEN               0x20000000  /* past the opening animation (until the word is cleared) */
#define MESSAGE_CHOICE             0x40000000  /* a choice box: one option per line, the quill on Message.choice */
#define MESSAGE_FRONT              0x80000000  /* the front window: it types and pages, and takes A, Z and the stick */
/* OpenMessageWindow's type (Message.type, TimedTextPage.window): the two places on the screen, or a choice box */
#define MESSAGE_WINDOW_LOWER        0
#define MESSAGE_WINDOW_UPPER        1
#define MESSAGE_WINDOW_CHOICE       (-1)  /* a choice box, sized by its lines */
#define MESSAGE_WINDOW_SAVE_TEXT    (-2)  /* the save menu's two (MESSAGE_SAVE_MENU_CHOICE), which nothing in the game opens */
#define MESSAGE_WINDOW_SAVE_CHOICE  (-3)
typedef struct Message
{
    s32 flags;                      /* 0x00: MESSAGE_ (above) */
    s16 xpos;
    s16 ypos;
    s16 width;
    s16 height;
    s16 quillTimer;
    u8 type;                        /* 0x0E: the window's type: OpenMessageWindow's 0 to 3 (its place on screen,
                                       gWindowPlacements) or 0x80 for a choice box; 0 once reset. FindMessageWindow,
                                       which nothing calls, finds a window by it */
    u8 charDelay;                   /* 0x0F: frames per character */
    s8 charTimer;                   /* 0x10: frames left until the next character */
    s8 unk11;
    u16 textPos;                    /* 0x12: how far the text is typed (index into text) */
    u8 heldChar;                    /* 0x14: the character at textPos, held back while text[textPos] is 0xFF */
    s8 choice;                      /* 0x15: the option the quill points at (choice boxes) */
    u8 stickHeld;                   /* 0x16: set while the stick stays pushed (one step per push) */
    u8 name[SPEAKER_NAME_SIZE];     /* 0x17: speaker name, 0xFF-terminated (0xFF first = no name tag) */
    char unk37;
    s16 lineCount;                      /* lines in use */
    s16 unk3A;
    u8 lines[4][0x18];              /* 0x3C: the window's lines, 0xFF-terminated */
    u8 text[MESSAGE_TEXT_SIZE];     /* 0x9C: the message text (Eltale's 0x4B0, Quest 0x400): slots are 0x9FC */
    u8 page[MESSAGE_TEXT_SIZE];     /* 0x54C: the page being shown (PageMessage fills it, DrawMessageText draws it) */
} Message;

typedef struct {
    s32 lineCount;          /* lines in use */
    s32 unk4;
    u8* lines[4];           /* the lines to copy into the window */
} MessageLines;             /* gMessageLines */

typedef struct FontStrip {
    char texels[0x7B8];         /* 304 x 13 texels, CI4 */
} FontStrip;                     /* one strip of the font sheet (gFontSheet[], DrawString) */

typedef struct {
    void* image;            /* 0x00: the CI texture (LoadHUDTexture) */
    u16 ci4;                /* 0x04: 0 = CI8, else CI4 (loaded as 8-bit at half width) */
    u16 unk6;
    u32 width;              /* 0x08: texels per row */
    s32 height;             /* 0x0C: the image's height in texels (45 the HUD font's, 80 the info window's); no code reads it */
} HudImage;

/* ==== Sound and music (docs/AUDIO.md) ==== */
typedef struct {
    u8 delay;
    s8 id;
    u8 volume;
} DelayedSound;

typedef struct {
    s32 volume;
} MusicVolume;

/* ==== The Controller Pak's notes (docs/SAVE.md) ==== */
/* the Controller Pak notes per controller (gPakNotes; controller.c scans them, save_menu.c lists the saves) */
typedef struct {
    s16 flags;                      /* 0x00: PAK_NOTES_ (below), and in the low four bits the number of this game's saves */
    s8 ext[16];                     /* 0x02: an extension letter per note (0x1A = 'A' in the pak font) */
    s8 status;                      /* 0x12: 0 ok, -1 no response, -2 not a standard pad, -3 no controller */
    u8 freePages;                   /* 0x13: free pak pages (ScanControllerPak), 0xFF before a scan */
} PakNoteExts;                      /* 0x14 per controller (gPakNotes) */

/* PakNoteExts.flags */
#define PAK_NOTES_COUNT      0x000F  /* the saves of this game on it (ScanControllerPak) */
#define PAK_NOTES_FULL       0x2000  /* no room for another: sixteen saves, sixteen notes, or too few free pages */
#define PAK_NOTES_HAS_SAVES  0x4000  /* at least one save of this game */
#define PAK_NOTES_INSERTED   0x8000  /* a pak is in the controller (InitControllers) */

/* ==== A frame as it is built, and the scheduler that shows it (docs/VIEW.md) ==== */
typedef struct {
    Mtx list[3];        /* the frame's matrices from the start, the draw functions' mtxList: [0] the projection and
                           [2] the view (UpdateCamera), [1] the HUD's orthographic projection (InitRoomCamera) */
    Mtx drawMtx[MATRIX_POOL_SIZE];  /* list[3] on: one matrix per draw, gMatrixHead counts them (segment 2 + 3 + n);
                           nothing stops a count past the pool, after which lie the look-at, 0x10 unused bytes
                           and the display list */
} mkst;                 /* 0x8A40 */

typedef struct {
    mkst mtx;                      /* 0x0000: the frame's matrices */
    LookAt lookat;                 /* 0x8A40: the camera's look-at (UpdateCamera) */
    char unk8A60[0x10];            /* nothing reads or writes it */
    Gfx glist[0xA00];              /* 0x8A70: the display list (BuildFrame), 2,560 commands; BuildFrame keeps
                                      each frame's length in gDisplayListLength and the longest in
                                      gLongestDisplayList, and checks neither */
} FrameDynamic;                    /* 0xDA70: a frame's dynamic block, segment 2 */

#define NN_SC_SWAPBUFFER   0x0040
#define NN_SC_RETRACE_MSG  1
#define NN_SC_DONE_MSG     2
#define NN_SC_PRE_NMI_MSG  3
#define NN_SC_GTASKEND_MSG 4
#define NN_SC_MAX_MESGS    8
#define NN_SC_STACKSIZE    0x1000  /* each scheduler thread's stack (Quest 64's nnsched.h has 0x2000) */
#define OS_SC_SWAPBUFFER   0x0040  /* as in the SDK sched.h */
#define NN_SC_PRI          120
#define NN_SC_AUDIO_PRI    110
#define NN_SC_GRAPHICS_PRI 100
#define VIDEO_MSG       666
#define RSP_DONE_MSG    667
#define RDP_DONE_MSG    668
#define PRE_NMI_MSG     669
#define NN_SC_PERF
#define NN_SC_PERF_NUM    4
#define NN_SC_GTASK_NUM   8
#define NN_SC_AUTASK_NUM   4
typedef short NNScMsg;
typedef struct SCClient_s {
    struct SCClient_s   *next;
    OSMesgQueue         *msgQ;
} NNScClient;

typedef struct SCTask_s {
    struct SCTask_s     *next;
    u32                 state;
    u32			flags;
    void		*framebuffer;
    OSTask              list;
    OSMesgQueue         *msgQ;
    OSMesg              msg;
} NNScTask;

typedef struct {

  NNScMsg   retraceMsg;
  NNScMsg   prenmiMsg;

  OSMesgQueue audioRequestMQ;
  OSMesg      audioRequestBuf[NN_SC_MAX_MESGS];
  OSMesgQueue graphicsRequestMQ;
  OSMesg      graphicsRequestBuf[NN_SC_MAX_MESGS];

  OSMesgQueue retraceMQ;
  OSMesg      retraceMsgBuf[NN_SC_MAX_MESGS];
  OSMesgQueue rspMQ;
  OSMesg      rspMsgBuf[NN_SC_MAX_MESGS];
  OSMesgQueue rdpMQ;
  OSMesg      rdpMsgBuf[NN_SC_MAX_MESGS];

  OSMesgQueue waitMQ;
  OSMesg      waitMsgBuf[NN_SC_MAX_MESGS];

  OSThread    schedulerThread;
  OSThread    audioThread;
  OSThread    graphicsThread;

  NNScClient  *clientList;

  NNScTask    *curGraphicsTask;
  NNScTask    *curAudioTask;
  NNScTask    *graphicsTaskSuspended;

  u32         firstTime;
} NNSched;

typedef struct OSScTask_s {
    struct OSScTask_s   *next;
    u32                 state;
    u32			flags;
    void		*framebuffer;

    OSTask              list;
    OSMesgQueue         *msgQ;
    OSMesg              msg;
#ifndef _FINALROM
    OSTime              startTime;
    OSTime              totalTime;
#endif
} OSScTask;

typedef struct {                   /* one frame's graphics task */
    OSScTask task;
    FrameDynamic dyn;
    NNScMsg msg;                   /* 0xDAC8: what the scheduler sends back when the task is done (type 2) */
    char unkDACA[2];
    void* framebuffer;             /* 0xDACC */
} GfxFrame;

/* ==== The console's library (docs/PLATFORM.md) ==== */
#define OS_TV_TYPE_PAL 0
#define OS_TV_TYPE_NTSC 1
#define OS_TV_TYPE_MPAL 2
#define VI_STATE_01 0x01
#define VI_STATE_XSCALE_UPDATED 0x02
#define VI_STATE_YSCALE_UPDATED 0x04
#define VI_STATE_08 0x08
#define VI_STATE_10 0x10
#define VI_STATE_BLACK 0x20
#define VI_STATE_REPEATLINE 0x40
#define VI_STATE_FADE 0x80
#define VI_CTRL_ANTIALIAS_MODE_3 0x00300
#define VI_CTRL_ANTIALIAS_MODE_2 0x00200
#define VI_CTRL_ANTIALIAS_MODE_1 0x00100
#define VI_SCALE_MASK 0xfff
#define VI_2_10_FPART_MASK 0x3ff
#define VI_SUBPIXEL_SH 0x10
#define BURST(hsync_width, color_width, vsync_width, color_start) \
    (hsync_width | (color_width << 8) | (vsync_width << 16) | (color_start << 20))
#define WIDTH(v) v
#define VSYNC(v) v
#define HSYNC(duration, leap) (duration | (leap << 16))
#define LEAP(upper, lower) ((upper << 16) | lower)
#define START(start, end) ((start << 16) | end)
#define FTOFIX(val, i, f) ((u32)(val * (f32)(1 << f)) & ((1 << (i + f)) - 1))
#define F210(val) FTOFIX(val, 2, 10)
#define SCALE(scaleup, off) (F210((1.0f / (f32)scaleup)) | (F210((f32)off) << 16))
#define VCURRENT(v) v
#define ORIGIN(v) v
#define VINTR(v) v
#define HSTART START
typedef struct
{
     f32 factor;
     u16 offset;
     u32 scale;
} __OSViScale;

typedef struct
{
     u16 state;
     u16 retraceCount;
     void *framep;
     OSViMode *modep;
     u32 control;
     OSMesgQueue *msgq;
     OSMesg msg;
     __OSViScale x;
     __OSViScale y;
} __OSViContext;

typedef struct
{
    unsigned int inst1;
    unsigned int inst2;
    unsigned int inst3;
    unsigned int inst4;
} __osExceptionVector;

#endif
