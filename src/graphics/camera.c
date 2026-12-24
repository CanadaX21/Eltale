/* The camera: its modes in the field, at fixed places and in battle, the rooms' setups, its shake. (docs/VIEW.md) */
#include "common.h"
BSS_ORDER_PAD(128)
#include "graphics/camera.h"
#include "world/collision.h"
#include "system/math.h"
#include "system/controller.h"
#include "battle/encounter.h"
#include "actors/npc_enemy.h"
#include "interface/hud_items.h"
#include "system/main.h"
#include "world/map.h"
#include "actors/player.h"
#include "world/map_ids.h"
/* camera state, 0x88 (Quest tempstruct1) */
Camera gSavedCamera;                 /* the camera saved while a timed override runs (SnapSpellCamera), put back when it ends (Quest D_80086B00) */
s32 gCameraSetupCount;                         /* camera setups in the map's table */
s32 D_80085C0C;                         /* unreferenced */
Coordinates2D gCameraOffset;                         /* a 2D vector the camera code reuses: an offset in x and z (.y holds
                                                     z), rotated by an angle, when the camera is placed or aimed; and in
                                                     UpdateCamera the bob, .y added to the eye's height */
s32 D_80085C18[2];                      /* unreferenced */
CollisionPollingResult gCameraFloorPoll;      /* the camera's floor poll */
u16 gCameraFloorFlags;                         /* its flags */
CameraTarget gSpellCameraTarget;                /* the action camera's target (SnapSpellCamera; Quest D_80086BC0) */
s32 gCameraShakeTimer;
f32 gCameraShakeX;
f32 gCameraShakeY;
s32 gCameraBob;                         /* set when the map / submap is in gCameraBobRooms */
s32 D_80085CBC;                         /* unreferenced */
u8 D_80085CC0[0x188];                   /* unreferenced */
Camera gCamera;               /* the camera */
MtxF gProjectionMtxF;                        /* the projection matrix: UpdateCamera builds it with guPerspectiveF, which writes gPerspNorm too */
MtxF gViewMtxF;                        /* the view matrix */
f32 gFieldOfView;                         /* the vertical field of view, degrees (guPerspectiveF's fovy); DrawMapProps culls a prop whose horizontal bearing from the eye is more than this far from the view direction */
f32 gNearPlane;                         /* near plane distance */
f32 gFarPlane;
f32 gTanHalfFieldOfView;                  /* tan(gFieldOfView / 2), set by UpdateCamera: WorldToScreen's scale */
s32 gCameraSetupIndex;                         /* the current camera setup */
CameraSetup* gCameraSetups;                /* the map's camera setups */
CameraTransition gCameraTransition;
f32 gBattleCameraYawOffset;                         /* battle camera yaw offset, +45 deg per press (Quest D_80086EFC) */
u16 gPerspNorm;

/* the camera setups of a map without its own table (InitRoomCamera) */
CameraSetup gDefaultCameraSetups[] = {
    { CAMERA_FOLLOW, 0.0f, 0.0f, 0.0f, 11.0f, 15.0f, 65.0f, 0.0f, 0.0f, 0.0f, 0.0f, 25.0f, 15.0f, 2500.0f },
    { CAMERA_FOLLOW, 0.0f, 0.0f, 0.0f, 11.0f, 72.0f, 144.0f, 0.0f, 0.0f, 0.0f, 0.0f, 25.0f, 15.0f, 2500.0f },
    { CAMERA_FOLLOW, 0.0f, 0.0f, 0.0f, 11.0f, 20.0f, 55.0f, 0.0f, 0.0f, 0.0f, 0.0f, 25.0f, 15.0f, 2500.0f },
};
/* the camera mode handlers, by mode (UpdateCamera): every handler takes the Camera */
void (*gCameraModeHandlers[])(Camera*) = {
    CameraMode_Field, CameraMode_Fixed, CameraMode_Field, AimFixedCamera, CameraMode_Battle, CameraMode_AfterBattle,
};
/* the submaps whose camera starts with gCameraBob set (InitRoomCamera) */
MapRef gCameraBobRooms[] = {
    { MAP_SKYE_AND_SHIP_ROOMS, 2 }, { MAP_SKYE_AND_SHIP_ROOMS, 3 }, { MAP_SKYE_AND_SHIP_ROOMS, 4 }, { MAP_SKYE_AND_SHIP_ROOMS, 5 },
    { MAP_SKYE_AND_SHIP_ROOMS, 8 }, { MAP_SKYE_AND_SHIP_ROOMS, 9 }, { MAP_ISLE_OF_SKYE, 2 },
};
f32 gCameraShakeOffsets[] = { 0.0f, -0.1f, 0.0f, -0.05f, 0.1f, -0.1f, -0.05f, 0.08f };   /* pairs of floats (StartCameraShake) */

