#ifndef WORLD_WORLD_TYPES_H
#define WORLD_WORLD_TYPES_H

/* The types of a map: its rooms and doors, its models, its floors and walls, the chests, spirits and signs in it, and the
 * header that holds them all. (docs/MAPS.md, docs/MOVEMENT.md) */

#include "game_types.h"
#include "actors/actor_types.h"
#include "battle/battle_types.h"
#include "graphics/graphics_types.h"

/* ==== A room, its doors, and the way from one to another (docs/MAPS.md) ==== */
typedef struct {
    f32 x;
    f32 z;
    f32 angle;
    f32 halfWidth;
    f32 halfDepth;
    u16 flags;          /* DOOR_ (below the struct) */
    u16 keyItem;        /* the item DOOR_NEEDS_ITEM / DOOR_REFUSES_ITEM test */
    char unk18[2];      /* 0 in every record; no code reads it. Alignment does not explain it: purpose unknown */
    u16 model;          /* the door's model (index into gMapModels), copied to gPendingWarp.door when used. A DOOR_PASSAGE has none to move:
                           the number it holds is copied and not used */
        char unk1C[2];      /* no code reads it. Set on 89 of the 538 doors, 86 of them passages. Read as one u16 it equals model on 67, and on
                           21 of the other 22 it is the model of another door of the map: probably a model number too (inferred) */
    u16 dest[3];        /* 0x1E: map, submap and entrance the door leads to (SetDoorWarp) */
} MapDoor;              /* a door / warp trigger, 0x24 (gSubmapHeader->doors[]): a box of half size
                          halfWidth x halfDepth at (x, z), turned by angle (the way Brian must face) */

/* MapDoor.flags; gPendingWarp.doorFlags takes them when Brian walks into the door, then gArrivalFlags on the other side: the door he left
   by also says how he comes in. Bits 8-11 are the door's kind: what he does at it (StartBrianDeparture) and how he comes in (SpawnBrian).
   It is one of the four below, or none, on two doors that both have DOOR_LEAVE_STANDING: without it no countdown would start */
#define DOOR_KIND_OF(flags)   (((flags) >> 8) & 0xF)   /* the kind's number, as the code switches on it. SpawnBrian reads three bits of it */
#define DOOR_PASSAGE          0x100  /* an open way, no door moves: he walks on, and walks in on the other side */
#define DOOR_THROUGH          0x200  /* he opens a hinged door and walks through it, and comes out through the one that the other side's
                                        entrance names (MapEntrance.doorModel) */
#define DOOR_SWINGS           0x300  /* the door swings open, away from him, while he stays before it. On the other side he walks in (the door
                                        was meant to move there too, and does not: the BUG in SpawnBrian) */
#define DOOR_SLIDES           0x400  /* the model (a rock, a wall, a bookcase) slides 12 units aside while he stands, and he walks in */
#define DOOR_PULL             0x01   /* with DOOR_THROUGH: the leaf opens toward Brian, and he pulls it (BRIAN_ANIM_DOOR_PULL, gDoorAnimPull);
                                        without it he pushes. A leaf always turns to the same side of its model, so the bit says from which
                                        side he comes: on the 177 doors that have it the trigger's angle is the model's own, on the other 178
                                        the opposite */
#define DOOR_ANY_FACING       0x02   /* the trigger works whichever way Brian faces (CheckDoorTriggers) */
#define DOOR_LEAVE_STANDING   0x04   /* Brian stands instead of leaving by the kind (StartBrianDeparture); the place changes after 19 frames
                                        (gModeCountdown), before his state's 30 run out */
#define DOOR_ARRIVE_STANDING  0x08   /* Brian stands 15 frames instead of arriving by the kind (SpawnBrian) */
#define DOOR_NEEDS_ITEM       0x10   /* opens only with keyItem in the inventory (CheckDoorKeyItem) */
#define DOOR_REFUSES_ITEM     0x20   /* opens only without keyItem in the inventory (CheckDoorKeyItem) */
#define WARP_ARRIVAL          (DOOR_PASSAGE | DOOR_ARRIVE_STANDING)   /* how a warp sets Brian down (gArrivalFlags: the Wings, Return, Exit, a
                                        defeat, a new game, the ending's scenes) */
