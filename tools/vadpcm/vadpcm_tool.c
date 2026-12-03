/*
 * vadpcm_tool: the build's VADPCM codec, a thin command line over ZeldaRET's CC0-1.0 VADPCM code (codec/, from
 * sampleconv; tools/vadpcm/PROVENANCE.md). This file is the decompilation's own. tools/vadpcm.py builds it and calls
 * it; PCM is raw 16-bit little-endian mono, a codebook a text file.
 *
 *   vadpcm_tool decode BOOK IN.vadpcm OUT.pcm
 *       IN.vadpcm: whole 9-byte frames (one trailing zero pad byte allowed). The matching decode: for each frame,
 *       16 values whose encoding with BOOK gives that frame exactly (the codec's search, where the plain decode's
 *       values do not). OUT.pcm has 16 values per frame.
 *   vadpcm_tool encode BOOK IN.pcm OUT.vadpcm [LOOP_START LOOP_END]
 *       Encodes IN.pcm (its length a multiple of 16 values) with BOOK, as the codec's vadpcm_enc does with no loop
 *       repeats and no truncation, padded to an even length. With a loop, prints its state on stdout, 16 values: what
 *       the bank's loop record holds for it.
 *   vadpcm_tool design IN.pcm OUT.book
 *       Designs a codebook for IN.pcm with the SDK tool's defaults: order 2, 4 predictors (2 bits), 2 refinement
 *       passes, threshold 10, frames of 16.
 *
 * BOOK: "order npredictors", then 8 * order * npredictors coefficients, whitespace-separated.
 * Exit 0 on success; 1 on a usage or file error; 2 on a codec error. Messages on stderr.
 */
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "glue.h"

void
error(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    fputs("vadpcm_tool: codec error: ", stderr);
    vfprintf(stderr, fmt, ap);
    fputc('\n', stderr);
    va_end(ap);
    exit(2);
}

static void
fail(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    fputs("vadpcm_tool: ", stderr);
    vfprintf(stderr, fmt, ap);
    fputc('\n', stderr);
    va_end(ap);
    exit(1);
}

static uint8_t *
read_file(const char *path, size_t *size)
{
    FILE *f = fopen(path, "rb");
    if (f == NULL)
        fail("cannot open %s", path);
    if (fseek(f, 0, SEEK_END) != 0)
        fail("cannot read %s", path);
    long n = ftell(f);
    if (n < 0 || fseek(f, 0, SEEK_SET) != 0)
        fail("cannot read %s", path);
    uint8_t *buf = checked_malloc(n > 0 ? (size_t)n : 1);
    if (n > 0 && fread(buf, (size_t)n, 1, f) != 1)
        fail("cannot read %s", path);
    fclose(f);
    *size = (size_t)n;
    return buf;
}

static void
write_file(const char *path, const void *data, size_t size)
{
    FILE *f = fopen(path, "wb");
    if (f == NULL || (size > 0 && fwrite(data, size, 1, f) != 1) || fclose(f) != 0)
        fail("cannot write %s", path);
}

static int16_t *
read_book(const char *path, int16_t *order, int16_t *npred)
{
    FILE *f = fopen(path, "r");
    if (f == NULL)
        fail("cannot open %s", path);
    int o, p;
    if (fscanf(f, "%d %d", &o, &p) != 2 || o < 1 || o > 8 || p < 1 || p > 16)
        fail("%s: no codebook header (order, npredictors)", path);
    int n = 8 * o * p;
    int16_t *book = checked_malloc(sizeof(int16_t) * (size_t)n);
    for (int i = 0; i < n; i++) {
        int v;
        if (fscanf(f, "%d", &v) != 1 || v < -32768 || v > 32767)
            fail("%s: coefficient %d of %d missing or out of range", path, i + 1, n);
        book[i] = (int16_t)v;
    }
    int extra;
    if (fscanf(f, "%d", &extra) == 1)
        fail("%s: more than %d coefficients", path, n);
    fclose(f);
    *order = (int16_t)o;
    *npred = (int16_t)p;
    return book;
}

static int16_t *
read_pcm(const char *path, uint32_t *count)
{
    size_t size;
    uint8_t *raw = read_file(path, &size);
    if (size % 2)
        fail("%s: an odd number of bytes (16-bit samples)", path);
    uint32_t n = (uint32_t)(size / 2);
    int16_t *pcm = checked_malloc(sizeof(int16_t) * (n > 0 ? n : 1));
    for (uint32_t i = 0; i < n; i++)
        pcm[i] = (int16_t)(uint16_t)(raw[2 * i] | (raw[2 * i + 1] << 8));
    free(raw);
    *count = n;
    return pcm;
}

static void
write_pcm(const char *path, const int16_t *pcm, uint32_t count)
{
    uint8_t *raw = checked_malloc(2 * (size_t)(count > 0 ? count : 1));
    for (uint32_t i = 0; i < count; i++) {
        raw[2 * i] = (uint8_t)((uint16_t)pcm[i] & 0xFF);
        raw[2 * i + 1] = (uint8_t)((uint16_t)pcm[i] >> 8);
    }
    write_file(path, raw, 2 * (size_t)count);
    free(raw);
}

