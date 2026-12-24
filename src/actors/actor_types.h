#ifndef ACTORS_ACTOR_TYPES_H
#define ACTORS_ACTOR_TYPES_H

/* The types of everything that is placed and animated: models, the actors' state in and out of battle, Brian, the enemies,
 * the bosses, the people. (docs/PLAYER.md, docs/MONSTERS.md, docs/NPCS.md) */

#include "game_types.h"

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

#define AI_ACTION_SPELL 0x8000  /* action_tag: the option casts the spell in the bits below (SPELL_, src/battle/spell_ids.h) */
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
                              multiplied by it too (docs/MONSTERS.md, "What each field of a monster's record affects") */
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

/* MonsterBaseData.monsterType, and gBrianStats' (0): where an actor's body is, for its shadow, the effects on it and what can touch it */
#define BODY_ON_GROUND  0
#define BODY_FLYING     1    /* its place is its floor; its middle is ActorStats.flyY */
#define BODY_LAST_BOSS  2    /* the last boss's alone */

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
    u8 unk35;              /* 0x35-0x37: 0 at a new game, and only copied with the whole struct, into the save and back; alignment alone would
                              leave these three bytes */
    u8 unk36;
    u8 unk37;
} BrianData1;    /* 0x38 in Eltale: Brian's state block (PlayerState, gPlayerState) follows it at gBrianStats + 0x38, and the save
                   slot record copies exactly these 0x38 bytes (WriteSaveRecord). Quest's version ran on to 0x4C. */

typedef struct {
    s16 timer;              /* a view of ProjSlot (effects.c) */
    s16 unk2;               /* 0x02-0x07: ProjSlot's period, age and colour, which this view's users leave alone */
    s16 unk4;
    s16 unk6;
    u16 flags;
    char unkA[2];           /* ProjSlot.unkA */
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
 u8 status[7];        /* 0x12: the icon shown for each kind of status (gStatusIcons), 0 = none */
 char unk19[0x9];     /* no code reads or writes it, nor unk29 and unk54. Each fills its array to 16 elements, the number of status slots, and
                         ends where the next one begins: the arrays were probably declared with 16, of which the game uses 7 or 4 */
 s8 statusTimer[7];   /* 0x22: frames left per status, 0 = no limit (DrawMonsterStatusIcons counts them down) */
 char unk29[0x9];     /* as unk19 */
 s8 statusFxTimer[0x12];  /* 0x32: the same for the effects (statusFx); the game uses 4 */
 StatusFxObject* statusFx[4];
 char unk54[0x30];    /* as unk19 */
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
    s32 unk14;      /* 0x14, 0x18: no code reads or writes them, and alignment does not explain them: purpose unknown */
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
    char unk126[2];                 /* 0x126: no code reads or writes it, and alignment does not explain it: purpose unknown */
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
    s32 unkC;                /* 0 in every record; no code reads it. Alignment does not explain it: purpose unknown */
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
    char unk7C[4];           /* no C code reads or writes it, and alignment does not explain it: purpose unknown */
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

#endif
