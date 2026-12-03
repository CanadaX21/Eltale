/*
 * The decompilation's own glue for ZeldaRET's CC0-1.0 VADPCM code (codec/vadpcm.c, codec/vadpcm.h and
 * codec/vadpcm_tabledesign.c, unmodified: PROVENANCE.md). Those files include two headers of their program, sampleconv,
 * that are MPL-2.0 (its src/util.h, and its src/codec/codec.h with src/container/container.h): none of them is used
 * here. This header is written here, not copied, and declares what the three CC0 files use:
 *   - the helpers MALLOC_CHECKED, MALLOC_CHECKED_INFO, MIN, UNUSED and error();
 *   - the structures they take, with the member names they read and write: the sample's data (container_data)
 *     and its loops (container_loop), the codec's frame size (codec_spec) and the options (enc_dec_opts);
 *   - the sample and loop types, whole, with upstream's names and values: the CC0 files use four of their eight
 *     enumerators (SAMPLE_TYPE_PCM16, SAMPLE_TYPE_VADPCM, SAMPLE_TYPE_VADPCM_HALF, LOOP_FORWARD).
 * util.h and codec/codec.h, at the paths the CC0 files include, are ours too: one line each, including this file.
 */
#ifndef TOOLS_VADPCM_GLUE_H
#define TOOLS_VADPCM_GLUE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#include "codec/vadpcm.h"

#define UNUSED __attribute__((unused))
#define MIN(a, b) (((a) < (b)) ? (a) : (b))

/* the codec's error report: vadpcm_tool.c defines it (prints the message, exits 2) */
__attribute__((noreturn, format(printf, 1, 2))) void error(const char *fmt, ...);

static inline void *
checked_malloc(size_t n)
{
    void *p = malloc(n);
    if (p == NULL)
        error("out of memory (%zu bytes)", n);
    return p;
}

#define MALLOC_CHECKED(length) checked_malloc((size_t)(length))
#define MALLOC_CHECKED_INFO(length, ...) checked_malloc((size_t)(length))

/* what a sample's data is */
typedef enum {
    SAMPLE_TYPE_PCM16,
    SAMPLE_TYPE_PCM8,
    SAMPLE_TYPE_VADPCM,
    SAMPLE_TYPE_VADPCM_HALF
} sample_data_type;

typedef enum {
    LOOP_NONE = 0,
    LOOP_FORWARD = 1,
    LOOP_FORWARD_BACKWARD = 2,
    LOOP_BACKWARD = 3
} loop_type;

/* a loop of the uncompressed data, in samples */
typedef struct {
    uint16_t id;
    loop_type type;
    uint32_t start;
    uint32_t end;
    uint32_t fraction;
    uint32_t num;
} container_loop;

/* one sample: its data and, for VADPCM, its codebook and loops */
typedef struct container_data {
    unsigned int num_channels;
    uint16_t bit_depth;
    uint32_t num_samples;

    sample_data_type data_type;
    void *data;
    size_t data_size;

    unsigned num_loops;
    container_loop *loops;

    struct {
        int16_t book_version;
        ALADPCMbookhead book_header;
        int16_t *book_data;
        bool has_book;

        int16_t loop_version;
        unsigned num_loops;
        ALADPCMloop *loops;
    } vadpcm;
} container_data;

/* the codec: only the frame size is read (9 bytes: 4-bit VADPCM) */
typedef struct codec_spec {
    int frame_size;
} codec_spec;

typedef struct enc_dec_opts {
    bool matching;
    bool truncate;
    uint32_t min_loop_length;
    table_design_spec design;
} enc_dec_opts;

#endif
