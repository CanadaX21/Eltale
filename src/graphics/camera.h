#ifndef GRAPHICS_CAMERA_H
#define GRAPHICS_CAMERA_H

/* The camera: its modes in the field, at fixed places and in battle, the rooms' setups, its shake. (docs/VIEW.md)
 * What src/graphics/camera.c gives the others, declared once for every file that uses it. */

#include "common.h"

/* The camera's modes (Camera.mode, a camera setup's type): the index of gCameraModeHandlers. */
#define CAMERA_FOLLOW         0     /* trails the target at the setup's distance (CameraMode_Field) */
#define CAMERA_FIXED          1     /* the setup's eye, aiming at the target within its pitch and yaw limits */
#define CAMERA_FOLLOW_BEHIND  2     /* as CAMERA_FOLLOW, but always turning behind the target, as if B were held */
#define CAMERA_SCRIPTED       3     /* a scene places the eye and the focus, and the camera only keeps its yaw
                                       (the ending's scenes, the staff credits) */
#define CAMERA_BATTLE         4     /* the battle's orbit around the battle centre; with CAMERA_OVERRIDE, the
                                       battle's action camera (SnapSpellCamera) */
#define CAMERA_AFTER_BATTLE   5     /* the turn back to the field's camera after a battle */
/* Camera.flags. Bit 0 is set by InitRoomCamera and tested by nothing. */
#define CAMERA_TURN           0x04  /* turn toward orbit_yaw this frame (CameraTurnToAngle): set by CameraMode_Field
                                       while B is held or in CAMERA_FOLLOW_BEHIND (outside messages, a change of
                                       place, the battle intro and an override), or while the target is within 25 */
#define CAMERA_TURN_KEEP      0x10  /* turn toward orbit_yaw until a setup is loaded: set by a change of place
                                       (ClampCameraToTarget), the battle's start and the after-battle camera; a
                                       setup's load clears it (LoadCameraSetup, InitRoomCamera, ApplyCameraSetup),
                                       and so does the after-battle restore */
#define CAMERA_BEHIND         0x20  /* orbit_yaw is behind the target (B held, or CAMERA_FOLLOW_BEHIND) */
#define CAMERA_OVERRIDE       0x40  /* the camera is under an override: the battle's action camera
                                       (SnapSpellCamera, for a staff swing, a spell or an enemy action; in
                                       CAMERA_BATTLE its timer runs down and gSavedCamera comes back) or a boss
                                       scene's setup (ApplyCameraSetup); LoadCameraSetup clears it */
/* StartCameraShake's kinds, gCameraShakeOffsets' (x, y) pairs. Kinds 0 (0, -0.1) and 3 (-0.05, 0.08) have no
   caller. */
#define CAMERA_SHAKE_IMPACT   1     /* (0, -0.05): a spell landing (SpellMove_Flies, SpellMove_Stays), a boss effect
                                       step with its flag 4 (UpdateBossEffectScript) */
#define CAMERA_SHAKE_HIT      2     /* (0.1, -0.1): Brian hurt (DamageBrian) */

void InitRoomCamera(void);
void UpdateCamera(FrameDynamic* dyn);
void CameraMode_Field(Camera* cam);
void CameraMode_Fixed(Camera* cam);
void AimFixedCamera(Camera* cam);
void CameraMode_Battle(Camera* cam);
void CameraMode_AfterBattle(Camera* cam);
void func_80015B88(Camera* cam);
void CameraFollowHeight(Camera* cam, MonsterBattleData* target);
void CameraTurnToAngle(Camera* cam, Vec3f* target);
void StartCameraShake(s32 kind);
void LoadCameraSetup(s32 index);
void SnapSpellCamera(s32 duration, MonsterBattleData* caster);
void StartAfterBattleCamera(s32 index);
void ApplyCameraSetup(CameraSetup* setup, MonsterBattleData* target);
void ClampCameraToTarget(void);
f32 CameraAboveNpcs(Camera* cam, f32 height);
void UpdateCameraBob(Coordinates2D* obj);

/* ---- camera.c's .bss (0x80085B80-0x80085F90), in address order. IDO 5.3 lays a unit's .bss
   out by its variables' block numbers, so a declaration added or removed before them, in a header too, can change
   their order; BSS_ORDER_PAD keeps the original order and `python3 tools/bss_order.py fix` recomputes it
   (docs/DECLARATIONS.md). The D_ names marked unreferenced are space no code addresses (unknown
   variables). ---- */
typedef struct {                        /* laid out like MonsterBattleData's first 0x6C bytes */
    Vec3f pos;
    char unkC[0x18];                    /* 0x0C-0x23, and unk28: the members of MonsterBattleData that the camera does not use; SnapSpellCamera
                                           leaves them unset */
    f32 scale;                          /* 0x24 */
    char unk28[0x3C];
    MonsterBaseData* monster;
    ActorStats* stats;
} CameraTarget;                         /* the action camera's target (SnapSpellCamera copies the actor's position into it) */
typedef struct {
    s32 map;
    s32 submap;
} MapRef;

/* The state src/graphics/camera.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern Camera gSavedCamera;   /* the camera saved while a timed override runs (SnapSpellCamera), put back when it ends (Quest D_80086B00) */
extern s32 gCameraSetupCount;   /* camera setups in the map's table */
extern s32 D_80085C0C;   /* unreferenced */
extern Coordinates2D gCameraOffset;   /* a 2D vector the camera code reuses: an offset in x and z (.y holds
                                       z), rotated by an angle, when the camera is placed or aimed; and in
                                       UpdateCamera the bob, .y added to the eye's height */
extern s32 D_80085C18[2];   /* unreferenced */
extern CollisionPollingResult gCameraFloorPoll;   /* the camera's floor poll */
extern u16 gCameraFloorFlags;   /* its flags */
extern CameraTarget gSpellCameraTarget;   /* the action camera's target (SnapSpellCamera; Quest D_80086BC0) */
extern s32 gCameraShakeTimer;
extern f32 gCameraShakeX;
extern f32 gCameraShakeY;
extern s32 gCameraBob;   /* set when the map / submap is in gCameraBobRooms */
extern s32 D_80085CBC;   /* unreferenced */
extern u8 D_80085CC0[0x188];   /* unreferenced */
extern Camera gCamera;   /* the camera */
extern MtxF gProjectionMtxF;   /* the projection matrix: UpdateCamera builds it with guPerspectiveF, which writes gPerspNorm too */
extern MtxF gViewMtxF;   /* the view matrix */
extern f32 gFieldOfView;   /* the vertical field of view, degrees (guPerspectiveF's fovy); DrawMapProps culls a prop whose horizontal bearing from the eye is more than this far from the view direction */
extern f32 gNearPlane;   /* near plane distance */
extern f32 gFarPlane;
extern f32 gTanHalfFieldOfView;   /* tan(gFieldOfView / 2), set by UpdateCamera: WorldToScreen's scale */
extern s32 gCameraSetupIndex;   /* the current camera setup */
extern CameraSetup* gCameraSetups;   /* the map's camera setups */
extern CameraTransition gCameraTransition;
extern f32 gBattleCameraYawOffset;   /* battle camera yaw offset, +45 deg per press (Quest D_80086EFC) */
extern u16 gPerspNorm;

/* The data src/graphics/camera.c defines. */
extern CameraSetup gDefaultCameraSetups[];
extern void (*gCameraModeHandlers[])(Camera*);
extern MapRef gCameraBobRooms[];
extern f32 gCameraShakeOffsets[];   /* pairs of floats (StartCameraShake) */

/* Places in the frame's FrameDynamic, by their segment address */
extern Mtx gSegment2ViewMtx;   /* segment 2: its matrix 2, the view (UpdateCamera) */
extern Light gSegment2LookAtX;   /* segment 2: FrameDynamic.lookat, its x half */
extern Light gSegment2LookAtY;   /* segment 2: FrameDynamic.lookat, its y half */

#endif
