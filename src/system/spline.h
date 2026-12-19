#ifndef SYSTEM_SPLINE_H
#define SYSTEM_SPLINE_H

/* Curves: reading a point between the stored keys of an animation or a camera's path. (docs/PLAYER.md)
 * What src/system/spline.c gives the others, declared once for every file that uses it. */

#include "common.h"

void SampleSpline(ModelPart* part, ModelKey* key, s32 frame);   /* key: x, y, z, then three angles in degrees */
void HermiteBasis(f32 t, f32 *h00, f32 *h01, f32 *h10, f32 *h11);

#endif