typedef struct {
    f32 x;
    f32 z;
    f32 yrot;
    char unkC[2];                /* { 2, 1 } in 436 entrances, { 2, 0 } in the other 106; no code reads it */
    u16 doorModel;               /* copied to gEntranceDoorModel */
    char unk10[4];               /* 0 in every record; no code reads it. Alignment does not explain it: purpose unknown */
} MapEntrance;              /* 0x14: where Brian appears when he enters a submap (gSubmapHeader->entrances[gPendingWarp.entrance]) */

typedef struct {
    u16 modelSet;               /* this submap's model set (gMapHeader->modelSets[]) */
    u16 light;               /* its light record (gMapHeader->lights[]) */
    MapDoor* doors;
    s32 doorCount;          /* doors[] */
    MapEntrance* entrances;      /* entrances */
    u16 entranceCount;      /* how many entrances it has. No code reads it: a door's dest is not checked against it */
    u16 area;               /* the area: its NPC blob (LoadNPCArea) and its monster set (LoadMonsterSet) */
    u16 flags;              /* SUBMAP_ (below the struct); copied to gSubmapFlags */
} Submap;                 /* a submap, 0x18 (gMapHeader->submaps[], gSubmapHeader) */

/* Submap.flags (gSubmapFlags) */
#define SUBMAP_ENCOUNTERS     0x1  /* random encounters (FieldLoop, InitEncounters) and the area's monster set
                                      (ResetEnemies: LoadMonsterSet); no NPCs are set up (SetupNPCs); the walking that trains agility counts
                                      800 units, not 1500 (UpdateBrianGrowth) */
#define SUBMAP_FLOOR_CAMERAS  0x2  /* the camera setup follows the floor Brian stands on (its floor flags' bits 1-3), and
                                      L does not cycle the setups (UpdateCamera) */
#define SUBMAP_NO_RETURN      0x4  /* the Return spell and the Wings do nothing here (SpellEffect_Return,
                                      CheckIfTeleportPossible) */
#define SUBMAP_NO_EXIT        0x8  /* the Exit spell does nothing here, and the compass is not drawn (SpellEffect_Exit,
                                      DrawHUD) */
typedef struct {
    s32 map;
    s32 submap;
    s32 entrance;
    u16 doorFlags;           /* the door's flags (MapDoor.flags, DOOR_): how Brian leaves (StartBrianDeparture, read
                                with lhu); SpawnBrian reads them again from gArrivalFlags for his arrival */
    char unkE[2];
    s32 door;          /* the door: index into gMapModels */
    f32 yaw;          /* the door's angle (SetDoorWarp): the way Brian faces as he leaves through it */
} PendingWarp;


typedef struct {
    s32 timer;
    s32 state;
    s32 frame;
    s32 doorFlags;
    void* model;     /* the door's model (its ModelTransform: StartDoorAnimation; FindDoorAnim matches it) */
    f32 xSlideOffset;
    f32 yRotation;
} DoorAnimData;

/* ==== What stands in a room: the placed models (docs/MAPS.md) ==== */
/* ModelTransform.flags: a placed model's kind and roles. The map file holds the records and the game writes into
   them: LoadMap (the floor drop, a prop's angle, the timers), SortMapModels (the water surfaces' places),
   DrawMapFrame (a path model's frame), the flames and the dust (their counters in index). */
#define MODEL_KIND         0x00FF  /* the kind (MODEL_KIND_, below); for a path model its current frame instead,
                                      which LoadMap and PollModelInstance still read as a kind (in the shipped
                                      data to no effect: no path model has faces, and at frame 16, taken for a
                                      prop at a room load, its angle and row are 0 or its map has one room) */
#define MODEL_ARG          0x0F00  /* bits 8-11: with MODEL_PATH the path (gMapModelPaths), with MODEL_SOUND the
                                      sound (gMusicSourceSounds); otherwise only bit 8 is read (MODEL_DOOR). No code
                                      reads 0x400, which 113 models carry: the houses, towers, halls and ships with
                                      a doorway cut in them (by their pictures), every one that has their 43 shapes */
