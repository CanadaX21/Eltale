# Sound and music

[Documentation](README.md) · Rendering and presentation

This page describes how the game plays its songs and sound effects, how its sound data is built from source, and how to
change a song, a sound or a sample.

**To change something, start here.**

| To change | Open | Read on |
|---|---|---|
| which song plays in a place | `gMapBgmTable`, `src/audio/sound.c`. The houses of a town are a map of their own (`MAP_DONDORAN_HOUSES`) | [What plays where](#what-plays-where) |
| the song of a battle, a menu or a scene | the calls of `RequestMusic` and `UpdateBGMDelay` in `src/battle/encounter.c`, `src/system/main.c`, `src/actors/player.c` and `src/cutscenes/ending_text.c` | [How a song starts](#how-a-song-starts) |
| a song itself | `assets/audio/songs/song_NN.cmf`, `NN` the number of its `SONG_` name (`src/audio/sound_ids.h`), through a MIDI editor | [Changing the audio](#changing-the-audio) |
| a sound effect | its script in `src/audio/audio.c`; its sample and envelope in `assets/audio/` | [The sound scripts](#the-sound-scripts) |

`assets/` is not in the repository: `./configure` writes it from your ROM ([ASSETS.md](ASSETS.md)).

**How it is known.** It is read from the matched C (`src/audio/audio.c`, the audio manager on its own thread;
`src/audio/sound.c`, the requests the game makes), the game's tables and the ROM's sound data. The names of the sounds
and songs are those of `src/audio/sound_ids.h`.

**On this page:** [Where it lives](#where-it-lives) · [The audio thread and its frame](#the-audio-thread-and-its-frame)
· [Music](#music) · [Sound effects](#sound-effects) · [The sound data as source](#the-sound-data-as-source) · [Changing
the audio](#changing-the-audio) · [Memory and timing hazards](#memory-and-timing-hazards) · [For a port](#for-a-port) ·
[Limits](#limits)

## Where it lives

| What | Where |
|---|---|
| The audio thread, the music players, the sound player, the sound scripts | `src/audio/audio.c` (`src/audio/audio.h`) |
| The requests: `PlaySound`, `RequestMusic`, `FindMapBGM`, the music change each frame (`UpdateSound`), the volumes | `src/audio/sound.c` (`src/audio/sound.h`) |
| The sound and song names | `src/audio/sound_ids.h` |
| The music bank's and the sound-effect bank's records | `assets/audio/music_bank.audiobank.inc.c`, `assets/audio/sfx_bank.audiobank.inc.c` (segments `instrument_ctl`, `sfx_ctl`) |
| Their 75 samples | `assets/audio/samples/music/sample_NN.wav` (47) and `assets/audio/samples/sfx/sample_NN.wav` (28), encoded at build time into the tables `assets/audio/music_samples.samplebank.s` and `sfx_samples.samplebank.s` (segments `instrument_tbl`, `sfx_tbl`) |
| The codec the build encodes them with | `tools/vadpcm/` (ZeldaRET's CC0 VADPCM code, `PROVENANCE.md`) and `tools/vadpcm.py` |
| The 44 songs | `assets/audio/songs.seqbank.s` and `assets/audio/songs/song_NN.cmf` (segment `sequence_bank`) |
| The audio microcode | `aspMain` in main's data (an SDK binary, outside this source's C) |

The formats are libultra's and are documented in the N64 programming manual, chapter 19: the bank files (19.1), ADPCM
samples (19.2), sequence banks (19.3) and compressed MIDI (19.4).

## The audio thread and its frame

`mainproc` starts `AudioThread` (`StartAudioThread`, priority 0x32) on the SDK sample scheduler (`nnsched`). `InitAudio`
sets up the library:
- a heap of 0x68000 bytes (`gAudioHeapMemory`) for everything that follows;
- two command lists (0x8000 bytes each) and three output buffers (0x8000 bytes each);
- output at 22,050 Hz as asked for (`osAiSetFrequency(22050)`). On NTSC the AI's rate is the video clock over a divider
  of 2,208, 48,681,812 / 2,208, about 22,047.9 Hz, and `osAiSetFrequency` returns 22,047, which the library takes as its
  output rate (read in ares). 16 virtual and 16 physical voices, 64 updates, the small-room effect;
- `__amDmaNew` as the synthesizer's DMA routine.

On each retrace message `AudioThread` does three things:
- it runs `UpdateSoundPlayer` (below);
- it builds one audio frame with `alAudioFrame`. The frame holds 368 samples (22,047 / 60 rounded up to 16), less what
  the AI still holds, plus 0x60, at least 352;
- it hands the frame to the scheduler as an audio task (rspboot and `aspMain`), waits for it, and gives the buffer to
  the AI.

After the reset button's PRE-NMI message it fades both music players out, each retrace by a 28th of its volume at the
press (an integer): 29 retraces at every music setting but the lowest (23,167 at the default, 827 a step), 32 at the
lowest (127, 4 a step). A volume of 1 to 27 at the press steps by 0, and that fade never ends. A finished fade-out
leaves one: `StepMusicFadeOut` stops the player at its last volume, the setting's volume less whole steps, until the
next song starts: 18 or 9 after the staff credits' fade at the two lowest music settings, 7 after the inn's fade at the
highest. The player is stopped then, so nothing is heard; the thread goes on making frames. Once both are 0 it stops
making frames.

**Two clocks, both called frames in the code:** the game thread's delays (`PlaySound`'s, the music change's) count game
frames, at most 30 a second in the field; the audio thread's steps (the sound scripts, one queued sound taken, the
music's fades) count retraces, 60 a second on NTSC. A port that runs either thread at another rate changes one set of
timings and not the other.

The synthesizer reads samples through `__amDma`:
- each read is a 0x500-byte chunk of the ROM in one of the DMA buffers, kept while it is used and for the three frames
  after its last use, freed as the fourth begins (`__clearAudioDMA` tests `lastFrame + 2 < audFrameCt`, then counts the
  frame, before `alAudioFrame` stamps the frame's reads);
- nothing waits for a read to finish, and `__clearAudioDMA` never takes the reads' completion messages from their
  one-slot queue (the SDK's version takes them each frame, without waiting, to report a late read);
- `ReadAudioRom` is the plain blocking read the loaders use.

**The audio interface.** Each frame's size follows what the AI still held when the last task was sent, before its buffer
was queued: 368 less that count, plus 0x60, rounded down to 16, at least 352. `osAiSetNextBuffer` returns at once
without queueing when the AI is busy, and the game ignores its result; the audio thread's retrace queue holds 8
messages, and the scheduler's sends to it do not block; the sample reads (`__amDma`) are never waited for and share the
cartridge bus with the game's loads. The mechanism is read from the code; how much margin it leaves on the console was
not measured, and an emulator cannot settle it.

**Voices.** Music and sound effects share the synthesizer's 16 physical voices.
- **Priorities.** Every instrument and every effect starts its voice at priority 5: the bank's 29 instruments,
  `alSndpAllocate`'s sounds, and no song changes it. When a note is released, the music player drops its voice to
  priority 0 for the release's tail (`__seqpReleaseVoice`: `alSynSetPriority` 0, then the volume ramps to 0). The sound
  player never changes a voice's priority.
- **Taking a voice.** When none is free, the library takes one of the lowest priority, the oldest among equals, not
  already being taken (`_allocatePVoice`: the lame list, the free list, then the allocation list, which `alLink` keeps
  newest first, scanned for a priority at or below the lowest yet). It ramps the voice down and stops it. So a releasing
  music note goes first and loses the rest of its tail; a held note or a sound goes only when no voice is releasing, and
  is silent for the rest of its length. No caller tests the allocation (the sound player's play event, the music
  player's note-on).
- **The shipped songs reach the limit with their release tails.** In ares, after a warp into map 29, its song
  (`SONG_BOIL_HOLE`) took a voice at 24.83 s, with no sound effect started since Brian arrived. A model of the songs
  (each track looped at its own period; each note held for its duration, then its release) gives 17 voices at once for
  `SONG_BOIL_HOLE`, `SONG_BLUE_CAVE` and `SONG_ISLE_OF_SKYE` and 16 for `SONG_FIELDS`, release tails included, and gave
  the run's moment as 24.89 s. Held notes alone reach at most 13 at once in any song (a note counted until the tick it
  ends), so music alone takes only releasing voices, cutting tails short; with sound effects playing, a held note or a
  sound can be taken.
- This is the library's rule met by the game's data, not a defect. A host synthesizer with more voices, or another rule
  for taking one, sounds different in those places.

**Which thread calls what.** The audio thread runs the sound player and the music (`UpdateSoundPlayer`, `alAudioFrame`),
and the game thread calls into the same sound player:
- `StopSound` selects a sound (`alSndpSetSound`) and then stops whatever is selected (`alSndpStop`). It runs on the game
  thread from `StopLoopingSounds` (three mode loops) and `StopLoopingSoundSlot4` (the map's drawing), and the audio
  thread selects sounds at every step and take: a retrace between the two calls would stop another sound.
- `PushSoundQueue` (the game thread) stores a request's sound before its volume scale and pan, and `ProcessSoundQueue`
  (the audio thread) takes an entry by its sound alone, so a take between the stores reads the old scale and pan.
- Only `alEvtqPostEvent`'s interrupt mask separates the threads. On the console a retrace would have to fall inside
  those few instructions (a reading of the code, not seen); a port that runs the threads at the same time must serialise
  every audio call.

## Music

### How a song starts

Every music request goes through `src/audio/sound.c`:
- `RequestMusic(song)` asks for a song (`SONG_NONE`, -1, for silence) unless it is the one recorded as playing
  (`gMusicPlaying`, which `RequestMusic`, `UpdateBGMDelay` and `FindMapBGM` all compare with). The record changes only
  when a requested change takes effect (to the new song, or to -1 for silence) and at each pass of `mainproc`'s outer
  loop (`InitializeSoundData`: -1). A song's own end and a fade-out's stop leave it, so a request for a song that has
  ended or faded is dropped, and while a change to another song is pending a request for the recorded one is dropped too
  (the pending song plays). The game's own requests never meet this: each song that ends is followed by a request for
  another (the victory's by the place's, the opening's by silence). A modified place song that ends stays silent while
  rooms with the same song follow;
- `UpdateBGMDelay(song, frames)` asks for it after a delay;
- `FindMapBGM(map, room, frames)` takes the first row of `gMapBgmTable` that matches. Rows for single rooms come before
  their map's row for every room (`room` -1).

Each frame every mode loop but `TitleLoop` calls `UpdateSound`, which changes the song in steps. The title requests no
song and pushes its sounds straight to the queue, so a delayed sound or a music change asked for there would wait for
the next mode (the intro's exit asks for silence and runs one `UpdateSound`, which stops the song; the rest of that
change waits for the next mode: the intro takes it up, while a new game's field first asks for its place's song, which
replaces it):
1. **Change requested** (`gMusicChangeFlags`, `MUSIC_CHANGE_ASKED`): wait out the delay.
2. **Stop the old song** (`MUSIC_CHANGE_STOP`): stop music slot 0.
3. **Start the new one** (`MUSIC_CHANGE_START`), once slot 0 has stopped:
   - `LoadSequence(0, song)` reads the song from the ROM into the slot's buffer (an odd length is rounded up);
   - `SetBGMVolume` applies the volume setting;
   - `StartSequence(0)` hands the song to libultra's compressed-sequence player (`alCSeqNew`, `alCSPSetSeq`,
     `alCSPPlay`) with every channel's effect mix at 0x18.

The music volume setting (the Start menu's Environment page) picks one of `gMusicVolumeLevels` (0, 120, 180, 220, 255).
`ApplyMusicVolume` sets the players to `(level << 7) + 0x7F`. `StartMusicFadeOut(frames)` fades the playing song out by
0x8000 / frames a frame.

### What plays where

| Requested by | Song |
|---|---|
| A place: `FindMapBGM` on a field start, after a battle and after a victory | `gMapBgmTable` (72 rows; a place's song goes by the place, `SONG_MELRODE`, or by what its places share, `SONG_FIELDS`, `SONG_HOUSES`; the comments in `sound_ids.h` list every map and room) |
| A random encounter (`RollRandomEncounter`) | `SONG_BATTLE` (13) |
| A boss (`StartScriptedBattle`) | `SONG_BOSS_BATTLE` (0); the last boss `SONG_LAST_BOSS_BATTLE` (41) |
| A battle won (`StepBattleRound`) | `SONG_VICTORY` (43), then the place's song |
| Brian knocked down | `SONG_KNOCKED_DOWN` (30) |
| The save pages an inn's rest opens (`MenuLoop`) | `SONG_SAVE_PAGES` (19) |
| The intro (the intro overlay's `Intro_Update`) | `SONG_OPENING` (27), once through (it has no loop). In ares it starts a few seconds into `MODE_SPLASH`, and the title screen that Start skips to plays no song |
| The ending's scenes (`gEndingScenes[].music`, `LoadEndingScene`) | `SONG_ENDING` (38) for scenes 0-5, `SONG_ENDING_LAST_SCENE` (42) for the last |
| The epilogue (`EpilogueLoop`), on into the staff credits | `SONG_EPILOGUE` (20). It loops forever: each of its six tracks goes back to its own loop start (count byte 0xFF) over the same 107,520 ticks, about 206 seconds at its tempos (read from the song with `tools/cmf.py`). The epilogue and the credits last about 6 minutes ([VIEW.md](VIEW.md), Pacing; the frame counts in [GAME_FLOW.md](GAME_FLOW.md)), so it plays through once and starts over before the last scene fades it out |

Map 11's rooms 3-7 and map 30's room 6 have no music.

No request reaches songs 4, 16, 17, 28, 29, 32 and 40 [static: every request and every value enumerated]:
- Every request comes from one of the places in the table above, or asks for silence (`SONG_NONE`). The values they read
  are constants, `gMapBgmTable`'s 72 rows, the seven rows of `gEndingScenes` (`EndingLoop` takes them in order), and
  `gPendingSound`, which is only ever its starting 0 or -1. No code writes either table.
- Every call of the request functions and of the sequence loads in the machine code is one of these sites, and none goes
  through a pointer. The second music slot's path is never taken (below).
- The code kept as assembly (the seven functions, the SDK, the boot entry) requests nothing. The intro's scene player
  and the epilogue's backdrop only fade the music out (`StartMusicFadeOut`).

So the game never plays these seven. Each holds the same bytes as the song at its index in Quest 64's US release, whose
place table names none of them either. A modified build can play one by naming it in a request or in a row of
`gMapBgmTable`. Never requested does not mean removable: a song's number is its row in the sequence bank's header ("The
songs", below), so removing one renumbers every song after it, and every request naming those. A build or a port that
leaves one out keeps its row.

### What the source has but the game never reaches

`src/audio/audio.c` has a second music slot and a request path the game never takes:
- `UpdateSoundPlayer` calls `SwitchMusic` only while `gMusicRequest` holds a request, and only `SwitchMusic` sets it.
  `ChangeMusicIfIdle`, its other caller, is called by nothing.
- So slot 1, `LoadMusicSequences` (which would keep song 1 in slot 1), and the request 0x50 + n (song n with a fade-in)
  are all unused.
- Likewise `FieldLoop` would start `gPendingSound` as a song, but nothing sets it to anything but -1.

The music is always slot 0.

## Sound effects

### How a sound plays

`PlaySound(delay, id, level)` works out a volume scale: `gSoundVolumes[id] * level * gSoundVolume >> 16`. The table
holds each sound's volume (entries 70 and 71 hold 0); `level` is 0xFF at every call; `gSoundVolume` is 0xFF, and 0
during the staff credits (`StaffCreditsLoop`).
- With no delay it pushes the sound on the queue (`PushSoundQueue(id, scale, pan 0x40)`), whatever the scale.
- With a delay it parks the sound in one of 16 delayed slots (`gDelayedSounds`); `UpdateSound` counts the slot down and
  then pushes it.
- `PlaySoundNow(id, level)` pushes at once, unless the scale is 0.

A scale of 0 does not silence a sound: a slot takes 0 as no scale and plays the script's own volumes
(`StepLoopingSound`). So while `gSoundVolume` is 0, a sound from `PlaySound` plays at its script's volume and only
`PlaySoundNow`'s (the map models' sounds) are skipped. Whether anything calls `PlaySound` during the staff credits is
not checked here.

The queue holds 8 sounds. On the audio thread, `ProcessSoundQueue` takes one per frame and looks up the sound's script
(`gSoundScripts[id]`). The script's first word picks the slot:
- **0:** one of slots 0-3, by the queue's position. If that slot is still playing another sound, that sound stops; the
  same sound in another of those slots is dropped from it.
- **Nonzero:** slot 4, which holds one sound at a time; the 11 scripts that take it all loop.

`StartSound(id)` selects the sound-effect bank's sound `id` in libultra's sound player and plays it (`alSndpPlay`,
effect mix 0x10) only when that sound is stopped: called while it plays, it leaves it playing, not restarted.
`ProcessSoundQueue` then runs the script's first step at once, in the same call (but a scripted sound queued while it
already holds slot 4, `gLoopingSounds[4]`, is neither started nor stepped again), and `StepLoopingSound` the rest, one
step every that many frames (`UpdateSoundPlayer`).

**A sound requested again.** A request for a sound that is still playing runs its script on the sound as it is, and the
earlier start's envelope still ends it: effects 0x05 to 0x18, whose envelopes end, stop at the earlier instance's time
(its start posted the decay, and the decay the stop).

**A request taken while a stop of the same sound is pending is lost** (a defect of the original, marked `BUG` at
`StartSound`, apart from the rule above). A stop is only posted: by a script's end (`StepLoopingSound`) or by
`StopSound` from the game thread (`StopLoopingSounds`, `StopLoopingSoundSlot4`). The sound player handles it at its next
call within an `alAudioFrame` (its calls at most 16,000 microseconds of output apart) and marks the sound stopped only
after its release, 100 or 500 microseconds over the pitch. Until then `StartSound` finds the sound not stopped and does
not play it, and the stop then ends the sound: the request's whole script runs silent.

What decides is that state alone: **a sound starts only if its last instance has stopped.** The time between two
requests is not the condition. It only makes it more or less likely that the sound has stopped by then.
- **Seen in ares,** on the title's menu with real stick input, for the cursor sound, whose script is 6 retraces long.
  The observation kit's `title_sounds` reads the state that `StartSound` tests. At all 2,208 requests of 46 runs the
  sound played exactly when its last instance had stopped. What that came to, by the time since the last request:
  - **6 retraces:** each request came in the retrace its predecessor's script ended. Right after a sound that had
    played, the stop was only just posted, so that request was lost: every other one was silent.
  - **7 retraces:** the sound had nearly always stopped, but in 12 of 86 runs one of the twelve requests came before it
    had, and was lost; never more than one. Wherever the state was read at such a loss, the sound was still stopping.
    Its release had run past the player's last call in the audio frame between, so the player would end it only in the
    next frame, and a retrace's requests are taken before its frame is made.
  - **8 or 20 retraces:** the sound had stopped every time, and all played.
- **By a reading of the code:** a request 7 retraces after the last is lost as well when the audio frame between has no
  call of the player, which can happen (below), so that the stop itself still waits. And a request after a stop from the
  game thread (`StopLoopingSounds`, `StopLoopingSoundSlot4`) is lost the same way, in slot 4 too, though the slot-4
  scripts all loop and so never end by themselves.

How often play meets any of these was not measured.

### The sound player's queue

Every play, stop, pitch, volume, pan and effect mix is an event in the sound player's own queue. `alEvtqPostEvent` posts
it with no delay, and the player handles it at its next call within an `alAudioFrame`. The player keeps its own timing
in the same queue: the end of a sound's attack, the stop its envelope asks for, the end of a release, and its tick,
which it posts again every 16,000 microseconds of output. The queue has 32 events for all of them
(`gSndpConfig.maxEvents`). With none free, `alEvtqPostEvent` returns at once and the post is lost, with no error and no
count.

**How full it gets.** The highest use seen in the completed runs in ares is 12 events at once. The runs were a new game,
every submap of the 36 maps, the eight boss rooms, the start of a fight with Nepty, a save and its load, and battles
with up to 15 spells. One run reached 12, before its battle began. Every other run stayed at 9 or below, the ones that
took the same steps included, so the peak moves from run to run. (Each music player has a queue of 64 events. Slot 0's,
the one that plays, had at most 27 in use.) These are the highest values those runs showed, not the game's maximum.

**What could fill it** [by the code]. One retrace's posts cannot:
- a script's step posts at most three events (a pitch, a volume, a pan), so the five slots post at most 15;
- the one sound taken from the game's queue posts at most six: the stop of the slot's old sound, the play, the effect
  mix, and its first step's three;
- with the timed events of the sounds that play or are ending, and the tick, that makes at most 29.

Two retraces' posts together could: the scripts allow about 40. The player's calls come 353 samples apart when nothing
else is due, and a frame can be 352 samples long, so now and then a frame passes with no call, and its posts wait for
the next. Whether play ever posts that much then was not shown.

**A full queue stops the game.** Between two calls the player holds its next event, already taken out of the queue. When
a whole frame passes with no call, that event is its tick. The first thing the next call does with it is to post the
tick again, and the waiting requests still fill the queue, so the tick's post is lost. (So is any request past the
32nd.) The call then handles what waits.

With no tick to come, the queue runs empty once the last event is done (a playing sound's own timed stop can put that
off by up to about a second). `alEvtqNextEvent` then returns a wait of 0 and an event of type -1, which no case handles,
and `_sndpVoiceHandler` goes round again for as long as the wait is 0: that call never returns. The audio thread runs
above the game's thread, so the whole game stops.

Forced in ares, by hiding the free events from one post of the tick while a typing sound's events waited: in the six
seconds after it no audio frame was made, and the game did not read the controller once.

A modification that starts more sounds at once should raise `gSndpConfig.maxEvents` (`InitSoundEffects`), at 28 bytes of
the audio heap for each event. (After the reset button's fade-out no more frames are made, so nothing empties the queue
and it can fill; by then that has no effect.)

### The sound scripts

Every sound effect plays through a script: 70 of them in `src/audio/audio.c`, written with the `SS_` macros there:
- **The slot word:** `SS_SLOTS_0_TO_3` or `SS_SLOT_4`.
- **The steps:** `SS_STEP(frames, pitch, volume, pan)` holds the sound that many frames at that pitch, volume and pan:
  - the pitch is `SS_PITCH(n)`, n quarter tones from the sample's own pitch, its pitch played at the output rate
    (`gSoundPitchTable`: -48 to +24; `SS_PITCH(0)` is 1.0, the sample at the output rate);
  - the volume runs 0-0x7FFF; a queued volume scale makes it `scale * (volume >> 8)`;
  - the pan runs 0-127;
  - `SS_KEEP` leaves the pitch, volume or pan as it was.
- **Between steps:** `SS_LOOP_START` and `SS_LOOP_BACK` repeat a run of steps; `SS_END` stops the sound.

59 scripts take slots 0-3, and all of them but sound 0x37's play once (0x37 loops there); 11 take slot 4, and all of
them loop. They run from 1 step to 246.

The long ones are melodies made by pitch-stepping one sample. Sound 27 (`SFX_MAP_SOURCE_1`) has 165 steps. The map
models play them:
- a model whose flags have bit 12 set is a sound source, and bits 8-11 pick one of `gMusicSourceSounds`
  (`SFX_MAP_SOURCE_0`-`_3`: sounds 25, 27, 30 and 32);
- `DrawMapFrame` plays the nearest source in slot 4, louder as Brian comes within 600 units, and stops it farther away.

Models in maps 0, 2, 5 and 11 use sound 27; models in maps 4, 5, 7, 10 and 32 use sound 32. Sounds 25 and 30 are picked
by no map model.

### The sounds

The sound-effect bank has one instrument with 64 sounds; a sound's number is its index there.

The code plays 15 sounds by number, named in `sound_ids.h` for what it plays them for:

| Sound | Name | Played for |
|---|---|---|
| 0x00 | `SFX_CURSOR` | a cursor or page move |
| 0x01 | `SFX_DECIDE` | opening, closing, taking a choice |
| 0x02 | `SFX_CANCEL` | backing out |
| 0x03 | `SFX_TYPING` | each character a message types; the item cursor |
| 0x04 | `SFX_SPIRIT_GAIN` | the spirit window raising an element |
| 0x08 | `SFX_DOOR_OPEN` | a door opening |
| 0x09 | `SFX_DOOR_CLOSE` | a door shutting behind Brian |
| 0x0A | `SFX_ENEMY_KNOCKED_OUT` | an enemy knocked back to 0 HP, removed with a burst at the end of its knockback (`EnemyKnockback`; a spell's instant kill or escape removes one without this sound, the spell's own hit sound playing) |
| 0x0B | `SFX_HEAL` | a healing item |
| 0x13 | `SFX_SPELL_UNDO` | a spell press refused or taken back; the Map page's free cursor put away |
| 0x17 | `SFX_SWISH` | a spell press, a dodge, an enemy's miss, the Map page's free cursor taken up |
| 0x18 | `SFX_HIT` | damage |
| 0x21 | `SFX_FOOTSTEP` | Brian's steps |
| 0x35 | `SFX_STAT_GROWTH` | a stat growing |
| 0x3B | `SFX_ITEM_GET` | an item received; the Wings |

The spell effects name their sounds as data. The fields `sound`, `hit_sound`, `land_sound` and `trail_sound` of the
spell bank's `SpellAnimDef` records use 27 sounds, from 0x07 up to 0x3F; some are also named above (0x0B, 0x17, 0x35,
0x3B).

22 sounds have no use found in the code or the spell records: 0x05, 0x06, 0x0E, 0x12, 0x14, 0x1A, 0x1C, 0x1D, 0x1F,
0x23-0x26, 0x28, 0x2B, 0x2D, 0x2F, 0x32-0x34, 0x36 and 0x37. Sounds 0x19 and 0x1E are only `gMusicSourceSounds` entries
that no map model picks (above). Other data this source keeps as bytes could still use them.

## The sound data as source

### The bank files

A bank file (.ctl) holds an `ALBankFile`, its `ALBank`, the bank's `ALInstrument`s, each instrument's `ALSound`s, and
the `ALEnvelope`s, `ALKeyMap`s, `ALWaveTable`s, ADPCM codebooks and loops the sounds point at.
- **The music bank:** 29 instruments (the songs' programs 0-28), 52 sounds, 47 samples; its sampleRate 22,050.
- **The sound-effect bank:** 1 instrument with 64 sounds, 28 samples; its sampleRate 44,100, which no code reads: the
  effects play at the output rate ("The samples", below).

`./configure` writes each file as typed records (splat's `audiobank` type, `tools/splat_ext/audiobank.py`):
- **One variable per record, in the file's order.** Each pointer is the name of the record it leads to. A wavetable's
  sample is named too: its base is the sample's label in the bank's table (`gMusicSample05`), and its length the label's
  `_len` symbol (`gMusicSample05_len`). Both follow the table, so a sample that changes size moves the ones after it,
  and every wavetable keeps up.
- **Pointers as offsets.** The file stores offsets from its own start where the types hold pointers, and `alBnkfNew`
  turns them into pointers once the game has read the file into the heap. The build links each bank file at address 0,
  so a record's name is its offset: a change of layout keeps every pointer right.
- **Alignment.** The SDK's instrument compiler (ic) put every record on an 8-byte boundary with zero fill; `BANK_RECORD`
  (`src/audio/audiobank.h`) gives each record that alignment. Each codebook is 8 bytes longer than its predictors: the
  `tail` member, zeros nothing reads (all 75 codebooks have them; that ic wrote them so is inferred).
- **Names and comments.** The sound-effect bank's sounds are named by number (`gSfxCtlSound08`) with the game's name
  beside them; the comments say which records use each envelope, keymap, wavetable, loop and codebook.

### The samples

Each bank's samples are VADPCM data in its table (.tbl), which the synthesizer streams from the ROM as voices need it.
The source keeps every sample as PCM.

- **The files.** `assets/audio/samples/music/sample_NN.wav` (47) and `assets/audio/samples/sfx/sample_NN.wav` (28).
  - Each is 16-bit, one channel, at 22,050 Hz, the rate the game asks its audio for: a nominal rate, since the NTSC
    output runs at about 22,047.9 Hz (the library computing with 22,047), 0.01% lower, about 0.16 cents.
  - **The effects play at the output rate.** The sound player holds no bank: it plays an effect's sample at the output
    rate times the sound's pitch, so at pitch 1.0 an effect plays at that rate, and the sound-effect bank's 44,100 is
    read by no code. Seen in ares: a sound's sample was fetched at 0.90 to 0.96 of the rate the output rate implies,
    never twice it (each pitch change showing one audio frame late); that the microcode plays what is fetched is the
    library's design. And 18 of the 20 effects whose envelopes end (0x05 to 0x18) end them within 2 ms of their sample's
    end at the output rate, twice the time the sample would last at 44,100 (0x12 loops its sample; 0x18's envelope ends
    first). Played at 44,100 Hz an effect sounds an octave high and twice as fast, and a 44.1 kHz recording put into an
    effect's WAV unchanged plays an octave low. Whether the music player reads its bank's rate was not examined; the
    music bank's says 22,050.
  - **Kept edits saved against the old header.** The extraction wrote the effects' WAVs at their bank's 44,100 Hz before
    it wrote 22,050. A kept edit of an effect's WAV saved then names the old header, so `./configure` stops on it once
    ("the extracted sound is not the one ... replaces"). Copy your kept WAV,
    `asset_patches/audio/samples/sfx/sample_NN.wav`, to the generated file's place (`./configure` removed it) and save
    it again (`python3 tools/asset_patches.py save assets/audio/samples/sfx/sample_NN.wav`): the samples are the same,
    and so is the build. If your WAV's header still says 44,100 Hz the build warns: an edit of the game's own sample
    plays as it should, only its header being off (set it to 22,050 Hz and save it again to quiet the warning), while a
    sound recorded at 44.1 kHz plays at half its speed and pitch and needs resampling to 22,050 Hz.
  - A sample's number is its place in its table, by offset.
  - The table's file lists, beside each label, the wavetables that play it and the instruments or sounds that use them.
- **What they are.** The extraction decodes each sample from the ROM with ZeldaRET's VADPCM code
  ([tools/vadpcm/PROVENANCE.md](../tools/vadpcm/PROVENANCE.md)).
  - The decoder searches, frame by frame, for PCM whose encoding is exactly the ROM's frame.
  - For 2,428 of the 42,832 frames that PCM differs from the plain decode's.
  - So a WAV is PCM that encodes to the game's data. It is not the original recording, which the ROM does not hold.
- **The pad byte, which nothing plays.** 38 samples' lengths end in one zero byte: their frames are odd in number, and
  each is padded to an even length (9N+1).
  - The library never plays that byte. The first time a voice uses a wavetable, `alLoadParam` rounds the wavetable's
    length down to whole 9-byte frames, in RAM.
  - Seen in ares: `SFX_DECIDE`'s sample 0, 3,934 bytes in the bank, read 3,933 bytes from its second voice on.
  - The encoder writes the same pad for a new sample of an odd number of frames.
- **The tables.** `assets/audio/music_samples.samplebank.s` and `sfx_samples.samplebank.s`
  (`tools/splat_ext/samplebank.py`).
  - Each sample has its label, the `.incbin` of its encoding, its end label and its `_len` symbol.
  - Each sample starts on an 8-byte boundary and each table ends on a 16-byte one, as the originals do.
  - The tables are linked at address 0, so a label is the sample's offset in its table.
- **The build.** configure.py writes one rule for each `.incbin`.
  - `tools/vadpcm.py encode` encodes the WAV with the codebook of the wavetables that play the sample, read from the
    bank's typed records.
  - It also checks that the encoding gives the loop state the bank's loop record holds.
  - For the original samples the encodings are the ROM's bytes, so the build stays byte-identical.
- **The checks.**
  - At every extraction, each sample is decoded, encoded again by the same tool and compared with the ROM, and each
    loop's state with the bank's. Any difference stops `./configure`.
  - A sample is never kept as the ROM's bytes instead.
- **The codec.** `./configure` builds `tools/vadpcm/` with the host's C compiler (`cc`, or `$CC`), so the build needs
  one. The flags are fixed; `PROVENANCE.md` says why.

### The songs

The sequence bank holds "S1", the song count, then each song's offset and length. The 44 songs follow it, in libultra's
compressed MIDI: per-channel tracks, note-ons that carry their duration, loop marks, and pattern compression. All have a
division of 480 ticks; they run from 355 to 19,756 bytes.

`./configure` writes the bank as assembler data (splat's `seqbank` type, `tools/splat_ext/seqbank.py`):
- `assets/audio/songs.seqbank.s`: the header, whose offsets and lengths the assembler computes from each song's labels,
  then each song as an `.incbin` of `assets/audio/songs/song_NN.cmf`;
- after a song, the 0-3 bytes the original carries before the next 4-byte boundary. Nothing reads them, except that
  `LoadSequence` rounds an odd length up and so reads one. A replaced song keeps them after it, before the alignment:
  harmless, and the line may go with the song.

The segment is linked at address 0, so a song's label is its offset, as `alSeqFileNew` expects. The assembler lists the
song files as the object's dependencies, so changing one rebuilds it. It also stops on a song longer than 0x8000 bytes
(below).

### The compressed MIDI, as the game's player reads it

`tools/cmf.py` turns a song into a standard MIDI file and back. It follows the manual's 19.4 as the player reads the
format: `alCSeqNextEvent`, and the byte reader before it (the SDK code at 0x8003BC30).
- **Tracks.** One per channel, each event after a delta time (a variable-length number).
- **Notes.** A note-on carries its duration, a variable-length number that does not count toward the next delta, and
  there are no note-offs.
- **Channel messages.** Program change and channel pressure take one data byte; the others take two.
- **Running status.** It holds, but the player clears it after a tempo event and after either loop mark.
- **Meta events.**
  - tempo: `FF 51 tt tt tt`;
  - end of track: `FF 2F`;
  - loop start: `FF 2E nn FF`. The player reads nn and drops it: a loop end goes back to a place, not to a number;
  - loop end: `FF 2D cc cc dddddddd`.
- **Loop ends.** The player reads a loop end's six bytes straight from the song, not through the byte reader.
  - The count is stored twice, the second copy being the current count, which the player decrements in the song's
    buffer.
  - At the loop end the player exits when the current count is 0, and restores it. Otherwise it decrements it, unless it
    is 0xFF, and goes back dddddddd bytes from the loop end's end to the event after the loop start.
  - So a count of c plays the loop c + 1 times, and 0xFF plays it forever. Every loop in the game's songs plays forever.
  - Each track loops at its own loop end: `alCSeqNextEvent` keeps each track's own delta and place, and a loop end moves
    only its own track. So tracks whose loops differ in length drift apart at every pass. Four songs have such tracks:
    `SONG_MELRODE` (2: track 0, which carries the song's 30 tempo events, loops 10 ticks shorter than the others),
    `SONG_BLUE_CAVE_2` (11: track 7, 40 ticks shorter), `SONG_NEPTYS_LAIR` (14: track 8's loop starts at tick 1,920, so
    it is 1,920 ticks, four quarter notes, shorter) and song 17 (track 9, 480 ticks longer), which nothing requests. The
    three others play in Melrode, Blue Cave's rooms 3-4 and Nepty's lair (map 35). That is the original's data played as
    the player plays it, not a defect; a player that loops a song as a whole would change those songs.
- **Patterns.** `FE hh ll nn` repeats nn bytes found hhll bytes before the `FE`; `FE FE` is a literal 0xFE. Bytes inside
  a repeat are plain data.

In a standard MIDI file (type 1, the song's division of 480), `cmf.py decode` writes:
- **Tracks.** One MIDI track per song track. Each opens with a channel prefix (`FF 20`), which keeps a track of tempo
  events with its channel.
- **Notes.** Each note is a note-on and a note-off its duration later.
- **Loops.** The controllers the SDK's midicomp reads (the manual's 20.5):
  - 102 starts a loop, its value the loop's number;
  - 103 ends the loop of that number;
  - before each end, 104 (counts 0-127) or 105 (128-255, value + 128) sets the count. In the manual's words it
    "specifies the number of times the looped section should play"; 0, the default, loops forever, and a count holds for
    the loops after it until changed. So a count of n is written as the byte n - 1, and 0 as 0xFF.
  - Where two loop starts of a track share a number, the later one gets the lowest free number; the player never reads
    it.

`cmf.py encode` reads such a file back:
- **Channels.** Each channel's events go to its track. A tempo event goes to the track its channel prefix names (or the
  track's own channel).
- **Notes.** A note-on and its note-off become one note with its duration.
- **Loops.** A loop end goes back to the latest start of its number.
- **Order within a tick.** Events at one tick keep their order. At a loop start's tick, the events after controller 102
  are inside the loop, so an editor that reorders a tick's events can move a note out of it.

What it cannot represent or leaves out:
- **Refused:** a system message other than system exclusive, a note with no end, a loop that ends before it starts, and
  a loop with no event inside it or no length (the manual asks for an event between a loop's start and end; a forever
  loop of no length would never let time pass). `cmf.py decode` refuses a song with a note of velocity 0, which standard
  MIDI would read as a note-off (the game's songs have none).
- **Left out, and reported:** system exclusive (an editor's GM or GS reset), meta events other than tempo (track names,
  texts, time and key signatures), chunks other than tracks, note-off velocities, and a note-off with no note.
- **Read as editors write it:** running status carried on after a meta event, which the format does not allow but some
  editors write.
- **Not written:** the encoder writes no pattern compression, so a song comes out larger than the original. Song 20, the
  largest, comes out at 29,972 bytes.
- **Over 0x8000 bytes:** a longer song is refused.

`cmf.py check SONG...` decodes each song, writes and reads it as standard MIDI, encodes it and decodes it again.
- **All 44 songs agree throughout:** each track's events in order, their times, the notes' durations, the controllers,
  programs, tempo, and which start each loop end goes back to.
- **Song 43**, which uses no patterns, re-encodes to its original bytes exactly.
- **Seven songs** (2, 5, 12, 13, 14, 15 and 18) have, in track 9, a second loop end after a loop that plays forever,
  going back to no loop start (a distance of 0xFFFFFF). The player never reaches it; the decoder leaves it out and says
  so.

`python3 tools/test_cmf.py` covers what the 44 songs do not hold, each case replayed as the player plays it: 0xFE bytes
the encoder must double, finite, long and nested loops, a loop distance holding 0xFE, the refusals, and a file as
editors write one.

The original songs are never re-encoded: the build uses their files as the ROM has them.

## Changing the audio

To keep any change to a generated file, save it with `python3 tools/asset_patches.py save <file>`
([ASSETS.md](ASSETS.md)). `./configure` writes the files from the ROM each time.

- **A sound's character.** Edit its records in `assets/audio/sfx_bank.audiobank.inc.c`:
  - the wavetable it plays (any other sample in the bank);
  - the envelope's times, which decide how long the sound lasts: the sound player stops it by itself after the attack
    time and then the decay time, each divided by the pitch, unless the decay time is -1, when it lasts until its script
    ends. Sounds 0x00-0x04 and 0x19-0x3F share an envelope with a decay of -1. Each of 0x05-0x18 has its own, 82 to 844
    ms: 18 of them stop as their samples end, 0x12 stops its looping sample at about half a second and 0x18 (`SFX_HIT`)
    stops at 92 ms of its 284. A longer sample swapped into one of these is cut at the old time unless its decay is
    lengthened too;
  - the envelope's decay volume, which scales every volume the script sets (`alSndpSetVol` ramps to decayVolume times
    the volume over 1 ms), and its release time, the fade when the sound stops;
  - the sound's `samplePan`.

  The sound player (the SDK code from 0x8003C6C0; its events: the play posts the decay after the attack time, the decay
  posts the stop after the decay time, the stop posts the end after the release) never reads an effect's keymap: an
  effect's pitch comes from its script alone. The envelope's attack volume and the sound's `sampleVolume` (read by
  `alSndpAllocate`) set only the first volume, which the script's first step, run in the same call
  (`ProcessSoundQueue`), replaces in the same audio frame: they likely change little (not measured).
- **An instrument.** Edit its records in `assets/audio/music_bank.audiobank.inc.c`. Here the keymap counts: the
  compressed-sequence player plays a note `(key - keyBase) * 100 + detune` cents from the sample's own pitch (the SDK
  code at 0x8003A9A0).
- **A sound's shape in time.** Edit its script in `src/audio/audio.c`: the steps, pitches, loop and slot.
- **What the game plays.** Change the names in the code (`PlaySound(..., SFX_...)`, `RequestMusic(SONG_...)`) or
  `gMapBgmTable`'s rows (`src/audio/sound.c`).
- **A song.**
  1. Decode it: `python3 tools/cmf.py decode assets/audio/songs/song_NN.cmf song.mid`.
  2. Edit `song.mid` with a MIDI editor. No particular editor has been tested: `tools/test_cmf.py` reads a file written
     the way editors commonly write one, and `cmf.py encode` refuses or reports what it cannot represent (above). Its
     programs are the music bank's instruments 0-28; keep the loop controllers.
  3. Encode it into a file outside `assets/`: `python3 tools/cmf.py encode song.mid mods/song.cmf`.
  4. Point the song's `.incbin` in `assets/audio/songs.seqbank.s` at that file and keep the change.

  The header's offset and length, and every song after it, follow. Any compressed-MIDI file of any length up to 0x8000
  bytes can be pointed at the same way.
- **A sample.** Each change is kept with `python3 tools/asset_patches.py save`. A sample's WAV is 16-bit PCM, one
  channel, of any length, at 22,050 Hz: the game plays it at that rate at its natural pitch whatever the file says, and
  the build warns at another rate. There are two routes.
  - **Replace one in place.** Edit or overwrite its WAV under `assets/audio/samples/`, then:
    1. Design a codebook for it: `python3 tools/vadpcm.py book <the WAV>` prints a `BookRec2x4` record. Put its
       coefficients in the codebook record that the sample's wavetable names.
    2. If it loops, set the loop record's start and end (in samples) and its state.
       `python3 tools/vadpcm.py loop --bank <the bank file> --book <the codebook> --start S --end E <the WAV>` prints
       the record. If the state is wrong, the build stops and prints the right one.
    3. Save the WAV (kept whole, as an image is) and the bank file (kept as a patch).

    Every wavetable that plays the sample changes with it. Its length and the later samples' offsets follow by
    themselves.
  - **Add one.** Put the WAV outside `assets/`, such as `mods/audio/new.wav` (`./configure` rewrites `assets/`). Then:
    1. In the table's file, before its last `.balign 16`, add `.balign 8` and the sample's entry, written as the others
       are: its label (the next number), `.incbin "build/mods/audio/new.vadpcm"` (the encoding of `mods/audio/new.wav`),
       its end label and its `_len` symbol.
    2. In the bank file, add:
       - a codebook record (`tools/vadpcm.py book`);
       - a wavetable that names the label and its `_len`, and a loop record if the sample loops;
       - the new records' and labels' declarations, with the others at the top.

       Then point the sound or the instrument that should play it at the wavetable.
    3. Save both files.

  The codebook design is ZeldaRET's CC0 version of the SDK's `tabledesign`, with its defaults: order 2, 4 predictors. A
  sample has one encoding, so two wavetables that play it must name the same codebook and loop.

### Limits a change must respect

- **The music rows** are `MAP_BGM_ROWS` (0x48, `src/audio/sound.h`), which `FindMapBGM` counts down from; an added row
  needs it raised (the compiler refuses more rows than it, and `tools/check_decls.py` fewer). The first row that matches
  wins, so a room's own row must come before its map's default row (`BGM_ANY_ROOM`). A row's song is a signed byte.
- **A song must fit 0x8000 bytes,** the slot's buffer (`InitMusicPlayer`). The build stops on a longer one (an assertion
  in `songs.seqbank.s`), and `cmf.py encode` refuses one.
- **The heap.** `InitMusicPlayer` and `InitSoundEffects` read each bank file into the 0x68000-byte heap whole, so a
  larger bank file takes more of it.
  - An added wavetable takes 0x18 bytes of the bank file (its 0x14-byte record, on an 8-byte boundary), and a codebook
    of order 2 with 4 predictors 0x90 (with its 8-byte tail). One of each made the demonstration's sound-effect bank
    0xA0 bytes larger: the bank's end is padded to 16 bytes.
  - The samples stream from the ROM and take no heap.
  - The heap's free space: start-up allocates 321,440 of its 425,984 bytes, and in the run that tracked the heap's
    cursor the top 104,544 were never allocated (docs/MEMORY.md).
- **A sample's encoding.**
  - The build encodes a sample with the codebook of the wavetables that play it. A sample that no wavetable plays cannot
    be built, since nothing gives it a codebook.
  - A looping sample's loop state must be the one the encoding computes.
  - The build stops on either, with the reason.
  - Give a wavetable's base and length as its sample's names, as the extraction writes them
    (`(u8*)gSfxSample28, (s32)gSfxSample28_len`). The build reads a sample's codebook from the wavetables whose base
    names it, and stops when such a wavetable's length is not the sample's `_len`, or when a wavetable is written in
    another form (a length without its `(s32)` cast, for one). A wavetable whose base is a number is not checked, and
    its number stays as it is when a sample before it changes size. A sample that no wavetable names gets no codebook,
    and the build stops.
- **Sound numbers.** `gSoundIds` has an entry for each of the bank's 64 sounds. `gSoundVolumes` has 72 entries and
  `gSoundScripts` 71, so a number from 64 to 69 has a volume (250) and a script but reads past `gSoundIds`. 70 has a
  volume of 0 and a NULL script, which `ProcessSoundQueue` would read through. Any number outside 0-70, 71 among them,
  gets sound 0's script (`SelectSoundScript`) and still reads past `gSoundIds`.
- **A modified build** is checked as [ASSETS.md](ASSETS.md) describes; a change of size moves the segments after it,
  which the code finds by their linker symbols.

## Memory and timing hazards

Read from the code; not observed running.

| Hazard | The original | A modder or a port |
|---|---|---|
| `__amDmaNew` links 32 DMA buffers but gives memory to the first 31; the last keeps a NULL buffer | the voices would have to hold more than 31 chunks at once (a chunk is kept for the three frames after its last use): the 32nd read would DMA 0x500 bytes to the address NULL, and the next would take a NULL buffer from the free list | more voices or busier banks raise the demand; a port's DMA routine should not reproduce the limit |
| `audDMAIOMesgBuf` has 32 entries and `nextDMA` is reset each frame | more than 32 reads in one frame would run past it | as above |
| The reads' completion messages go to a one-slot queue that nothing empties (`__clearAudioDMA` does not take them, unlike the SDK's) | after the first read the queue stays full and later messages are dropped; nothing waits for a read, so a chunk is used on the assumption that its read has finished | a port that delays its reads must finish them before the frame's synthesis |
| Sound 63's script has a volume of 0x8CA0, above 0x7FFF | `alSndpSetVol` takes an s16, so the step's volume arrives negative; what the synthesizer then does is not checked | keep script volumes at or below 0x7FFF |
| A sound number of 64 or more | no code or spell record uses one | it reads past `gSoundIds`, and 70 through a NULL script (above) |
| The sound player's event queue (32 events) | the highest use seen in the completed runs in ares is 12, which is not shown to be the game's maximum; a full queue loses the player's own tick, and the whole game stops ("The sound player's queue") | more sounds at once raise the demand: raise `gSndpConfig.maxEvents` |
| The sound queue (8) and the delayed slots (16) | the queue is a ring with no full check: a ninth sound pushed before the first is taken overwrites it; a delayed sound finding the first 15 slots busy takes the 16th, whatever it holds | a burst of sounds loses some |

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

The game's own audio code is portable C: the requests, the queue, the scripts and the music change. What a port must
supply is libultra's audio library and the audio microcode. In this source the library is SDK assembly and `aspMain` is
a binary. Which libultra the library is, is in the platform report ([PLATFORM.md](PLATFORM.md), "Which libultra"): no
single release compiles to all of it, and of its audio functions `alSynStartVoiceParams` and `alSynSetFXMix` compile
only from 2.0I-or-earlier source. A host synthesizer that replaces it keeps the shared voices and their stealing, each
track's own loop and a playing sound's rules, and serialises the two threads' calls (above).

The game uses the library as follows:
- **Set-up:** `alHeapInit` on the 0x68000-byte heap; `alInit` with the configuration above; the game's allocations from
  the heap (`alHeapDBAlloc`); `alBnkfNew` on each bank file; `alSeqFileNew` on the sequence bank's header.
- **Music:** two compressed-sequence players (`alCSPNew`: 64 voices, 64 events, 16 channels; only slot 0 plays).
  `alCSeqNew`, `alCSPSetSeq`, `alCSPPlay`, `alCSPStop`, `alCSPSetVol`, `alCSPGetVol`, `alCSPGetState`, `alCSPSetBank`,
  `alCSPSetChlFXMix`.
- **Sound effects:** one sound player (`alSndpNew`: 80 sounds, 32 events). `alSndpAllocate` once per bank sound, then
  `alSndpSetSound`, `alSndpPlay`, `alSndpStop`, `alSndpSetPitch`, `alSndpSetVol`, `alSndpSetPan`, `alSndpSetFXMix`,
  `alSndpGetState`.
- **Each frame:** `alAudioFrame` into a command list, which the RSP runs with `aspMain`, then the AI plays the buffer
  (`osAiSetNextBuffer`, `osAiGetLength`).
- **Sample data:** the library asks for it through the DMA routine the game gives it (`__amDma`), with ROM addresses of
  the .tbl.

A port can keep the library as it is and run the command lists with a host implementation of `aspMain`. Or it can
replace the library with a host synthesizer that gives the same calls the same meaning: it reads the bank records, plays
compressed MIDI, and decodes VADPCM. The data a host needs is all in the forms above:
- the bank files' records;
- the samples, as PCM in the WAV files, or as the VADPCM the build encodes them to, an effect's played at the output
  rate times its pitch (not at its bank's 44,100);
- the songs.

## Limits

- **Names from the code.** A sound is named by what the code plays it for, and a song by what requests it or where. How
  a sound or song sounds is not recorded here.
- **Larger songs.** `cmf.py` writes no pattern compression, so an edited song is larger than the original. The largest
  re-encoded song (20) leaves 2,796 bytes of the buffer; a song edited beyond the buffer would need compression, which
  this source does not write.
- **The samples are not the original recordings.** Each WAV is PCM that the decoder found to encode to the ROM's frames.
  2,428 frames differ from the plain decode.
- **The codec's determinism is shown on x86-64 with gcc 14.2 only.**
  - At -O0, -O2 and -O3, with and without FMA contraction, every build gave the same PCM and the same encodings.
  - With -O3 -march=native, 6 samples decoded to other PCM, which still encodes to the ROM's bytes.
  - Other compilers and architectures were not tried.
  - The extraction's own check (decode, encode, compare) stops `./configure` on a host whose codec encodes other bytes.
    A host whose codec decodes other PCM that still encodes to the ROM's bytes passes it, with other WAV files. A kept
    WAV edit then stops `./configure` there, because the WAV it replaces is not the one that host extracted.
- **Unused sounds:** listed above, as not found rather than unused. The seven songs no request reaches are shown never
  requested ("What plays where").
- **Measured use, not limits.** The heap's free space is measured in the runs [MEMORY.md](MEMORY.md) lists. The DMA
  buffers are measured in ares, in a new game, every submap, the eight boss rooms, a save and its load, battles with up
  to 15 spells, and the start of a fight with Nepty. At most 17 of the 31 buffers were in use at once, and at most 7
  reads started in one audio frame, each of which takes one of `audDMAIOMesgBuf`'s 32 messages. These are the runs'
  peaks, not the game's maximum: a busier moment than any of them could use more.
