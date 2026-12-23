// miniaudio's implementation TU. The MA_NO_* switches come from k2ma.h so this file and
// platforms/audio/fmod_miniaudio.cpp cannot disagree about them.
#ifdef __EMSCRIPTEN_PTHREADS__
// The game runs on a worker (-sPROXY_TO_PTHREAD), and Web Audio exists only on the page's thread:
// run every script block of miniaudio's Web Audio backend there. The audio callback then also runs
// on the page's thread, into the same shared memory.
#include <emscripten.h>
#undef EM_ASM
#undef EM_ASM_INT
#define EM_ASM     MAIN_THREAD_EM_ASM
#define EM_ASM_INT MAIN_THREAD_EM_ASM_INT
#endif
#define MINIAUDIO_IMPLEMENTATION
#include "k2ma.h"