#define MODEL_ARG_SHIFT    8
#define MODEL_DOOR         0x0100  /* without MODEL_PATH: a door's model, which DrawMapFrame moves and turns by the
                                      door's running animation (FindDoorAnim; in the first list only) */
#define MODEL_SOUND        0x1000  /* a looping sound source: SortMapModels finds the nearest within 600 units of
                                      Brian and DrawMapFrame plays it (PlaySoundNow, full within 200, fading
                                      out to 600), or stops slot 4 when none is left; its sound in MODEL_ARG */
#define MODEL_PATH         0x2000  /* follows a path (MODEL_ARG) in each frame it is in the first list, and counts as
                                      kind 0 there; MODEL_KIND holds the path's current frame */
#define MODEL_ON_PATH(path)        (MODEL_PATH | (path) << MODEL_ARG_SHIFT)     /* with the path's row in gMapModelPaths */
#define MODEL_SOUND_SOURCE(sound)  (MODEL_SOUND | (sound) << MODEL_ARG_SHIFT)   /* with the sound's row in gMusicSourceSounds */
#define MODEL_LATE         0x4000  /* drawn in the second list, after the first */
#define MODEL_ON_FLOOR     0x8000  /* set onto the floor at each room load (y from the objects' poll) */
/* the kinds (flags & MODEL_KIND; SortMapModels sorts by them). PollModelInstance takes a floor only from a kind
   below MODEL_KIND_PROP; kinds 4-7 and 9-0x0F collide but no list draws them. */
#define MODEL_KIND_DRAWN        0x00  /* drawn (the first list, or the late one) */
#define MODEL_KIND_WATER        0x01  /* 1-3: a water surface, swaying about a rest place (gWaterRests) by the first, second or third
                                           of the sway tables' sets (gWaterSwaySpeeds); drawn in the translucent list */
#define MODEL_KIND_WATER_2      0x02
#define MODEL_KIND_WATER_3      0x03
#define MODEL_KIND_DRAWN_8      0x08  /* drawn as kind 0 */
#define MODEL_KIND_PROP         0x10  /* a prop: solid to the movers (gPropsNear), drawn facing the camera by
                                           DrawMapProps; index is its prop type (gMapHeader->propGfx), and its
                                           angle becomes its row of gPropFloorNormals at the load */
#define MODEL_KIND_FLAME_0      0x11  /* a flame of look 0, drawn facing the camera (DrawFlames: kind - 0x11 picks
                                           the look); index is its frame counter */
#define MODEL_KIND_FLAME_1      0x12  /* a flame of look 1 */
#define MODEL_KIND_SCROLLING    0x40  /* 0x40-0x45: a translucent scrolling texture, kind - 0x40 its texture
                                           (DrawMapTranslucent' five: a 0x45 passes SortMapModels' test and
                                           reads past them) */
#define MODEL_KIND_SCROLLING_1  0x41
#define MODEL_KIND_SCROLLING_2  0x42
#define MODEL_KIND_SCROLLING_3  0x43
#define MODEL_KIND_SCROLLING_4  0x44
#define MODEL_KIND_TRANSLUCENT   0x7F  /* drawn at its own angle in DrawMapTranslucent's translucent pass (the map's
                                           gPropAlpha), in the list the kinds of water share; the list's models
                                           set their own render mode, translucent without depth write in all but
                                           three of the data's */
#define MODEL_KIND_TRANSLUCENT_80 0x80 /* as 0x7F; no shipped model has it */
#define MODEL_KIND_SMOKE        0x81  /* a source of smoke, with no picture of its own (UpdateSmokeSource) */
#define MODEL_KIND_SPINNING     0x82  /* a spinning prop (AddSpinningProp) */
#define MODEL_KIND_DUST_PUFFS   0x83  /* puffs of dust, eight frames then a pause of 60 to 120 (UpdateDustEmitter;
                                           index its counter; its angle used as radians); no shipped model
                                           has it */