/* The camera of the room just loaded: the set-up that the floor under Brian asks for, from the room's own list, or
 * the default one on a map that has no lists. */
void InitRoomCamera(void) {
    Camera* cam;
    ActorTransform* brian;
    sMapData* map;
    MapCameras* cams;
    CameraSetup* setup;
    s32 i;

    cam = &gCamera;
    brian = &gPlayerState.brian.transform;
    guOrtho(&gFrames[0].dyn.mtx.list[1], -159.0f, 159.0f, 119.0f, -119.0f, 10.0f, 200.0f, 1.0f);
    guOrtho(&gFrames[1].dyn.mtx.list[1], -159.0f, 159.0f, 119.0f, -119.0f, 10.0f, 200.0f, 1.0f);
    if (gPendingWarp.entrance < 0) {
        cam->arrivalYaw = 3.1415927f;
    }
    gCameraSetupIndex = FACE_CAMERA_SETUP_OF(gPlayerState.brian.transform.floorFlags);
    map = gMapHeader;
    cams = map->cameras;
    if (cams != NULL) {
        gCameraSetups = cams[gCurrentSubmap].setups;
        gCameraSetupCount = map->cameras[gCurrentSubmap].count;
    } else {
        gCameraSetups = gDefaultCameraSetups;
        gCameraSetupCount = 1;
    }
    setup = &gCameraSetups[gCameraSetupIndex];
    cam->mode = setup->type;
    cam->flags = 1;
    cam->timer = 0;
    cam->target_transform = brian;
    cam->min_angle_x = setup->min_angle_x;
    cam->max_angle_x = setup->max_angle_x;
    cam->min_angle_y = setup->min_angle_y;
    cam->max_angle_y = setup->max_angle_y;
    cam->ideal_planar_distance = setup->ideal_planar_distance;
    cam->unk50 = 0.0f;
    cam->local_camera_height = setup->local_camera_height;
    cam->local_focus_height = setup->local_focus_height;
    switch (cam->mode) {
        case CAMERA_FOLLOW:
        case CAMERA_FOLLOW_BEHIND:
            gCameraOffset.x = 0.0f;
            gCameraOffset.y = cam->ideal_planar_distance * 0.8;
            cam->cam_y = brian->pos.y + setup->local_camera_height;
            rotateCoordinatesByAngle(cam->arrivalYaw + gBrianSpawnYaw, &gCameraOffset);
            cam->cam_x = brian->pos.x - gCameraOffset.x;
            cam->cam_z = brian->pos.z - gCameraOffset.y;
            cam->orbit_yaw = 0.0f;
            break;
        case CAMERA_FIXED:
            cam->cam_x = setup->x;
            cam->cam_y = setup->y;
            cam->cam_z = setup->z;
            cam->orbit_yaw = 0.0f;
            break;
    }
    cam->pitch = 0.0f;
    cam->target_yaw = cam->yaw = 0.0f;
    cam->focus_x = brian->pos.x;
    cam->focus_y = brian->pos.y + cam->local_focus_height;
    cam->focus_z = brian->pos.z;
    cam->unk30 = 0.0f;
    cam->focus_speed_y = 0.0f;
    cam->unk38 = 0.0f;
    cam->cam_speed_x = cam->cam_speed_y = cam->cam_speed_z = 0.0f;
    cam->orbit_speed = 0.0f;
    cam->pull = 0.02f;
    cam->drag = 0.8f;
    cam->orbit_pull = 0.005f;
    cam->orbit_drag = 0.8f;
    gCameraShakeTimer = 0;
    gCameraFloorFlags = 0;
    gFieldOfView = setup->fieldOfView;
    gNearPlane = setup->nearPlane;
    gFarPlane = setup->farPlane;
    gBattleCameraYawOffset = 0.0f;
    gCameraBob = 0;
    for (i = 0; i < 7; i++) {
        if (gCurrentMap == gCameraBobRooms[i].map && gCurrentSubmap == gCameraBobRooms[i].submap) {
            gCameraBob++;
            break;
        }
    }
}
void UpdateCamera(FrameDynamic* dyn) {
    /* The camera's frame: Brian's camera preset on submaps with SUBMAP_FLOOR_CAMERAS, the mode's handler, L cycles the map's camera
       setups, the bob, the projection (gFieldOfView degrees, 4:3) and view into the frame's matrices, the screen
       shake (gCameraShakeTimer frames of a translate that flips and shrinks by 0.8), the look-at, perspNorm, and
       gTanHalfFieldOfView = tan(half the field of view) */
    Camera* cam;
    f32 half;
    s32 next;
    LookAt* look;

    cam = &gCamera;
    if ((gSubmapHeader->flags & SUBMAP_FLOOR_CAMERAS) && !(gBattleState & BATTLE_ACTIVE) && cam->mode != CAMERA_SCRIPTED) {
        next = FACE_CAMERA_SETUP_OF(gPlayerState.brian.transform.floorFlags);
        if (next != gCameraSetupIndex) {
            LoadCameraSetup(next);
        }
    }
    gCameraModeHandlers[cam->mode](cam);
    if (!(gGameState & (GAME_STATE_MESSAGE | GAME_STATE_MAP_CHANGE)) && gFieldFreeze == 0 && !(gBattleState & BATTLE_ACTIVE) && !(gSubmapHeader->flags & SUBMAP_FLOOR_CAMERAS) &&
        (gButtonsPressed & L_TRIG) && gCameraSetupCount >= 2) {
        gCameraSetupIndex++;
        if (gCameraSetupIndex >= gCameraSetupCount) {
            gCameraSetupIndex = 0;
        }
        LoadCameraSetup(gCameraSetupIndex);
    }
    gCameraOffset.y = 0.0f;
    if (gCameraBob != 0) {
        UpdateCameraBob(&gCameraOffset);
    }
    guPerspectiveF(gProjectionMtxF.mf, &gPerspNorm, gFieldOfView, 4.0f / 3.0f, gNearPlane, gFarPlane, 1.0f);
    look = &dyn->lookat;
    guLookAtReflectF(gViewMtxF.mf, look, cam->cam_x, cam->cam_y + gCameraOffset.y, cam->cam_z, cam->focus_x, cam->focus_y,
                  cam->focus_z, 0.0f, 1.0f, 0.0f);
    guMtxF2L(gProjectionMtxF.mf, &dyn->mtx.list[0]);
    guMtxF2L(gViewMtxF.mf, &dyn->mtx.list[2]);
    if (gCameraShakeTimer != 0) {
        guTranslate(&dyn->mtx.drawMtx[gMatrixHead], gCameraShakeX, gCameraShakeY, 0.0f);
        gCameraShakeTimer--;
        gCameraShakeX *= -0.8;
        gCameraShakeY *= -0.8;
        gSPMatrix(gDisplayListHead++, &gSegment2Matrices[gMatrixHead] + 3, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_PROJECTION);
        gMatrixHead++;
        gSPMatrix(gDisplayListHead++, gSegment2Matrices, G_MTX_NOPUSH | G_MTX_MUL | G_MTX_PROJECTION);
    } else {
        gSPMatrix(gDisplayListHead++, gSegment2Matrices, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_PROJECTION);
    }
    gSPMatrix(gDisplayListHead++, &gSegment2ViewMtx, G_MTX_NOPUSH | G_MTX_MUL | G_MTX_PROJECTION);
    gSPLookAtX(gDisplayListHead++, &gSegment2LookAtX);
    gSPLookAtY(gDisplayListHead++, &gSegment2LookAtY);
    gSPPerspNormalize(gDisplayListHead++, gPerspNorm);
    half = gFieldOfView * 0.017453292519943295 / 2;
    gTanHalfFieldOfView = sinf(half) / cosf(half);
}
/* The following camera (Quest func_80013008): trail the target at the setup's distance, swing to its side when it
   is within 25 and behind it while CAMERA_BEHIND is set, clamp to the floor poll and the camera height, then aim at
   the focus. */
