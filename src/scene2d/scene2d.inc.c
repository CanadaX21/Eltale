/*
 * The 2D scene engine: the functions the splash-and-intro overlay and the epilogue overlay hold word for word, apart
 * from addresses (include/scene2d.h). Each overlay's first source file includes this one at the place the functions
 * hold in it, so each overlay has its own copy, as the original holds two (both units compile at -O2 -g0,
 * configure.py's optg0_files). Before the include, the overlay defines:
 *   SCENE2D(name)   its copy's name for a function (Intro_FindSprite, Epilogue_FindSprite: both overlays link into one
 *                   image, so the two copies need their own names);
 *   SCENE2D_HEADER  its scene's header (Scene2DHeader);
 *   SCENE2D_SLOTS   its slots (Scene2DSlot[SCENE2D_SLOT_COUNT], its .bss);
 *   SCENE2D_PART    the part to compile: the file comes in parts around the run's functions still assembly, which each
 *                   overlay's file holds between its includes (StepGrow and StepShrink after part 1, StepMove after
 *                   part 2, StepMoveX and StepMoveY after part 3). Their C is written; the original's register choices
 *                   (which value takes the return register, a pointer kept on the stack) are not yet reproduced. As
 *                   they match, the parts merge.
 */

#if SCENE2D_PART == 1

/* the sprite shown in `slot`: its index in its list, and that list's number in *list; -1 if no sprite is */
s32 SCENE2D(FindSprite)(s32 slot, u32* list) {
    u32 i;
    u32 j;

    for (i = 0; i < SCENE2D_HEADER.listCount; i++) {
        for (j = 0; j < SCENE2D_HEADER.lists[i].count; j++) {
            if (slot == SCENE2D_HEADER.lists[i].sprites[j].slot) {
                *list = i;
                return j;
            }
        }
    }
    return -1;
}

/* a sprite into slot `slot`: its cue's flags with its own, its place, size and offset, its image (a CI4 image's width
 * rounded up to 16), its cue's frames and the spawn count; the rest of the slot cleared */
void SCENE2D(SpawnSlot)(s16 slot, u32 flags, s16 x, s16 y, s16 s, s16 t, s16 w, s16 h, s16 imageWidth,
                        s16 imageHeight, u8* image, u16* palette, s32 cueFrames, s32 spawnNumber) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];

    p->flags = flags;
    p->x = x;
    p->y = y;
    p->s = s;
    p->t = t;
    p->w = w;
    p->h = h;
    if ((flags & SCENE2D_CI4) == SCENE2D_CI4) {
        p->imageWidth = (imageWidth + 15) & 0xFFF0;
    } else {
        p->imageWidth = imageWidth;
    }
    p->imageHeight = imageHeight;
    p->palette = palette;
    p->image = image;
    p->sizeFrame = 0;
    p->fadeLevel = 0xFF;
    p->fadeFrame = 0;
    p->moveFrame = 0;
    p->holdFrame = 0;
    p->growW = 0.0f;
    p->growH = 0.0f;
    p->fadeProgress = 0.0f;
    p->moveX = 0.0f;
    p->moveY = 0.0f;
    p->cueFrames = cueFrames;
    p->spawnNumber = spawnNumber;
    p->right = p->bottom = 0;
}

/* every slot cleared */
void SCENE2D(ResetSlots)(void) {
    Scene2DSlot* p = SCENE2D_SLOTS;
    s32 i;

    for (i = 0; i < SCENE2D_SLOT_COUNT; i++, p++) {
        p->flags = 0;
        p->x = 0;
        p->y = 0;
        p->s = 0;
        p->t = 0;
        p->w = 0;
        p->h = 0;
        p->imageWidth = 0;
        p->imageHeight = 0;
        p->palette = NULL;
        p->image = NULL;
        p->fadeProgress = 0.0f;
        p->fadeLevel = 0xFF;
        p->fadeFrame = 0;
        p->moveX = 0.0f;
        p->moveY = 0.0f;
        p->moveFrame = 0;
        p->toX = 0;
        p->toY = 0;
        p->fromX = 0;
        p->fromY = 0;
        p->holdFrame = 0;
        p->growW = 0.0f;
        p->growH = 1.0f;
        p->sizeFrame = 0;
        p->cueFrames = 0;
        p->spawnNumber = 0;
        p->right = p->bottom = 0;
    }
}

/* slot `slot` cleared, as ResetSlots clears each */
void SCENE2D(ClearSlot)(s32 slot) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];

    p->flags = 0;
    p->x = 0;
    p->y = 0;
    p->s = 0;
    p->t = 0;
    p->w = 0;
    p->h = 0;
    p->imageWidth = 0;
    p->imageHeight = 0;
    p->palette = NULL;
    p->image = NULL;
    p->fadeProgress = 0.0f;
    p->fadeLevel = 0xFF;
    p->fadeFrame = 0;
    p->moveX = 0.0f;
    p->moveY = 0.0f;
    p->moveFrame = 0;
    p->toX = 0;
    p->toY = 0;
    p->fromX = 0;
    p->fromY = 0;
    p->holdFrame = 0;
    p->growW = 0.0f;
    p->growH = 1.0f;
    p->sizeFrame = 0;
    p->cueFrames = 0;
    p->spawnNumber = 0;
    p->right = p->bottom = 0;
}

