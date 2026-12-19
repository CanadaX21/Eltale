#ifndef AUDIO_SOUND_IDS_H
#define AUDIO_SOUND_IDS_H

/* The game's sound and song numbers, named where the code or a table shows what plays them. The other numbers stay
   numbers; docs/AUDIO.md lists every sound and song with its uses.

   A sound number indexes the sound-effect bank's one instrument (its 64 sounds), gSoundVolumes and gSoundScripts.
   PlaySound(delay, id, level) and PushSoundQueue(id, volumeScale, pan) take one. The spell effects' records
   (SpellAnimDef: sound, hit_sound, land_sound, trail_sound) hold their own numbers as data. */

/* ---- sounds: named by what the code plays them for ---- */
#define SFX_CURSOR          0x00  /* a cursor or a page moves: the Start menu's page turns and rows, the save list,
                                     a message's choice, the save prompt's hand, the title's options */
#define SFX_DECIDE          0x01  /* the Start menu opened or closed, a row or a choice taken, a message advanced, the
                                     item menu opened, the save prompt answered; also a spirit picked up and the
                                     spirit window opening; the title's Start and the intro's skip */
#define SFX_CANCEL          0x02  /* backing out: the sliders left, the save pages' No and back, the item menu
                                     closed, the title's B */
#define SFX_TYPING          0x03  /* each character a message window types (none when the page is shown at once or
                                     skipped); also the item menu's cursor */
#define SFX_SPIRIT_GAIN     0x04  /* the spirit window raises an element (SpiritGainWindow) */
#define SFX_DOOR_OPEN       0x08  /* a door opens: Brian goes through one or arrives by one, a map object opens */
#define SFX_DOOR_CLOSE      0x09  /* a door shuts after Brian has walked through it (BrianWalkThroughDoor) */
#define SFX_ENEMY_KNOCKED_OUT 0x0A  /* an enemy knocked back to 0 HP is removed with a burst at the end of its
                                     knockback, its EXP and stone counted (EnemyKnockback); a spell's instant
                                     kill or escape removes one without this sound */
#define SFX_HEAL            0x0B  /* a healing item is used (UseHealingItem) */
#define SFX_SPELL_UNDO      0x13  /* a spell press refused (too little MP or spirits) or taken back (B), the spell
                                     input left; also the Map page's free cursor put away (B) */
#define SFX_SWISH           0x17  /* a spell press (an element's charge); also a dodge (StartBrianDodge), an enemy's
                                     miss (ShowEnemyMiss) and the Map page's free cursor taken up (A) */
#define SFX_HIT             0x18  /* damage to Brian or an enemy; a spell's hit that has no sound of its own */
#define SFX_FOOTSTEP        0x21  /* Brian's step: running, and going out and in through a door */
#define SFX_STAT_GROWTH     0x35  /* a stat grows (UpdateBrianGrowth) */
#define SFX_ITEM_GET        0x3B  /* an item received: picked up, given by an NPC, dropped by a monster; also the
                                     Wings' use */

/* The map models' looping sounds (gMusicSourceSounds): a model with flags bit 12 plays the one its flags' bits 8-11
   pick, louder as Brian nears it (DrawMapFrame, SortMapModels). */
#define SFX_MAP_SOURCE_0    25    /* no map model picks it */
#define SFX_MAP_SOURCE_1    27    /* models in maps 0, 2, 5 and 11 (Melrode, the Holy Plains, West Carmagh, Baragoon
                                     Moor) */
#define SFX_MAP_SOURCE_2    30    /* no map model picks it */
#define SFX_MAP_SOURCE_3    32    /* models in maps 4, 5, 7, 10 and 32 (Larapool, West Carmagh, East Limelin,
                                     Shamwood, map 32) */

/* ---- songs: the sequence bank's 44 songs. RequestMusic and UpdateBGMDelay take one; FindMapBGM reads them from
   gMapBgmTable. Named by what requests them; a place's song by the place, with the maps that play it in the
   comment (MAP_, src/world/map_ids.h; "but its rooms" are those gMapBgmTable gives another song). Songs 4, 16, 17, 28, 29, 32 and 40: no request reaches them; every request site and every value it
   reads is enumerated in docs/AUDIO.md, "What plays where". ---- */
