/* The maps' tables: every map's header (gMapTable), the region blocks, which tiles around the camera are drawn, the
 * animations of the doors and of the models that move, the flames, the dust, the skies, and how opaque each map's
 * water is. Data only: map.c reads it. (docs/MAPS.md, docs/EFFECTS.md) */
#include "common.h"
#include "world/map_tables.h"
#include "segment_symbols.h"
#include "maps.h"
#include "ids.h"
#include "map_format.h"

sMapData gMapTable[] = {   /* flags, ROM block, load address, then pointers into the map as loaded, encounters, encounterSets, NPC list, region block, unk40 */
    /*  0 MAP_MELRODE */
    { MAP_IS_TOWN | MAP_FOG_SKY, { 0, 0 }, map_00_ROM_START, map_00_ROM_END, map_00_VRAM,
             gMap00Geometry, gMap00ModelSets, gMap00Submaps, gMap00Lights,
             gMap00PropGfx, gMap00Cameras, gMap00CameraNavmesh, gMap00ActorNavmesh,
             0x0, 0x0, gMap00NpcList, 0, { 0, 0, 0, 5 } },
    /*  1 MAP_DONDORAN */
    { MAP_IS_TOWN, { 0, 0 }, map_01_ROM_START, map_01_ROM_END, map_01_VRAM,
             gMap01Geometry, gMap01ModelSets, gMap01Submaps, gMap01Lights,
             gMap01PropGfx, gMap01Cameras, gMap01CameraNavmesh, gMap01ActorNavmesh,
             0x0, 0x0, gMap01NpcList, 1, { 0, 0, 0, 1 } },
    /*  2 MAP_HOLY_PLAINS */
    { MAP_IS_FIELD, { 0, 0 }, map_02_ROM_START, map_02_ROM_END, map_02_VRAM,
             gMap02Geometry, gMap02ModelSets, gMap02Submaps, gMap02Lights,
             gMap02PropGfx, gMap02Cameras, gMap02CameraNavmesh, gMap02ActorNavmesh,
             gMap02EncounterZones, gMap02EncounterSets, NULL, 1, { 0, 0, 0, 1 } },
    /*  3 MAP_DONDORAN_FLATS */
    { MAP_IS_FIELD, { 0, 0 }, map_03_ROM_START, map_03_ROM_END, map_03_VRAM,
             gMap03Geometry, gMap03ModelSets, gMap03Submaps, gMap03Lights,
             gMap03PropGfx, gMap03Cameras, gMap03CameraNavmesh, gMap03ActorNavmesh,
             gMap03EncounterZones, gMap03EncounterSets, gMap03NpcList, 1, { 0, 0, 0, 2 } },
    /*  4 MAP_LARAPOOL */
    { MAP_IS_TOWN, { 0, 0 }, map_04_ROM_START, map_04_ROM_END, map_04_VRAM,
             gMap04Geometry, gMap04ModelSets, gMap04Submaps, gMap04Lights,
             gMap04PropGfx, gMap04Cameras, gMap04CameraNavmesh, gMap04ActorNavmesh,
             0x0, 0x0, gMap04NpcList, 2, { 0, 0, 0, 3 } },
    /*  5 MAP_WEST_CARMAGH */
    { MAP_IS_FIELD, { 0, 0 }, map_05_ROM_START, map_05_ROM_END, map_05_VRAM,
             gMap05Geometry, gMap05ModelSets, gMap05Submaps, gMap05Lights,
             gMap05PropGfx, gMap05Cameras, gMap05CameraNavmesh, gMap05ActorNavmesh,
             gMap05EncounterZones, gMap05EncounterSets, gMap05NpcList, 2, { 0, 0, 0, 2 } },
    /*  6 MAP_NORMOON */
    { MAP_IS_TOWN, { 0, 0 }, map_06_ROM_START, map_06_ROM_END, map_06_VRAM,
             gMap06Geometry, gMap06ModelSets, gMap06Submaps, gMap06Lights,
             gMap06PropGfx, gMap06Cameras, gMap06CameraNavmesh, gMap06ActorNavmesh,
             0x0, 0x0, gMap06NpcList, 2, { 0, 0, 0, 1 } },
    /*  7 MAP_EAST_LIMELIN */
    { MAP_IS_FIELD, { 0, 0 }, map_07_ROM_START, map_07_ROM_END, map_07_VRAM,
             gMap07Geometry, gMap07ModelSets, gMap07Submaps, gMap07Lights,
             gMap07PropGfx, gMap07Cameras, gMap07CameraNavmesh, gMap07ActorNavmesh,
             gMap07EncounterZones, gMap07EncounterSets, gMap07NpcList, 3, { 0, 0, 0, 2 } },
    /*  8 MAP_LIMELIN */
    { MAP_IS_TOWN, { 0, 0 }, map_08_ROM_START, map_08_ROM_END, map_08_VRAM,
             gMap08Geometry, gMap08ModelSets, gMap08Submaps, gMap08Lights,
             gMap08PropGfx, gMap08Cameras, gMap08CameraNavmesh, gMap08ActorNavmesh,
             0x0, 0x0, gMap08NpcList, 3, { 0, 0, 0, 2 } },
    /*  9 MAP_DINDOM_DRIES */
    { MAP_IS_FIELD, { 0, 0 }, map_09_ROM_START, map_09_ROM_END, map_09_VRAM,
             gMap09Geometry, gMap09ModelSets, gMap09Submaps, gMap09Lights,
             gMap09PropGfx, gMap09Cameras, gMap09CameraNavmesh, gMap09ActorNavmesh,
             gMap09EncounterZones, gMap09EncounterSets, NULL, 4, { 0, 0, 0, 1 } },
    /* 10 MAP_SHAMWOOD */
    { MAP_IS_FIELD, { 0, 0 }, map_10_ROM_START, map_10_ROM_END, map_10_VRAM,
             gMap10Geometry, gMap10ModelSets, gMap10Submaps, gMap10Lights,
             gMap10PropGfx, gMap10Cameras, gMap10CameraNavmesh, gMap10ActorNavmesh,
             0x0, 0x0, NULL, 4, { 0, 0, 0, 2 } },
    /* 11 MAP_BRANNOCH_AND_MOOR */
    { MAP_IS_FIELD, { 0, 0 }, map_11_ROM_START, map_11_ROM_END, map_11_VRAM,
             gMap11Geometry, gMap11ModelSets, gMap11Submaps, gMap11Lights,
             NULL, gMap11Cameras, gMap11CameraNavmesh, gMap11ActorNavmesh,
             gMap11EncounterZones, gMap11EncounterSets, gMap11NpcList, 4, { 0, 0, 0, 8 } },
    /* 12 MAP_ISLE_OF_SKYE */
    { MAP_IS_FIELD, { 0, 0 }, map_12_ROM_START, map_12_ROM_END, map_12_VRAM,
             gMap12Geometry, gMap12ModelSets, gMap12Submaps, gMap12Lights,
             gMap12PropGfx, gMap12Cameras, gMap12CameraNavmesh, gMap12ActorNavmesh,
             gMap12EncounterZones, gMap12EncounterSets, gMap12NpcList, 5, { 0, 0, 0, 3 } },
    /* 13 MAP_MELRODE_MONASTERY */
    { MAP_IS_INTERIOR, { 0, 0 }, map_13_ROM_START, map_13_ROM_END, map_13_VRAM,
             gMap13Geometry, gMap13ModelSets, gMap13Submaps, gMap13Lights,
             gMap13PropGfx, gMap13Cameras, gMap13CameraNavmesh, gMap13ActorNavmesh,
             0x0, 0x0, gMap13NpcList, 0, { 0, 0, 0, 18 } },
    /* 14 MAP_DONDORAN_CASTLE */
    { MAP_IS_INTERIOR, { 0, 0 }, map_14_ROM_START, map_14_ROM_END, map_14_VRAM,
             gMap14Geometry, gMap14ModelSets, gMap14Submaps, gMap14Lights,
             NULL, gMap14Cameras, gMap14CameraNavmesh, gMap14ActorNavmesh,
             0x0, 0x0, gMap14NpcList, 1, { 0, 0, 0, 16 } },
    /* 15 MAP_MELRODE_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_15_ROM_START, map_15_ROM_END, map_15_VRAM,
             gMap15Geometry, gMap15ModelSets, gMap15Submaps, gMap15Lights,
             gMap15PropGfx, gMap15Cameras, gMap15CameraNavmesh, gMap15ActorNavmesh,
             0x0, 0x0, gMap15NpcList, 0, { 0, 0, 0, 14 } },
    /* 16 MAP_DONDORAN_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_16_ROM_START, map_16_ROM_END, map_16_VRAM,
             gMap16Geometry, gMap16ModelSets, gMap16Submaps, gMap16Lights,
             gMap16PropGfx, gMap16Cameras, gMap16CameraNavmesh, gMap16ActorNavmesh,
             0x0, 0x0, gMap16NpcList, 1, { 0, 0, 0, 22 } },
    /* 17 MAP_LARAPOOL_INN */
    { MAP_IS_INTERIOR, { 0, 0 }, map_17_ROM_START, map_17_ROM_END, map_17_VRAM,
             gMap17Geometry, gMap17ModelSets, gMap17Submaps, gMap17Lights,
             gMap17PropGfx, gMap17Cameras, gMap17CameraNavmesh, gMap17ActorNavmesh,
             0x0, 0x0, gMap17NpcList, 2, { 0, 0, 0, 8 } },
    /* 18 MAP_LARAPOOL_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_18_ROM_START, map_18_ROM_END, map_18_VRAM,
             gMap18Geometry, gMap18ModelSets, gMap18Submaps, gMap18Lights,
             NULL, gMap18Cameras, gMap18CameraNavmesh, gMap18ActorNavmesh,
             0x0, 0x0, gMap18NpcList, 2, { 0, 0, 0, 8 } },
    /* 19 MAP_NORMOON_ROOMS */
    { MAP_IS_INTERIOR, { 0, 0 }, map_19_ROM_START, map_19_ROM_END, map_19_VRAM,
             gMap19Geometry, gMap19ModelSets, gMap19Submaps, gMap19Lights,
             NULL, gMap19Cameras, gMap19CameraNavmesh, gMap19ActorNavmesh,
             0x0, 0x0, NULL, 2, { 0, 0, 0, 4 } },
    /* 20 MAP_NORMOON_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_20_ROM_START, map_20_ROM_END, map_20_VRAM,
             gMap20Geometry, gMap20ModelSets, gMap20Submaps, gMap20Lights,
             gMap20PropGfx, gMap20Cameras, gMap20CameraNavmesh, gMap20ActorNavmesh,
             0x0, 0x0, gMap20NpcList, 2, { 0, 0, 0, 12 } },
    /* 21 MAP_LIMELIN_CASTLE */
    { MAP_IS_INTERIOR, { 0, 0 }, map_21_ROM_START, map_21_ROM_END, map_21_VRAM,
             gMap21Geometry, gMap21ModelSets, gMap21Submaps, gMap21Lights,
             NULL, gMap21Cameras, gMap21CameraNavmesh, gMap21ActorNavmesh,
             0x0, 0x0, gMap21NpcList, 3, { 0, 0, 0, 13 } },
    /* 22 MAP_LIMELIN_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_22_ROM_START, map_22_ROM_END, map_22_VRAM,
             gMap22Geometry, gMap22ModelSets, gMap22Submaps, gMap22Lights,
             gMap22PropGfx, gMap22Cameras, gMap22CameraNavmesh, gMap22ActorNavmesh,
             0x0, 0x0, gMap22NpcList, 3, { 0, 0, 0, 26 } },
    /* 23 MAP_GREENOCH_BRANNOCH_HOUSES */
    { MAP_IS_INTERIOR, { 0, 0 }, map_23_ROM_START, map_23_ROM_END, map_23_VRAM,
             gMap23Geometry, gMap23ModelSets, gMap23Submaps, gMap23Lights,
             gMap23PropGfx, gMap23Cameras, gMap23CameraNavmesh, gMap23ActorNavmesh,
             0x0, 0x0, gMap23NpcList, 4, { 0, 0, 0, 26 } },
    /* 24 MAP_SHAMWOOD_ROOMS */
    { MAP_IS_INTERIOR, { 0, 0 }, map_24_ROM_START, map_24_ROM_END, map_24_VRAM,
             gMap24Geometry, gMap24ModelSets, gMap24Submaps, gMap24Lights,
             NULL, gMap24Cameras, gMap24CameraNavmesh, gMap24ActorNavmesh,
             0x0, 0x0, gMap24NpcList, 4, { 0, 0, 0, 3 } },
    /* 25 MAP_SKYE_AND_SHIP_ROOMS */
    { MAP_IS_INTERIOR, { 0, 0 }, map_25_ROM_START, map_25_ROM_END, map_25_VRAM,
             gMap25Geometry, gMap25ModelSets, gMap25Submaps, gMap25Lights,
             gMap25PropGfx, gMap25Cameras, gMap25CameraNavmesh, gMap25ActorNavmesh,
             0x0, 0x0, gMap25NpcList, 5, { 0, 0, 0, 10 } },
    /* 26 MAP_BLUE_CAVE */
    { MAP_IS_DUNGEON | MAP_FOG_SKY, { 0, 0 }, map_26_ROM_START, map_26_ROM_END, map_26_VRAM,
             gMap26Geometry, gMap26ModelSets, gMap26Submaps, gMap26Lights,
             NULL, gMap26Cameras, gMap26CameraNavmesh, gMap26ActorNavmesh,
             gMap26EncounterZones, gMap26EncounterSets, gMap26NpcList, 0, { 0, 0, 0, 5 } },
    /* 27 MAP_CULL_HAZARD */
    { MAP_IS_DUNGEON | MAP_FOG_SKY, { 0, 0 }, map_27_ROM_START, map_27_ROM_END, map_27_VRAM,
             gMap27Geometry, gMap27ModelSets, gMap27Submaps, gMap27Lights,
             NULL, gMap27Cameras, gMap27CameraNavmesh, gMap27ActorNavmesh,
             gMap27EncounterZones, gMap27EncounterSets, NULL, 0, { 0, 0, 0, 1 } },
    /* 28 MAP_BARAGOON_TUNNEL */
    { MAP_IS_DUNGEON | MAP_FOG_SKY, { 0, 0 }, map_28_ROM_START, map_28_ROM_END, map_28_VRAM,
             gMap28Geometry, gMap28ModelSets, gMap28Submaps, gMap28Lights,
             NULL, gMap28Cameras, gMap28CameraNavmesh, gMap28ActorNavmesh,
             gMap28EncounterZones, gMap28EncounterSets, NULL, 0, { 0, 0, 0, 1 } },
    /* 29 MAP_BOIL_HOLE */
    { MAP_IS_DUNGEON | MAP_FOG_SKY, { 0, 0 }, map_29_ROM_START, map_29_ROM_END, map_29_VRAM,
             gMap29Geometry, gMap29ModelSets, gMap29Submaps, gMap29Lights,
             NULL, gMap29Cameras, gMap29CameraNavmesh, gMap29ActorNavmesh,
             gMap29EncounterZones, gMap29EncounterSets, NULL, 0, { 0, 0, 0, 1 } },
    /* 30 MAP_BRANNOCH_CASTLE */
    { MAP_IS_DUNGEON, { 0, 0 }, map_30_ROM_START, map_30_ROM_END, map_30_VRAM,
             gMap30Geometry, gMap30ModelSets, gMap30Submaps, gMap30Lights,
             NULL, gMap30Cameras, gMap30CameraNavmesh, gMap30ActorNavmesh,
             gMap30EncounterZones, gMap30EncounterSets, gMap30NpcList, 0, { 0, 0, 0, 16 } },
    /* 31 MAP_CONNOR_FOREST */
    { MAP_IS_DUNGEON, { 0, 0 }, map_31_ROM_START, map_31_ROM_END, map_31_VRAM,
             gMap31Geometry, gMap31ModelSets, gMap31Submaps, gMap31Lights,
             NULL, gMap31Cameras, gMap31CameraNavmesh, gMap31ActorNavmesh,
             gMap31EncounterZones, gMap31EncounterSets, NULL, 0, { 0, 0, 0, 3 } },
    /* 32 MAP_GLENCOE_FOREST */
    { MAP_IS_DUNGEON, { 0, 0 }, map_32_ROM_START, map_32_ROM_END, map_32_VRAM,
             gMap32Geometry, gMap32ModelSets, gMap32Submaps, gMap32Lights,
             NULL, gMap32Cameras, gMap32CameraNavmesh, gMap32ActorNavmesh,
             gMap32EncounterZones, gMap32EncounterSets, gMap32NpcList, 0, { 0, 0, 0, 3 } },
    /* 33 MAP_WINDWARD_FOREST */
    { MAP_IS_DUNGEON, { 0, 0 }, map_33_ROM_START, map_33_ROM_END, map_33_VRAM,
             gMap33Geometry, gMap33ModelSets, gMap33Submaps, gMap33Lights,
             NULL, gMap33Cameras, gMap33CameraNavmesh, gMap33ActorNavmesh,
             gMap33EncounterZones, gMap33EncounterSets, NULL, 0, { 0, 0, 0, 3 } },
    /* 34 MAP_WORLD_OF_MAMMON */
    { MAP_IS_DUNGEON, { 0, 0 }, map_34_ROM_START, map_34_ROM_END, map_34_VRAM,
             gMap34Geometry, gMap34ModelSets, gMap34Submaps, gMap34Lights,
             NULL, gMap34Cameras, gMap34CameraNavmesh, gMap34ActorNavmesh,
             gMap34EncounterZones, gMap34EncounterSets, gMap34NpcList, 0, { 0, 0, 0, 11 } },
    /* 35 MAP_NEPTYS_LAIR */
    { MAP_IS_DUNGEON | MAP_FOG_SKY, { 0, 0 }, map_35_ROM_START, map_35_ROM_END, map_35_VRAM,
             gMap35Geometry, gMap35ModelSets, gMap35Submaps, gMap35Lights,
             NULL, gMap35Cameras, gMap35CameraNavmesh, gMap35ActorNavmesh,
             0x0, 0x0, NULL, 0, { 0, 0, 0, 1 } },
};
u8* gRegionBlocks[18] = {     /* the extra region blocks, 3 words each: ROM start, end, load address (LoadMap, sMapData.regionBlock) */
    region_0_ROM_START, region_0_ROM_END, region_0_VRAM,   /* region_0 is a code segment linked where it loads */
    region_1_ROM_START, region_1_ROM_END, region_1_VRAM,   /* region_1 is a code segment linked where it loads */
    region_2_ROM_START, region_2_ROM_END, region_2_VRAM,   /* region_2 is a code segment linked where it loads */
    region_3_ROM_START, region_3_ROM_END, region_3_VRAM,   /* region_3 is a code segment linked where it loads */
    region_4_ROM_START, region_4_ROM_END, region_4_VRAM,   /* region_4 is a code segment linked where it loads */
    region_5_ROM_START, region_5_ROM_END, region_5_VRAM,   /* region_5 is a code segment linked where it loads */
};
/* the tile neighbourhoods, (dx, dz) pairs, one table per tile mode: DrawMapFrame visits the camera's tile plus each */
s8 gTileOffsets0[2] = {
    0, 0,
};
s8 gTileOffsets1[314] = {
    -1, -7, 0, -7, 1, -7, -3, -6, -2, -6, -1, -6, 0, -6, 1, -6, 2, -6, 2, -6,
    -4, -5, -3, -5, -2, -5, -1, -5, 0, -5, 1, -5, 2, -5, 3, -5, 4, -5, -5, -4,
    -4, -4, -3, -4, -2, -4, -1, -4, 0, -4, 1, -4, 2, -4, 3, -4, 4, -4, 5, -4,
    -6, -3, -5, -3, -4, -3, -3, -3, -2, -3, -1, -3, 0, -3, 1, -3, 2, -3, 3, -3,
    4, -3, 5, -3, 6, -3, -6, -2, -5, -2, -4, -2, -3, -2, -2, -2, -1, -2, 0, -2,
    1, -2, 2, -2, 3, -2, 4, -2, 5, -2, 6, -2, -7, -1, -6, -1, -5, -1, -4, -1,
    -3, -1, -2, -1, -1, -1, 0, -1, 1, -1, 2, -1, 3, -1, 4, -1, 5, -1, 6, -1,
    7, -1, -7, 0, -6, 0, -5, 0, -4, 0, -3, 0, -2, 0, -1, 0, 0, 0, 1, 0,
    2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, -7, 1, -6, 1, -5, 1, -4, 1,
    -3, 1, -2, 1, -1, 1, 0, 1, 1, 1, 2, 1, 3, 1, 4, 1, 5, 1, 6, 1,
    7, 1, -6, 2, -5, 2, -4, 2, -3, 2, -2, 2, -1, 2, 0, 2, 1, 2, 2, 2,
    3, 2, 4, 2, 5, 2, 6, 2, -6, 3, -5, 3, -4, 3, -3, 3, -2, 3, -1, 3,
    0, 3, 1, 3, 2, 3, 3, 3, 4, 3, 5, 3, 6, 3, -5, 4, -4, 4, -3, 4,
    -2, 4, -1, 4, 0, 4, 1, 4, 2, 4, 3, 4, 4, 4, 5, 4, -4, 5, -3, 5,
    -2, 5, -1, 5, 0, 5, 1, 5, 2, 5, 3, 5, 4, 5, -3, 6, -2, 6, -1, 6,
    0, 6, 1, 6, 2, 6, 3, 6, -1, 7, 0, 7, 1, 7,
};
s8 gTileOffsets2[178] = {
    -1, -5, 0, -5, 1, -5, -3, -4, -2, -4, -1, -4, 0, -4, 1, -4, 2, -4, 3, -4,
    -4, -3, -3, -3, -2, -3, -1, -3, 0, -3, 1, -3, 2, -3, 3, -3, 4, -3, -4, -2,
    -3, -2, -2, -2, -1, -2, 0, -2, 1, -2, 2, -2, 3, -2, 4, -2, -5, -1, -4, -1,
    -3, -1, -2, -1, -1, -1, 0, -1, 1, -1, 2, -1, 3, -1, 4, -1, 5, -1, -5, 0,
    -4, 0, -3, 0, -2, 0, -1, 0, 0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0,
    -5, 1, -4, 1, -3, 1, -2, 1, -1, 1, 0, 1, 1, 1, 2, 1, 3, 1, 4, 1,
    5, 1, -4, 2, -3, 2, -2, 2, -1, 2, 0, 2, 1, 2, 2, 2, 3, 2, 4, 2,
    -4, 3, -3, 3, -2, 3, -1, 3, 0, 3, 1, 3, 2, 3, 3, 3, 4, 3, -3, 4,
    -2, 4, -1, 4, 0, 4, 1, 4, 2, 4, 3, 4, -1, 5, 0, 5, 1, 5,
};
s8 gTileOffsets3[18] = {
    -1, -1, 0, -1, 1, -1, -1, 0, 0, 0, 1, 0, -1, 1, 0, 1, 1, 1,
};
s8 gTileOffsets4[42] = {
    -1, -2, 0, -2, -1, -2, -2, -1, -1, -1, 0, -1, 1, -1, 2, -1, -2, 0, -1, 0,
    0, 0, 1, 0, 2, 0, -2, 1, -1, 1, 0, 1, 1, 1, 2, 1, -1, 2, 0, 2,
    1, 2,
};
/* the doors' animations (StartDoorAnimation): each part's keys, then the part */
static ModelKeyFrame sDoorKeysPush[11] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 13 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 22 },
    { 0.0f, 128.5f, 0.0f, -8.9999f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 30 },
    { 0.0f, 128.5f, 0.0f, -30.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 37 },
    { 0.0f, 128.5f, 0.0f, -45.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 43 },
    { 0.0f, 128.5f, 0.0f, -59.7f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 50 },
    { 0.0f, 128.5f, 0.0f, -70.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 56 },
    { 0.0f, 128.5f, 0.0f, -65.9999f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 63 },
    { 0.0f, 128.5f, 0.0f, -45.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 69 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 81 },
};
ModelPart gDoorAnimPush = { sDoorKeysPush, 11, 81, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } };   /* DOOR_THROUGH, pushed, and DOOR_SWINGS: the leaf opens away from Brian */
static ModelKeyFrame sDoorKeysUnused[15] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 7 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 13 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 21 },
    { 0.0f, 128.5f, 0.0f, -28.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 30 },
    { 0.0f, 128.5f, 0.0f, -38.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 35 },
    { 0.0f, 128.5f, 0.0f, -49.5f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 44 },
    { 0.0f, 128.5f, 0.0f, -70.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 52 },
    { 0.0f, 128.5f, 0.0f, -73.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 58 },
    { 0.0f, 128.5f, 0.0f, -69.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 64 },
    { 0.0f, 128.5f, 0.0f, -65.9999f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 71 },
    { 0.0f, 128.5f, 0.0f, -54.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 78 },
    { 0.0f, 128.5f, 0.0f, -26.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 84 },
    { 0.0f, 128.5f, 0.0f, -2.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 91 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 110 },
};
ModelPart D_80057D24 = { sDoorKeysUnused, 15, 110, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } };   /* unreferenced: a part of the same kind */
static ModelKeyFrame sDoorKeysPull[11] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 1.0f, 0, 21 },
    { 0.0f, 128.5f, 0.0f, -28.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 30 },
    { 0.0f, 128.5f, 0.0f, -38.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 35 },
    { 0.0f, 128.5f, 0.0f, -49.5f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 44 },
    { 0.0f, 128.5f, 0.0f, -70.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 52 },
    { 0.0f, 128.5f, 0.0f, -73.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 58 },
    { 0.0f, 128.5f, 0.0f, -69.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 64 },
    { 0.0f, 128.5f, 0.0f, -66.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 71 },
    { 0.0f, 128.5f, 0.0f, -54.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 1.0f, 1.0f, 0.0f, 0, 78 },
    { 0.0f, 128.5f, 0.0f, 0.0f, 0.0f, 0.0f, 14.2857f, 14.2857f, 14.2857f, 0.0f, 0.0f, 0.0f, 0, 100 },
};
ModelPart gDoorAnimPull = { sDoorKeysPull, 11, 100, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } };   /* the same with DOOR_PULL: it opens toward him */
static ModelKeyFrame sDoorKeysSlide[2] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0, 0 },
    { 12.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0, 30 },
};
ModelPart gDoorAnimSlide = { sDoorKeysSlide, 2, 30, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } };   /* DOOR_SLIDES */
static ModelKeyFrame sMapModelPathKeys0[3] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { 0.0f, 0.0f, 10.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 30 },
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 60 },
};
static ModelKeyFrame sMapModelPathKeys1[4] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { 0.0f, 10.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 15 },
    { 0.0f, -10.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 45 },
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 60 },
};
static ModelKeyFrame sMapModelPathKeys2[5] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { -5.0f, 0.0f, -5.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 20 },
    { 0.0f, 0.0f, -10.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 40 },
    { 5.0f, 0.0f, -5.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 60 },
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 80 },
};
static ModelKeyFrame sMapModelPathKeys3[5] = {   /* x, y, z, yrot, xrot, zrot, sx, sy, sz, tension, continuity, bias, linear, frame */
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 0 },
    { -5.0f, 5.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 20 },
    { 0.0f, 10.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 40 },
    { 5.0f, 5.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 60 },
    { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0, 80 },
};
ModelPart gMapModelPaths[4] = {   /* the animated models' paths (DrawMapFrame) */
    { sMapModelPathKeys0, 3, 60, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } },
    { sMapModelPathKeys1, 4, 60, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } },
    { sMapModelPathKeys2, 5, 80, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } },
    { sMapModelPathKeys3, 5, 80, { 0.0f, 0.0f, 0.0f }, 0, 0, 0, 0, NULL, 0, { 0, 0 } },
};
/* the flames' art (effects/flame_art.records.inc.c): per kind eight times a 256-colour palette, 0x200 zero bytes
   and a 16 x 32 CI8 frame; every palette is the same, and each kind's setup list loads only its first */