/* the number of slots not in use (called by neither overlay) */
s32 SCENE2D(CountFreeSlots)(void) {
    Scene2DSlot* p = SCENE2D_SLOTS;
    s32 count;
    s32 i;

    for (i = 0, count = 0; i < SCENE2D_SLOT_COUNT; i++, p++) {
        if (!(p->flags & SCENE2D_SLOT_USED)) {
            count++;
        }
    }
    return count;
}

/* the number of slots in use */
s32 SCENE2D(CountUsedSlots)(void) {
    Scene2DSlot* p = SCENE2D_SLOTS;
    s32 count;
    s32 i;

    for (i = 0, count = 0; i < SCENE2D_SLOT_COUNT; i++, p++) {
        if (p->flags & SCENE2D_SLOT_USED) {
            count++;
        }
    }
    return count;
}

/* the first slot not in use, -1 if every slot is */
s16 SCENE2D(FindFreeSlot)(void) {
    Scene2DSlot* p = SCENE2D_SLOTS;
    s32 i;

    for (i = 0; i < SCENE2D_SLOT_COUNT; i++, p++) {
        if (!(p->flags & SCENE2D_SLOT_USED)) {
            return i;
        }
    }
    return -1;
}

#endif

#if SCENE2D_PART == 2

/* the slot's right and bottom edges from its place and size */
void SCENE2D(SetSlotEdges)(s32 slot) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];

    p->right = p->x + p->w;
    p->bottom = p->y + p->h;
}

/* one frame of a fade over the cue's frames: the slot's fade level rises from 0 to 0xFF, or falls when `out`; 0xFF once
 * the frames have passed (the level left at its end, the fade's counters cleared), 0 while it runs or the slot is not
 * in use. The drawing applies the level as the sprite's alpha (cues SCENE2D_CUE_FADE_IN, _FADE_OUT) */
s32 SCENE2D(StepFadeAlpha)(s32 slot, s32 out) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];
    f32 step;

    if (!(p->flags & SCENE2D_SLOT_USED)) {
        return 0;
    }
    p->fadeFrame++;
    step = 255.0f / (f32)p->cueFrames;
    p->fadeProgress += step;
    if (p->fadeProgress >= 255.0f || p->fadeFrame >= p->cueFrames) {
        p->fadeProgress = 255.0f;
    }
    if (!out) {
        p->fadeLevel = p->fadeProgress;
    } else {
        p->fadeLevel = 255.0f - p->fadeProgress;
    }
    if (p->fadeFrame >= p->cueFrames) {
        p->fadeFrame = 0;
        p->fadeProgress = 0.0f;
        if (!out) {
            p->fadeLevel = 0xFF;
        } else {
            p->fadeLevel = 0;
        }
        return 0xFF;
    }
    return 0;
}

/* StepFadeAlpha's twin, word for word: the drawing applies this level as the sprite's brightness (cues
 * SCENE2D_CUE_LIGHT_IN, _LIGHT_OUT) */
s32 SCENE2D(StepFadeLight)(s32 slot, s32 out) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];
    f32 step;

    if (!(p->flags & SCENE2D_SLOT_USED)) {
        return 0;
    }
    p->fadeFrame++;
    step = 255.0f / (f32)p->cueFrames;
    p->fadeProgress += step;
    if (p->fadeProgress >= 255.0f || p->fadeFrame >= p->cueFrames) {
        p->fadeProgress = 255.0f;
    }
    if (!out) {
        p->fadeLevel = p->fadeProgress;
    } else {
        p->fadeLevel = 255.0f - p->fadeProgress;
    }
    if (p->fadeFrame >= p->cueFrames) {
        p->fadeFrame = 0;
        p->fadeProgress = 0.0f;
        if (!out) {
            p->fadeLevel = 0xFF;
        } else {
            p->fadeLevel = 0;
        }
        return 0xFF;
    }
    return 0;
}

#endif

#if SCENE2D_PART == 3

/* a move's start (the slot's place now) and its target */
void SCENE2D(SetSlotMove)(s32 slot, s32 toX, s32 toY) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];

    p->toX = toX;
    p->toY = toY;
    p->fromX = p->x;
    p->fromY = p->y;
}

#endif

#if SCENE2D_PART == 4

/* one frame of a hold: 0xFF once the cue's frames have passed, else 0 */
s32 SCENE2D(StepHold)(s32 slot) {
    Scene2DSlot* p = &SCENE2D_SLOTS[slot];

    p->holdFrame++;
    if (p->holdFrame >= p->cueFrames) {
        return 0xFF;
    }
    return 0;
}

/* a hold's count cleared */
void SCENE2D(ClearHold)(s32 slot) {
    SCENE2D_SLOTS[slot].holdFrame = 0;
}

#endif
