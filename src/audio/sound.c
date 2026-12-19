/* What the game asks of the sound: which song plays where, and sound effects, at once or after a delay. The players
 * that carry the requests out are in audio.c. (docs/AUDIO.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "audio/sound.h"
#include "audio/audio.h"
#include "interface/start_menu.h"
#include "world/map_ids.h"
/* The Start menu's code follows this file's in the ROM, in a file of its own (start_menu.c): this file's
   .bss ends eight bytes before the menu's, as a .bss padded to sixteen does, and the menu's first function starts
   on a sixteen-byte boundary. */
/* ---- this file's .bss (0x8008FAF0-0x8008FB27), in address order; the object pads it to 0x8008FB30 ---- */
s8 gMusicPlaying;                 /* the music playing, -1 = none */
s8 gNextMusic;                    /* the music to play next (RequestMusic) */
u16 gMusicChangeFlags;            /* MUSIC_CHANGE_ */
u8 gSoundVolume;
u16 gMusicChangeDelay;
DelayedSound gDelayedSounds[16];  /* sounds waiting for their delay (PlaySound) */

void InitializeSoundData(void) {
    s32 i;
    DelayedSound* tmp;

    gMusicChangeFlags = 0;
    gMusicChangeDelay = 0;
    gNextMusic = -1;
    gMusicPlaying = gNextMusic;
    gSoundVolume = 0xFF;

    i = 0x10;
    tmp = gDelayedSounds;
    while(i > 0) {
        tmp->delay = 0;
        tmp++;
        i--;
    }
}
/* The sound's part of the game's frame: changes the song, a step a frame, and sends off the delayed sounds that are
 * due. */
void UpdateSound(void)
{
    DelayedSound *slot;
    s32 i;

    if ((gMusicChangeFlags & MUSIC_CHANGE_ASKED) != 0)
    {
        if (gMusicChangeDelay == 0)
        {
            if (gMusicPlaying != (-1))
            {
                gMusicChangeFlags = gMusicChangeFlags | MUSIC_CHANGE_STOP;
            }
            else
            {
                gMusicChangeFlags = gMusicChangeFlags | MUSIC_CHANGE_START;
            }
            gMusicChangeFlags = gMusicChangeFlags & (~MUSIC_CHANGE_ASKED);
        }
        else
        {
            gMusicChangeDelay--;
        }
    }
    if (gMusicChangeFlags & MUSIC_CHANGE_STOP)
    {
        gMusicChangeFlags = gMusicChangeFlags & (0xFFFF ^ MUSIC_CHANGE_STOP);
        gMusicChangeFlags = gMusicChangeFlags | MUSIC_CHANGE_START;
        StopMusicSlot(0);
    }
    else
        if ((gMusicChangeFlags & MUSIC_CHANGE_START) && (!GetMusicSlotState(0)))
    {
        gMusicChangeFlags &= ~MUSIC_CHANGE_START;
        gMusicPlaying = gNextMusic;
        if (gMusicPlaying != -1)
        {
            LoadSequence(0, gMusicPlaying);
            SetBGMVolume();
            StartSequence(0);
        }
    }

    i = 16;
    slot = gDelayedSounds;
    for (i; i > 0; i--)
    {
        if (slot->delay != 0)
        {
            slot->delay--;
            if (!slot->delay)
            {
                PushSoundQueue(slot->id, slot->volume, 64);
            }
        }
        slot++;
    }
}
/* Asks for a song, unless it is the one that plays. */
void RequestMusic(s8 song) {
    if (song != gMusicPlaying) {
        gNextMusic = song;
        gMusicChangeFlags |= MUSIC_CHANGE_ASKED;
    }
}
/* The same after so many frames. */
void UpdateBGMDelay(s8 song, u16 delay) {
    if (song != gMusicPlaying) {
        gNextMusic = song;
        gMusicChangeFlags |= MUSIC_CHANGE_ASKED;
        gMusicChangeDelay = delay;
    }
}
/* Asks for the song of a room, the first row of gMapBgmTable that fits it, after so many frames. */
void FindMapBGM(s32 map, s32 room, u16 delay) {
    BgmEntry* entry = gMapBgmTable;
    s32 i;
    s8 song;

    for (i = ARRAY_COUNT(gMapBgmTable); i != 0; i--, entry++) {
        if (map == entry->map && (room == entry->room || entry->room == BGM_ANY_ROOM)) {
            break;
        }
    }
    if (i != 0) {
        song = entry->song;
        if (song != gMusicPlaying) {
            gNextMusic = song;
            gMusicChangeFlags |= MUSIC_CHANGE_ASKED;
            gMusicChangeDelay = delay;
        }
    }
}
/* Asks for a sound effect, at a volume, now or after some frames. */
void PlaySound(u8 delay, s8 id, u8 level) {
    s32 i;
    s32 volume;
    DelayedSound* slot;

    volume = (u32)(gSoundVolumes[id] * level * gSoundVolume) >> 0x10;
    if (delay == 0) {
        PushSoundQueue(id, volume, 0x40);
        return;
    }
    
    i = 0xF;
    slot = gDelayedSounds;

    while (i != 0 && slot->delay != 0) {
        i--;
        slot++;
    }
    
    slot->delay = delay;
    slot->id = id;
    slot->volume = volume;
}
void PlaySoundNow(s8 id, u8 level) {
    u32 volume = (u32)(gSoundVolumes[id] * level * gSoundVolume) >> 0x10;

    if (volume != 0) {
        PushSoundQueue(id, volume, 0x40);
    }
}
void SetBGMVolume(void) {
    ApplyMusicVolume(gMusicVolumeLevels[gMusicVolumeSetting]);
}

