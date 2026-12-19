/* Power-on. The boot entry jumps to boot, which sets the system up and starts the idle thread; idle starts the PI
 * manager and the main thread, mainproc. (docs/ARCHITECTURE.md) */
#include "common.h"
BSS_ORDER_PAD(0)
#include "system/boot.h"
#include "system/main.h"

/* The boot code's state, in this order in .bss. The boot entry (asm/entry.s) clears main's .bss from gBootStack
 * on and starts the stack pointer at its top; boot starts the idle thread, and idle the main thread, each on a
 * stack of its own. */
u64 gBootStack[0x2000 / sizeof(u64)];  /* the stack boot runs on */
OSThread gIdleThread;                  /* the idle thread */
OSThread gMainThread;                  /* the main thread (mainproc) */
u64 gIdleStack[0x1000 / sizeof(u64)];  /* the idle thread's stack */
u64 gMainStack[0x3000 / sizeof(u64)];  /* the main thread's stack */
OSMesgQueue gPiMesgQueue;              /* the PI manager's command queue */
OSMesg gPiMesgBuf[50];                 /* its messages */

/* Called by the boot entry: sets the system up and starts the idle thread. */
void boot(void* arg) {
    osInitialize();
    osCreateThread(&gIdleThread, 1, idle, NULL, STACK_TOP(gIdleStack), 1);
    osStartThread(&gIdleThread);
}
/* The idle thread: starts the PI manager and the main thread (mainproc), then gives way to every other. */
void idle(void *arg) {
    osCreatePiManager(150, &gPiMesgQueue, gPiMesgBuf, ARRAY_COUNT(gPiMesgBuf));
    osCreateThread(&gMainThread, 6, (void*)mainproc, arg, STACK_TOP(gMainStack), 5);
    osStartThread(&gMainThread);
    do {} while (TRUE);
}
