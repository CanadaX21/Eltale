#ifndef AUDIO_AUDIOBANK_H
#define AUDIO_AUDIOBANK_H

#include "ultra64.h"

/* A sound bank file (.ctl) as typed records: libultra's bank format (PR/libaudio.h; the N64 programming manual's
   chapter 19), written by tools/splat_ext/audiobank.py.
   - A bank file stores offsets from its own start where the types hold pointers; alBnkfNew turns them into pointers
     when the game has loaded the file (InitMusicPlayer, InitSoundEffects). The build links each bank file at address
     0, so a pointer written as a record's name is that record's offset, as the file stores it, and follows a change
     of layout.
   - The SDK's instrument compiler (ic), which wrote the original files, put every record on an 8-byte boundary, with
     zero fill: BANK_RECORD gives a record that alignment (the s64), so the records lay out as ic's did and a record
     added anywhere keeps the ones after it aligned. ALADPCMBook's own comment asks for 8-byte alignment.
   - A wavetable's base and length name its sample in the bank's sample table (assets/audio/<name>.samplebank.s,
     built from the samples' PCM files). The table is linked at address 0 too, so the base is the sample's offset
     in it, as the file stores it; the table is streamed from the ROM as the synthesizer needs it.
   - The sized forms below give a variable-length record (the types' [1] arrays) its real length. */
#define BANK_RECORD(type) union { type r; s64 align; }

#define AL_BANK_FILE(banks) struct { s16 revision; s16 bankCount; ALBank* bankArray[banks]; }
#define AL_BANK(insts)                                                                                          \
    struct { s16 instCount; u8 flags; u8 pad; s32 sampleRate; ALInstrument* percussion; ALInstrument* instArray[insts]; }
#define AL_INSTRUMENT(sounds)                                                                                   \
    struct {                                                                                                    \
        u8 volume; ALPan pan; u8 priority; u8 flags;                                                            \
        u8 tremType; u8 tremRate; u8 tremDepth; u8 tremDelay;                                                   \
        u8 vibType; u8 vibRate; u8 vibDepth; u8 vibDelay;                                                       \
        s16 bendRange; s16 soundCount; ALSound* soundArray[sounds];                                              \
    }
/* A codebook: order x npredictors predictors of 8 coefficients. ic sized a book as sizeof(ALADPCMBook) plus the
   coefficients, rounded to 8: the last 8 bytes (tail) are zeros nothing reads. */
#define AL_ADPCM_BOOK(ord, npred) \
    struct { s32 order; s32 npredictors; s16 book[8 * (ord) * (npred)]; s16 tail[4]; }

#define BANK_REVISION_B1 0x4231   /* "B1": the file's revision (ALBankFile.revision) */

#endif