/* ---- this file's .data: the sound tables (FindMapBGM, SetBGMVolume, PlaySound) ---- */
BgmEntry gMapBgmTable[] = {      /* map, room, song: FindMapBGM takes the first row that fits */
    { MAP_MELRODE, 2, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_MELRODE, 3, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_MELRODE, 4, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_BRANNOCH_AND_MOOR, 4, SONG_NONE, 0 },
    { MAP_BRANNOCH_AND_MOOR, 3, SONG_NONE, 0 },
    { MAP_BRANNOCH_AND_MOOR, 5, SONG_NONE, 0 },
    { MAP_BRANNOCH_AND_MOOR, 7, SONG_NONE, 0 },
    { MAP_BRANNOCH_AND_MOOR, 6, SONG_NONE, 0 },
    { MAP_MELRODE, BGM_ANY_ROOM, SONG_MELRODE, 0 },
    { MAP_DONDORAN, BGM_ANY_ROOM, SONG_DONDORAN, 0 },
    { MAP_HOLY_PLAINS, BGM_ANY_ROOM, SONG_FIELDS, 0 },
    { MAP_DONDORAN_FLATS, BGM_ANY_ROOM, SONG_FIELDS, 0 },
    { MAP_LARAPOOL, BGM_ANY_ROOM, SONG_LARAPOOL, 0 },
    { MAP_WEST_CARMAGH, BGM_ANY_ROOM, SONG_FIELDS, 0 },
    { MAP_NORMOON, BGM_ANY_ROOM, SONG_NORMOON, 0 },
    { MAP_EAST_LIMELIN, BGM_ANY_ROOM, SONG_FIELDS, 0 },
    { MAP_LIMELIN, BGM_ANY_ROOM, SONG_LIMELIN, 0 },
    { MAP_DINDOM_DRIES, BGM_ANY_ROOM, SONG_DINDOM_DRIES, 0 },
    { MAP_SHAMWOOD, BGM_ANY_ROOM, SONG_SHAMWOOD, 0 },
    { MAP_BRANNOCH_AND_MOOR, BGM_ANY_ROOM, SONG_BRANNOCH_AND_MOOR, 0 },
    { MAP_ISLE_OF_SKYE, BGM_ANY_ROOM, SONG_ISLE_OF_SKYE, 0 },
    { MAP_DONDORAN_CASTLE, 13, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_MELRODE_HOUSES, 13, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_LIMELIN_HOUSES, 0, SONG_CONNOR_FOREST, 0 },
    { MAP_LIMELIN_HOUSES, 1, SONG_CONNOR_FOREST, 0 },
    { MAP_LIMELIN_HOUSES, 24, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_LIMELIN_HOUSES, 25, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 0, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 1, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 2, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 3, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 4, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 5, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 19, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 20, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, 21, SONG_HOUSES, 0 },
    { MAP_SKYE_AND_SHIP_ROOMS, 6, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_SKYE_AND_SHIP_ROOMS, 7, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_MELRODE_MONASTERY, BGM_ANY_ROOM, SONG_MELRODE_MONASTERY, 0 },
    { MAP_DONDORAN_CASTLE, BGM_ANY_ROOM, SONG_DONDORAN_CASTLE, 0 },
    { MAP_MELRODE_HOUSES, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_DONDORAN_HOUSES, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_LARAPOOL_INN, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_LARAPOOL_HOUSES, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_NORMOON_ROOMS, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_NORMOON_HOUSES, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_LIMELIN_CASTLE, BGM_ANY_ROOM, SONG_LIMELIN_CASTLE, 0 },
    { MAP_LIMELIN_HOUSES, BGM_ANY_ROOM, SONG_HOUSES, 0 },
    { MAP_GREENOCH_BRANNOCH_HOUSES, BGM_ANY_ROOM, SONG_BRANNOCH_AND_MOOR, 0 },
    { MAP_SHAMWOOD_ROOMS, BGM_ANY_ROOM, SONG_SHAMWOOD, 0 },
    { MAP_SKYE_AND_SHIP_ROOMS, BGM_ANY_ROOM, SONG_SKYE_AND_SHIP_ROOMS, 0 },
    { MAP_BLUE_CAVE, 2, SONG_CRYSTAL_VALLEY, 0 },
    { MAP_BLUE_CAVE, 3, SONG_BLUE_CAVE_2, 0 },
    { MAP_BLUE_CAVE, 4, SONG_BLUE_CAVE_2, 0 },
    { MAP_BRANNOCH_CASTLE, 6, SONG_NONE, 0 },
    { MAP_CONNOR_FOREST, 1, SONG_CONNOR_FORTRESS, 0 },
    { MAP_CONNOR_FOREST, 2, SONG_GLENCOE_FOREST, 0 },
    { MAP_GLENCOE_FOREST, 1, SONG_CONNOR_FOREST, 0 },
    { MAP_GLENCOE_FOREST, 2, SONG_CONNOR_FOREST, 0 },
    { MAP_WINDWARD_FOREST, 1, SONG_CONNOR_FOREST, 0 },
    { MAP_WINDWARD_FOREST, 2, SONG_CONNOR_FOREST, 0 },
    { MAP_WORLD_OF_MAMMON, 1, SONG_ENDING, 0 },
    { MAP_BLUE_CAVE, BGM_ANY_ROOM, SONG_BLUE_CAVE, 0 },
    { MAP_CULL_HAZARD, BGM_ANY_ROOM, SONG_CULL_HAZARD, 0 },
    { MAP_BARAGOON_TUNNEL, BGM_ANY_ROOM, SONG_BARAGOON_TUNNEL, 0 },
    { MAP_BOIL_HOLE, BGM_ANY_ROOM, SONG_BOIL_HOLE, 0 },
    { MAP_BRANNOCH_CASTLE, BGM_ANY_ROOM, SONG_BRANNOCH_CASTLE, 0 },
    { MAP_CONNOR_FOREST, BGM_ANY_ROOM, SONG_CONNOR_FOREST, 0 },
    { MAP_GLENCOE_FOREST, BGM_ANY_ROOM, SONG_GLENCOE_FOREST, 0 },
    { MAP_WINDWARD_FOREST, BGM_ANY_ROOM, SONG_GLENCOE_FOREST, 0 },
    { MAP_WORLD_OF_MAMMON, BGM_ANY_ROOM, SONG_WORLD_OF_MAMMON, 0 },
    { MAP_NEPTYS_LAIR, BGM_ANY_ROOM, SONG_NEPTYS_LAIR, 0 },
};
u8 gMusicVolumeLevels[5] = { 0, 120, 180, 220, 255 };   /* the music volume per setting (SetBGMVolume) */
u8 gSoundVolumes[72] = {             /* each sound's volume, by sound id (PlaySound) */
    250, 250, 250, 250, 250, 200, 250, 250, 250, 250, 250, 250,
    250, 250, 250, 250, 250, 250, 250, 150, 250, 250, 250, 250,
    250, 255, 250, 255, 250, 250, 255, 250, 255, 180, 250, 250,
    250, 250, 250, 200, 250, 250, 250, 250, 250, 250, 250, 250,
    200, 250, 250, 250, 250, 180, 250, 250, 250, 200, 250, 200,
    200, 200, 200, 250, 250, 250, 250, 250, 250, 250, 0, 0,
};
