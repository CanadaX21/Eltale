#ifndef WORLD_COLLISION_H
#define WORLD_COLLISION_H

/* Floors and walls, as everything that moves or stands asks for them, and the doors: which one Brian has walked into
 * and where it leads. (docs/MOVEMENT.md)
 * What src/world/collision.c gives the others, declared once for every file that uses it. */

#include "common.h"

/* PollWorldCollision's flags. The low bits choose the walls the sample is pushed out of first; the whole value is also
   the face mask (FACE_ in world/world_types.h): a face counts if it shares a bit with it. So the movement mask's
   COLLISION_ACTOR_WALLS bit also takes the FACE_FOR_MOVEMENT faces, which no other poll sees, and the camera mask's
   COLLISION_CAMERA_WALLS bit (bit 1) takes any face whose camera setup (FACE_CAMERA_SETUP_OF) is odd. */
#define COLLISION_ACTOR_WALLS   0x0001   /* push out of the submap's actor walls (gWallNavmeshActors) */
#define COLLISION_CAMERA_WALLS  0x0002   /* else push out of its camera walls (gWallNavmeshCamera) */
#define POLL_MASK_OBJECTS  (FACE_FOR_ACTORS | FACE_FOR_ALL)          /* 0xA00: no walls: placements, shadows,
                                                                    objects, spells, the battle ring; Brian through a
                                                                    door or picking up an item; an enemy's move when
                                                                    idle or not a ground monster */
#define POLL_MASK_MOVE     (POLL_MASK_OBJECTS | COLLISION_ACTOR_WALLS) /* 0xA01: a step: Brian's, an NPC's, an
                                                                    acting ground enemy's; an enemy's spawn */
#define POLL_MASK_CAMERA   (FACE_FOR_CAMERA | FACE_FOR_ALL | COLLISION_CAMERA_WALLS)   /* 0x602: the camera */
#define POLL_NO_FLOOR      0x8000   /* CollisionPollingResult.flags while no face is found: y is the sample's */

void PollWorldCollision(f32 sample_x, f32 sample_y, f32 sample_z, u16 flags, CollisionPollingResult* result);   /* floor poll (collision.c): result->x carries the mover's radius in */
s32 PollModelInstance(f32 sample_x, f32 sample_z, u16 face_mask, u16 model_index, CollisionPollingResult* result);
s32 PollModelFaces(f32 x, f32 z, f32 scale, u16 face_mask, ModelGeometry* geometry, CollisionPollingResult* result);
s32 EdgeCrossesRight(f32 x, f32 z, f32 ax, f32 az, f32 bx, f32 bz);
s32 PushOutOfWallSegment(f32* x, f32* z, f32 radius, f32 ax, f32 az, f32 bx, f32 bz);
s32 PushOutOfWalls(f32 actor_x, f32 actor_z, NavMeshData* navmesh, CollisionPollingResult* result);
s32 CheckDoorTriggers(f32 x, f32 z, f32 yaw);   /* walked into a door (collision.c) */
s32 IsAngleWithin22(f32 angle);
s32 CheckDoorKeyItem(MapDoor* door);
void SetDoorWarp(MapDoor* door);

/* The state src/world/collision.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern f32 gCollisionRadius;   /* collision radius (Quest D_80085340) */
extern s32 D_800842F4;   /* unreferenced (at least two variables before gPendingWarp; */
extern s32 D_800842F8;   /* unreferenced  0x800842FC may be padding) */
extern PendingWarp gPendingWarp;   /* the change of place under way: map, submap, entrance, the door. In this unit's
                                     .bss; set by the doors (SetDoorWarp), the Return and Exit spells, the Wings,
                                     the new game and scenes (entrance -1), Brian's defeat (the saved place:
                                     BrianState_KnockedDown) and RespawnAtSavePoint (its entrance); read by the
                                     field loop, Brian's departure and arrival, LoadMap and the camera */
extern u16* gWarpDoorDest;   /* the destination triple of the door last used */
extern Coordinates2D gDoorOffset;

#endif
