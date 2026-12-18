# Observing the original game

[Documentation](README.md) · Verification

The docs describe what the game does. Most of it is read from the code. Some of it was measured by running your own copy
of the original ROM in the [ares](https://ares-emu.net/) emulator: the RAM a boot fills, a defect's effect, a frame
count. The observation kit in `tools/observe/` runs those measurements again, from the build's own symbols and types, so
a developer can check a claim against the original game rather than trust it. It is also how new run-time questions get
answered.

**The kit is optional.** The build, the modification tests and the byte-identity check never use it, and nothing here
needs to be installed to build or modify the game.

**On this page:** [What you need](#what-you-need) · [Running it](#running-it) · [How a probe works](#how-a-probe-works)
· [What ares's debugger gives](#what-aress-debugger-gives) · [The probes](#the-probes)

## What you need

- **Your own copy of the original ROM**, `baserom.jp.z64`, and this repository built from it byte for byte
  ([BUILDING.md](BUILDING.md)), with its catalogue, which the default build does not write:

  ```sh
  ninja -f catalogue.ninja build/eltail.jp.catalogue.json    # docs/CATALOGUE.md
  ```

  The ROM must be in a folder ares can write to: ares v148 loads no game from a read-only folder, and then opens no GDB
  server, with no message (seen on Linux). The kit checks this before it starts ares. It reads four things from the
  build:
  - `build/eltail.jp.elf`, for the addresses;
  - `build/eltail.jp.catalogue.json`, for main's variables and their declared types;
  - `build/eltail.jp.z64`, which must be the ROM it runs, so that the ELF's addresses are the running code's;
  - the headers, laid out by `tools/c_layout.py`, for the types.
- **Python 3.** The kit uses its standard library only.
- **ares v148**, unmodified, the release of 2026-05-30. The kit drives it through its own GDB server and settings. It
  needs no patch, plug-in or other emulator.
  - **Windows:** `ares-windows-x64.zip` from the v148 release. The release lists its SHA-256 as
    `fa97958e1d359e3fe254353f87b6508f2762a959d7eb264c69965ad002037298`.
  - **Linux:** ares publishes no Linux binary, so build v148 from the release's `ares-source.tar.gz` (SHA-256
    `06b053d0f407d33272222efd55446d46bfd61859eea46b6ae16c0cc4fa1e51e5`) the way ares's own CI builds it. This was done
    on Ubuntu 24.04 (ares's CI platform) and on Debian 13, where the packages have the same names:

    ```sh
    sudo apt-get install cmake ninja-build g++ make pkg-config libsdl2-dev libgtk-3-dev libao-dev libopenal-dev \
        ca-certificates xz-utils xvfb xauth python3 libvulkan1 mesa-vulkan-drivers
    mkdir ares && tar -xzf ares-source.tar.gz -C ares && cd ares   # the tarball has no folder of its own
    cmake --preset ubuntu-ci -DARES_CORES=n64 -DARES_BUILD_OPTIONAL_TARGETS=OFF -DENABLE_CCACHE=OFF
    ninja -C build -j4                 # the binary: build/rundir/bin/ares
    ```

    The preset fetches ares's prebuilt dependency bundle, which the tarball's `deps.json` pins by SHA-256.
    `ARES_CORES=n64` builds only the Nintendo 64 system; the other two options leave out ares's optional tools and the
    compiler cache.

    `-j4` caps the build at four compilers at once. Without it, ninja runs one per CPU core plus two, counting the
    host's cores even inside a container limited to fewer. Each compiler took several hundred megabytes, mostly on the
    Nintendo 64 graphics renderer's files. In a container limited to 6 GB and 6 CPUs on a 16-core host, ninja's default
    of 18 compilers ran out of memory and swapped for seven hours without finishing. In the same container, `-j4` built
    ares in about two minutes. With more memory per core, a higher number is safe.

    **ares needs a Vulkan driver** for the console's graphics processor, even with no picture shown. With no Vulkan
    device, ares falls back to a software path for it, and the original game then stalls a few frames into the intro:
    its main thread waits for graphics that never finish (seen on Debian 13 with no GPU). On a machine with no GPU,
    Mesa's software driver (`mesa-vulkan-drivers`, lavapipe) serves, and with it the game runs as on Windows.
  - **macOS:** the release's `ares-macos-universal.zip` should serve, but it has not been tried.

## Running it

```sh
python3 tools/observe/observe.py --ares /path/to/ares --list           # the probes
python3 tools/observe/observe.py --ares /path/to/ares                  # every probe but the long one
xvfb-run -a python3 tools/observe/observe.py --ares ~/ares/build/rundir/bin/ares interface   # Linux, no display
```

On Windows, give `--ares` the path to `ares.exe`.

**What a run does.** Each probe gets its own run of the ROM, from power-on. A probe stops ares only at breakpoints and
watchpoints, and gives input only where it says so.

**What it writes.** `build/observe/PROBE.txt` and `PROBE.json` hold each check's verdict and detail, what was recorded,
the probe's class and the claims it tests. What is recorded are addresses, sizes, counts, hashes and single values of
the game's state (a mode, a window's flags, a word a forced probe writes with its old and new value), never the ROM's
bytes or a stretch of memory.

ares's own files for the run go in `build/observe/PROBE/`: its settings, its output and, in `saves/`, the Controller Pak
image it keeps, which holds whatever the game saved. git ignores `build/observe/`; a pak image is a save of your game,
and stays with you.

**Options.**
- `--interpreter` runs ares's interpreter instead of its recompiler, which places watchpoint stops exactly (below).
- `--show` keeps ares's picture.
- `--rom` names another copy of the ROM.
- `--port` gives ares's debugger another port than 9200, so that several runs can go on side by side.

The exit status is 1 when a check fails.

**How long it takes.** The probes spend their time in stops, not in emulation, so it depends on what one exchange with
ares's debugger costs: about 16 ms on Windows, where ares sleeps for a tick of the system's timer, and a fraction of a
millisecond on Linux. Eighteen of the 29 (all but `key_doors`, `hidden_spirit`, `story_route` and the eight that arrange
fights: `boss_reach`, `brian_spells`, `enemy_reach`, `first_field`, `first_turns`, `item_spells`, `staff_swings` and
`unread_settings`) in a row took about two hours and twenty minutes on Windows and under 40 minutes on Linux (`places`,
the longest, an hour against 12 minutes), or about 20 minutes there in two groups side by side. For the whole set, use
Linux (a container serves) and `--port`; each ares uses two or three CPUs and about 1 GB. On Linux `key_doors` takes
about four minutes more and `hidden_spirit` about one. `story_route` takes about an hour there, so it runs only when it
is named.

## How a probe works

**The run.** The kit starts ares with these settings, all of them ares's own options:
- the GDB server on;
- the power-on hold (`Boot/AwaitGDBClient`);
- the audio, input and video drivers off (no device is needed);
- `Input/Defocus=Allow`, so an unfocused window keeps running;
- the CPU core: the recompiler unless `--interpreter` is given;
- `Nintendo64/ExpansionPak=false`: the stock console's 4 MB of RAM, the layout [MEMORY.md](MEMORY.md) describes (ares's
  default is 8 MB). No code of the game reads the RAM's size (`osMemSize`), so this changes how much RAM exists, not
  what the game does;
- `Paths/Saves`: the run's own `saves/` folder, emptied before every run. ares keeps the Controller Pak's image there
  (by default it writes it beside the ROM), so no run starts with a pak another run wrote, and nothing lands beside your
  ROM. Each result lists the files ares left there, by name and size. ares writes the pak's image by itself every 30
  seconds while a game runs, and not when the kit ends it: its debugger's kill packet only disconnects, so the kit
  terminates ares. A probe that needs the image waits until ares has written it. `save_load` does, then switches the
  console off and on again: its second run starts with a copy of the first run's folder, as a player keeps the same pak.

A fresh settings file per run holds ares's defaults and these only.

**The controllers.** ares connects a standard controller with a Controller Pak to every port: the game sees four
controllers (`gControllerBits` 0x0F), where a console with one controller would show one. None of ares's settings
changes that, so the `interface` probe records what the game sees in port 1.

**The guard.** ares holds the console at power-on until a client connects, and then lets it run at once. So where the
client's first stop falls depends on the host's timing. Before anything else, the kit sets a breakpoint at the game's
entry, the boot address in the build's own ROM header, and requires it to be the first stop. When it is, no game code
has run before the probe was attached. When it is not, the run stops and says so.

**Names, not numbers.** A probe reads state the way the source names it:
- addresses come from the ELF, each symbol keyed by its section, because the title, intro and epilogue overlays share
  one link address (0x8020C0D0);
- a variable's type comes from the catalogue;
- a type's layout comes from `tools/c_layout.py` over the project's headers, the same engine as the catalogue's layouts,
  which the build's compiler checks.

Every probe that relies on addresses also reads RAM at a few functions and compares it with the ELF's bytes: the
positive control that the build's addresses are the running ROM's.

**Predictions first.** A probe's expected values are the claim's own numbers, written into the probe before it runs. A
probe that disagrees is a finding about the claim, the probe or the emulator. It is never retuned until it agrees.

**Input.** A probe that presses buttons gives them the way a controller does. Each frame the game calls
`ReadController`, which has libultra read every controller into `gContPads` and then copies the pad of
`gControllerChannel` into `gButtonsHeld`, `gStickX` and `gStickY`. The kit stops at the instruction after that read,
found in the build's code, and writes the probe's buttons and stick into that pad. The game's own code then takes them
from the place a controller's data arrives, so this is input, not a forced state. Code that reads the controllers itself
is given input the same way at its own reads: the boot-time Controller Pak manager reads them into an array on its
stack, which the kit finds from the instruction that passes it (`addiu a0, sp, X`).

A press lasts one poll, and the kit stops at the poll only while a press is pending. A push of the stick is one poll
too: the next poll reads the idle stick, so a menu that moves its cursor once per push (the title's words, a Yes / No
hand) moves it once. A probe can also hold the stick: at every poll until it lets go, a function works out the stick
from the game's state at that moment, as a player steers (`battle.py` walks Brian this way).

What to press comes from the game's state, never from a count of frames (`tools/observe/scenario.py`): Start in the
intro; at the title, Start at PUSH START (`gTitleMenuState` 0) and again on New Game (`gTitleMenuState` 2 with
`gTitleChoice` on New Game); in the field, A when the front message window waits at a full page (`MESSAGE_PAGE_FULL`) or
at its text's last page (`MESSAGE_LAST_PAGE`), never while it opens or types. A run that plays reads that state at its
stops, at most every sixth of a second of emulated time: at each DMA, at each change of `gGameMode` and at the client's
interrupts. A page that waits is therefore read after some wait, as a reader would read it.

**Emulated time.** `__osViIntrCount`, libultra's count of the video retraces, 60 a second, is the clock. A probe that
runs for a span of emulated time does not stop every frame to read it. It reads the count at its own stops, and the kit
interrupts the run when nothing else has stopped it for a second of host time (half a second in the runs that play).

**Classes.** Each probe says how far its scenario is the game's own:
- `natural`: from power-on, with no input;
- `input`: from power-on, with controller input only;
- `forced`: a state written into memory (a place, items, a flag), so the game reached that state only because the probe
  put it there;
- `emu`: a property of the emulator, not of the game. On a console the value may differ.

A probe's class is the strongest intervention it uses: a `forced` probe that first plays a new game with the controller
is still `forced`, and its report lists both the presses and the writes.

**Forced states** (`tools/observe/forced.py`). A place the controller would take minutes to reach is reached the way the
game itself moves Brian, and nothing more is written. `warp` makes the Return spell's writes (`SpellEffect_Return`) with
another destination: `gPendingWarp`'s map, submap and entrance, `gArrivalFlags = WARP_ARRIVAL`,
`gPlayerState.animCue = 0`, `GAME_STATE_MAP_CHANGE` in `gGameState` and `gModeCountdown = 0x1E`. `FieldLoop` then counts
down, fades out, and the next field start loads the place, as after the spell. The spell's point of MP experience is a
reward, not part of the transition, and is left out. A warp is made only where Brian could cast (in the field, with no
menu, message, spell input or change of place under way), at the controller's poll, where the main thread is between two
frames. Each write goes into the report with its old and new bytes.

`wings` makes the Wings' writes (`UseWings`) with another destination. It is the one transition that sets Brian down at
a point of the place, facing a given way, rather than at an entrance: `gPendingWarp`'s map and submap with its entrance
-1, so the next field start keeps the spawn point; `gBrianSpawnX`, `gBrianSpawnZ` and `gBrianSpawnYaw`;
`gArrivalFlags = WARP_ARRIVAL`, `gPlayerState.animCue = 0`, `gTransitionStyle = TRANSITION_WHITE`,
`GAME_STATE_MAP_CHANGE` and `gModeCountdown = 0x16`. The item's ring of light and its sound are effects of using it, not
of the transition, and are left out. `save_load` uses it to stand Brian in front of an innkeeper.

**A random battle** (`tools/observe/battle.py`). A probe that needs a battle walks into one, with the stick only:
- **The encounter.** `RollRandomEncounter` adds Brian's steps, and every 50 units raises `gEncounterChance` by 50 and
  rolls against it out of 2,000. A roll starts a battle only when a fight spot of the submap lies 50 to 90 units from
  Brian and one of its encounter zones holds him. The step reads both tables in RAM (`gSubmapEncounterSet`,
  `gSubmapEncounterZones`), picks the nearest point inside a zone with a fight spot about 70 units off, walks Brian
  there and then round a small circle about it until a battle starts. The stick for each step is `BrianFieldMovement`'s
  reading undone: the game negates the stick, rotates it by the camera's `target_yaw` and turns Brian toward the result,
  so the stick that heads him for a point follows from the camera's yaw, read at each poll.
- **Its start.** At `SetupBrianForBattle`, which the roll calls once it has chosen the fight spot, the step reads
  Brian's place, the spot (`gBattleCenterX`, `gBattleCenterZ`) and the zones, so a probe can check the two conditions.
  In a room without random battles (five of the eight bosses' rooms) there are no zones to read: the pointer is the last
  room's ([BATTLE.md](BATTLE.md), "Starting a battle"). From there the audio and frame instruments keep the battle's
  peaks apart from the run's.
- **Spells.** On Brian's turn (an active battle, neither an enemy's turn nor the intro, `gTurnDelay` 0, Brian not busy)
  a C button starts a spell with its element, and A casts it. The game reads that input only while Brian can act
  (`CanBrianAct`, which also waits for every spell in the air to end), so a press can go unread. A breakpoint at
  `BrianSpellInput`'s entry notes each call that finds a C button pressed: a press the game read and did not count
  (`gPlayerState.spellPresses` still 0) is a refusal, short of MP or spirits; an unread one is pressed again. Casts are
  counted at `BrianStartCast`, which pays the MP, and spawns at `SpawnSpell`, Brian's apart from the enemies' by the
  caster, so a press counts for nothing until the game acts on it. A probe can also ask for spells by number, of one to
  three presses: the step reads each one's directions from its `SpellDef` and walks into another battle when one ends
  with spells left.
- **The turns.** On request the step logs each cast, spawn, hit, dodge, enemy action and end of a turn, in the order the
  game runs them, each with `gBattleState` and Brian's state at that moment.
- **Spell input carried in** (`carried_input`). The step presses C on the last poll from which Brian's coasting still
  reaches an encounter roll, which it works out from `gEncounterWalkDistance` and `gBrianStepDistance` at each poll.
  When the roll starts no battle, B closes the input and he walks on. When a roll comes with no press before it and
  starts a battle with the input closed, the run answers nothing: the probe notes it, sets it aside and starts over from
  power-on. A run started over has Brian stand a little longer first, because from power-on the same presses can bring
  the same random numbers, and so the same battle.

**An arranged fight** (`tools/observe/fight.py`). A probe that asks what a spell or an enemy does from a given distance
needs the same fight many times over with one thing changed. Walking into such fights would take hours, so it arranges
them:
- **The room** is one with level ground (map 34, submap 2). At `LoadMonsterSet`'s entry the number of the wanted monster
  set is written into the room's header, so the one room can hold any set's monsters.
- **The battle** is walked into as above, after the room's enemy packs in RAM have been made to bring one enemy and
  `gEncounterChance` has been raised. So the game itself places the enemy and starts the battle. Its circle is then
  moved to the open middle of the room.
- **The enemy's kind** is changed on Brian's turn, by writing the fields `SpawnEnemy` writes with the values it would
  give them for another record of the loaded set.
- **The distance** is set by placing the two on a line through the circle's middle, facing each other: for an enemy's
  move as its turn begins (`FlagTurnEnemy`), for Brian's spell on his own turn. There the turn's circle is moved with
  him (`gTurnCenterX`, `gTurnCenterZ`), because `MoveBrian` pulls him back inside it in every frame: without that he
  casts from somewhere else than where he was put. For an enemy's move its standing animation is also put at a frame
  chosen for the case (`Fight.stand_at`): a move counts from where that animation has the enemy, and one just given its
  record would begin every turn in the same frame. From there everything is the game's.
- **A boss** is met by the Wings' transition to a point inside the circle that starts his scene; the scene is read with
  A, and the battle begins by itself. The Escape spell's bit ends a battle that is to be left, and an enemy that is to
  fall is given 1 HP and struck with the staff.
- **What is read,** at the functions' own entries:
  - the move begun, with where the enemy's animation has its root at that moment, and the enemy's place in every frame
    of the move;
  - where both stand as each shot starts, and the place of every live spell and of both actors in every frame (a hit
    moves an enemy);
  - each touch before its accuracy is rolled, the damage or the dodge, and each status given.

The frames are calls of `UpdateSpells`, counted from the first shot's start.

A battle in which nothing new happens for 60 seconds of the game's time ends the probe with what it was doing, and so do
300 seconds without anything new outside a battle. These probes take from two minutes to forty; with
`OBSERVE_PROGRESS=1` in the environment each prints a line for every case as it ends.

`tools/observe/reach.py` compares that with what `tools/combat.py` works out, in two parts, so that a fault in one does
not hide in the other: where the enemy is in each frame of its move, from the place it began it in, and each shot's
flight, from where the enemy really was as the shot left. The arrangement says nothing of how often play brings such a
distance about.

In an ordinary fight (`first_turns`, `first_field`) other enemies, props and walls can move an enemy during its walk and
its move. The tool then knows the room's walls from the build, and is given two things that the run read: how the walk
or the move began (the places of the enemy and of Brian, and which way it faced or where the animation had its root),
and where the other enemies and the props were in each frame. It is not given where the enemy itself went after that.
Which of two others pushed it is the tool's own answer, so a wrong rule shows as a wrong place. How the others came to
stand where they did is not part of the comparison, not even where the enemy itself pushed them. In the walk beside a
wall that [BATTLE.md](BATTLE.md#what-the-enemies-do) tells of, the wall makes 27 units of where it ended, and the places
of the enemy it pushed make 6.

**The audio DMA buffers** (`tools/observe/audio_dma.py`). The synthesizer reads its samples from the ROM through
`__amDma`, in chunks of 0x500 bytes, each held in one of 32 buffers ([AUDIO.md](AUDIO.md)). Two limits follow:
- `__amDmaNew` gives memory to only 31 buffers. The 32nd starts last in the free list, and freed buffers go in after the
  list's head, so it is taken only when the other 31 are all in use, and its transfer would write to address 0.
- `__amDma` counts each audio frame's transfers in `nextDMA`, an index into `audDMAIOMesgBuf`'s 32 entries, so a 33rd
  transfer in one frame would run past the array.

Every probe that plays the game, and `boot_to_title`, measures both at each transfer `__amDma` starts. It recognises
these stops by their return address in `__amDma`, not by the destination, so a transfer to address 0 would be caught
too. At each one it reads `dmaState`, the 32 `dmaBuffs` and `nextDMA`, and walks the used and free lists from those
bytes. It checks that at most 31 buffers are in use and at most 32 transfers fall in one frame, and records the peaks,
where they came, and how many buffers were in use after each transfer. The number in use rises only when `__amDma` takes
a buffer, which always means such a transfer, so the recorded peak is the run's true peak, not a sample. The reads go in
the same batch as the DMA's own, so the instrument adds no stop.
- **Its positive control:** the 31 buffers' memory must lie at 0x8035DD40, 0x500 apart, and the 32nd's must be NULL.
  Every read must also find each buffer in exactly one of the two lists.
- **Emulator-dependent:** the transfers in one frame depend on the audio frame's size, which follows the audio
  interface's timing, here ares's ([AUDIO.md](AUDIO.md), "The audio interface").
- **Not covered:** the peaks are these runs' own, not the game's maximum. The battles are against one field's monsters,
  and no run includes a boss battle.

**The audio players' event queues** (`tools/observe/event_queues.py`). The sound player and the two music players each
keep their requests and timings as events in a fixed queue, of 32 and 64 events ([AUDIO.md](AUDIO.md), "The sound
player's queue"). A post that finds no free event is dropped in silence. Every probe that plays the game, and
`boot_to_title`, measures how full each queue gets, with no stop at all:
- The free events form a stack: a post takes the top one, and every event given back goes on top. So an event deep in
  the stack is taken only when all those above it are in use, and the events a run ever takes are exactly its most in
  use at once.
- A post overwrites the event it takes, and nothing reads a free one. So the kit writes a mark into each free event once
  the boot has set the players up, and reads them back at the end. The peak is the queue's size less the marks still
  there. A battle gets marks of its own at its start.
- **Its positive control:** each event is in one of the queue's two lists, once, and the untouched ones lie at the
  bottom of the free stack in the order they had when marked, which is the stack argument itself. One run also stopped
  at every change of the sound player's free list for two seconds of typing: 1,230 stops, at most 6 events in use, and
  the marks said 6.

**The frame pools** (`tools/observe/frame_pools.py`). Each frame's block holds a pool of 550 matrices and a display list
of 2,560 commands ([VIEW.md](VIEW.md), "The frame block"):
- Every frame starts its matrix count, `gMatrixHead`, at 0, and every draw takes the next matrix. Only four kinds of
  effect stop at `EFFECT_MATRIX_LIMIT` (486); a 551st matrix would overwrite the block's look-at and then its display
  list.
- `BuildFrame` stores the frame's display-list length in `gDisplayListLength`, and the longest so far in
  `gLongestDisplayList`. Nothing checks either count against its limit.

A probe that asks for it (`Scenario(..., frames=True)`: `bosses`, `places` and `battle_spells`; `known_defects` at one
view only) stops once per built frame. The stop is the instruction after `BuildFrame`'s store to `gDisplayListLength`,
found in the build's code, where both counts are that frame's totals. It checks both against their limits and records
each peak, where it came, and how many frames reached `EFFECT_MATRIX_LIMIT`.
- **Its positive control:** the run starts at power-on, so the instrument sees every frame. Its longest display list
  must equal the game's own `gLongestDisplayList`, read at the end.
- **Its cost:** a stop per frame lengthens a run. On Windows `bosses` took 357 s with it and 192 s without, and `places`
  3,699 s and 2,444 s. A trial of `boot_to_title` took 894 s with it and 251 s without, so the other probes leave it
  out. That trial saw 8,507 frames from power-on to 10 s into the title. The longest display list was 530 commands, at
  the title, and no frame used a matrix from the pool.
- **It moves a run's timing.** A scenario consults its plan at its stops, at most every 10 retraces (`scenario.py`), and
  the frame stops add one at every frame. With them, a step acts at different retraces than it does without them: the
  first of `places`' warps came at retrace 1,184 with them and 1,915 without. The verdicts compare each count with its
  limit and hold either way, but the counts and peaks that depend on when a step acts, such as the audio samples'
  transfers, differ between the two (below).

## What ares's debugger gives

These are ares v148's properties, measured on Windows (the release binary, a GPU's Vulkan) and on Linux (built as above,
on Ubuntu 24.04 and Debian 13; Mesa's software Vulkan). The platforms agreed in every property and in every verdict,
with two kinds of difference, both the emulator's:
- how many extra stop replies one continue brings (below), which can vary from run to run;
- timing by one retrace. In `boot_to_title` the 68 loads have the same destinations and sizes on both, but seven of
  them, and the title, come one retrace apart, and the audio samples' transfers shift with them. The emulated timing of
  the console's graphics differs with the Vulkan driver.

A probe's checks rest on what does not move. A count or a retrace that does is recorded, not judged. The `interface`
probe tries each property on your machine.

- **Memory:** reads and writes.
  - A read of exactly 2, 4 or 8 bytes at an address not aligned to that size comes back from the server as the aligned
    access's bytes. The kit's client reads such an address as the aligned 16-byte span around it and takes the bytes
    asked for, so a probe always gets the right bytes.
- **Registers:** read (64-bit in the protocol; the game's are 32-bit values) and written.
- **Execution breakpoints.** On a plain continue from a breakpoint, ares reports the same place again, so the kit never
  continues from one directly. It lifts the breakpoint, sets one at the next instruction, and swaps them back when that
  one stops. This gives one stop per execution. The kit never single-steps: an ares step is not one instruction, and it
  can end in an exception handler.
- **Watchpoints:** write, read and access, on one word or a range.
  - **They see the CPU's accesses only.** A DMA's writes into a watched range stop nothing, though the bytes change. A
    probe of memory use therefore logs every DMA at `osPiStartDma`'s breakpoint, watches the CPU's writes, and checks
    RAM over time, as the method behind [MEMORY.md](MEMORY.md)'s Unused RAM did.
  - **Where a stop falls.** Under the recompiler, a watchpoint stop falls at the start of the next compiled block after
    the access, not at the instruction that made it. A store at the end of a function is therefore reported in its
    caller, after the return. Under the interpreter (`--interpreter`) the stop falls on the instruction after the
    access.
  - **Several stops for one continue.** One continue can bring more than one stop reply: a range that one block writes
    several words of gives further replies, one in most runs on either platform and two in one. A late reply can arrive
    after the client has sent its next command. No answer to a memory, register or watchpoint command has a stop reply's
    form, so the client sets aside any stop reply that comes in their place rather than reading it as the answer.
- **Interrupts.** GDB's interrupt byte (0x03) halts the run, but ares reports it with signal 05, a breakpoint's, at
  wherever the CPU was. The client knows when it sent one, so a stop that follows its interrupt, at no breakpoint of its
  own and with no watchpoint's field, is taken as the interrupt's.
- **Each packet waits for the server.** While the console is halted, ares's server handles every packet waiting in its
  socket in one pass and then sleeps, on Windows for a tick of the system's timer: a round trip costs about 16 ms there,
  and about 0.2 ms on Linux. The client therefore sends packets that belong together in one write, such as a resume's
  lifting, setting and continuing. It also turns off TCP's delay of small packets (`TCP_NODELAY`): with it on, the
  client's acknowledgement and its next command waited on each other, and a round trip on Linux cost 45 ms.
- **Exceptions the game takes** stop the run with a signal other than 05. One example is `S10` at a thread's first
  floating-point instruction, where libultra enables the FPU for that thread. The kit records each and continues, and
  the game goes on as on a console.

## The probes

| Probe | Class | Claims | What it shows |
|---|---|---|---|
| `interface` | emu | this page's list above | each property of ares's debugger that the probes rely on, on your machine |
| `startup_memory` | natural | [MEMORY.md](MEMORY.md): the boot's DMAs in order; the 31 DMA buffers of 0x500 bytes from 0x8035DD40, the 32nd with none; 321,440 of the audio heap's 425,984 bytes allocated at start-up | the DMAs from power-on to the intro overlay's, each destination named from the build; the audio heap at `InitAudio`'s return (220,240 bytes) and at the intro (321,440); the 15 later allocations, named by the allocator's callers (`InitMusicPlayer`, the two sequence players, the bank loads, `InitSoundEffects`); the positive control |
| `boot_to_title` | natural | [MEMORY.md](MEMORY.md), Unused RAM: the three unused ranges and the audio heap's top untouched, and the heap's cursor unmoved, from power-on to the title with no input; Loading: 61 transfers of game code and data before the title; [AUDIO.md](AUDIO.md), What plays where: the intro's song starts in `MODE_SPLASH` | every DMA from power-on until 10 s into the title, each with its retrace; address-derived canaries in the four ranges, written at the entry and read back at the end (they catch every writer, the DMAs and the RSP included, which a watchpoint would not); the mode changes; the retrace at which the title comes (7,936 on Windows, 7,937 on Linux: 132 s) and the DMAs by then (2,062 and 2,061: 61 of game code and data, the rest audio samples streaming into the DMA buffers) |
| `new_game` | input | [MEMORY.md](MEMORY.md), Unused RAM: the ranges untouched and the heap's cursor unmoved through a new game's start; [GAME_FLOW.md](GAME_FLOW.md), A new game: the first field start in map 13, submap 17, with `FIELD_MODE_NEW_GAME`, and the opening speech in a window | from power-on: Start through the intro, New Game at the title, A at each full page of the opening speech, then 5 s in the first place; every DMA with the ROM file it reads, the canaries, the heap's cursor; the files the first field start loads (13 files in 74 DMAs, the larger moved in 0x4000-byte pieces by `dma_write`) |
| `bosses` | forced | [MEMORY.md](MEMORY.md), Unused RAM, with each of the eight bosses' files loaded (one of that page's runs); the table's 0x802BB4D0, above the largest boss file; `LoadMapBoss`: a boss room loads its boss on a new game | `new_game`'s steps, then the Return spell's transition into each room of `gBossPlacements` (read in RAM), 5 s in each, every write listed; per room `gBossLoaded`, the file loaded at `gBossVAddr` and its end (Mammon's ends at 0x802BB4D0), whether a window opened or a battle began |
| `pak_manager` | input | [SAVE.md](SAVE.md): the boot-time Controller Pak manager shows its menu when Start is held at power-on; with no notes the hand is on the right, where A returns; [MEMORY.md](MEMORY.md), Unused RAM, through the manager's menu (one of that page's later runs) | Start at the manager's first read of the controllers, A at its top row once drawn with the hand on the right, then `new_game`'s steps; the manager's state, choice and the pak's free pages (123 on ares's empty pak); every DMA, the canaries, the heap's cursor |
| `save_load` | forced | [SAVE.md](SAVE.md): in ares a save of the original loads with every saved field restored; the inn's Yes, the new row's save and prompt 23; the title's Continue and the load; the note's parts carrying the RAM after their variables, and the name test's unset 17th byte; [MEMORY.md](MEMORY.md), Unused RAM, through a save and a load (one of that page's later runs) | `new_game`'s steps; the Return spell's transition to an inn's room (map 15, submap 5) and the Wings' to a point in front of its innkeeper (the room's `NPC_TALK_INN` NPC, read in `gNpcs`), until the game picks it as `gTalkTarget`; a minute of play; A to talk, Yes, A on the new row, No at prompt 23. The console off and on with the same pak: Continue, A on the save's row. Every field of `tools/save_format.json` read from its variable at `SaveToPak` and after `LoadSaveSlot`'s `ReadSaveRecord`, and found at its offset in the pak's note; each write of the note compared with the RAM it came from, the parts' last bytes included; the canaries, the heap's cursor and every DMA in both runs |
| `battle_spells` | forced | [MEMORY.md](MEMORY.md), Unused RAM, through a random battle with spells cast (one of that page's runs); [BATTLE.md](BATTLE.md): a random battle starts at a fight spot 50 to 90 units from Brian, with Brian inside one of the submap's zones; a C button then A casts a spell the game allows, and it spawns | `new_game`'s steps; the Return spell's transition to map 2, submap 0; a battle walked into (`battle.py`); on each of Brian's turns one spell, each element in turn; 5 s after the fourth cast. Brian's place, the fight spot and the zones at `SetupBrianForBattle`; his HP, MP and spirits; each cast at `BrianStartCast`, each spawn at `SpawnSpell`; the canaries, the heap's cursor, every DMA, and the battle's own audio and frame peaks |
| `sound_queue` | forced | [AUDIO.md](AUDIO.md), "The sound player's queue": how full the queue gets in a battle; a full queue loses the player's own tick, and the game stops | `battle_spells`' way to a battle, then up to 15 spells. A second run goes to the opening speech and makes one post of the tick find no free event while a typing sound's events wait. The audio frames and the game's controller reads before and after, the audio thread's state, where the CPU is |
| `carried_input` | forced | [BATTLE.md](BATTLE.md), Turns: spell input opened in the field stays open when a battle starts; A then casts in the enemy's turn, and the turns slip; a cast pressed as a killing blow lands keeps Brian standing at 0 HP | the same way to a field; Brian's agility lowered to 1, so that an enemy has the first turn; then the controller alone: C pressed as he coasts into an encounter roll until a battle starts with the input open, A in the enemy's turn, and three more spells. Every cast, spawn, hit, enemy action and end of a turn, in order. Two more runs the same way: A as the battle starts; and, with his HP at 1, A in the frame after the hit, then no press at the next hit, which does defeat him |
| `volley_gap` | forced | [BATTLE.md](BATTLE.md), Turns: Nepty's spell leaves one frame with no shot in the air, in which Brian can start a cast; the third shot can then cut it off | the Wings' transition to a point in front of Nepty, her scene and her battle, with his HP and MP raised so that he lasts; he runs sideways through each volley with a C button pressed in every frame. The live spell slots and the queued shots at every read of the controller; the press the game takes; every spawn, hit and end of a turn |
| `leftover_npcs` | forced | [VIEW.md](VIEW.md), For a port: on a room's first frame the last room's NPC list is still read, and an NPC left in it can push Brian | every door of the 258 submaps read from the build's data, with the point where each sets Brian down and how far each NPC can wander; the 11 where one left over can stand close enough passed: the Wings' transition sets Brian on the door, and the game takes him through. The list, the slots it names and his step before and after the first `PushBrianOutOfEnemies` in each new room |
| `effect_slots` | forced | [EFFECTS.md](EFFECTS.md), Projectiles: a spell that outlives its model carries the next effect in its slot along; one boosted spell can fill the pool's 32 slots | the same way to a field, Brian's spirits set to 49 each and MP to 99; the five spells that outlive their model cast, then, with the spirits at 50, one of them again and Fire Ball Lv3. Each call of `AllocProjectileSlot`, the slot it takes, and for a slot that changes hands under a live spell, both places frame by frame |
| `known_defects` | forced | defects that [PORTING.md](PORTING.md) lists as seen in ares, each with its page's figures: [GAME_FLOW.md](GAME_FLOW.md), Return after the Wings to map 6; [MAPS.md](MAPS.md), the water surfaces' rests and the model lists that overflow; [MOVEMENT.md](MOVEMENT.md), a `DOOR_SWINGS` arrival's unset local and the wall vertices that stop the game; [INTERFACE.md](INTERFACE.md), the blank text that types on | one tour, each place reached by the game's own transitions: where Return sets Brian down; a water surface's rest over two round trips and a change of map; the argument at `StartDoorAnimation`; the two lists' counts and the matrices where they were counted before; the typing sounds of the blank text. Last, Brian set down 0.37 units beside a wall's vertex, then on it, in each of two runs |
| `title_sounds` | input | [AUDIO.md](AUDIO.md), How a sound plays: a sound starts only if its last instance has stopped, so a cursor sound asked for as the last one's script ends is lost, and now and then one a retrace later; the 22,047 output rate; no song at the title Start skips to; the decide sound's 3,933 bytes. [VIEW.md](VIEW.md), Pacing: the splash and the title at 60 frames a second | Start to the title's menu, then pushes of the stick in series of 12, at 8, 20, 6 and 7 retraces apart: each sound the audio thread takes (`StartSound`), the state it finds (`alSndpGetState`) and each it plays (`alSndpPlay`) |
| `pacing` | forced | [VIEW.md](VIEW.md), Pacing: 30 frames a second in the field, 60 in the Start menu; [GAME_FLOW.md](GAME_FLOW.md), the Start menu: Start opens it over a waiting spirit window, whose bit survives | the game's reads of the controller counted over four seconds in each; the window's bit set as a pickup sets it, the menu opened and closed over it |
| `movement` | forced | [MOVEMENT.md](MOVEMENT.md): the walk, the run, the stop and the skid, and the frames a `DOOR_PASSAGE` and a `DOOR_THROUGH` door take to change the room | Brian's speed at every read of the controller in map 12 with the stick held at 40, let go, held at 80 and let go; the frames from a door's trigger to the room's change |
| `key_doors` | forced | [WORLD.md](WORLD.md), What opens the way: the 19 doors that test an item, each shut or open as the item is absent or held; [GAME_FLOW.md](GAME_FLOW.md), Through a door: a door whose test fails is passed over, and the next one he stands in is used | the doors read from the build's data; Brian set down in each doorway by the Wings' transition, without the door's item and then with it. At the game's own door test: where he stands and what he holds, the door it takes him through and the room he comes to; or three seconds without one, and then the test seen running again |
| `hidden_spirit` | forced | [WORLD.md](WORLD.md), Places worth knowing: the spirit behind a gap exactly as wide as Brian; [MOVEMENT.md](MOVEMENT.md), The service: a wall pushes a mover only where his circle overlaps it | Brian set down in the corridor of map 10, submap 0, then moved by the stick alone: through the crack, round the building, and A at the spirit; his place in the crack, and the spirit's bit in `gSpiritsFound` |
| `story_route` | forced | [WORLD.md](WORLD.md), The order this makes: the shortest chain of doors from a new game to Mammon, 95 of them, can be walked; Shannon gives the Book and the Key | a walk, not a play-through: Brian goes through the 95 doors by the stick, along paths found on each room's walls, until Mammon's scene begins; each door the game takes him through (`SetDoorWarp`); the two gifts, by talking. The seven bosses on the way count as beaten (`gStoryFlags[0]`, written before he enters the room), the items they drop are handed over, and random fights are held off (`gEncounterWalkDistance`, 0 at every read of the controller) |
| `enemy_reach` | forced | [MONSTERS.md](MONSTERS.md), How an enemy picks its move and Where a move reaches: from which distances each of the monsters' moves is begun, and from which of them it touches a Brian who stands still; [SPELLS.md](SPELLS.md), How a spell travels | arranged fights (above) against each of the 67 monsters in turn, set 0.4 units to each side of every limit that `tools/combat.py` gives between where a move reaches and where it does not, near both ends of the distances it is picked from, and so that it walks first. The move begun and from where, the enemy's place in every frame of it, each shot's start, its path frame by frame, each touch, and what it did |
| `boss_reach` | forced | the same for the eight bosses' moves; [SPELLS.md](SPELLS.md), The bosses' spells | Brian set down before each boss by the Wings' transition, the scene read, and the boss's turns begun from chosen distances, Brian standing still and kept whole; the boss's place in every frame of his move; the battle then left by the Escape spell's bit |
| `first_field` | input | [MONSTERS.md](MONSTERS.md), What an enemy's first turn can do: in the first field of a new game, monsters begin turns from distances at which they cannot touch a Brian who stands still, and do not touch him | new games, walked by the stick alone through the eight doors to the Holy Plains (map 2), and random battles walked into there: three games, and more, up to eight, until five turns have started at such distances. From the second on he waits in the monastery's yard, five seconds longer each time, where the people's walks draw the game's random numbers: these start from the same seed at every power-on, and without a wait the games go almost alike. A turn that contradicts the page ends the run as a failure; too few such turns in eight games is reported as insufficient coverage. Brian stands still until every enemy has had a turn, then walks out of the battle's circle. Nothing is written. Each turn: where it starts, what it begins and from where, what its shots touch |
| `first_turns` | forced | [MONSTERS.md](MONSTERS.md), What an enemy's first turn can do: in ordinary fights, no monster touches a standing Brian from where the page says it cannot; each walk ends where `tools/combat.py` has it end for the way the enemy faced, what stood about it and the room's walls, the enemy is where it has it in every frame of its move, and each blow and spell touches him or not as it has it for the heights of the two | three open points in the fight areas of each of ten rooms, Brian set down there by the Wings' transition and a random battle walked into from each (`gEncounterChance` raised, Brian's HP kept up), and Brian standing still. Each enemy's first turn: where it starts and which way it faces, what stands about it, what it begins and from where, where and how high the two stand as each shot leaves, what it touches. No two runs bring the same fights |
| `brian_spells` | forced | [SPELLS.md](SPELLS.md), Brian's spells and How far each reaches: what each of his 58 battle spells does, its cost and power, where it touches and in which frame | arranged fights against one enemy that loses its turns; each spell cast with its own buttons from 0.4 units to each side of every limit the page gives and, with the spirits at 50, from farther; the five spells that some enemies cannot be touched by, cast at those |
| `item_spells` | forced | [SPELLS.md](SPELLS.md), Items that cast a spell; [BATTLE.md](BATTLE.md), Items: the six items' spells, sure to hit and to take, and where the menu refuses them | the inventory written to hold one item at a time, the menu opened and the item used in an arranged fight, several times each; then each asked for with `BATTLE_BOSS` set |
| `staff_swings` | forced | [BATTLE.md](BATTLE.md), The staff: A in a swing's last `comboWindow` frames earns a second swing of 18 frames at half power | an arranged fight at arm's length; A pressed again in the first frame of the window, the frame before it, the swing's last frame, or not at all, with a window of 3 frames and one of 16 |
| `unread_settings` | forced | [MONSTERS.md](MONSTERS.md) and [SPELLS.md](SPELLS.md), Settings with no known use: no load touches those fields in a battle | read watchpoints on the records in use, from the enemy's appearance to its defeat, in two arranged fights and Solvaring's battle, with the enemies' moves begun and three of Brian's spells cast; each load with the function that made it. It runs in ares's interpreter by itself. Fields the source does read, at the battle's start, in its turns and at the defeat, are the positive control |
| `places` | forced | [MEMORY.md](MEMORY.md), Unused RAM, as every submap of every map loads (one of that page's runs); the table's `monster_file` and `npc_file` rows: the six monster sets and the seven NPC area files share 0x8020E6F0, the largest ending at 0x80295AB0 and 0x8026E340 | `new_game`'s steps, then the Return spell's transition into each of the 258 submaps of the 36 maps (from `gMapTable` and the maps' own data) at entrance 0, a second in each; the canaries read back after every map; every DMA with its ROM file; the files loaded at 0x8020E6F0. About an hour on Windows |

A probe shows what it runs, and no more:
- `startup_memory` stops at the intro overlay's first DMA, so it shows nothing about the title or play.
- `boot_to_title` gives no input, so it shows nothing about a new game, play, the Controller Pak manager or saving.
- `new_game` stops in the first place: it shows nothing about walking, menus, other places, battles or saving.
- `bosses` enters each room and stands: it shows the boss files loaded, not the fights, the way to each room or the
  dungeons' other submaps.
- `pak_manager` sees ares's empty pak: it shows the top row and leaving it, not the note list, deleting a note or
  repairing a pak.
- `places` stands at each submap's entrance 0 for a second: it shows each place's loads, not walking, battles, events
  that need a story flag or an item, or the other entrances.
- `sound_queue` hides the free events from one post of the tick, as a full queue would: it shows what losing that post
  does, not a queue that play has filled.
- `carried_input` shows that the input carries over and what follows, not how often a player meets it: at a full run,
  about one C press in seven made while running leaves the input open at an encounter roll, and the roll must then start
  a battle in which an enemy goes first.
- `volley_gap` presses C in every frame: a player's press has to fall in that one frame, a thirtieth of a second, and
  Brian has to be moving for the third shot to reach him.
- `leftover_npcs` passes each door once, soon after the room has loaded. Ten of its eleven doors depend on where a
  wandering NPC has walked by then, so a longer stay could show a push there too.
- `known_defects` shows each defect at the place its page names, reached by a forced transition, not that play gets
  there. Its model counts depend on where the camera comes to rest, so they can be a few under the page's.
- `title_sounds` asks for one sound at a steady pace; how often play meets the same is not measured.
- `pacing` counts a small room's frames: a busier one can take longer than two retraces a frame.
- `movement` measures open ground: no walls, slopes, NPCs or camera zones.
- `key_doors` sets Brian down in each doorway: it shows the item test and where the door leads, not the walk to it or
  how the item is come by.
- `enemy_reach`, `boss_reach` and `brian_spells` test a target that stands still on level ground, straight ahead. They
  do not show how often play brings a distance about, or a Brian who walks while the shots fly. Only `first_turns` and
  `first_field` have the fields' own, uneven ground.
- `first_turns` and `first_field` can call one thing a failure that the untouched game does, since the tool leaves it
  out. A spell that lands or rolls, such as Fire Bomb, can touch a Brian who stands higher where the tool has it miss:
  the tool has the two's heights, not the ground between them. None of ten full runs of `first_turns` met it; fights
  arranged with three Flamed Manes in a row did.
- `hidden_spirit` is told the way: it shows that he fits through, not how a player would find it. It takes this one
  spirit. That the other 97 can be reached is worked out from the data ([WORLD.md](WORLD.md#places-worth-knowing)), not
  seen.
- `story_route` walks one way to Mammon, with the bosses' defeats supplied and random fights held off: it does not show
  the battles, the ending, the rooms off the route, that the way is easy to find, or that the game can be finished.
- `effect_slots` sees Brian's spells and what these battles bring; the status visuals and the boss scripts keep pointers
  into the pool too.
- `battle_spells` fights one random battle with a new game's Brian (HP 50, MP 15, one spirit of each element): it shows
  the four one-press spells, not those of two or three presses, boosted spells (all four elements at 50), a battle's
  end, a boss battle or other fields' monsters.
- `save_load` saves a new game's state at one inn: 15 of the 21 fields already held the saved value before the load (a
  new game's state is close to a fresh console's), so for them it shows the save and the load's keeping the value, not
  its writing it. It shows no overwrite, deletion, full or damaged pak, other inn or later save. The save list's name
  test reads a stack byte the pak's file system never writes, 0x00 in ares ([SAVE.md](SAVE.md)), so the list's step is
  emulator-dependent.

The audio's fixed pools on Windows, in one run of each probe that measures them (see "How a probe works"). The positive
controls held, every buffer and every event was in exactly one list, and no event queue was ever full. The peaks:

| Probe | Sample transfers | Most DMA buffers in use (of 31) | Where | Most transfers in one audio frame (of 32) | The sound player's events (of 32) | Music slot 0's events (of 64) | Music slot 1's events (of 64) |
|---|---|---|---|---|---|---|---|
| `boot_to_title` | 2,000 | 10 | the intro | 4 | 1 | 25 | 2 |
| `title_sounds` | 34 | 2 | the title | 1 | 7 | 1 | 1 |
| `new_game` | 351 | 12 | map 13, submap 17 | 4 | 7 | 20 | 2 |
| `pak_manager` | 362 | 12 | map 13, submap 17 | 4 | 6 | 20 | 2 |
| `pacing` | 490 | 13 | the Start menu | 4 | 7 | 20 | 2 |
| `movement` | 498 | 12 | map 13, submap 17 | 4 | 6 | 20 | 2 |
| `bosses` | 1,060 | 14 | map 29, submap 0 | 5 | 6 | 21 | 2 |
| `places` | 11,755 | 15 | map 29, submap 0 | 6 | 7 | 25 | 2 |
| `leftover_npcs` | 885 | 12 | map 13, submap 17 | 5 | 6 | 20 | 2 |
| `known_defects` | 1,230 | 12 | map 13, submap 17 | 6 | 6 | 22 | 2 |
| `save_load`, the save | 1,612 | 12 | map 13, submap 17 | 5 | 7 | 21 | 3 |
| `save_load`, the load | 50 | 9 | map 15, submap 5 | 5 | 6 | 20 | 2 |
| `battle_spells` | 1,563 | 17 | map 2, submap 0 | 7 | 7 | 27 | 2 |
| `sound_queue` | 2,671 | 17 | map 2, submap 0 | 7 | 9 | 27 | 2 |
| `carried_input` | 1,329 | 15 | map 2, submap 0 | 6 | 9 | 26 | 2 |
| `volley_gap` | 505 | 12 | map 13, submap 17 | 4 | 9 | 20 | 2 |
| `effect_slots` | 2,161 | 17 | map 2, submap 0 | 7 | 7 | 27 | 2 |

These runs used at most 17 of the 31 buffers, under a quarter of `audDMAIOMesgBuf`'s entries, at most 9 of the sound
player's 32 events, and 27 of the 64 events of the music player that plays. They are these runs' peaks, not the game's.
Timing alone moves them: two other runs of `places`, which stopped at different moments, peaked at 14 and 15 buffers, in
different places. The most buffers were in use while Brian walked the field before a battle; the battles themselves,
with up to 15 spells cast, used at most 16, and 9 of the sound player's events.

The frame pools on Windows, in the probes that measure them at every frame: the positive control held in each.

| Probe | Frames built | Most matrices in one frame (of 550) | Where | Longest display list (of 2,560 commands) | Where |
|---|---|---|---|---|---|
| `bosses` | 2,161 | 151 | map 35, submap 0 | 1,084 | map 13, submap 17 |
| `places` | 17,293 | 173 | map 0, submap 0 | 1,084 | map 13, submap 17 |
| `battle_spells` | 1,977 | 190 | map 2, submap 0 | 1,084 | map 13, submap 17 |
| `battle_spells`, the battle only | 731 | 190 | the battle | 1,027 | the battle |

No frame reached `EFFECT_MATRIX_LIMIT`. These frames used about a third of the matrix pool and under half the display
list. `known_defects` looks at the fullest view the docs name, map 26's: 354 matrices in a frame ([VIEW.md](VIEW.md): at
most 357). Each run's longest list came in the first place, while a full page of the opening speech was shown, before
the first warp. [VIEW.md](VIEW.md)'s own measurement saw more of both in its battle (196 and 1,195), where Brian had all
four elements at 50, which boosts every spell, and MP 99. These too are the runs' peaks, not the game's.

On Linux (the Debian 13 container above) every probe passes the same checks. Outside the random battles every load is
the same: some 10,000 compared one by one, each the same file to the same place in the same order. What differs is
timing and what follows from it, as it does between two runs on one machine: a few transfers and frames more or less, a
peak moved by one or two (by three once: `carried_input` used 12 of the sound player's 32 events there, the most of any
run), and, where the game draws lots, the battle a probe meets (one enemy or two, a hit or a dodge, and with them the
animations it loads).
