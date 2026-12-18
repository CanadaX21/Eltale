#ifndef SPELL_BURST_H
#define SPELL_BURST_H

/* SpellBurstDef: spells.c's type, in a header of its own so the spell bank's generated records are written through it
 * (tools/splat_ext/anim.py lays records out from the project's headers). spells.c includes it. */
typedef struct {
    u16 kind;       /* SPELL_BURST_ (below): the burst StartSpellVisual starts (on the caster, at spawn) */
    u16 color;      /* a row of gParticleColours, as the other two */
    u16 land_kind;  /* 0x04: on the target when the object lands (StartSpellLandVisual) */
    u16 land_color;
    u16 hit_kind;   /* 0x08: on the target when a hit resolves (StartSpellHitVisual) */
    u16 hit_color;
} SpellBurstDef;    /* gSpellBurstDefs[school][index], 0xC each: the per-slot effect entry */
/* SpellBurstDef.kind, land_kind, hit_kind */
#define SPELL_BURST_NONE     0
#define SPELL_BURST_STEADY   1  /* a sparkle every other frame for 30 frames (QueueSparkleBurst) */
#define SPELL_BURST_AT_ONCE  2  /* all at once (SpawnSparkleBurst) */

#endif
