# tools/vadpcm: the VADPCM codec the build uses

The audio samples are kept as PCM (`assets/audio/samples/*/sample_NN.wav`, docs/AUDIO.md). The extraction decodes each
of the ROM's VADPCM samples to PCM with this codec, and the build encodes the PCM back with it, using each sample's
codebook from the bank's typed records. For this game's 75 samples the encoding gives the ROM's bytes: every frame, the
length and the pad byte.

## Where it comes from

ZeldaRET's VADPCM code, from `sampleconv`, the sample converter of the zeldaret/oot decompilation:
<https://github.com/zeldaret/oot>, revision `62a67e2fecc66386f054973d9557dc327da90e30`, directory
`tools/audio/sampleconv/src/codec/`.

| File here | Upstream | Licence | SHA-1 |
|---|---|---|---|
| `codec/vadpcm.c` | `tools/audio/sampleconv/src/codec/vadpcm.c` | CC0-1.0 | `063a3136ff6c022855398d3d22ffdd7120b3578f` |
| `codec/vadpcm.h` | `tools/audio/sampleconv/src/codec/vadpcm.h` | CC0-1.0 | `5747a004b69e92baaf547b8fe20baac41e6d76e3` |
| `codec/vadpcm_tabledesign.c` | `tools/audio/sampleconv/src/codec/vadpcm_tabledesign.c` | CC0-1.0 | `367a363880c63af5396cef0cd5cff33dab6a3453` |

The three files are unmodified. `upstream.tsv` holds the same hashes, and `tools/vadpcm.py build` refuses to compile
when a file differs from it.

## The licences

- **The three files above** carry `SPDX-License-Identifier: CC0-1.0` and `SPDX-FileCopyrightText: Copyright (C) 2024
  ZeldaRET`.
- **The rest of `sampleconv` is MPL-2.0**: its main program, its WAV and AIFF containers, its `util.h`, `codec.h` and
  `uncompressed.c`/`.h`. Its README says so: "The programs `atblgen`, `sampleconv`, `sbc` and `sfc` are (mostly)
  distributed under MPL-2.0. The VADPCM encoding and decoding portions of `sampleconv` are under CC0-1.0."
- **None of the MPL files is here.** The CC0 files include two of them (`../util.h`; `codec.h`, which brings in
  `container/container.h`). From those they use five helpers (`MALLOC_CHECKED`, `MALLOC_CHECKED_INFO`, `MIN`,
  `UNUSED`, `error`), the member names of four structures (`container_data`, `container_loop`, `codec_spec`,
  `enc_dec_opts`) and four enumerators of two enums (`SAMPLE_TYPE_PCM16`, `SAMPLE_TYPE_VADPCM`,
  `SAMPLE_TYPE_VADPCM_HALF`, `LOOP_FORWARD`). `glue.h` declares those, and the two enums whole, with upstream's
  names and values: their other four enumerators (`SAMPLE_TYPE_PCM8`, `LOOP_NONE`, `LOOP_FORWARD_BACKWARD`,
  `LOOP_BACKWARD`) nothing here uses. It is written here, not copied.

## What is the decompilation's own

- `glue.h`, the declarations above.
- `util.h` and `codec/codec.h`: one line each, at the paths the CC0 files include, including `glue.h`.
- `vadpcm_tool.c`: the command line (`decode`, `encode`, `design`).
- `tools/vadpcm.py`, the build's front end: it builds the tool, reads and writes the WAV files, reads the codebooks and
  loops from the bank's typed records, and checks a loop's state.

## How it is built, and why the flags are pinned

`tools/vadpcm.py build` (`./configure` runs it before the split) compiles the four C files with
`cc -std=gnu11 -O2 -ffp-contract=off` into `tools/vadpcm/bin/vadpcm_tool`. It builds again when a source, the flags or
the compiler changes (`bin/vadpcm_tool.stamp`).

The matching decode searches for PCM in floating point. A build with other code generation can find other PCM, still
valid:
- With `gcc -O3 -march=native` on x86-64, 6 of the 75 samples decoded to other PCM. Their encoding was still the ROM's.
- With fixed flags, every build so far gave the same PCM.

So the flags are fixed, and the extraction checks every sample. It decodes the sample, encodes it again with the same
tool, compares the result with the ROM, and stops `./configure` on any difference. The build never falls back to the
ROM's bytes.

## What it was checked on

- **All 75 samples:** decoded, encoded again, and the bytes equal to the ROM's. All 44 loops' states equal the bank's.
- **The builds:** gcc 14.2 on x86-64, at -O0, -O2 and -O3, with and without FMA contraction. Every one gave the same
  PCM and the same bytes.
- **Not checked:** other compilers, such as clang, and other architectures, such as ARM.

Credit: ZeldaRET, for the zeldaret/oot project's audio tools.