void CameraMode_Field(Camera* cam) {
    u8 behind;
    f32 dx;
    f32 dy;
    f32 dz;                     /* also the floor height below (RULE-EXCEPTION R30: its own local takes another register) */
    f32 dist;
    f32 ratio;
    f32 pushX;
    f32 diff;
    f32 pushZ;
    ActorTransform* target;

    target = cam->target_transform;
    func_80015B88(cam);
    if (!(gGameState & (GAME_STATE_MESSAGE | GAME_STATE_MAP_CHANGE)) && !(gBattleState & BATTLE_INTRO) && !(cam->flags & CAMERA_OVERRIDE)) {
        if ((gButtonsHeld & B_BUTTON) || cam->mode == CAMERA_FOLLOW_BEHIND) {
            cam->flags |= CAMERA_BEHIND | CAMERA_TURN;
        } else {
            cam->flags &= ~(CAMERA_BEHIND | CAMERA_TURN);
        }
    } else {
        cam->flags &= ~(CAMERA_BEHIND | CAMERA_TURN);
    }
    dx = target->pos.x - cam->cam_x;
    dz = target->pos.z - cam->cam_z;
    dist = sqrtf(dx * dx + dz * dz);
    if (dist != 0.0f) {
        if (cam->ideal_planar_distance < dist) {
            ratio = cam->ideal_planar_distance / dist;
            pushX = (dx - dx * ratio) * cam->pull;
            pushZ = (dz - dz * ratio) * cam->pull;
        } else if (dist <= cam->ideal_planar_distance) {
            ratio = cam->ideal_planar_distance / dist;
            pushX = (dx - dx * ratio) * cam->pull * 0.5;
            pushZ = (dz - dz * ratio) * cam->pull * 0.5;
        }
    } else {
        pushZ = 0.0f;
        pushX = 0.0f;
    }
    cam->cam_speed_x += pushX;
    cam->cam_speed_z += pushZ;
    cam->cam_x += cam->cam_speed_x;
    cam->cam_z += cam->cam_speed_z;
    cam->cam_speed_x *= cam->drag;
    cam->cam_speed_z *= cam->drag;
    behind = 0;
    if (dist < 25.0f && !(gGameState & GAME_STATE_MAP_CHANGE)) {
        diff = target->yrot - cam->target_yaw;
        if (diff > 3.141592653589793) {
            diff -= 6.283185307179586;
        } else if (diff < -3.141592653589793) {
            diff += 6.283185307179586;
        }
        if (diff < 1.5707963267948966 && diff > -1.5707963267948966) {
            cam->orbit_yaw = ((diff < 0.0f) ? 1.5707963267948966 : -1.5707963267948966) + target->yrot;
        }
        cam->flags |= CAMERA_TURN;
        behind = 1;
    } else if (cam->flags & CAMERA_BEHIND) {
        cam->orbit_yaw = target->yrot + 3.141592653589793;
        if (cam->orbit_yaw > 3.141592653589793) {
            cam->orbit_yaw -= 6.283185307179586;
        } else if (cam->orbit_yaw < -3.141592653589793) {
            cam->orbit_yaw += 6.283185307179586;
        }
    }
    CameraTurnToAngle(cam, &target->pos);
    gCameraFloorPoll.x = 4.0f;
    PollWorldCollision(cam->cam_x, cam->cam_y, cam->cam_z, POLL_MASK_CAMERA, &gCameraFloorPoll);
    cam->cam_x = gCameraFloorPoll.x;
    cam->cam_z = gCameraFloorPoll.z;
    if (gCameraFloorPoll.flags & POLL_NO_FLOOR) {
        dy = target->pos.y;
    } else {
        dy = gCameraFloorPoll.y;
    }
    gCameraFloorFlags = gCameraFloorPoll.flags;
    if (dy < target->pos.y + cam->local_camera_height) {
        dy = target->pos.y + cam->local_camera_height;
    }
    dz = CameraAboveNpcs(cam, dy);
    if ((gBattleState & BATTLE_ACTIVE) && dz < gPlayerState.brian.transform.pos.y) {
        dz = gPlayerState.brian.transform.pos.y;
    }
    dy = dz - cam->cam_y;
    dy *= cam->pull * ((dy < 0.0f) ? 0.2 : 0.8);
    cam->cam_speed_y += dy;
    cam->cam_y += cam->cam_speed_y;
    cam->cam_speed_y *= cam->drag;
    CameraFollowHeight(cam, (MonsterBattleData*)target);
    dx = cam->cam_x - cam->focus_x;
    dy = cam->cam_y - cam->focus_y;
    dz = cam->cam_z - cam->focus_z;
    if (dx > -0.5 && dx < 0.5 && dz > -0.5 && dz < 0.5) {
        cam->cam_x += 0.5;
        cam->cam_z += 0.5;
    }
    dist = sqrtf(dx * dx + dz * dz);
    if (dy != 0.0f || dist != 0.0f) {
        cam->pitch = Atan2(dy, dist);
    }
    if (dx != 0.0f || dz != 0.0f) {
        cam->yaw = Atan2(dx, dz);
        if (!behind) {
            cam->target_yaw = cam->yaw;
        }
    }
}
/* The fixed camera: its position stays and it turns toward the point it looks at. When the pitch or the yaw would pass
 * one of the setup's limits, it is held there and the focus is moved onto the limited direction. Pitch limits that are
 * both 0, or yaw limits that are equal, mean no limit. A smallest yaw above the largest describes a range that passes
 * through pi. */
