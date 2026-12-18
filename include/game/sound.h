#ifndef GAME_SOUND_H
#define GAME_SOUND_H

/* What the game asks of the sound (songs by place, effects with a delay). Its data holds many of the game's main
 * tables: the maps, the monster sets, the people's files, Brian's animations, experience, the new game's numbers, the
 * inns, the skies. (docs/AUDIO.md, docs/MAPS.md)
 * What src/game/sound.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "game/sound_ids.h"

void InitializeSoundData(void);
void UpdateSound(void);   /* sound update (sound.c) */
void RequestMusic(s8 song);   /* music request (sound.c) */
void UpdateBGMDelay(s8 song, u16 fade);
void FindMapBGM(s32 map, s32 room, u16 fade);
void PlaySound(u8 delay, s8 id, u8 level);   /* sound.c */
void PlaySoundNow(s8 id, u8 level);
void SetBGMVolume(void);

/* background music by place: MAP_BGM_ROWS entries (gMapBgmTable). FindMapBGM takes the first with the map and either the room or BGM_ANY_ROOM */
#define BGM_ANY_ROOM  (-1)
typedef struct {
    s16 map;
    s16 room;
    s8 song;
    s8 pad;
} BgmEntry;

/* The state src/game/sound.c defines (.bss), in its storage order: the order of these declarations is the
 * unit's .bss layout (include/bss_order.h). */
extern s8 gMusicPlaying;   /* the music playing, -1 = none */
extern s8 gNextMusic;   /* the music to play next (RequestMusic) */
extern u16 gMusicChangeFlags;   /* MUSIC_CHANGE_ */
#define MUSIC_CHANGE_ASKED  0x1
#define MUSIC_CHANGE_STOP   0x2  /* stop the song that plays */
#define MUSIC_CHANGE_START  0x4  /* start the next, once the slot has stopped */
extern u8 gSoundVolume;
extern u16 gMusicChangeDelay;
extern DelayedSound gDelayedSounds[16];   /* sounds waiting for their delay (PlaySound) */

/* The data src/game/sound.c defines. */
#define MAP_BGM_ROWS 0x48   /* gMapBgmTable's rows: FindMapBGM, defined before the table, counts them from here */
extern BgmEntry gMapBgmTable[MAP_BGM_ROWS];
extern u8 gMusicVolumeLevels[5];   /* the music volume per setting (SetBGMVolume) */
extern u8 gSoundVolumes[72];
extern AnimEntry* gBrianAnims[1];   /* Brian's animation table per model */
extern BrianData1 gNewGameStats;   /* his stats at a new game */
extern u32 gSpiritExpTable[100];   /* exp needed per level */
extern u16 gXPTable[70];   /* XP needed per stat level */
extern RomRange gBrianAnimRom[30];   /* Brian's animations in ROM */
extern RespawnLocation gRespawnLocationTbl[17];
extern MonsterSet gMonsterSets[6];
extern BossFxEntry* gBossEffectScripts[20];   /* the boss effect scripts, by a boss action's low tag byte */
extern SpellAnimStage gEnemySpellEffects[22];   /* the enemies' effect stages: the boss scripts count them flat; SpawnEnemyLandingBurst takes 18-21 for a SpellAnimDef and reads its landing stage, 20 */
extern RomRange gNpcBlobs[7];   /* each area's NPC blob in ROM: its NPCs' models and names (LoadNPCArea loads it to gNpcFileBuffer) */
extern sMapData gMapTable[MAP_COUNT];   /* every map's header */
extern u8* gRegionBlocks[18];   /* extra ROM blocks, 3 words each: start, end, RAM (sMapData.regionBlock; Quest D_800558A0) */
extern s8 gTileOffsets0[2];   /* tile neighbourhoods: (dx, dz) pairs, one table per tile mode */
extern s8 gTileOffsets1[314];
extern s8 gTileOffsets2[178];
extern s8 gTileOffsets3[18];
extern s8 gTileOffsets4[42];
extern ModelPart gDoorAnimPush;   /* DOOR_THROUGH, pushed, and DOOR_SWINGS: the leaf opens away from Brian */
extern ModelPart D_80057D24;   /* unreferenced: a part of the same kind */
extern ModelPart gDoorAnimPull;   /* the same with DOOR_PULL: it opens toward him */
extern ModelPart gDoorAnimSlide;   /* DOOR_SLIDES */
extern ModelPart gMapModelPaths[4];   /* the animated models' animations */
extern MapPropGfx gFlameModelLists[2];   /* the flame kinds' setup and model, [kind - 0x11] */
extern u32** gFlameFrameTables[2];   /* their 8 texture frames, [kind - 0x11] (DrawFlames) */
extern Gfx gMapDustGfx[16];   /* their display list */
extern Gfx gDustGfx2[10];   /* its display list */
extern SkyRecord gSkyRecords[8];
extern u8 gPropAlpha[MAP_COUNT];   /* per map: the opacity of the see-through models and the water and the scrolling textures, not of the props */

/* What sound.c includes in its data that other units read, declared here once: the records writer reads this
   header too, so the records files define them with these types (include/included_data.h declares the records
   only sound.c reads). */
extern u8 gOpeningSpeechText[];   /* the opening speech (SetupNPCs): opening_speech.textrecords.inc.c */
extern u64 gMapDustPalette[];   /* effects/map_dust_art.records.inc.c */
extern u8 gMapDustTextures[];   /* effects/map_dust_art.records.inc.c: 8 frames of 0x400 */
extern u8 gDustTexture2[];   /* effects/dust2_art.records.inc.c */

#endif