#define MODEL_KIND_DUST_TIMER   0x84  /* one dust every 150 to 299 frames (TickDustEmitter; index its countdown);
                                           no shipped model has it */
typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 angle;        /* degrees; a prop's (MODEL_KIND_PROP) is replaced at the load by its gPropFloorNormals row;
                         a dust emitter's (MODEL_KIND_DUST_PUFFS) is used as radians */
    f32 model_scale;
    s16 index;        /* 0x14: the geometry (gMapGeometry[index]) of the kinds drawn from it; a prop's type
                         (gMapHeader->propGfx); a flame's frame counter; the dust kinds' counters; not read for
                         a source of smoke */
    u16 flags;        /* 0x16: MODEL_ (above) */
} ModelTransform;                   /* 0x18: a placed map model (gMapModels[]; doors use x/z/angle, BrianWalkThroughDoor) */

typedef struct {
    u16 transform_count;    /* placed models at 0x18 */
    u16 model_count;        /* 0x02: untiled models, indices at non_tiled */
    s16 tile_columns;       /* 0x04 */
    s16 tile_rows;          /* 0x06 */
    f32 min_x;              /* 0x08 */
    f32 min_z;              /* 0x0C */
    f32 tile_w;             /* 0x10 (Quest: aabb_max_x) */
    f32 tile_d;             /* 0x14 (Quest: aabb_max_z) */
    ModelTransform* transforms;  /* 0x18 (Quest: x18_vertices); gMapModels */
    u16* tile_offsets;      /* 0x1C (Quest: vertex_pairs) */
    u16* wall_defs;         /* 0x20 */
    u16* non_tiled;         /* 0x24 */
    u16 tileRange;         /* 0x28: TILES_ (below) */
    u16 unk2A;
} MapModelData;             /* names from vbhayden's Quest 64 scratches */

/* MapModelData.tileRange: whether the set's models lie in tiles, and how many tiles round the camera's DrawMapFrame draws (gTileOffsets0 to 4) */
#define TILES_NONE  0   /* not divided: every model of the set's one list */
#define TILES_157   1
#define TILES_89    2
#define TILES_9     3   /* no shipped set */
#define TILES_21    4
typedef struct {
    s32 active;             /* 0 = free; copied from the same prop last frame, else 1 */
    f32 x;
    f32 y;
    f32 z;
    f32 angle;              /* the model's placed angle, degrees (ModelTransform.angle) */
    f32 spin;               /* radians: a random multiple of pi / 4 at first, minus pi / 200 a frame */
    ModelTransform* prop;   /* matched against the previous frame's records */
} SpinningProp;              /* a spinning prop: gSpinningProps1 / gSpinningProps0, one per frame (AddSpinningProp) */

typedef struct {
    Gfx* setup;             /* drawn once before the first visible prop of this type */
    Gfx* model;             /* drawn for each visible prop */
} MapPropGfx;               /* per prop type (DrawMapProps) */

/* ==== Floors and walls (docs/MOVEMENT.md) ==== */
typedef struct {
    s16 a;                          /* vertex indices */
    s16 b;
    s16 c;
    u16 flags;                      /* FACE_ (below): which polls see the face, its camera setup and floor kind;
                                       returned in CollisionPollingResult.flags */
    f32 nx;                         /* the face's plane normal */
    f32 ny;
    f32 nz;
} GeometryFace;                     /* 0x14 */

/* GeometryFace.flags. A poll's mask (its flags, src/world/collision.h) is tested against the whole value: the face
   counts if they share a bit. The first face whose triangle holds the sample's x and z wins (PollModelFaces); its
   flags become the poll's result and, for Brian and the enemies, their ActorTransform.floorFlags. */
#define FACE_FOR_MOVEMENT   0x0001   /* seen only by the movement polls (POLL_MASK_MOVE: the steps of Brian, the
                                       NPCs and the acting ground enemies); shadows, objects and the camera ignore
                                       them. In the data: steep banks between floor levels, flat tops, and vertical
                                       faces with no area in x and z (taken only at a vertex) */
