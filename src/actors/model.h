#ifndef ACTORS_MODEL_H
#define ACTORS_MODEL_H

/* Models: picking and advancing an animation, and drawing a model part by part. (docs/PLAYER.md, docs/NPCS.md)
 * What src/actors/model.c gives the others, declared once for every file that uses it. */

#include "common.h"

void SetAnimation(ActorTransform* actor, s32 nextAnim, s32 nextFramerate, s32 afterAnim, s32 afterFramerate, u16 flags);
void ApplyRootMotion(ActorTransform* actor, AnimEntry* anim, f32 scale);
/* DrawModel's flags: what of the root part's keys is left out of the picture, since the actor's place already has it */
#define DRAW_WITHOUT_ROOT_XZ  0x1
#define DRAW_WITHOUT_ROOT_Y   0x2   /* no caller sets it */
void DrawModel(s32 flags, ActorTransform* actor, AnimEntry* anim, Mtx* mtxList);
void DrawModelPart(MtxF* parent, Vec3f scale, s32 flags, s32 index, s32 frame, s32 frames, AnimEntry* anim, ModelPart* parts, Mtx* mtxBuf);   /* draw one part and its children (recursive) */
void AdvanceAnimation(s32 framerate, ActorTransform* model, AnimEntry* anim);
void ApplyPivotOffset(MtxF* mtx, ModelPart* part);

/* The state src/actors/model.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern Vec3f gPartPositions[4];   /* recorded part positions: 4 fill the space to gPartPositionCount */
extern s32 gPartPositionCount;
extern MtxF gBillboardMtx;

#endif