void CameraMode_Fixed(Camera* cam) {
    f32 dx;
    f32 dy;
    f32 dz;
    f32 planar_camera_distance;
    MonsterBattleData* followed;

    followed = (MonsterBattleData*)cam->target_transform;
    func_80015B88(cam);
    CameraFollowHeight(cam, followed);

    dx = cam->cam_x - cam->focus_x;
    dy = cam->cam_y - cam->focus_y;
    dz = cam->cam_z - cam->focus_z;

    planar_camera_distance = sqrtf((dx * dx) + (dz * dz));

    if ((dy != 0.0f) || (planar_camera_distance != 0.0f)) {
        cam->pitch = Atan2(dy, planar_camera_distance);
    }

    if ((dx != 0.0f) || (dz != 0.0f)) {
        cam->target_yaw = Atan2(dx, dz);
    }

    if ((cam->min_angle_x != 0.0f) || (cam->max_angle_x != 0.0f)) {
        if (cam->pitch < cam->min_angle_x) {
            cam->pitch = cam->min_angle_x;
            dx = planar_camera_distance / cosf(cam->min_angle_x);
            cam->focus_y = cam->cam_y - (sinf(cam->min_angle_x) * dx);
        } else if (cam->max_angle_x < cam->pitch) {
            cam->pitch = cam->max_angle_x;
            dx = planar_camera_distance / cosf(cam->max_angle_x);
            cam->focus_y = cam->cam_y - (sinf(cam->max_angle_x) * dx);
        }
    }

    if (cam->min_angle_y < cam->max_angle_y) {
        if (cam->target_yaw < cam->min_angle_y) {
            cam->target_yaw = cam->min_angle_y;
            gCameraOffset.x = 0.0f;
            gCameraOffset.y = -planar_camera_distance;
            rotateCoordinatesByAngle(cam->target_yaw, &gCameraOffset);
            cam->focus_x = cam->cam_x + gCameraOffset.x;
            cam->focus_z = cam->cam_z + gCameraOffset.y;
        } else if (cam->max_angle_y < cam->target_yaw) {
            cam->target_yaw = cam->max_angle_y;
            gCameraOffset.x = 0.0f;
            gCameraOffset.y = -planar_camera_distance;
            rotateCoordinatesByAngle(cam->target_yaw, &gCameraOffset);
            cam->focus_x = cam->cam_x + gCameraOffset.x;
            cam->focus_z = cam->cam_z + gCameraOffset.y;
        }
    } else if (cam->max_angle_y < cam->min_angle_y) {
        if (cam->target_yaw < 0.0) {
            if (cam->max_angle_y < cam->target_yaw) {
                cam->target_yaw = cam->max_angle_y;
                gCameraOffset.x = 0.0f;
                gCameraOffset.y = -planar_camera_distance;
                rotateCoordinatesByAngle(cam->target_yaw, &gCameraOffset);
                cam->focus_x = cam->cam_x + gCameraOffset.x;
                cam->focus_z = cam->cam_z + gCameraOffset.y;
            }
        } else if (cam->target_yaw < cam->min_angle_y) {
            cam->target_yaw = cam->min_angle_y;
            gCameraOffset.x = 0.0f;
            gCameraOffset.y = -planar_camera_distance;
            rotateCoordinatesByAngle(cam->target_yaw, &gCameraOffset);
            cam->focus_x = cam->cam_x + gCameraOffset.x;
            cam->focus_z = cam->cam_z + gCameraOffset.y;
        }
    }

    cam->yaw = cam->target_yaw;
}
void AimFixedCamera(Camera* cam) {
    f32 dx = cam->cam_x - cam->focus_x;
    f32 dz = cam->cam_z - cam->focus_z;

    if ((dx != 0.0f) || (dz != 0.0f)) {
        cam->target_yaw = cam->yaw = Atan2(dx, dz);
    }
}
void CameraMode_Battle(Camera* cam) {
    f32 angle;
    ActorTransform* subject;

    if (cam->flags & CAMERA_OVERRIDE) {
        cam->timer--;
        if (cam->timer == 0) {
            cam->flags &= ~CAMERA_OVERRIDE;
            *cam = gSavedCamera;
        }
    } else {
        subject = cam->target_transform;
        angle = Atan2(gBattleCenterX - subject->pos.x, gBattleCenterZ - subject->pos.z) + 3.141592653589793;

        if (angle > 3.141592653589793) {
            angle -= 6.283185307179586;
        } else if (angle < -3.141592653589793) {
            angle += 6.283185307179586;
        }

        angle = (s32)(angle / 0.39269908169872414) * 0.39269908169872414 - 0.19634954084936207;

        if (angle > 3.141592653589793) {
            angle -= 6.283185307179586;
        } else if (angle < -3.141592653589793) {
            angle += 6.283185307179586;
        }
        angle += gBattleCameraYawOffset;
        if (angle > 3.141592653589793) {
            angle -= 6.283185307179586;
        } else if (angle < -3.141592653589793) {
            angle += 6.283185307179586;
        }
        cam->orbit_yaw = angle;
        if (gButtonsPressed & L_TRIG) {
            gBattleCameraYawOffset += 0.7853981633974483;

            if (gBattleCameraYawOffset > 3.141592653589793) {
                gBattleCameraYawOffset -= 6.283185307179586;
            } else if (gBattleCameraYawOffset < -3.141592653589793) {
                gBattleCameraYawOffset += 6.283185307179586;
            }
        }
    }
    CameraMode_Field(cam);
}
void CameraMode_AfterBattle(Camera* cam) {
    switch (gCameraTransition.phase) {
    case 0:
        if (--gCameraTransition.timer == 0) {
            gCameraTransition.phase++;
            gCameraTransition.timer = 0x4B;
            cam->flags |= CAMERA_TURN_KEEP;
        }
        break;
    case 1:
        if (--gCameraTransition.timer == 0) {
            cam->mode = gCameraTransition.savedMode;
            cam->flags = gCameraTransition.savedFlags;
            gCamera.orbit_pull = gCameraTransition.orbitPull;
            gCamera.orbit_drag = gCameraTransition.orbitDrag;
        }
        break;
    }
    CameraMode_Field(cam);
}
void func_80015B88(Camera* cam) {   /* empty in the original; CameraMode_Field and CameraMode_Fixed call it */
}
void CameraFollowHeight(Camera* cam, MonsterBattleData* target) {
    f32 y;

    cam->focus_x = target->transform.pos.x;
    cam->focus_z = target->transform.pos.z;
    if (target->transform.base.monster->monsterType == BODY_FLYING) {
        y = target->stats->flyY;
    } else {
        y = target->transform.pos.y;
    }
    y += cam->local_focus_height - cam->focus_y;
    cam->focus_speed_y = cam->focus_speed_y + y * cam->pull * (1.0f + 1.0f);
    cam->focus_y += cam->focus_speed_y;
    cam->focus_speed_y = cam->focus_speed_y * (cam->drag * 0.8);
}
/* Turns the camera's position around the target like a damped spring: each frame orbit_pull times the angle left to
 * orbit_yaw is added to orbit_speed, and orbit_drag then slows it. Without CAMERA_TURN or CAMERA_TURN_KEEP nothing
 * pulls, and the turn runs out. The distance to the target does not change. */
