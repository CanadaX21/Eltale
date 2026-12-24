# The intro, the title, the ending and the credits

[Documentation](README.md) · Rendering and presentation

This page describes the presentation sequences outside normal play: the splash and intro, the title screen, the ending,
the epilogue and the staff credits. The build creates each of them from editable source files, listed below, which
`./configure` extracts from your ROM.

**Where to find the rest.** [GAME_FLOW.md](GAME_FLOW.md) has the order the game plays them in, and
[ASSETS.md](ASSETS.md) how to keep a change.

| What | Mode, loader | Segment, RAM | Files in `assets/` | Types, declarations |
|---|---|---|---|---|
| the splash and intro's images | `MODE_SPLASH`, `LoadOvl_Splash_and_Intro` | `intro_overlay` at the overlay slot | `cutscenes/intro/`: the images and palettes | `src/cutscenes/scene2d.h`; `cutscenes/intro/intro.h` |
| the title's art and prompts | `MODE_TITLE`, `LoadOvl_TitleScreen` | `title_overlay` at the overlay slot (0x8020C0D0) | `interface/title/`: the images and palettes, the prompts' texts (`title_texts.strings.txt`) | `src/interface/title/title_data.h` |
| the ending's scenes | `MODE_ENDING`, `EndingLoop` | `event_blob_a` at `gEventBlob` (0x801C0000) | `cutscenes/ending/ending.textrecords.inc.c`, `ending.strings.txt` | `EndingScene`, `TimedTextPage` (`cutscenes/ending_text.h`); `src/cutscenes/ending_data.h` |
| the epilogue | `MODE_EPILOGUE`, `LoadOvl_Epilogue` | `credits_overlay` (its historical name) at the overlay slot | `cutscenes/epilogue/`: `tables.records.inc.c`, the images | `src/cutscenes/scene2d.h`; `src/cutscenes/epilogue/epilogue_data.h` |
| the staff credits | `MODE_STAFF_CREDITS`, `StaffCreditsLoop` | `event_blob_b` at `gEventBlob` | `cutscenes/staff_credits/`: `paths.records.inc.c`, `lists.records.inc.c`, the images and palettes | `SceneEntry`, `CameraPath`, `CreditImage` (`cutscenes/staff_credits.h`); `src/cutscenes/staff_credits_data.h` |

Every pointer in these files is a name, so a record, a text or an image may change size and what points at it follows. A
count stored beside its list's pointer is written `ARRAY_COUNT` of that list; the epilogue header's count of cue lists,
which does not point at its lists, stays a number. Two counts live in the code: the ending's scenes
(`ENDING_SCENE_COUNT`, 7) and the staff credits' (`CREDIT_SCENE_COUNT`, 14). Each data file checks its scene table
against its count when it builds, so a scene added or removed changes the count with it.