static const codec_spec VADPCM_9 = { 9 };

static int
cmd_decode(const char *book_path, const char *in, const char *out)
{
    size_t len;
    uint8_t *data = read_file(in, &len);
    size_t frames = len / 9, rest = len % 9;
    if (rest > 1 || (rest == 1 && data[len - 1] != 0))
        fail("%s: %zu bytes: not whole 9-byte frames and one zero pad byte", in, len);

    container_data c;
    memset(&c, 0, sizeof(c));
    c.num_channels = 1;
    c.bit_depth = 16;
    c.num_samples = (uint32_t)(frames * 16);
    c.data_type = SAMPLE_TYPE_VADPCM;
    c.data = data;
    c.data_size = frames * 9;
    c.vadpcm.has_book = true;
    c.vadpcm.book_data = read_book(book_path, &c.vadpcm.book_header.order, &c.vadpcm.book_header.npredictors);

    enc_dec_opts opts;
    memset(&opts, 0, sizeof(opts));
    opts.matching = true;
    vadpcm_dec(&c, &VADPCM_9, &opts);
    write_pcm(out, c.data, c.num_samples);
    return 0;
}

static int
cmd_encode(const char *book_path, const char *in, const char *out, const char *loop_start, const char *loop_end)
{
    container_data c;
    memset(&c, 0, sizeof(c));
    uint32_t count;
    int16_t *pcm = read_pcm(in, &count);
    if (count == 0 || count % 16)
        fail("%s: %u samples: not a whole number of 16-sample frames (tools/vadpcm.py pads them)", in, count);
    c.num_channels = 1;
    c.bit_depth = 16;
    c.num_samples = count;
    c.data_type = SAMPLE_TYPE_PCM16;
    c.data = pcm;
    c.data_size = 2 * (size_t)count;
    c.vadpcm.has_book = true;
    c.vadpcm.book_data = read_book(book_path, &c.vadpcm.book_header.order, &c.vadpcm.book_header.npredictors);

    container_loop loop;
    if (loop_start != NULL) {
        char *e1, *e2;
        unsigned long s = strtoul(loop_start, &e1, 0), e = strtoul(loop_end, &e2, 0);
        if (*e1 || *e2 || s >= e || e > count)
            fail("loop %s-%s: not a loop inside the %u samples", loop_start, loop_end, count);
        memset(&loop, 0, sizeof(loop));
        loop.type = LOOP_FORWARD;
        loop.start = (uint32_t)s;
        loop.end = (uint32_t)e;
        loop.num = 0xFFFFFFFF;
        c.num_loops = 1;
        c.loops = checked_malloc(sizeof(container_loop));
        *c.loops = loop;
    }

    enc_dec_opts opts;
    memset(&opts, 0, sizeof(opts));
    opts.truncate = false;
    opts.min_loop_length = 0;
    vadpcm_enc(&c, &VADPCM_9, &opts);
    write_file(out, c.data, c.data_size);
    if (loop_start != NULL) {
        if (c.vadpcm.num_loops != 1 || c.vadpcm.loops == NULL)
            error("the encoder computed no loop state");
        for (int i = 0; i < 16; i++)
            printf("%s%d", i ? " " : "", c.vadpcm.loops[0].state[i]);
        printf("\n");
    }
    return 0;
}

static int
cmd_design(const char *in, const char *out)
{
    uint32_t count;
    int16_t *pcm = read_pcm(in, &count);
    if (count < 16)
        fail("%s: fewer than 16 samples", in);
    table_design_spec spec = { .order = 2, .bits = 2, .refine_iters = 2, .thresh = 10.0, .frame_size = 16 };
    int16_t order, npred, *book;
    if (tabledesign_run(&order, &npred, &book, pcm, count, &spec) != 0)
        error("the codebook design failed");
    FILE *f = fopen(out, "w");
    if (f == NULL)
        fail("cannot write %s", out);
    fprintf(f, "%d %d\n", order, npred);
    for (int i = 0; i < 8 * order * npred; i++)
        fprintf(f, "%d%c", book[i], (i % 8 == 7) ? '\n' : ' ');
    if (fclose(f) != 0)
        fail("cannot write %s", out);
    return 0;
}

int
main(int argc, char **argv)
{
    if (argc == 5 && strcmp(argv[1], "decode") == 0)
        return cmd_decode(argv[2], argv[3], argv[4]);
    if ((argc == 5 || argc == 7) && strcmp(argv[1], "encode") == 0)
        return cmd_encode(argv[2], argv[3], argv[4], argc == 7 ? argv[5] : NULL, argc == 7 ? argv[6] : NULL);
    if (argc == 4 && strcmp(argv[1], "design") == 0)
        return cmd_design(argv[2], argv[3]);
    fprintf(stderr, "usage: vadpcm_tool decode BOOK IN.vadpcm OUT.pcm\n"
                    "       vadpcm_tool encode BOOK IN.pcm OUT.vadpcm [LOOP_START LOOP_END]\n"
                    "       vadpcm_tool design IN.pcm OUT.book\n");
    return 1;
}