void CameraTurnToAngle(Camera* cam, Vec3f* target) {
    f32 dx;
    f32 dz;
    f32 dtheta;
    f32 turn;

    dx = cam->cam_x - target->x;
    dz = cam->cam_z - target->z;
    if (cam->flags & (CAMERA_TURN_KEEP | CAMERA_TURN)) {
        dtheta = Atan2(dx, dz) - cam->orbit_yaw;
        if (3.141592653589793 < dtheta) {
            dtheta = dtheta - 6.283185307179586;
        } else if (dtheta < -3.141592653589793) {
            dtheta = dtheta + 6.283185307179586;
        }
        turn = (cam->orbit_pull * dtheta) + cam->orbit_speed;
    } else {
        turn = cam->orbit_speed;
    }
    cam->orbit_speed = cam->orbit_drag * turn;
    gCameraOffset.x = dx;
    gCameraOffset.y = dz;
    rotateCoordinatesByAngle(turn, &gCameraOffset);
    cam->cam_x = target->x - gCameraOffset.x;
    cam->cam_z = target->z + gCameraOffset.y;
}
void StartCameraShake(s32 kind) {
    gCameraShakeTimer = 0xF;
    gCameraShakeX = gCameraShakeOffsets[kind * 2];
    gCameraShakeY = gCameraShakeOffsets[kind * 2 + 1];
}
void LoadCameraSetup(s32 index) {
    Camera* cam = &gCamera;

    gCameraSetupIndex = index;
    if (cam->flags & CAMERA_OVERRIDE) {
        cam->target_transform = gSavedCamera.target_transform;
    }
    cam->mode = gCameraSetups[index].type;
    if (cam->mode != CAMERA_FOLLOW && cam->mode != CAMERA_FOLLOW_BEHIND) {
        cam->cam_x = gCameraSetups[index].x;
        cam->cam_y = gCameraSetups[index].y;
        cam->cam_z = gCameraSetups[index].z;
    }
    cam->flags &= ~(CAMERA_OVERRIDE | CAMERA_TURN_KEEP);
    cam->ideal_planar_distance = gCameraSetups[index].ideal_planar_distance;
    cam->local_camera_height = gCameraSetups[index].local_camera_height;
    cam->local_focus_height = gCameraSetups[index].local_focus_height;
    cam->min_angle_y = gCameraSetups[index].min_angle_y;
    cam->max_angle_y = gCameraSetups[index].max_angle_y;
    cam->min_angle_x = gCameraSetups[index].min_angle_x;
    cam->max_angle_x = gCameraSetups[index].max_angle_x;
    gFieldOfView = gCameraSetups[index].fieldOfView;
    gNearPlane = gCameraSetups[index].nearPlane;
    gFarPlane = gCameraSetups[index].farPlane;
    cam->cam_speed_x = cam->cam_speed_y = cam->cam_speed_z = 0.0f;
    cam->orbit_speed = 0.0f;
}

