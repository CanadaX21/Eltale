# Credits

Everyone whose work the Eltale Monsters decomp builds on, by the handle they use in the Quest 64 / Eltale community,
with the account name where it differs. The people credited here didn't take part in this AI-assisted project: the
credit is for the work it builds on, not an endorsement. Anyone credited who would rather not be can ask CanadaX21, and
the name comes out.

| In this project | By |
|---|---|
| The direction, the rules for the source, the decision on what counts as a match, the review, the tests in the game | CanadaX21 |
| The function matching (through decomp.wtf), and most of the names, comments, pages and tools | Claude, Anthropic's AI model |

**On this page:** [the code this project builds on](#upstream-code), [names](#names), [people](#people-by-handle), [the
community](#the-community), [tools](#tools).

## Upstream code

- **Mallos31 (Eltale_Librarian)**: Mallos31/EM, the Eltale Monsters decomp this project started from (splits, build,
  first matches); Mallos31/Quest, the Quest 64 decomp whose matched C was ported: 121 functions came over byte-identical
  (one of them, `count_digits`, is credited there to "a mysterious stranger"); and EltaleLibrarian/Quest64-Decomp (data
  names, migrated Mallos31-era C).
- **Rain (Rainchus)**: Rainchus/Quest64-Decomp (libultra matching, data and symbol work), Quest64-Recomp, and the Eltale
  recomp setup Rainchus/EltaleMonsters-Decomp.
- **zeldaret/oot** (the Ocarina of Time decompilation): `tools/vadpcm/codec/` holds three files of its sample converter,
  sampleconv (`vadpcm.c`, `vadpcm.h` and `vadpcm_tabledesign.c`, CC0-1.0, revision 62a67e2fecc6), unmodified: the VADPCM
  codec that decodes the audio samples to PCM at extraction and encodes them back at build time
  (`tools/vadpcm/PROVENANCE.md`).
- **pmret/papermario** (the Paper Mario decompilation): earlier versions of `tools/image_converter.py` came from its
  image build script (`tools/build/img/build.py`), through Mallos31/EM, and remain in this repository's history. The
  current converter was written anew for this project from the N64 texel formats: it keeps the command line the build
  uses and the bytes it writes, not that code. `first_diff.py` is the Paper Mario decompilation's, through Mallos31/EM
  too, adapted to this build.

## Names

Names in this source that were other people's first. Every one was checked against this game's code; the rest of the
names are this project's.

| Whose | What | Names |
|---|---|---|
| the Quest decomps, for byte-identical twins of their functions | 38 function names | `nnScCreateScheduler`, `nnScStartScheduler`, `nnScGetAudioMQ`, `nnScEventHandler`, `nnScAddClient`, `nnScRemoveClient`, `nnScEventBroadcast`, `nnScExecuteAudio`, `nnScExecuteGraphics`, `nnScWaitTaskReady`, `getRandomNumber`, `calc_arctan_in_radians`, `rotateCoordinatesByAngle`, `dma_write`, `count_digits`, `Init_MISS_Icon`, `Setup_MISS_Icon`, `Draw_MISS_Icon`, `Inventory_Init`, `AddItemToInventory`, `CheckIfItemUsable`, `UseItem`, `NoEffectItem`, `CheckIfHealingNeeded`, `CheckIfTeleportPossible`, `CheckIfSpellItemUsable`, `UseHealingItem`, `UseWings`, `UseSpellItem`, `DrawItemBox`, `InitializeSoundData`, `UpdateBGMDelay`, `FindMapBGM`, `SetBGMVolume`, `string_copy`, `loadTextTextureAndPal`, `LoadOvl_TitleScreen`, `osViSetEvent` |
| Acranon (eltale-decomp, another matching decompilation of Eltale Monsters, and eltale-pc-port, a native PC port built on it) | 1 data name | `gIntroSceneFrame` |
| Landmine36 | 1 data name | `gBattleStone` |
| Mallos31 (Eltale_Librarian) | 33 data names | `__osException`, `__osCleanupThread`, `gRespawnLocationTbl`, `gZeroDigitText`, `__osCurrentHandle`, `__osThreadTail`, `__osActiveQueue`, `vi`, `__osTimerList`, `__osRcpImTable`, `gDayLength`, `gMISSData`, `gVisibleInvItemIDs`, `gItemLightRingSize`, `__osEventStateTab`, `piAccessBuf`, `__osCurrentTime`, `__osBaseCounter`, `__osViIntrCount`, `__osTimerCounter`, `gBossVAddr`, `gHudTexture`, `gStatusSymbolsPalette`, `gStatusSymbolsImage`, `gWingData`, `gItemData`, `gItemNamePtrs`, `gItemDescriptionPtrs`, `gBaseItemLightRingData`, `gInventoryPalette`, `aspMainTextStart`, `__osPfsPifRam`, `osTvType` |
| Rain (Rainchus) | 7 data names | `gRespawnLocationTbl`, `gZeroDigitText`, `__osActiveQueue`, `__osRcpImTable`, `gDayLength`, `gBossVAddr`, `aspMainTextStart` |
| schooliedee (vbhayden) | 2 data names | `gBattleIntroStep`, `gBattleIntroTimer` |
| the Quest 64 decomps (Mallos31/Quest, Rainchus/Quest64-Decomp, EltaleLibrarian/Quest64-Decomp) | 16 data names | `gGameState`, `gEnemies`, `gInventory`, `gLastAutoHitEnemy`, `gBattleState`, `gGroundSample`, `gSpellCameraTarget`, `gBattleCameraYawOffset`, `gRunFootstepTimer`, `gWallNavmeshActors`, `gWallNavmeshCamera`, `gCollisionRadius`, `gMonsterFileBuffer`, `gRandomSeed`, `gProjAnims`, `gMapModelData` |

**The shared types.** Many types of `include/game_types.h` and of the systems' `_types.h` files began as those of
Mallos31/Quest (revision 401fe0e). They once stood in one header, sorted by the Quest 64 file a type came from; these
are the types that stood under each. They were checked and completed against this game's code, so the members, sizes and
comments are this game's, and a type that this project added may stand among them.

| Quest 64's file | Types |
|---|---|
| include/structs.h | `MtxF`, `Coordinates2D`, `CameraSetup`, `MapDoor`, `MapEntrance`, `Submap`, `FontStrip`, `MtxF_t` |
| include/player.h | `EnemyAIOption`, `MonsterBaseData`, `BrianData1`, `ActorTransform`, `Camera` |
| include/monsters.h | `StatusFxObject`, `ActorStats`, `MonsterBattleData`, `EnemyAction`, `PlayerState` |
| include/hud.h | `HudImage`, `MissIcon` |
| include/inventory.h | `ItemData` |
| include/bgm.h | `DelayedSound` |
| include/31A10.h | `qs510_t` |
| include/nnsched.h | `NNScClient`, `NNScTask`, `NNSched`, `NNScMsg` |
| include/guint.h | `Matrix` |
| include/viint.h | `__OSViScale`, `__OSViContext` |
| its C files (src/) | `Spirit`, `CameraTransition`, `OSScTask`, `DamageDigs`, `EncounterZone`, `EncounterZoneList`, `MusicVolume`, `Message`, `RespawnLocation`, `ModelKeyFrame`, `ModelPart`, `AnimEntry`, `NpcRecord`, `Npc`, `BossFxEntry`, `BossEffectScript`, `SpellAnimStage`, `MonsterSet`, `BossPlacement`, `bossFile`, `DoorAnimData`, `ModelTransform`, `SpinningProp`, `LightAnim`, `StatusFxDef`, `BaseItemLightRingData`, `PendingWarp`, `WingDest`, `mkst`, `FrameDynamic`, `GfxFrame`, `ShadowRec`, `__osExceptionVector` |
| src/1BCD0.c | `Dust`, `RomRange` |
| src/1D160.c | `sMapList`, `MapPropGfx`, `SkyRecord` |

## People, by handle

What each person's work gave this one: scratches on decomp.me, repositories, names. Every finding was used as a lead and
checked against this game's code.

### schooliedee (vbhayden)

Functions whose matching drew on their work: `IsInEncounterCircle`, `BrianState_Stand`, `UpdateSmokeTimers`,
`AllocProjectileSlot`, `CreateEncounter`, `UpdateSmokeSource`, `StartScriptedBattle`, `StartSpellVisual`,
`PollWorldCollision`, `CameraMode_Battle`, `SelectEnemyAction`, `SnapSpellCamera`, `CameraMode_Fixed`, `UpdateSpells`,
`BrianStartCast`, `CommitEnemyAIOption`, `OnBossDefeated`, `TickDustEmitter`, `ResetSpells`, `CameraTurnToAngle`,
`UpdateLavaPalette`, `UpdateDustEmitter`, `MoveBrian`, `DrawElementsPage`, `SpawnBattleRing`, `PickEnemyAIOption`,
`BrianState_Run`, `BrianState_Walk`, `RollRandomEncounter`, `PollModelFaces`, `PushOutOfWallSegment`,
`CameraMode_Field`, `LoadMap`.

Matches that use what their work showed:
- LoadMap: the flat region table, the stepped block pointer and the reading that the counter must be live early, which
  the reused local satisfies; on the way there: the scratch's commented s4 fake confirmed what held the match back (one
  more basic block); the scratch's commented fake located what held the match back: placed must be live from entry
  (decomp.me DeWpQ (Quest func_8000BD10))