#include "assets/effects/flame_art.records.inc.c"
static Vtx sFlameQuad0[4] = {
    { { { 8, 23, 0 }, 0, { 960, 0 }, { 0, 0, 0, 0 } } },
    { { { -8, 23, 0 }, 0, { 0, 0 }, { 0, 0, 0, 0 } } },
    { { { 8, 0, 0 }, 0, { 960, 1984 }, { 0, 0, 0, 0 } } },
    { { { -8, 0, 0 }, 0, { 0, 1984 }, { 0, 0, 0, 0 } } },
};
static Vtx sFlameQuad1[4] = {
    { { { 8, 32, 0 }, 0, { 960, 0 }, { 0, 0, 0, 0 } } },
    { { { -8, 32, 0 }, 0, { 0, 0 }, { 0, 0, 0, 0 } } },
    { { { 8, 0, 0 }, 0, { 960, 1984 }, { 0, 0, 0, 0 } } },
    { { { -8, 0, 0 }, 0, { 0, 1984 }, { 0, 0, 0, 0 } } },
};
static Gfx sFlameSetup0[13] = {   /* MODEL_KIND_FLAME_0: its palette */
    gsDPPipeSync(),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE),
    gsDPSetTextureLUT(G_TT_RGBA16),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsDPLoadTLUT_pal256(gFlame0Palette0),
    gsSPEndDisplayList(),
};
static Gfx sFlameSetup1[13] = {   /* MODEL_KIND_FLAME_1 */
    gsDPPipeSync(),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE),
    gsDPSetTextureLUT(G_TT_RGBA16),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsDPLoadTLUT_pal256(gFlame1Palette0),
    gsSPEndDisplayList(),
};
static Gfx sFlameModel0[3] = {   /* its quad */
    gsSPVertex(sFlameQuad0, 4, 0),
    gsSP2Triangles(0, 1, 2, 0, 1, 3, 2, 0),
    gsSPEndDisplayList(),
};
static Gfx sFlameModel1[3] = {   /* its quad */
    gsSPVertex(sFlameQuad1, 4, 0),
    gsSP2Triangles(0, 1, 2, 0, 1, 3, 2, 0),
    gsSPEndDisplayList(),
};
MapPropGfx gFlameModelLists[2] = { { sFlameSetup0, sFlameModel0 }, { sFlameSetup1, sFlameModel1 } };   /* the flame kinds' setup and model, [kind - 0x11] */
static u32* sFlameFrames0[8] = {
    gFlame0Frame0, gFlame0Frame1, gFlame0Frame2, gFlame0Frame3,
    gFlame0Frame4, gFlame0Frame5, gFlame0Frame6, gFlame0Frame7,
};
static u32* sFlameFrames1[8] = {
    gFlame1Frame0, gFlame1Frame1, gFlame1Frame2, gFlame1Frame3,
    gFlame1Frame4, gFlame1Frame5, gFlame1Frame6, gFlame1Frame7,
};
u32** gFlameFrameTables[2] = { sFlameFrames0, sFlameFrames1 };   /* their 8 texture frames, [kind - 0x11] (DrawFlames) */
/* the map dust's art (effects/map_dust_art.records.inc.c): its 256-colour palette, 0x200 zero bytes, its 8 CI8
   textures of 32 x 32 (UpdateDustEmitter picks one per object, 0x400 apart) */