**On this page:** [The splash and intro](#the-splash-and-intro) · [The title](#the-title) · [The ending's
scenes](#the-endings-scenes) · [The epilogue](#the-epilogue) · [The 2D scene engine](#the-2d-scene-engine) · [The staff
credits](#the-staff-credits) · [Changing a scene](#changing-a-scene) · [For a port](#for-a-port)

## The splash and intro

The splash-and-intro overlay (`intro_overlay`, `MODE_SPLASH`, loaded to the overlay slot by `LoadOvl_Splash_and_Intro`)
runs first. `IntroLoop` calls its entry, `Intro_Init`, and `BuildFrame` calls `Intro_Update` once a frame: 2 keeps the
intro running, 0 (its scene has ended) and 1 (START skipped it) go on to the title, 1 with main's `D_8006CC80` set. Its
code is two files (`cutscenes/intro/intro.h`): `src/cutscenes/intro/intro.c` (the entry, `Intro_Update`, the scene
player and its drawing, its copy of the 2D scene engine) and `intro_screens.c` (the screens below). Its data: each code
file's own variables and its functions' statics, then a third file, `intro_data.c`, data only: the display lists and the
scene's tables typed (`scene2d.h`); its images and palettes follow, typed (below). What `Intro_Update` does, read from
its code:

- **The start-up checks.** With no controller it draws "Turn off the power and connect a controller"
  (`Intro_DrawNoController`) every frame. Then, once, the Controller Pak check (Intro_Update's static `sPakCheck`) scans
  the controller's pak (`ScanControllerPak`). After its errors -1 and -2 the Rumble Pak and the Transfer Pak are tried
  (`osMotorInit`, `osGbpakInit`). If either answers, or the error is -3, something other than a Controller Pak is there;
  if neither does, nothing is. A Controller Pak whose `gPakNotes` entry has 0x2000 set gets the room notice, and any
  other goes straight on.

  The screen the check chose stays until the player answers. It says one of three things: that there is not enough room
  for the game's 1 note and 2 pages (`Intro_ShowPakFull`, until A or START), that there is no Controller Pak
  (`Intro_AskNoPak`), or that something else is in its place (`Intro_AskOtherPak`). The last two ask whether to play on
  without saving. Both also hold an image asking to turn the power off, connect a Controller Pak and turn it on again.
- **The splash screens** (Intro_Update's step, its static `sStep`, 0 to 2), each fading in, held and fading out
  (`gIntroFadeAlpha`, `gIntroFadePhase`, `gIntroTimer`): "Licensed by NINTENDO" (`Intro_PlayLicenseSplash`, its alpha 16
  a frame, held 90 frames), the Imagineer logo (`Intro_PlayImagineerSplash`, 8 a frame, held 100) and "imagineer
  INTERACTIVE" (`Intro_PlayInteractiveSplash`, 8 a frame, held 120). START ends the second and the third, and with them
  the intro (`sSplashSkipped`, the 1 above). The step starts at 1, its value in the ROM, and no code sets it to 0: as
  read from the code, the "Licensed by NINTENDO" screen is never shown.
- **A pause** of 45 frames (step 3), then the intro's music (`SONG_OPENING`) and **the scene** (step 4): each frame is
  built into one of two display lists of the overlay's own (`gIntroDisplayLists`, 3,000 commands each), as the
  epilogue's frames are, and `Intro_PlayScene` plays the scene. Its code would start the music's fade at the scene's
  frame 7,680, which play never reaches: the scene ends at its frame 7,511 (seen in ares on the original ROM). START
  fades the whole screen to black (a black image drawn over it, its alpha 10 more a frame) and ends the intro (the 1
  above).

**The images** are in `assets/cutscenes/intro/`, each named in `cutscenes/intro/intro.h` where the C uses it. First come
the scene's, in the order it shows them:
- a staff over a round emblem (`gIntroStaffEmblem`, 304 x 224 CI8), with two palettes: the intro opens on its grey one
  and fades to its own;
- the logo (`gIntroLogo`, 194 x 76 CI8), an orb's glow (`gIntroOrbGlow`, CI4) and a frame's two pieces;
- the island map (`gIntroIslandMap`, 176 x 129 CI8), with a flag set on it at each kingdom (`gIntroMapFlag`, 30 x 30
  CI8);
- the three kingdoms' pictures (`gIntroNorthKingdom`, `gIntroCentralKingdom`, `gIntroSouthKingdom`, 176 x 129 CI8:
  north, central and south as the narration places them);
- the hero (`gIntroHero`, 109 x 179 CI8) and the stolen book (`gIntroBook`, 92 x 103 CI8);
- the narration's seven texts (CI4), and a white strip that 40 sprites tile into the white-out before the closing
  emblem.

Then come the five start-up messages that the screens draw (CI4, 208 wide): four about the Controller Pak, one asking
for a controller. A CI8 image has 256 colours, which the drawing loads whole. A CI4 one has 16, the first of a
256-colour table whose rest, zeros, is a binary piece.
- The orb's glow is stored 64 x 63: its sprites give 64 x 64 and draw within 63 x 63.
- The black image START's fade draws is a black strip (`gIntroBlackStrip`, 320 x 6 CI8, every pixel the same opaque
  black), which the scene player draws 40 times down the screen once START is pressed, its 256 colours loaded whole.
- The splash screens' functions draw "Licensed by NINTENDO" (`gIntroLicenseText`, 208 x 18, 201 columns drawn; its
  screen is never shown, above), the Imagineer logo (`gIntroImagineerLogo`, 176 x 92) and "imagineer INTERACTIVE"
  (`gIntroInteractiveLogo`, 176 x 40), each CI4, the logos in strips of their first 168 columns. The two Controller Pak
  questions draw a cursor (`gIntroCursor`, 16 x 11 CI4, 11 x 11 drawn): the title's cursor and palette, byte for byte.