#define FACE_CAMERA_SETUP(setup)    ((setup) << 1)         /* a face's camera setup and its floor kind, as its flags hold them */
#define FACE_FLOOR_KIND(kind)       ((kind) << 6)
#define FACE_CAMERA_SETUP_OF(flags) (((flags) >> 1) & 7)   /* bits 1-3: an index into the submap's camera setups
                                       (gCameraSetups), taken from Brian's floor when he arrives (InitRoomCamera)
                                       and, in a submap flagged SUBMAP_FLOOR_CAMERAS, while he walks (outside
                                       battle, the camera not scripted); not checked against the setup count. Bit 1
                                       is also COLLISION_CAMERA_WALLS: the camera's poll sees an odd setup's face */
#define FACE_FLOOR_KIND_OF(flags)   (((flags) >> 6) & 7)   /* bits 6-8: the floor's effect on Brian (ApplyFloorEffect,
                                       FLOOR_KIND_); no face in the original's data has one */
#define FACE_FOR_ALL        0x0200   /* seen by every poll: actors, objects, shadows and the camera */
#define FACE_FOR_CAMERA     0x0400   /* seen by the camera's poll only */
#define FACE_FOR_ACTORS     0x0800   /* seen by the actors' and objects' polls, not the camera's */
/* the floor kinds: what ApplyFloorEffect does while Brian stands on the face */
#define FLOOR_KIND_NONE      0
#define FLOOR_KIND_DAMAGE    1   /* DamageBrian(1, 4, Brian) when PlayerState.floorTimer is 0, then the timer counts
                                    down from 0xFFFF; it is reset only when Brian is placed, so the floor hits on his
                                    first frame on it, then only after 65,536 frames there. ApplyFloorEffect runs in
                                    states 0-2 only (BrianFieldMovement) */
