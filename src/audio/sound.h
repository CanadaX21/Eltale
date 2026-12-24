#ifndef AUDIO_SOUND_H
#define AUDIO_SOUND_H

/* What the game asks of the sound: which song plays where, and sound effects, at once or after a delay. (docs/AUDIO.md)
 * What src/audio/sound.c gives the others, declared once for every file that uses it. */

#include "common.h"
#include "audio/sound_ids.h"

typedef struct {
    u8 delay;
    s8 id;
    u8 volume;
} DelayedSound;

void InitializeSoundData(void);
void UpdateSound(void);   /* sound update (sound.c) */
void RequestMusic(s8 song);   /* music request (sound.c) */
void UpdateBGMDelay(s8 song, u16 delay);
void FindMapBGM(s32 map, s32 room, u16 delay);
void PlaySound(u8 delay, s8 id, u8 level);   /* sound.c */
void PlaySoundNow(s8 id, u8 level);
void SetBGMVolume(void);

/* background music by place: MAP_BGM_ROWS entries (gMapBgmTable). FindMapBGM takes the first with the map and either the room or BGM_ANY_ROOM */
#define BGM_ANY_ROOM  (-1)
typedef struct {
    s16 map;
    s16 room;
    s8 song;
    s8 pad;     /* 0 in every row; no code reads it. Alignment alone would leave this byte */
} BgmEntry;

/* The state src/audio/sound.c defines (.bss), in its storage order: the order of these declarations is the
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

/* The data src/audio/sound.c defines. */
#define MAP_BGM_ROWS 0x48   /* gMapBgmTable's rows: FindMapBGM, defined before the table, counts them from here */
extern BgmEntry gMapBgmTable[MAP_BGM_ROWS];
extern u8 gMusicVolumeLevels[5];   /* the music volume per setting (SetBGMVolume) */
extern u8 gSoundVolumes[72];

#endif