#define SONG_NONE                (-1)  /* no music: RequestMusic(SONG_NONE) stops it */
#define SONG_BOSS_BATTLE         0     /* every boss's battle but the last's (StartScriptedBattle) */
#define SONG_BARAGOON_TUNNEL     1     /* map 28 (Baragoon Tunnel) */
#define SONG_MELRODE             2     /* map 0 (Melrode), but its rooms 2-4 */
#define SONG_DONDORAN_CASTLE     3     /* map 14 (Dondoran Castle), but its room 13 */
#define SONG_SHAMWOOD            5     /* maps 10 and 24 (Shamwood) */
#define SONG_SKYE_AND_SHIP_ROOMS 6     /* map 25 (Colleen's Cottage, the ship's rooms and the cabins), but its rooms 6-7 */
#define SONG_HOUSES              7     /* maps 15-20 and 22 (the buildings of Melrode, Dondoran, Larapool, West Carmagh,
                                         Normoon and Limelin, Larapool's inn, the rooms off Normoon), but room 13 of map 15
                                         and rooms 0-1 and 24-25 of map 22; also map 23's rooms 0-5 and 19-21 */
#define SONG_LIMELIN_CASTLE      8     /* map 21 (Limelin Castle) */
#define SONG_CRYSTAL_VALLEY      9     /* map 26's room 2 (Blue Cave: Crystal Valley) */
#define SONG_CULL_HAZARD         10    /* map 27 (Cull Hazard) */
#define SONG_BLUE_CAVE_2         11    /* map 26's rooms 3-4 (Blue Cave) */
#define SONG_CONNOR_FOREST       12    /* map 31 (Connor Forest), but its rooms 1-2; map 22's rooms 0-1; the rooms 1-2 of
                                         maps 32 and 33 */
#define SONG_BATTLE              13    /* a random encounter's battle (RollRandomEncounter) */
#define SONG_NEPTYS_LAIR         14    /* map 35 (Nepty's lair) */
#define SONG_MELRODE_MONASTERY   15    /* map 13 (Melrode Monastery) */
#define SONG_BOIL_HOLE           18    /* map 29 (Boil Hole) */
#define SONG_SAVE_PAGES          19    /* the save pages a rest at an inn opens (MenuLoop) */
#define SONG_EPILOGUE            20    /* the epilogue, and the staff credits after it (EpilogueLoop) */
#define SONG_FIELDS              21    /* maps 2, 3, 5 and 7 (the Holy Plains, the Dondoran Flats, West Carmagh, East
                                         Limelin) */
#define SONG_DINDOM_DRIES        22    /* map 9 (Dindom Dries) */
#define SONG_BLUE_CAVE           23    /* map 26 (Blue Cave), but its rooms 2-4 */
#define SONG_GLENCOE_FOREST      24    /* maps 32 and 33 (Glencoe Forest and Windward Forest), but their rooms 1-2;
                                         map 31's room 2 */
#define SONG_DONDORAN            25    /* map 1 (Dondoran) */
#define SONG_ISLE_OF_SKYE        26    /* map 12 */
#define SONG_OPENING             27    /* the splash and the opening (the intro overlay's Intro_Update requests it) */
#define SONG_KNOCKED_DOWN        30    /* Brian knocked down (BrianState_KnockedDown) */
#define SONG_BRANNOCH_CASTLE     31    /* map 30 (Brannoch Castle), but its room 6 (no music) */
#define SONG_WORLD_OF_MAMMON     33    /* map 34 (the World of Mammon), but its room 1; also the rooms 2-4 of map 0,
                                         room 13 of maps 14 and 15, rooms 24-25 of map 22 and rooms 6-7 of map 25 */
#define SONG_LARAPOOL            34    /* map 4 (Larapool) */
#define SONG_CONNOR_FORTRESS     35    /* map 31's room 1 (Connor Forest, where Solvaring waits) */
#define SONG_LIMELIN             36    /* map 8 (Limelin) */
#define SONG_NORMOON             37    /* map 6 (Normoon) */
#define SONG_ENDING              38    /* the ending's scenes 0-5 (gEndingScenes); also map 34's room 1 */
#define SONG_BRANNOCH_AND_MOOR   39    /* map 11 (Baragoon Moor), but its rooms 3-7 (no music); map 23 (the houses of
                                         Greenoch, Brannoch, Dindom Dries and the moor), but its rooms 0-5 and 19-21 */
#define SONG_LAST_BOSS_BATTLE    41    /* the last boss's battle (StartScriptedBattle) */
#define SONG_ENDING_LAST_SCENE   42    /* the ending's last scene (gEndingScenes[6]) */
#define SONG_VICTORY             43    /* a battle won (StepBattleRound), before the place's song again */

#endif