- One image and its palette have no known reference: `gIntroHolyMagicCenturyText`, 192 x 15 CI4, the words "~ The Holy
  Magic Century ~", with its 16 colours after it (`gIntroHolyMagicCenturyTextPalette`). No code, table or display list
  names either, and no address inside them is formed or stored in the intro's code or data. Their form is read from the
  bytes. They lie as the other CI4 images do: the image, an end command, a 256-colour table whose entries after the 16th
  are zeros, an end command. The colour indices the image uses (0 to 13) are the entries its table defines (14 of its
  16). Its rows agree best at 192 wide, where it reads as text.
- Change an image at its drawn size: the sprites' rectangles say what is drawn, their delays and cues when. An image may
  grow (rows below the drawn part): what lies after it moves, and every pointer follows. The segment links with a
  subalign of 8: three images end off an 8-byte boundary (the hero, the flag, the book), and the link's alignment writes
  the zeros after them that the original holds. Every texture and palette is asserted on an 8-byte boundary.

## The title

The push-start screen draws four things: the background (`gTitleBackground`, 320 x 224 CI8, from the screen's top left);
the logo (`gTitleLogo`, 194 x 76 CI8, at 63, 69); PUSH START (`gTitlePushStart`, 100 x 15 CI8, its first 91 columns
drawn); and the copyright line (`gTitleCopyright`, CI4 stored 160 x 16, 147 drawn, at 85, 178). The menu adds its three
words (`gTitleMenuWords`, 176 x 12 CI4, at x 53, 129 and 203 in row 160) and the cursor (`gTitleCursor`, 16 x 11 CI4)
left of the chosen one. PUSH START stands at 114, 160. Each image has its palette beside it; the copyright line, the
cursor and the menu words load 16 colours, the others 256. The rest of each 256-colour table the title loads 16 of (the
copyright line's, the cursor's) is a labelled binary piece.

- PUSH START and the menu words are drawn by display lists in `src/interface/title/title_menu.c` (`gTitlePushStartDL`,
  `gTitleMenuWord0DL` to `gTitleMenuWord2DL`): their sizes live there, so they can change size with their list. The
  other images are drawn by `TitleScreen_DrawMenu`, with their sizes in its code: an image of another size needs them
  changed with it.
- **The prompts:** `TitleScreen_DrawMenu` holds nine menu states that the game never enters (`TITLE_MENU_PAK_FULL` to
  `TITLE_MENU_PAK_DAMAGED_NO`). Their texts are in `title_texts.strings.txt`: five Controller Pak messages (no room for
  a new game note, the data damaged, no pak, insert a pak, the pak being repaired), yes and no. Their window tiles are
  `gTitleWindowTile0` and `gTitleWindowTile1` (4 x 4 CI8), and the prompts' pointer is `gTitlePromptIcons`, a 128 x 14
  CI8 sheet. These texts select a row before a new line and draw the next line's first glyph without another select,
  which the source text writes as `{row N}` ([TEXT.md](TEXT.md)).
- The segment links with a subalign of 4: PUSH START's 1,500 bytes end on a 4-byte boundary. Every texture and palette
  is asserted on an 8-byte boundary, which the RDP's loads need.

## The ending's scenes

**The letterbox.** The ending's, the epilogue's and the staff credits' loops set `FADE_SETUP` after `BuildColourRamp`,
which clears it (the field's loop runs it at every load), so on each of their frames `DrawScreenFade` first fills two
opaque black bars, the fill rectangles (0, 0)-(319, 40) and (0, 200)-(319, 239) of the 320 x 240 screen
(`gScreenFadeSetupGfx`, [VIEW.md](VIEW.md)). The scene shows in rows 40 to 199 (seen: in this list's 1-cycle mode a
rectangle's last row is not drawn). `BuildFrame` draws them after the world (the epilogue's scene, in its mode) and
before the message windows and the credit images, which show over them.

`EndingLoop` loads `event_blob_a` to `gEventBlob` and plays `gEndingScenes`, `ENDING_SCENE_COUNT` (7) `EndingScene`
records: `LoadEndingScene` loads the scene's map and submap, puts Brian down (`SCENE_SHOWS_BRIAN` in `flags` shows him),
spawns its NPC records, places the camera (position, pitch and yaw in degrees, field of view) and asks for its music.
All of them play at one hour: `EndingLoop` sets the clock to 16,875, the middle of the afternoon
([VIEW.md](VIEW.md#lights-fog-the-sky-and-the-time-of-day)); the staff credits start at 13,500, noon, and run on through
their thirteen outdoor scenes of 600 frames each, so the sky turns to evening in the tenth and the maps' textures in the
twelfth (worked out). Brian has a place in a scene that hides him too, and it matters: people are drawn only within 300
units of it.

`StepEndingText` then takes the scene's text records (`TimedTextPage`) in turn: each copies its text and its speaker's
name to the message buffers and opens a message window. The first opens 60 frames after the scene loads; each next one,
and after the last the scene's fade to black, 15 frames after the window before it closes (the frames count only while
no window is open). `FadeSceneMusic` fades the music out when the next scene's differs, and after the last scene.

**The records and what the player sees.** The data's units and the screen's do not match one to one. The source's names
say "page" for a text record (`TimedTextPage`, a scene's `textPages`, `gEndingScene0Page1Text`), and on screen a record
is a whole message; the message code's own page (`PageMessage`) is one screenful of a window.

| In the data | On screen |
|---|---|
| a text record (`TimedTextPage`) | one message window, opened with a short animation at its `window` type's place: the top of the screen (`MESSAGE_WINDOW_UPPER`, 20 of the 21 records) or the bottom (`MESSAGE_WINDOW_LOWER`, scene 2's), with the "Name" label and the record's speaker's name at its top |
| the record's text | typed into that window a screenful at a time, each up to 3 rows of up to 24 characters; the name stays at the top of every screenful |
| `\f` (0xF0) after a character, or a screenful's 3 rows full | the screenful ends: a quill moves at the window's lower right until A or Z is pressed, then the window clears and the text goes on in it |
| the text's end | the window waits for A or Z (the code's stick test never passes: [INTERFACE.md](INTERFACE.md)), then closes with a short animation; 15 frames later the next record's window opens, or the scene fades out after the last |

So an added record shows as a window closing and another opening, with its own name (the same speaker's or another's),
and an added `\f` as one more screenful of the same window, under the same name. How many screenfuls a text takes
depends on its rows as well as its `\f`s: a part longer than 3 rows takes more than one.
[INTERFACE.md](INTERFACE.md#message-windows) describes the windows.

- The texts and names are in `ending.strings.txt` (the dialogue's encoding, [TEXT.md](TEXT.md)). A text may change
  length up to `MESSAGE_TEXT_SIZE` (1,200) bytes with its end mark and a name up to `SPEAKER_NAME_SIZE` (32), what
  `CopyEndingSpeakerName` copies: a longer one would lose its end mark, and `tools/text_build.py` stops on it (it tells
  a text from a name by the array's name, ending in `Text` or `Name`: an added record's keep those endings). A message
  is added as a record: a name, a text and an entry in the scene's list (`gEndingScene0Pages`); a screenful within a
  message as a `\f` in its text.
- A scene's NPC records must name the scene's submap (`SpawnNPCs` keeps only those), and their models must be in the NPC
  area file that submap loads.
- The file may grow up to `field_shared`'s link address: the scenes on maps 7 and 12 load that block above it. The link
  asserts it, and that `event_blob_b` starts where it ends (`EndingLoop` copies up to there).
- `CopyEndingSpeakerName` copies `MESSAGE_TEXT_SIZE` bytes of a text and `SPEAKER_NAME_SIZE` of a name, whatever the
  string's length: it reads the bytes after a shorter one (the original's). In the original no copy runs past the file's
  end.

## The epilogue

The epilogue overlay plays one 2D scene, in the format the intro's overlay uses too (`src/cutscenes/scene2d.h`). Its
header `gEpilogueScene` holds a list of the sprites and their count; the word at +0x8 is the number of such lists the
code steps through (1: a second list would lie where that word is), and the word at +0xC the number of cue lists (8),
which no code reads (the code names the lists). After the header come:
- 97 sprites (`Scene2DSprite`). Each has an image with its palette and size, a rectangle of it and the rectangle's
  place, its cue list, and its delay: the frames after the previous spawn before it spawns, 0 for the same frame as a
  member of that sprite's group;
- 24 cues in 8 lists. A cue's flags pick the steps that the drawing runs on the sprite's slot, and its frames how long
  each runs: fades of the alpha or the brightness, moves, a rectangle that grows or shrinks, a hold. Its x and y are a
  move's target, which a group's members reach at their offsets from its leader;
- a set-up list and three combiner lists.

- **The painting** (`gEpiloguePainting`, 304 x 224 CI8) has two 256-colour palettes, its colours and its sepia
  (`gEpiloguePaintingPalette`, `gEpiloguePaintingSepiaPalette`), 33 sprites each: the picture turns sepia by palette.
  The sprites, strips of 6 rows, cover rows 0 to 197 of its 224.
- **The narration** (`gEpilogueNarration`, CI4 stored 272 x 310, its sprites drawing 267 wide) has 16 colours.
- Its code is one source file, `src/cutscenes/epilogue/epilogue.c` (`cutscenes/epilogue/epilogue.h`). 3 of its 23
  functions are assembly in the original build, each with equivalent C
  ([PORTING.md](PORTING.md#the-non-matching-configuration)):
  - its frame, `Epilogue_Update`, draws each frame into one of two display lists of its own (`gEpilogueDisplayLists`),
    which main's list then calls, and runs the scene player;
  - the scene player, `Epilogue_PlayScene`, does the spawns, the drawing in two passes (the background, then the rest),
    and each slot's next cue; its state is named from its code;
  - the backdrop behind the scene's end, `Epilogue_DrawBackdrop`, runs from the scene's frame 3,960. It draws two
    pictures of its table, each 37 strips of 6 rows scrolled with wrap-around under an alpha fade. The second fades in
    as the first fades out (its frame 9,900), and the music fades out at its frame 10,530.

The table (`EpilogueBackdropPicture`, in the tables unit) holds one entry of zeros, and the game's one call reads
entries 1 and 2, past it. What it finds there is the painting palette's first 32 bytes: colours, taken for image and
palette addresses and a width. That width (0xF7AFF7A7) would scroll the pictures out of the 32-bit range by the scene's
frame 4,829, where the scroll's conversion to an integer is out of range. In play the function never runs: the scene
ends at its frame 3,571, when the last of its sprites has played its last cue (`Epilogue_PlayScene` returns 0; the frame
count [GAME_FLOW.md](GAME_FLOW.md) records), before the first call; an emulator run of the original from the last boss's
defeat through the epilogue confirms it.

The file's .data is its own: the list and its spawned flag, then the frame's and the backdrop's statics (the tables,
generated, start at ROM 0xE25C80). Its entry and its drawing are C, and so are the 18 functions it holds word for word
with the intro's overlay, the 2D scene engine, from one source both overlays include (`src/cutscenes/scene2d.inc.c`).

Change an image at its drawn size: the sprites' rectangles say what is drawn, their delays and cues when. An image may
still grow (rows below the drawn part, as the modification test adds): what lies after it, the overlay's floating-point
constants (the unit's .rodata) and its .bss move with it.
- The overlay's .bss, defined by that unit, starts where the loaded image ends; its end is asserted below the depth
  buffer.

## The 2D scene engine

The intro's scene and the epilogue are played by one engine, compiled into each overlay from one source
(`src/cutscenes/scene2d.inc.c`, each overlay's copy named `Intro_` or `Epilogue_`; its types and flags in
`src/cutscenes/scene2d.h`). A scene is a header (`Scene2DHeader`) with its lists of sprites, played one after another
(each overlay's scene has one list), and each overlay's table of cue lists, which the scene player reads by its name
(the header's count of them is read by no code). Each frame the scene player (`Intro_PlayScene`, `Epilogue_PlayScene`,
assembly in the original build, equivalent C for the non-matching one) does three things:

- **It spawns** the list's next sprites into free slots (150 `Scene2DSlot`s). A sprite (`Scene2DSprite`) spawns once the
  frames since the last spawn reach its `delay`. A delay of 0 spawns it in the same frame as the one before, as a member
  of the group led by the last sprite that was spawned with a delay (its `anchor`). Until one has been, the anchor is 0,
  the list's first sprite: the entry clears it, and a list's end does not. A sprite starts at its cue list's first cue.
- **It draws** the scene in two passes (`Intro_DrawScene`, `Epilogue_DrawScene`: first the slots whose cue has
  `SCENE2D_CUE_BACKGROUND`, then the others), each in the order the slots' sprites spawned (a later one on top). For
  each slot the drawing first runs its cue's steps, then draws its rectangle of its image, clipped to the box the entry
  sets (x 10 to 310, y 1 to 224; a rectangle wholly outside it, or one that overhangs it on all four sides, is not
  drawn). A fade's alpha or brightness applies while the fade runs; at any other time the slot is drawn at full alpha
  and brightness, so a faded-out sprite shows again in its next cue unless that cue hides it.
- **It moves each shown sprite on** to the next cue in its list (`Scene2DCueList`) once every step of its cue has run,
  and clears its slot after the last.

A cue (`Scene2DCue`) is a set of steps, its flags, run over its frames. The steps are fades of the alpha or the
brightness; a move to its `x` and `y` (a group's members move to the same place at their offsets from the leader, so the
group keeps its spacing); a rectangle that grows or shrinks; a hold; and a hold with the slot hidden
(`SCENE2D_CUE_HOLD_HIDDEN`). The drawing skips a hidden slot while the cue runs: the intro's sprites wait hidden before
they fade in.

A hold's count is the slot's: spawning the slot and starting a `SCENE2D_CUE_HOLD` cue clear it, and nothing between a
sprite's cues does (a fade or a move keeps a count of its own), so a hidden hold that follows a hold, with any cues
between, counts on from where that hold stopped.

The epilogue's sepia sprites end with a 390-frame hold, a 180-frame fade-out and a 300-frame hidden hold, which ends on
its first frame. A simulation of the scene player over the ROM's tables ends the scene on frame 3,571, the count
measured on the original ROM ([GAME_FLOW.md](GAME_FLOW.md)); with the hidden hold run in full it would end on frame
3,870.

The next list starts once every sprite of the current one has spawned and every slot is free; after the last list the
player reports the end (the epilogue's: on to the staff credits; the intro's: on to the title).

## The staff credits

`StaffCreditsLoop` loads `event_blob_b` to `gEventBlob` and plays `gSceneSequence`, `CREDIT_SCENE_COUNT` (14)
`SceneEntry` records: `StartSequenceScene` loads the scene's map and submap, puts Brian down if `flags` has
`SCENE_SHOWS_BRIAN` (no scene has it: all fourteen hide him, though the last holds a place for him) and starts its
camera path; `StepCameraPath` samples the path every frame and holds its last key.

- **A camera path** (`CameraPath`) is the keys, their count and the frames: the head of a `ModelPart`, all
  `SampleSpline` reads; the data holds no more. Its keys are Kochanek-Bartels spline keys ([PLAYER.md](PLAYER.md),
  "Sampling": position, rotation, tension, continuity, bias) at frames from 0 to the path's `frames`.

  `SampleSpline` finds a frame's two keys by their frames, not by the count, which it reads only as one key or more. It
  reads the key before the first unless the first is at frame 0, and the key after the last unless the last is at
  `frames`. So a path's first key must be at frame 0 and its last at its `frames`, as all 14 are.

  Thirteen of the paths run 600 frames, the last 1,500. A scene starts the countdown to the next one 49 frames before
  its path's last frame. The countdown is 49 frames long (334 in the last scene), and after its second frame the screen
  starts to fade to black (`TRANSITION_BLACK_SLOW`: 31 steps, then held black). So a scene lasts about 600 frames and
  the last about 1,785, and then the game restarts.

  In the last scene the music fades out too: `StartMusicFadeOut(300)` sets a step of 0x8000 / 300 (109), which the audio
  thread takes off the song's volume at each retrace ([AUDIO.md](AUDIO.md)) until the volume is spent, and the fade then
  stops the song. The volume is the music setting's (`gMusicVolumeLevels`: 120, 180 by default, 220 or 255), so the fade
  lasts 143 to 301 retraces, 213 at the default: at 30 frames a second, it stops the song 72 to 150 frames into the
  countdown, about 107 at the default. `BuildFrame` draws the credit images after the fade, so they show over the black:
  End (from frame 800, for 900 frames) stays on a black screen until about frame 1,700.
- **The images** (`CreditImage`: the frame it starts on, its duration, its place and size, its palette and image):
  `DrawCreditImages` takes a scene's records in list order, each on the frame its start names, so a list is sorted by
  start (a record whose frame has passed holds up every record after it). 32 slots show at once (one more takes the last
  slot); each image fades in over 32 frames and out over its last 16, and its palette's colour 0 is cleared when it
  starts (colour 0 is transparent, whatever the palette image says). A list ends with a zero record: a start of 0, which
  the frame never comes back to once past frame 0, so a list's last image may not start on frame 0. An added image goes
  before it, in start order.
- An image's rows are its width rounded up to 16 pixels; its record's width is the drawn width. 62 records show 61
  images, CI4, each with 16 colours (60 of them stored as the first 16 of a 256-colour table whose rest, zeros, nothing
  reads). 576 bytes and 32 more that no record names and no code reads lie after the camera paths (raw: they look like a
  4-bit image and 16 colours); they stay as they are.
- The file may grow up to `field_shared`'s link address (the credits fly over maps 3 and 12); the link asserts it, and
  that `instrument_ctl` starts where it ends (`StaffCreditsLoop` copies up to there).

## Changing a scene

| You change | What follows from it, and what to mind |
|---|---|
| **an ending scene's place** (`map`, `submap` in `EndingScene`) | the camera, Brian's place and his people are given in that room's own units, so they change with it. The people's models must be in the file the room's `area` loads, and their records must name the room. Any of the 36 maps can be used: each ends below the ending's data, which the link checks |
| **where Brian stands in it** | who is seen: people are drawn only within 300 units of him, whether he is shown or not. Which of the map's sounds are heard also goes by him. The near and far planes, and with them the fog, come from the camera setup of the floor he stands on (`InitRoomCamera`); the scene's record gives only the eye, its direction and the field of view |
| **its texts** | how long it lasts: a scene has no length of its own. 15 frames after its last window closes it begins to fade, and 49 later it ends |
| **its hour** | all seven scenes: the clock is set once, in `EndingLoop`. The palettes and lights that go with an hour are in [VIEW.md](VIEW.md), "Lights, fog, the sky and the time of day" |
| **a staff-credits scene's camera path** | the scene's length, which is the path's `frames`, 50 at the least: the fade to the next begins when exactly 49 frames are left, and a shorter path never has them, so its scene would not end (`StepSequenceScene`). The last key moves with the length: it has to stand at `frames` ("The staff credits", above). The pictures' start frames count in the same frames, so one that starts after the scene's last is never seen. The clock runs on from scene to scene, so a longer one also moves the evening of the later ones |
| **a credit picture** | it is drawn from one load of the texture memory, half of which holds its colours: its width, rounded up to 16, times its height may be 4,096 pixels at the most. The largest in the game comes to 3,584. Its list must stay in the order of the start frames |
| **the cues of the intro's or the epilogue's scene** | the scene's length, which is when the last sprite's last cue ends. Each overlay has one thing waiting past the end that the game never reaches: from frame 7,680 the intro's music would fade, 169 frames after the scene's end, and from frame 3,960 the epilogue's unused backdrop would start and read past its table, 389 frames after. A scene made longer than that meets them ([PORTING.md](PORTING.md), "The findings, by kind") |

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

- Times are frames: the ending's and the staff credits' loops wait for two retraces a frame (at most 30 a second); the
  epilogue's waits only for the scheduler's message, and in ares it builds a frame at every retrace, 60 a second, so its
  3,571 frames take about 60 seconds ([VIEW.md](VIEW.md), Pacing: the measurement and its limit).
- `CopyEndingSpeakerName`'s fixed-length copies read past a short text or name; `DrawCreditImages` writes into an
  image's palette.
- A text's screenfuls are the message code's, not the data's: a `\f` ends one, and so do full rows, the count set by the
  window's size (`PageMessage`). With another font or window size the same texts break into other screenfuls unless a
  port keeps those rules.
- The ending's data and the staff credits load to one buffer at a fixed address (`gEventBlob`), the title and the
  epilogue to the overlay slot; each file's references are names, so a port can place them anywhere.
- The title's code is all C. The intro's and the epilogue's are C but for six functions, which have equivalent C that a
  port compiles with `NON_MATCHING` defined ([PORTING.md](PORTING.md)): the two scene players (`Intro_PlayScene`,
  `Epilogue_PlayScene`), the intro's two Controller Pak questions (`Intro_AskNoPak`, `Intro_AskOtherPak`), the
  epilogue's frame (`Epilogue_Update`) and its scrolling backdrop (`Epilogue_DrawBackdrop`). The two questions' frame
  keeps the image pointer in memory with 304 unused bytes, which no set of ordinary locals gives. Their state is each
  one's statics, and the rest is ordinary C.
- The intro's start-up checks scan the Controller Pak (the game's `ScanControllerPak`) and call libultra's Rumble and
  Transfer Pak functions (`osMotorInit`, `osGbpakInit`): a port without paks answers them, or starts at the splash
  screens.
