/* Models: picking and advancing an animation, and drawing a model part by part. (docs/PLAYER.md, docs/NPCS.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "actors/model.h"
#include "system/math.h"
#include "system/spline.h"
#include "graphics/camera.h"
#include "system/main.h"

/* ---- model.c's .bss (0x8008BFC0-0x8008C040): the recorded part positions and the
   billboard matrix. Defined in their storage order, the order its header declares them in: IDO 5.3 lays the unit's
   .bss out by those declarations (include/bss_order.h), and it 8-aligns every variable of
   8 bytes or more. ---- */
/* DrawModelPart stores the position of each part with flag bit 1 here, with no bound; DrawModel and
   DrawProjectileModel reset the count. The game's models record at most 3 (Brian's animations; DrawBrian polls the
   floor under the first): a model with a fifth such part would write over gPartPositionCount. */
Vec3f gPartPositions[4];                 /* recorded part positions: 4 fill the space to gPartPositionCount */
s32 gPartPositionCount;
MtxF gBillboardMtx;

/* Sets the animation an actor plays and its rate, and the one that follows it. */
void SetAnimation(ActorTransform* actor, s32 nextAnim, s32 nextFramerate, s32 afterAnim, s32 afterFramerate, u16 flags) {
    if (nextAnim != -1) {
        if (nextAnim != actor->animID) {
            actor->animID = nextAnim;
            actor->stateFlags |= ANIM_CHANGED;
            actor->stateFlags &= ~ANIM_LOOPED;
        }
        actor->animFramerate = nextFramerate;
        if (flags & 1) {
            actor->animFrame = actor->totalAnimFrames = 0;
        }
    }
    if (afterAnim != -1) {
        if (afterAnim != actor->afterAnim) {
            actor->afterAnim = afterAnim;
        }
        actor->afterFramerate = afterFramerate;
    }
}
void ApplyRootMotion(ActorTransform* actor, AnimEntry* anim, f32 scale) {
    f32 rx;
    f32 ry;
    f32 rz;
    s32 i;
    ModelKeyFrame* rec;
    s32 n;
    ModelKey key;
    ModelPart* part;
    s16 count;
    u16 frame;

    count = anim->count;
    frame = actor->animFrame;
    part = anim->parts;
    i = 0;
    while (i < count && part->parent != 0) {
        i++;
        part++;
    }
    n = part->frames;
    if (n != 0) {
        n = frame % n;
    } else {
        n = 0;
    }
    SampleSpline(part, &key, n);
    if (actor->stateFlags & ANIM_LOOPED) {
        rec = part->keys;
        n = part->frames;
        while (rec->frame != n) {
            rec++;
        }
        rx = rec->x;
        ry = rec->y;
        rz = rec->z;
        actor->rootMoveX = (key.x + rx) * scale - actor->rootX;
        actor->rootMoveY = (key.y + ry) * scale - actor->rootY;
        actor->rootMoveZ = (key.z + rz) * scale - actor->rootZ;
        actor->rootX = key.x * scale;
        actor->rootY = key.y * scale;
        actor->rootZ = key.z * scale;
    } else if (actor->stateFlags & ANIM_CHANGED) {
        actor->rootMoveX = 0.0f;
        actor->rootMoveY = 0.0f;
        actor->rootMoveZ = 0.0f;
        actor->rootX = key.x * scale;
        actor->rootY = key.y * scale;
        actor->rootZ = key.z * scale;
    } else {
        actor->rootMoveX = key.x * scale - actor->rootX;
        actor->rootMoveY = key.y * scale - actor->rootY;
        actor->rootMoveZ = key.z * scale - actor->rootZ;
        actor->rootX = key.x * scale;
        actor->rootY = key.y * scale;
        actor->rootZ = key.z * scale;
    }
}
/* Draws an actor's model, part by part, at the frame its animation has reached. */
void DrawModel(s32 flags, ActorTransform* actor, AnimEntry* anim, Mtx* mtxList) {
    s32 i;
    ModelPart* parts;
    s32 frame;
    s32 frames;
    MtxF mtx;
    Vec3f scale;

    gPartPositionCount = 0;
    BuildActorMatrix(&mtx, actor->xrot, actor->yrot, actor->zrot, actor->scale, actor->pos.x, actor->pos.y, actor->pos.z);
    scale.x = actor->scale;
    scale.y = actor->scale;
    scale.z = actor->scale;
    parts = anim->parts;
    frame = actor->animFrame;
    frames = actor->totalAnimFrames;
    for (i = 0; i < anim->count; i++) {
        if (parts[i].parent == 0) {
            DrawModelPart(&mtx, scale, flags, i, frame, frames, anim, parts, mtxList);
        }
    }
}
void DrawModelPart(MtxF* parent, Vec3f scale, s32 flags, s32 index, s32 frame, s32 frames, AnimEntry* anim,
                   ModelPart* parts, Mtx* mtxBuf) {
    s32* dlistFrames;
    Gfx** dlists;
    s32 i;
    ModelPart* part;
    MtxF mtx;
    ModelKey key;

    part = &parts[index];
    {
        s32 f = part->frames;

        if (f != 0) {
            f = frame % f;
        } else {
            f = 0;
        }
        SampleSpline(part, &key, f);
    }
    if (part->parent == 0) {
        if (flags & DRAW_WITHOUT_ROOT_XZ) {
            key.z = key.x = 0.0f;
        }
        if (flags & DRAW_WITHOUT_ROOT_Y) {
            key.y = 0.0f;
        }
    }
    BuildSRTMatrix(&mtx, key.x, key.y, key.z, key.xrot, key.yrot, key.zrot, key.scaleX, key.scaleY, key.scaleZ);
    ApplyPivotOffset(&mtx, part);
    scale.x *= key.scaleX;
    scale.y *= key.scaleY;
    scale.z *= key.scaleZ;
    if (part->flags & PART_FACES_CAMERA) {
        MatrixMultiply(parent, &mtx, &mtx);
        BuildLookAtMatrix(&gBillboardMtx, mtx.mf[3][0], mtx.mf[3][1], mtx.mf[3][2], gCamera.cam_x, gCamera.cam_y,
                      gCamera.cam_z);
        ScaleMatrix(&gBillboardMtx, scale.x, scale.y, scale.z);
        guMtxF2L(gBillboardMtx.mf, mtxBuf + 3 + gMatrixHead);
    } else {
        MatrixMultiply(parent, &mtx, &mtx);
        guMtxF2L(mtx.mf, mtxBuf + 3 + gMatrixHead);
    }
    gSPMatrix(gDisplayListHead++, gSegment2Matrices + 3 + gMatrixHead++, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW);
    if (part->flags & PART_RECORDS_PLACE) {
        gPartPositions[gPartPositionCount].x = mtx.mf[3][0];
        gPartPositions[gPartPositionCount].y = mtx.mf[3][1];
        gPartPositions[gPartPositionCount].z = mtx.mf[3][2];
        gPartPositionCount++;
    }
    dlists = anim->dlists;
    dlistFrames = part->dlistFrames;
    if (dlistFrames == NULL) {
        i = part->dlist;
        if (i != -1) {
            if (dlists[i] != NULL) {
                gSPDisplayList(gDisplayListHead++, dlists[i]);
            }
        }
    } else {
        gSPDisplayList(gDisplayListHead++, dlists[dlistFrames[frames % part->dlistFrameCount]]);
    }
    for (i = 0; i < anim->count; i++) {
        if (index + 1 == parts[i].parent) {
            DrawModelPart(&mtx, scale, flags, i, frame, frames, anim, parts, mtxBuf);
        }
    }
}
/* Moves an actor's animation on by a rate, and to the next one where it ends. The drawing calls it, not the logic. */
void AdvanceAnimation(s32 framerate, ActorTransform* model, AnimEntry* anim) {
    s32 frame = model->animFrame += framerate;

    if (frame >= anim->frames) {
        if (model->animID != model->afterAnim) {
            model->animID = model->afterAnim;
            model->animFrame = 0;
            model->totalAnimFrames = 0;
            model->animFramerate = model->afterFramerate;
            model->stateFlags |= ANIM_CHANGED;
        } else {
            model->animFrame = frame - anim->frames;
            model->stateFlags |= ANIM_LOOPED;
        }
    } else {
        model->stateFlags &= ~(ANIM_LOOPED | ANIM_CHANGED);
    }
    model->totalAnimFrames++;
}
void ApplyPivotOffset(MtxF* mtx, ModelPart* part) {
    f32 a, b, c;

    a = mtx->mf[0][0];
    b = mtx->mf[1][0];
    c = mtx->mf[2][0];
    mtx->mf[3][0] -= a * part->pivot.x + b * part->pivot.y + c * part->pivot.z;
    a = mtx->mf[0][1];
    b = mtx->mf[1][1];
    c = mtx->mf[2][1];
    mtx->mf[3][1] -= a * part->pivot.x + b * part->pivot.y + c * part->pivot.z;
    a = mtx->mf[0][2];
    b = mtx->mf[1][2];
    c = mtx->mf[2][2];
    mtx->mf[3][2] -= a * part->pivot.x + b * part->pivot.y + c * part->pivot.z;
}
