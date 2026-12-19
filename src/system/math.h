#ifndef SYSTEM_MATH_H
#define SYSTEM_MATH_H

/* Random numbers, angles, matrices, and where a point of the world lies on the screen. (docs/VIEW.md)
 * What src/system/math.c gives the others, declared once for every file that uses it. */

#include "common.h"

u32 getRandomNumber(u32 range);
f32 calc_arctan_in_radians(f32 x);
void Normalize2D(f32* x, f32* z);
f32 Atan2(f32 y, f32 x);
void rotateCoordinatesByAngle(f32 angle, Coordinates2D* coordinates);   /* rotate a 2D point */
void BuildActorMatrix(MtxF *mtx, f32 xrot, f32 yrot, f32 zrot, f32 scale, f32 x, f32 y, f32 z);
void BuildActorMtx(Mtx* mtx, f32 xrot, f32 yrot, f32 zrot, f32 scale, f32 x, f32 y, f32 z);
void BuildRotationMatrix(MtxF *mtx, f32 xrot, f32 yrot, f32 zrot);   /* rotation matrix */
void BuildRotationMtx(Mtx* mtx, f32 xrot, f32 yrot, f32 zrot);
void BuildLookAtMatrix(MtxF *mtx, f32 x, f32 y, f32 z, f32 atX, f32 atY, f32 atZ);
void BuildLookAtMtx(Mtx* mtx, f32 x, f32 y, f32 z, f32 atX, f32 atY, f32 atZ);
void TransformVecByRows(MtxF* m, f32 x, f32 y, f32 z, f32* outX, f32* outY, f32* outZ);
void TransformVecByCols(MtxF* m, f32 x, f32 y, f32 z, f32* outX, f32* outY, f32* outZ);
void MatrixFromDirection(MtxF* mtx, f32 x, f32 y, f32 z);
void MtxFromDirection(Mtx* mtx, f32 x, f32 y, f32 z);
void BuildSRTMatrix(MtxF* mtx, f32 x, f32 y, f32 z, f32 rx, f32 ry, f32 rz, f32 sx, f32 sy, f32 sz);
void ScaleMatrix(MtxF* m, f32 x, f32 y, f32 z);
void MatrixMultiply(MtxF *a, MtxF *b, MtxF *out);
s32 WorldToScreen(f32 x, f32 y, f32 z, s32* screenX, s32* screenY);   /* world to screen; 0 = off screen */

/* The state src/system/math.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern MtxF gScratchMtxF;

/* The data src/system/math.c defines. */
extern u8 gBitMasks[8];   /* bit n of a flag byte (story and map object flags) */
extern u32 gRandomSeed;   /* the random seed (Quest D_8004D748) */

/* Constants defined by assembly: math.c's six doubles, which the build takes from your ROM; that file says why */
extern f64 gArctanHalfPi;   /* pi / 2: calc_arctan_in_radians, for an argument above 1 */
extern f64 gArctanMinusHalfPi;   /* -pi / 2: the same, below -1 */
extern f64 gAtan2HalfPi;   /* pi / 2: Atan2, x 0 and y not negative */
extern f64 gAtan2MinusHalfPi;   /* -pi / 2: Atan2, x 0 and y negative */
extern f64 gAtan2PiSubtracted;   /* pi: Atan2 subtracts it, x negative and y not positive */
extern f64 gAtan2PiAdded;   /* pi: Atan2 adds it, x negative and y positive */

#endif