void SnapSpellCamera(s32 duration, MonsterBattleData* caster) {
    f32 cam_dist;
    MonsterBaseData* caster_attrs;

    if (gBattleState & BATTLE_ACTIVE) {
        if (!(gCamera.flags & CAMERA_OVERRIDE)) {
            gSavedCamera = gCamera;
        }

        gSpellCameraTarget.pos.x = caster->transform.pos.x;
        gSpellCameraTarget.pos.z = caster->transform.pos.z;

        if (caster->transform.actorFlags & ACTOR_IS_LAST_BOSS) {
            gSpellCameraTarget.pos.y = gPlayerState.brian.transform.pos.y;
        } else if (caster->transform.base.monster->monsterType == BODY_FLYING) {
            gSpellCameraTarget.pos.y = caster->stats->flyY;
        } else {
            gSpellCameraTarget.pos.y = caster->transform.pos.y;
        }

        gSpellCameraTarget.scale = caster->transform.scale;
        gSpellCameraTarget.monster = caster->transform.base.monster;
        gSpellCameraTarget.stats = caster->stats;

        if (caster->transform.actorFlags & ACTOR_IS_LAST_BOSS) {
            cam_dist = caster->transform.base.monster->height * caster->transform.scale + 40.0;
        } else {
            caster_attrs = caster->transform.base.monster;

            if (caster_attrs->height < caster_attrs->radius) {
                cam_dist = 2.0 * (caster_attrs->radius * caster->transform.scale) + 40.0;
            } else {
                cam_dist = 2.0 * (caster_attrs->height * caster->transform.scale) + 40.0;
            }
        }

        gCamera.mode = CAMERA_BATTLE;
        gCamera.flags |= CAMERA_OVERRIDE;
        gCamera.target_transform = &gSpellCameraTarget;

        gCamera.local_camera_height = (caster->transform.actorFlags & ACTOR_IS_LAST_BOSS) ? 20.0 : 15.0;
        gCamera.cam_speed_x = gCamera.cam_speed_y = gCamera.cam_speed_z = 0.0f;
        gCamera.ideal_planar_distance = cam_dist;
        gCamera.timer = duration;
        gCamera.orbit_speed = 0.0f;

        gCameraOffset.x = 0.0f;
        gCameraOffset.y = cam_dist + 10.0;

        rotateCoordinatesByAngle(gCamera.orbit_yaw, &gCameraOffset);

        gCamera.cam_x = caster->transform.pos.x + gCameraOffset.x;
        gCamera.cam_y = gSpellCameraTarget.pos.y + (gCamera.local_camera_height * 1.1);
        gCamera.cam_z = caster->transform.pos.z + gCameraOffset.y;

        if (gCamera.cam_y < gPlayerState.brian.transform.pos.y) {
            gCamera.cam_y = gPlayerState.brian.transform.pos.y;
        }
    }
}
void StartAfterBattleCamera(s32 index) {
    LoadCameraSetup(index);
    gCameraTransition.phase = 0;
    gCameraTransition.timer = 0xF;
    gCameraTransition.savedMode = gCamera.mode;
    gCameraTransition.savedFlags = gCamera.flags;
    gCameraTransition.orbitPull = 0.005f;
    gCameraTransition.orbitDrag = 0.9f;
    gCamera.mode = CAMERA_AFTER_BATTLE;
    gCamera.orbit_yaw = gCameraTransition.orbitYaw;
    
}
void ApplyCameraSetup(CameraSetup* setup, MonsterBattleData* target) {
    gCamera.mode = setup->type;
    gCamera.flags = CAMERA_OVERRIDE;

    gCamera.ideal_planar_distance = setup->ideal_planar_distance;
    gCamera.local_camera_height = setup->local_camera_height;
    gCamera.local_focus_height = setup->local_focus_height;

    gCamera.max_angle_y = 0.0f;
    gCamera.max_angle_x = 0.0f;
    gCamera.min_angle_y = gCamera.max_angle_y;
    gCamera.min_angle_x = gCamera.max_angle_x;

    gCamera.target_transform = &target->transform;

    switch (setup->type) {
    case CAMERA_FOLLOW:
        gCameraOffset.x = 0.0f;
        gCameraOffset.y = setup->ideal_planar_distance + 20.0;
        rotateCoordinatesByAngle(target->transform.yrot - 3.141592653589793 + 0.39269908169872414, &gCameraOffset);
        gCamera.cam_x = target->transform.pos.x - gCameraOffset.x;
        gCamera.cam_z = target->transform.pos.z - gCameraOffset.y;
        gCamera.cam_y = target->transform.pos.y + setup->local_camera_height;
        break;
    case CAMERA_FIXED:
        gCamera.cam_x = setup->x;
        gCamera.cam_y = setup->y;
        gCamera.cam_z = setup->z;
        break;
    }

    gCamera.cam_speed_z = 0.0f;
    gCamera.focus_speed_y = 0.0f;
    gCamera.orbit_speed = 0.0f;
    gCamera.cam_speed_y = gCamera.cam_speed_z;
    gCamera.cam_speed_x = gCamera.cam_speed_y;
}
void ClampCameraToTarget(void) {
    f32 yaw;

    yaw = gCamera.target_yaw - gPlayerState.brian.transform.yrot;
    if (yaw < -3.141592653589793) {
        yaw += 6.283185307179586;
    } else if (yaw > 3.141592653589793) {
        yaw -= 6.283185307179586;
    }
    if (yaw > 0.7853981633974483) {
        yaw = 0.7853982f;
    }
    if (yaw < -0.7853981633974483) {
        yaw = -0.7853982f;
    }
    yaw += 3.141592653589793;
    if (yaw < -3.141592653589793) {
        yaw += 6.283185307179586;
    } else if (yaw > 3.141592653589793) {
        yaw -= 6.283185307179586;
    }
    gCamera.arrivalYaw = yaw;
    gCamera.orbit_yaw = gPendingWarp.yaw + 3.141592653589793;
    if (gCamera.orbit_yaw > 3.141592653589793) {
        gCamera.orbit_yaw -= 6.283185307179586;
    } else if (gCamera.orbit_yaw < -3.141592653589793) {
        gCamera.orbit_yaw += 6.283185307179586;
    }
    gCamera.flags |= CAMERA_TURN_KEEP;
}
f32 CameraAboveNpcs(Camera* cam, f32 height) {
    s32 n;
    f32 dx;
    f32 dz;
    ActorTransform* npc;
    ActorTransform** list;

    if (gNpcsDrawn != 0) {
        for (n = gNpcsDrawn, list = gNpcsDrawnList; n != 0; n--) {
            npc = *list++;
            dx = npc->pos.y - height;

            if (dx < 20.0) {
                dx = npc->pos.x - cam->cam_x;
                dz = npc->pos.z - cam->cam_z;
                if (sqrtf((dx * dx) + (dz * dz)) < 30.0) {
                    height = npc->pos.y + 30.0;
                    break;
                }
            }
        }
    }
    return height;
}
/* the camera's bob (gCameraOffset.y, added to the eye height by UpdateCamera) */
void UpdateCameraBob(Coordinates2D* obj) {
    static f32 sPhase1 = 0.0f;          /* two sine phases; their sum sets the bob */
    static f32 sPhase2 = 0.0f;

    obj->y = sinf(sPhase1 + sPhase2);
    sPhase1 += 0.02617993877991494;     /* pi / 120 per frame */
    sPhase2 += 0.015707963267948967;    /* pi / 200 */
    if (sPhase1 > 6.283185307179586) {
        sPhase1 -= 6.283185307179586;
    }
    if (sPhase2 > 6.283185307179586) {
        sPhase2 -= 6.283185307179586;
    }
}