#include "assets/effects/map_dust_art.records.inc.c"
static Vtx sMapDustQuad[4] = {
    { { { 1, 1, 1 }, 0, { 1984, 0 }, { 0, 0, 0, 0 } } },
    { { { -1, 1, 1 }, 0, { 0, 0 }, { 0, 0, 0, 0 } } },
    { { { 1, -1, 1 }, 0, { 1984, 1984 }, { 0, 0, 0, 0 } } },
    { { { -1, -1, 1 }, 0, { 0, 1984 }, { 0, 0, 0, 0 } } },
};
Gfx gMapDustGfx[16] = {   /* the map dust's display list (gMapDustTemplate) */
    gsDPPipeSync(),
    gsDPSetCycleType(G_CYC_2CYCLE),
    gsDPSetRenderMode(G_RM_PASS, G_RM_ZB_XLU_SURF2),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsDPLoadTLUT_pal256(gMapDustPalette),
    gsSPVertex(sMapDustQuad, 4, 0),
    gsSP2Triangles(0, 1, 2, 0, 1, 3, 2, 0),
    gsSPEndDisplayList(),
};
/* the second dust's texture, 8 x 16 RGBA16 (gDustEmitterTemplate; effects/dust2_art.records.inc.c) */
#include "assets/effects/dust2_art.records.inc.c"
static Vtx sDustQuad2[4] = {
    { { { 1, 2, 1 }, 0, { 448, 0 }, { 0, 0, 0, 0 } } },
    { { { -1, 2, 1 }, 0, { 0, 0 }, { 0, 0, 0, 0 } } },
    { { { 1, -2, 1 }, 0, { 448, 960 }, { 0, 0, 0, 0 } } },
    { { { -1, -2, 1 }, 0, { 0, 960 }, { 0, 0, 0, 0 } } },
};
Gfx gDustGfx2[10] = {   /* its display list */
    gsDPPipeSync(),
    gsDPSetCycleType(G_CYC_2CYCLE),
    gsDPSetRenderMode(G_RM_PASS, G_RM_ZB_XLU_SURF2),
    gsSPClearGeometryMode(G_ZBUFFER | G_SHADE | G_CULL_BOTH | G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR | G_SHADING_SMOOTH),
    gsSPSetGeometryMode(G_ZBUFFER | G_SHADE),
    gsDPSetCombineLERP(0, 0, 0, TEXEL0, TEXEL0, 0, ENVIRONMENT, 0, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED),
    gsSPTexture(0x8000, 0x8000, 0, G_TX_RENDERTILE, G_ON),
    gsSPVertex(sDustQuad2, 4, 0),
    gsSP2Triangles(0, 1, 2, 0, 1, 3, 2, 0),
    gsSPEndDisplayList(),
};
SkyRecord gSkyRecords[8] = {   /* the skies: the ROM block LoadMap reads (0x800 palettes, then 0x4000 texture), the display list in segment 1 that DrawSky runs */
    { sky_0_ROM_START, gSegment1DL_01300 },
    { sky_1_ROM_START, gSegment1DL_01300 },
    { sky_2_ROM_START, gSegment1DL_02410 },
    { sky_3_ROM_START, gSegment1DL_03630 },
    { sky_4_ROM_START, gSegment1DL_03630 },
    { sky_5_ROM_START, gSegment1DL_03630 },
    { sky_6_ROM_START, gSegment1DL_03630 },
    { sky_7_ROM_START, gSegment1DL_03630 },
};
u8 gPropAlpha[] = {   /* per map: the opacity of the see-through models and the water and the scrolling textures (DrawMapTranslucent), not of the props; enemies drawn after them find it too */
    200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200,
    200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200,
    200, 200, 120, 120, 120, 120, 120, 150, 150, 150, 120, 120,
};