#define FLOOR_KIND_DOWNHILL  2   /* each frame Brian's position and speed move by twice the floor normal's x and z:
                                    down the slope (after MoveBrian: the walls check it in the next frame's step) */
typedef struct {
    s16 x;
    s16 y;
    s16 z;
    u16 unk6;               /* 0 in every vertex; no code reads it. Alignment does not explain it: purpose unknown */
} GeometryVertex;                   /* 8 bytes */

typedef struct {
    s16 x_min;              /* x_min to z_max: the faces' extent. PollModelFaces looks at no face for a point outside
                               x_min..x_max, z_min..z_max, so a moved vertex needs them moved too */
    s16 x_max;
    s16 y_min;
    s16 y_max;
    s16 z_min;
    s16 z_max;
    s32 unkC;               /* 0 in every model; no code reads it. Alignment does not explain it: purpose unknown */
    Gfx* dl;                /* 0x10: the model's display list */
    GeometryFace* faces;
    u16 face_count;
    u16 unk1A;              /* 0 in every model; no code reads it. Alignment alone would leave this gap */
    GeometryVertex* vertices;
} ModelGeometry;                    /* 0x20: gMapGeometry[ModelTransform.index] (names from vbhayden's Quest 64 scratches) */

typedef struct {
    f32 x;
    f32 z;
} VertexData;

typedef struct {
    s32 index;  /* first wall index in NavMeshData.indices */
    s32 count;  /* number of walls */
} VertexGroup;

typedef struct {
    VertexData* vertices;
    s32* indices;
    VertexGroup* groups;
    s32 group_count;
} NavMeshData;

typedef struct {
    f32 x;     /* in: the mover's radius, which only the walls use (gCollisionRadius); out: the place's x, pushed out
                  of the walls */
    f32 y;
    f32 z;
    f32 sn_x;  /* surface normal */
    f32 sn_y;
    f32 sn_z;
    u16 flags;  /* 0x18 */
} CollisionPollingResult;

/* ==== Things to find: chests, spirits, signs (docs/MAPS.md) ==== */
typedef struct {
    ActorTransform transform;
    s32 unk68;                   /* no code reads or writes it, and alignment does not explain it: purpose unknown */
} MapObject;                     /* 0x6C: a map object drawn by DrawMapObjects */

typedef struct {
    f32 x;                          /* 0x00 */
    f32 z;
    f32 yrot;
    f32 useX;                       /* -> transform.rootMoveX: the use point (FindMapObjectInFront: Brian within 300 of it, squared) */
    f32 useZ;                      /* -> transform.rootMoveZ */
    f32 useYaw;                      /* -> transform.yspeed: the facing Brian needs, meant within 45 degrees (FindMapObjectInFront's
                                       test wraps by pi: unless it is 0 a band facing away passes too, its BUG), and the use box's angle */
    f32 useHalfWidth;                      /* -> transform.xspeed: the use box's half width; zspeed its half depth */
    f32 useHalfDepth;                      /* -> transform.zspeed */
    u8 openedFlagId;                       /* 0x20: -> transform.floorFlags, the id of its opened flag; IsMapObjectOpened picks the animation
                                       from it */
    u8 item;                       /* -> transform.modelID: the item Brian takes when he opens it (UpdateBrian) */
    char unk22[2];
} MapObjRec;                        /* 0x24: one placed object of a submap (SpawnMapObjects) */

typedef struct {
    u16 count;
    MapObjRec* recs;
} MapObjList;                       /* per submap */

typedef struct {
    s32 map;
    MapObjList* submaps;
} MapObjTable;                      /* a row of gMapObjectTable: the maps that place these objects */

typedef struct {
    f32 x;
    f32 y;
    f32 z;
    f32 randomOffset;
    u16 pickedUp;
    s16 animTimer;
    u8 flag;                        /* 0x14: its found flag (SetSpiritFound) */
    char unk15[0x3];
} Spirit;

typedef struct {
    f32 x;
    f32 z;                          /* stored negated: the spirit's z is -z */
    u8 flag;                        /* its collected flag (IsSpiritFound) */
} SpiritSpot;                     /* 0xC: one spirit spot */

typedef struct {
    u16 map;
    u16 submap;
    u16 count;
    SpiritSpot* spots;
} SubmapSpirits;                      /* 0xC: the spirit spots of one submap (43 at gSubmapSpiritTable) */

typedef struct {
    u16 frames;                     /* the particle's frames left (Dust.frames): DrawDust counts it down before
                                       DrawSpiritSparkle runs, so bit 0, which picks the colour from
                                       gSparkleEnvColors, alternates each frame */
    char unk2[0x16];                /* Dust's flags to dustDL: how the particle is drawn */
    f32 x;                          /* 0x18 */
    f32 y;
    f32 z;
    char unk24[0xC];                /* Dust's roll, scaleX and scaleY */
    f32 velX;                       /* 0x30 */
    f32 velY;
    f32 velZ;
    u8 phase;                       /* 0x3C: wobble angle, 64 steps per turn */
} SpiritSparkle;                 /* a spirit's sparkle: its Dust particle as DrawSpiritSparkle, the update
                                     UpdateSpiritSparkles' template names, reads it */

typedef struct {
    s32 map;
    s32 submap;
    f32 x;
    f32 z;
    f32 yaw;                        /* 0x10 */
    f32 radius;                     /* 0x14: talk range */
    s32 flags;                      /* 0x18: SIGN_ */
    u16 name;                       /* 0x1C: its name, an offset from gDialogueSignsRom (LoadSignText: 0x20 bytes) */
    u16 text;                       /* 0x1E: its text, an offset from gDialogueSignsRom (0x200 bytes; SignText reads both) */
} SignObject;                   /* 0x20; 38 of them at gSigns */

/* SignObject.flags */
#define SIGN_ANY_SIDE  0x1  /* can be read from any side, not only from its front (FindSignTarget); no sign has it */
#define SIGN_NO_POSE   0x2  /* Brian does not take the reading pose: BRIAN_ANIM_NO_TARGET instead of SIGN_START, and no
                               SIGN_END after the message (UpdateBrian, PLAYER_SIGN_NO_POSE); one sign has it, a
                               signpost on map 28 */
typedef struct {
    SignObject* sign;
    f32 angle;                      /* Brian's yaw minus the direction to the sign, set when found (SignRef.readYaw) */
    s32 unk8;                       /* LoadRoomSigns sets it to 0; nothing reads it */
} SignSlot;                     /* 0xC: a sign in the room (gRoomSigns); LoadSignText reads it as a SignRef */

typedef struct {
    char unk0[0x1C];                     /* SignObject's map to flags */
    u16 nameOffset;                      /* offset into gDialogueSignsRom of the 0x20 bytes for gSpeakerName */
    u16 textOffset;                      /* offset of the 0x200 bytes for gTextBuffer */
} SignText;                       /* a SignObject as LoadSignText reads it: its name and text offsets */

typedef struct {
    SignText* text;
    f32 readYaw;
} SignRef;                        /* a SignSlot as LoadSignText reads it (UpdateBrian passes gSignTarget): text is
                                     SignSlot.sign seen as a SignText, readYaw is SignSlot.angle */

/* ==== The map header, which holds all of these (docs/MAPS.md) ==== */
/* the camera setups of one submap: InitRoomCamera (camera.c) reads gMapHeader->cameras[gCurrentSubmap] */
typedef struct MapCameras {
    CameraSetup* setups;
    u16 count;
} MapCameras;                           /* 8 bytes: a submap's camera table (sMapData +0x24, one per submap) */

typedef struct map_data_s{
    u16 flags;               /* MAP_ (below the struct); copied to gMapFlags */
    char unk2[2];
    u8* romStart;               /* the map's ROM block */
    u8* romEnd;               /* its end */
    void* ram;             /* the RAM it loads to */
    ModelGeometry* geometry;   /* geometry table (gMapGeometry) */
    MapModelData* modelSets;    /* model sets (gMapModelData) */
    Submap* submaps;       /* submaps (gSubmapHeader) */
    MapLight* lights;        /* light records (gSubmapLight) */
    MapPropGfx* propGfx;      /* prop display lists by type */
    struct MapCameras* cameras; /* the submaps' camera setups, one MapCameras each (above;
                                 InitRoomCamera); NULL = none */
    NavMeshData* cameraNavmesh;              /* wall navmesh, camera (gWallNavmeshCamera) */
    NavMeshData* actorNavmesh;              /* wall navmesh, actors (gWallNavmeshActors) */
    EncounterZoneList* encounters; /* the submaps' encounter zones, one EncounterZoneList (8 bytes) each */
    struct EncounterSet* encounterSets; /* the submaps' encounter sets, one EncounterSet each (src/battle/battle_types.h) */
    sMapList* npcList;      /* the NPC records and their count (SetupNPCs) */
    s32 regionBlock;        /* the region block loaded with the map (gRegionBlocks[]) */
    char unk40[4];          /* the last byte is the number of submaps the data gives the map; no code reads it */
} sMapData;                  /* 0x44: a map's header (gMapTable[map]; the current one is gMapHeader) */

#define MAP_COUNT 36   /* the maps: gMapTable and the tables a map number indexes (gBattleCameraMapAdjust,
                          gPropAlpha) */
/* sMapData.flags (gMapFlags): the kind of place. gMapTable gives 0x1 to maps 0, 1, 4, 6 and 8, 0x2 to maps 13 to 25,
   0x4 to maps 2, 3, 5, 7 and 9 to 12, 0x8 to maps 26 to 35; the names say what each holds and what the code does
   with it */
#define MAP_IS_TOWN       0x01  /* a town: time passes (UpdateTimeOfDay); leaving it for a MAP_IS_FIELD sets the Return
                                point (LoadMap); the compass is drawn */
#define MAP_IS_INTERIOR   0x02  /* buildings and rooms: LoadMap also loads the interiors' shared block; the Wings do
                                nothing here */
#define MAP_IS_FIELD      0x04  /* the open land: time passes, the Return spell works only where the flags are exactly
                                MAP_IS_FIELD, the compass is drawn */
#define MAP_IS_DUNGEON    0x08  /* entering it sets the Exit point (LoadMap); the Exit spell works here (but in maps 30
                                and 34), the Wings do not; the compass is drawn */
#define MAP_FOG_SKY    0x80  /* the screen behind the scene takes the fog colour, not black (StepLightAnim): map 0,
                                maps 26 to 29 and map 35 */

#endif
