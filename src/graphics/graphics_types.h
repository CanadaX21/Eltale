#ifndef GRAPHICS_GRAPHICS_TYPES_H
#define GRAPHICS_GRAPHICS_TYPES_H

/* The types of what is drawn around the actors: dust, shadows, damage numbers, an effect's material, the camera, the
 * lights and the time of day. (docs/EFFECTS.md, docs/VIEW.md) */

#include "game_types.h"
#include "actors/actor_types.h"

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
 char unkE[2];                /* no code reads or writes it; alignment alone would leave this gap */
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

/* ==== An effect model's material (docs/EFFECTS.md) ==== */
typedef struct {
    u16 flags;              /* PROJ_TEX_ (below) */
    u16 frameMask;          /* 0x02: with PROJ_TEX_FRAMES_REPEAT */
    u16 frameShift;         /* 0x04: the slot's age >> this picks the frame (SetProjectileTexture) */
    u16 palette;            /* 0x06: index into gProjPalettes */
    u8* texture;            /* 0x08: NULL = untextured */
    s16 s;                  /* 0x0C: texture scroll position, 10.2 */
    s16 t;
    s16 ds;                 /* 0x10: scroll per frame */
    s16 dt;
} ProjModelDef;         /* a projectile's material: gProjModelDefs[], 0x14 each (Quest D_800DA828); SetProjectileTexture */
/* ProjModelDef.flags */
#define PROJ_TEX_16             0x01  /* 16 x 16 texels, not 32 x 32 */
#define PROJ_TEX_GREY           0x02  /* I8, without a colour of its own; else CI8 with the palette `palette` names */
#define PROJ_TEX_FRAMES         0x04  /* several pictures after one another, by the effect's age; no shipped material has it */
#define PROJ_TEX_FRAMES_REPEAT  0x08  /* the same, over and over (frameMask) */
#define PROJ_TEX_MIRROR         0x10
#define PROJ_TEX_REFLECTS       0x20  /* placed by the surface's normals, as a reflection is (G_TEXTURE_GEN) */
#define PROJ_TEX_GREY_OPACITY   0x40  /* a grey picture's value is its opacity too */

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

#endif
