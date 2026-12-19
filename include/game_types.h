/* The types every system uses: vectors, matrices, colours, a block of the ROM. The types of one system are in its own
 * folder, in a file whose name ends in _types.h: src/actors/actor_types.h, src/world/world_types.h and the others that
 * common.h lists. A type that one module alone uses is in that module's header.
 *
 * Many of these types began as those of the Quest 64 decompilations (Mallos31/Quest, revision 401fe0e, and vbhayden's
 * scratches) and were checked and completed against this game's code (CREDITS.md). Names, sizes and comments are this
 * game's; where Quest 64's record differs, the comment says so.
 *
 * In all of these files, a member called unk... is one whose use was not found: no code reads it, though some are cleared
 * or copied along with the rest. In the records of the game's data it is 0 everywhere, but for SpellDef.unk3E
 * (docs/SPELLS.md). */
#ifndef _GAME_TYPES_H_
#define _GAME_TYPES_H_
#include <ultra64.h>
#include <os_internal.h>

typedef struct Vec3f {
  union {
    struct {
      f32 x;
      f32 y;
      f32 z;
    };
    f32 f[3];
  };
} Vec3f;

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

typedef struct {
    u8* start;              /* ROM */
    u8* end;
} RomRange;                 /* a block of ROM to DMA (dma_write(start, ram, end - start)) */

#endif