Names:
- Camera members (cam_x / cam_y / cam_z, focus_x / focus_y / focus_z): the member names (the camera struct's comments in
  the Quest 64 decomp.me scratches)
- Camera, EnemyAIOption and effect member names: the names kept and extended when three camera views became Camera and
  the enemy and effect records were named (Quest 64 scratches, as the header comments record)

### Acranon (eltale-decomp, another matching decompilation of Eltale Monsters, and eltale-pc-port, a native PC port built on it)

Both repositories are at github.com/verdite-project now; the old addresses lead there.

Matches that use what their work showed:
- StepMove (the 2D scene engine's move step, compiled into the intro and the epilogue): its statement order: the
  direction's default set between the first axis's step and its add, which gives the direction the original's register;
  written in this source's names and types (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/ending/ending.c,
  Ending_StepMoveXY (CC0))
- TitleScreen_DrawMenu (the title screen's frame drawing): its C as the starting point: the drawing, the stick handling,
  the switch with its fall-throughs and the tests inside its cases, and its state as its own statics; written in this
  source's names, types and named GBI commands; its three unused byte locals replaced by one pad under MATCHING_HACK_IDO
  (the frame needs 3 to 6 bytes there) (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/title/title_draw.c,
  Title_DrawScreenAndMoveCursor (CC0))
- Intro_DrawLicenseText, Intro_DrawImagineerLogo, Intro_DrawInteractiveLogo, Intro_DrawNoController, Intro_ShowPakFull
  (the intro's splash images and three start-up screens): their C as the starting point, the license text's loop test on
  a strip's bottom edge included; written in this source's names and named GBI commands (Acranon/eltale-decomp
  2f24c69bb11e, src/overlays/intro/intro_screens.c, Intro_DrawSplash1 to 3, Intro_DrawNoControllerMessage,
  Intro_RunPakFullScreen (CC0))
- Intro_Update (the intro's frame: the Controller Pak check and the steps): its C as the starting point, its state as
  its own statics; written in this source's names (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro/intro.c,
  Intro_Update (CC0))
- StepGrow, StepShrink, StepMoveX, StepMoveY (the 2D scene engine's last four, compiled into the intro and the
  epilogue): their C as the starting point: the repeated direction default, StepShrink's parameters reused once read and
  its two pointers (each needed by the bytes, each with a NOTE); written in this source's names and types (StepGrow's
  cue frames in a local of their own since the review: the same code) (Acranon/eltale-decomp 2f24c69bb11e,
  src/overlays/intro/intro.c, Intro_StepClipGrow, Intro_StepClipShrink, Intro_StepMoveX, Intro_StepMoveY (CC0; its intro
  copies))
- Intro_DrawScene, Epilogue_DrawScene (each overlay's drawing of its 2D scene): their C as the starting point, and the
  drawing rectangle's two fields after 0x2C (alpha, brightness); written in this source's names and named flags; their
  two unused locals in each replaced by a pad under MATCHING_HACK_IDO (the frame needs 5 to 8 bytes there)
  (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro/intro.c Intro_UpdateAndDrawSprites,
  src/overlays/ending/ending.c Ending_UpdateAndDrawSprites (CC0))
- PakMenu_DrawText (the Controller Pak manager's text, drawn by the CPU): its C as the starting point, adapted: the
  string read by an ordinary loop and the strip offset as one expression; its font and spacing its own statics; written
  in this source's names (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/pakmenu/pakmenu.c, PakMenu_DrawText (CC0))

Leads, each checked against this game's code before use:
- the six unit cuts the code does not settle (docs/ARCHITECTURE.md): its unit boundaries at the six offsets where the
  function before ends on a 16-byte boundary, recorded beside this project's as cuts the code does not settle; none of
  its code is used (Acranon/eltale-decomp 2f24c69bb11e (another matching decompilation of this ROM))
- the interface layer's memory hazards (docs/INTERFACE.md): the overruns as leads, each verified in this source and
  documented with what it means for a modder or a port; none of its code is used (Acranon/eltale-pc-port 7e2a86ecd929,
  its list of retail overruns in docs/MEMORY_SAFETY.md (M2, M3-M5))
- the message copies and the recorded part positions (docs/NPCS.md, docs/PLAYER.md): the opening speech's over-read
  confirmed in this source, with the same pattern in the last boss's defeat text; the part-position overrun not
  reproduced with this game's code and data (recorded as latent); none of its code is used (Acranon/eltale-pc-port
  7e2a86ecd929, its list of retail overruns in docs/MEMORY_SAFETY.md (M1, the opening speech; the part positions in that
  native build))
- the view pipeline (docs/VIEW.md): its findings on how the game draws a frame, as leads: the frame's opening and
  segments, one matrix per draw and no matrix stack, no framebuffer effects, drawing as updating and what a port must
  interpolate, the pacing, the places that assume 4:3, the props' cone cull, the talk marker's window choice, the NPCs'
  draw distances, the lights, the fog and the palette systems; each verified in this source or measured in an emulator,
  and documented with that evidence; none of its code or text is used (Acranon/eltale-pc-port 7e2a86ecd929 (a native PC
  port of Eltale Monsters), its renderer notes)
- the intro overlay's .data in three units (src/cutscenes/intro/intro.c, intro_screens.c, intro_data.c): its file
  layout, which agrees with the statics' places in the original's .data, the evidence the split rests on; none of its
  data definitions is used (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro (intro.c, intro_screens.c,
  intro_data.c: the variables and the functions' statics in the code files, the tables and images in a data file))
- the Controller Pak manager's data as its one unit's .data (src/interface/pak_menu/pak_menu.c): the unit's layout,
  which this project's own compiler experiment confirmed; the data typed from the ROM and the code
  (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/pakmenu/pakmenu.c (CC0): the module's data as the one file's arrays
  in ROM order, PakMenu_DrawText's two statics after them, its font metrics one record)
- ControllerPakMenu (the boot-time Controller Pak manager's entry; kept assembly): its C as the reference form, compared
  in this source's names: three of its four matching constructs given ordinary forms, the fourth (an empty block)
  documented as the barrier (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/pakmenu/pakmenu.c, PakMenu_Run (CC0))
- Intro_AskNoPak, Intro_AskOtherPak (the intro's two Controller Pak questions; kept assembly): their state as each
  function's statics, which this project's probes confirmed, and their C as the reference form: the frame documented as
  the barrier (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro/intro_screens.c, Intro_RunNoPakScreen,
  Intro_RunPakErrorScreen (CC0))
- the intro scene state's names (gIntroSceneFrame to gIntroListSpawned, gIntroCueLists): its names for the intro's scene
  variables as leads for their roles; the names given are the epilogue twins' of this source, whose roles its C
  established (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro/intro.c (CC0))
- ControllerPakMenu's equivalent C (the non-matching configuration): its C as the starting point of the equivalent C
  beside the assembly, in this source's names, with ordinary forms for three of its four matching constructs and without
  the fourth (an empty block); not a match (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/pakmenu, PakMenu_Run (CC0))
- Epilogue_PlayScene's and Intro_PlayScene's equivalent C (the non-matching configuration): their C as the starting
  point of the equivalent C beside the assembly, in this source's names and types, without their empty uses of the loop
  index and the list; not a match (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/ending/ending.c
  Ending_RunSpriteScript and src/overlays/intro/intro.c Intro_RunSpriteScript (CC0))
- Intro_AskNoPak's and Intro_AskOtherPak's equivalent C (the non-matching configuration): their C as the starting point
  of the equivalent C beside the assembly, in this source's names with libultra's macros, their state as statics,
  without their frame-filling array; not a match (Acranon/eltale-decomp 2f24c69bb11e, src/overlays/intro/intro_screens.c
  Intro_RunNoPakScreen and Intro_RunPakErrorScreen (CC0))
- Epilogue_Update's and the backdrop's equivalent C, and the epilogue's .data as its code file's (the non-matching
  configuration): their C as the starting point (Epilogue_Update's statement form found here gives the original's
  instructions; the backdrop's without its unused read and unused sum); its note that the display-list index is a
  function static, which the .data split's layout confirms; not a match (Acranon/eltale-decomp 2f24c69bb11e,
  src/overlays/ending/ending.c Ending_Update and Ending_UpdateAndDrawScrollingBackdrop (CC0))
- the two images of the ROM (docs/PORTING.md): the other image's checksum, which both projects expect, and the
  comparison: its C, compiled with IDO 5.3 and its own flags, gives this ROM's code function for function (877
  functions); none of its code is used (Acranon/eltale-decomp 2f24c69bb11e (another matching decompilation of Eltale
  Monsters, CC0), and Acranon/eltale-pc-port, which carries no licence)

### Rain (Rainchus)

Functions whose matching drew on their work: `CommitEnemyAIOption`, `DrawModelPart`, `FindNoteExtension`,
`ScanSaveList`, `SaveToPak`, `PushSoundQueue`, `SetupMapSpirits`, `BrianSpellInput`, `SpiritGainWindow`,
`DrawScreenFade`.

Matches that use what their work showed:
- SaveToPak: the form: the cursor read at every use, the for with no step, the empty else; on the way there: a near
  oracle: same 201 instructions and registers (decomp.me hrLAI (Quest func_8002D8BC))

Steps on the way to a match:
- BrianSpellInput: x-- vs x -= 1 compile differently: the cancel branch decrement.
- SpiritGainWindow: x-- vs x -= 1: the glow countdown.

Identified by their work:
- Controller pak routines (0x8003D554, 0x8003D6B0, 0x8003ED60, 0x8003EDC0): the names osMotorInit, osGbpakInit,
  osPfsRepairId and osPfsNumFiles, now the functions' names (Rainchus/EltaleMonsters-Decomp symbol_addrs.txt)
- main's library functions: Quest 64 twins built from source: Quest 64's twins built from C, one basis of the
  identification; its file order and compile rules (Rainchus/Quest64-Decomp d964ce0 (a matching decompilation of Quest
  64 USA))

Names:
- Audio SDK names (alAudioFrame, osAiGetLength, osAiSetNextBuffer, alSndpSetPan / Vol / Pitch / FXMix): the same names
  for the same seven functions: an independent confirmation of this project's (the sndplayer event order reading); their
  n_alSeqpGetVol / alSeqpSetVol for 0x8003A620 / 0x80039E40 recorded (Rainchus/EltaleMonsters-Decomp symbol_addrs.txt
  (Eltale addresses))
- MODE_GAMEPLAY, MODE_TITLE, MODE_SPLASH: the game mode names kept from Quest64-Decomp (its MODE_PAUSED and MODE_CREDITS
  are MODE_MENU and MODE_EPILOGUE here; MODE_NONE, MODE_ENDING and MODE_STAFF_CREDITS are this decomp's own)
  (Quest64-Decomp (gGameMode values))
- main's library functions: candidate names: candidates checked against the code, never taken as proof
  (Rainchus/EltaleMonsters-Decomp symbol_addrs.txt)

### Mallos31 (Eltale_Librarian)

Functions whose matching drew on their work: `ItemMenu`, `WorldToScreen`, `QueueSound`, `PushSoundQueue`, `DrawString`,
`ResetSpells`, `UpdateStatusVisuals`, `DrawEnvironmentPage`, `LoadMapBoss`.

Matches that use what their work showed:
- TitleScreen_UpdateMenu (title overlay): the structure: the button tests as one if-else chain over the menu states
  (this project's names and types) (Mallos31/Quest src/ovl_overlay1/DA68F0.c (Quest func_801006D8_DA6FC8))
- TitleScreen_DrawFade (title overlay): the form: the switch with its default before the black kinds; the frame count
  unsigned (this project's names) (Mallos31/Quest src/ovl_overlay1/DA68F0.c (Quest func_80102F14_DA9804; its source
  credits Alex with the match))

Steps on the way to a match:
- DrawString: the loop over *str, idx before the switch, the metrics pointer in the glyph branch (decomp.me fLEOq (Quest
  func_80030EA0))

Leads, each checked against this game's code before use:
- ItemMenu: compared with this project's draft, which was further along (decomp.me hQUaF (Quest func_80021524))

Identified by their work:
- osContStartQuery / osContGetQuery (func_8003EEE0 / func_8003EF64): the names of their identical twins, now the
  functions' names (Mallos31/Quest symbol names (identical twins))

Names:
- osTvType: the SDK name for 0x80000300 (the Quest decomps' data names (Quest osTvType))
- Audio SDK names (Quest twins): alAudioFrame, alSndpSetPitch / Vol / Pan agree; their alSeqpSetVol / n_alSeqpGetVol
  kept as the community spelling beside this project's (alCSPSetVol / GetVol: this project's compact player family and
  its 2.0I headers) (Mallos31/Quest symbol names)
- main's library functions: Quest 64 names as a second lineage: the second lineage for identities from Quest 64's twins
  (Mallos31/Quest (names on Quest 64's functions, matched to their Eltale twins))

### LLONSIT (LLONSIT-glitch)

Functions whose matching drew on their work: `WorldToScreen`, `SpellEffect_DrainMP`.

Matches that use what their work showed:
- SpellEffect_DrainMP: the brian pointer local that supplies the missing -g3 home (decomp.me vS0oh (Quest
  func_8001679C))

### zeldaret (the Ocarina of Time decompilation, zeldaret/oot)

Leads, each checked against this game's code before use:
- tools/bss_order.py: the IDO symbol-table reading and the .bss layout rule: the way to read the block numbers from the
  compiler's symbol table and the rule that lays a unit's .bss out by them, which tools/bss_order.py follows (written
  for IDO 7.1, checked here against IDO 5.3) (zeldaret/oot's tools/ido_block_numbers.py and tools/fix_bss.py (CC0-1.0))

Names:
- STACK_TOP / ARRAY_COUNT (common.h): the macro names and the idiom: a stack array sized at its definition, its top
  passed to the thread (zeldaret/oot (STACK_TOP and ARRAY_COUNT in its headers; its boot code passes STACK_TOP(stack) to
  osCreateThread))

### Iconoclast (eltale-font-tool, the Eltale Monsters Translator)

Leads, each checked against this game's code before use:
- the glyph table (text/encoding.json): the characters of 484 font cells, used as leads: each checked against the cell's
  bitmap in the original ROM's font sheet (one corrected); none of its code is used (eltale-font-tool, font.c's fontmap
  (the Eltale Monsters Translator, 2024, GPL-3.0-or-later, as its header states))

### Landmine36

Names:
- MonsterBaseData stone (+0x14): the member name (with the battle tally in EnemyKnockback)

### Together

What more than one of them is credited with:

- **Mallos31 and LLONSIT**, WorldToScreen: the starting forms that the target was read against; the match drops their
  flag; on the way there: the first visibility test reads the global, the second the near local (decomp.me cFdEN; TPP0T
  (Quest func_8002413C))
- **Mallos31 and schooliedee**, the unused locals (pads): their Quest matches of DrawElementsPage's and
  UpdateStatusVisuals' twins carry the same unused locals (decomp.me onYlT; StqHE)
- **Mallos31 and Rain**, rspbootTextStart: the RSP boot code's name (the Quest decomps' data names;
  EltaleMonsters-Decomp/symbol_addrs.txt)
- **Mallos31 and Rain**, gspF3DEXTextStart / rspbootTextEnd: this project's follows the ROM's microcode string (F3DEX
  1.23); the boot code ends at the same address, so that name stays for the size (Quest gspFast3DTextStart at the same
  address)
- **Mallos31 and Rain**, gGfxFifoBuffer (0x8031C5A0): their gThreadOutStack recorded; this project's kept: InitFrameTask
  sets it as the graphics task's output_buff (the RDP output FIFO, not a stack) (EltaleLibrarian/Quest64-Decomp,
  Rainchus/Quest64-Decomp (Quest 0x8031B2A0))

## The community

Thanks also to the wider Quest 64 / Eltale community, whose years of shared research this builds on.

## Tools

- **splat** (Ethan Roseman / ethteck, MIT; github.com/ethteck/splat): the ROM splitter.
- **asm-processor** (Simon Lindholm, public domain): GLOBAL_ASM inside C.
- **decomp-permuter** (Simon Lindholm and contributors, MIT): the permutation search.
- **m2c** (Matt Kempster, GPL-3.0; github.com/matt-kempster/m2c): the machine drafts.
- **objdiff** (encounter; objdiff-cli 3.8.2 inside decomp.wtf): object diffing.
- **decomp.me**: the shared scratch site the community uses.
- **decomp.wtf** (github.com/i12bp8/decomp.wtf, 0.10.6): the local matching service the matching was done in (judge,
  notes, drafts, the m2c seeds).
- **IDO 5.3** (Silicon Graphics) and the **Nintendo 64 SDK** (libultra 2.0I headers): the original toolchain.
- **ido-static-recomp** (decompals and contributors; github.com/decompals/ido-static-recomp): IDO recompiled for today's
  Linux, the form in which `tools/setup.sh` downloads the compiler and every build runs it.
- **ares** (github.com/ares-emulator/ares): the emulator in which the original game was run and measured; the
  observation kit drives it.
- **N64Recomp** (N64Recomp and contributors, MIT; github.com/N64Recomp/N64Recomp): the recompiler that docs/PORTING.md
  reports on.
- **QuestEdit** (a Quest 64 editor; its author is unknown and no licence was found): its text table named the 351 kanji
  that eltale-font-tool left unknown, used as leads for the glyph table (`text/encoding.json`): each checked against the
  cell's bitmap in the original ROM's font sheet (one left uncertain, one a duplicate of another cell); none of its code
  is used.
- **ultralib** (decompals and contributors; github.com/decompals/ultralib): the reconstruction of libultra's source,
  built locally per release with IDO 5.3 as the reference that identified most of the library's functions in main and
  the release it is closest to (docs/PLATFORM.md). Nothing from it is in this repository.
- The decompilation skills (github.com/lemiur/Game-Decompilation-Skill-For-Claude).

(The tools' licences were checked against each project's repository and package metadata.)
