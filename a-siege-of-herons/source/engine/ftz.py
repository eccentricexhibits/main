"""Tell the CPU to treat denormal numbers as zero in this process. Filters ringing out into silence run about ten times
faster, and nothing audible changes (denormals are some 6000 dB down)."""
import ctypes, os, subprocess, tempfile, hashlib

SRC = b'#include <xmmintrin.h>\nvoid ftz_on(void){_mm_setcsr(_mm_getcsr()|0x8040);}\nunsigned ftz_get(void){return _mm_getcsr();}\n'


def enable():
    so = os.path.join(tempfile.gettempdir(), f'ftz_{os.getuid()}_{hashlib.md5(SRC).hexdigest()[:8]}.so')
    try:
        if not os.path.exists(so):
            tmp = f'{so}.{os.getpid()}'
            subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-x', 'c', '-', '-o', tmp], input=SRC, check=True, capture_output=True); os.replace(tmp, so)
        lib = ctypes.CDLL(so); lib.ftz_on(); lib.ftz_get.restype = ctypes.c_uint
        return bool(lib.ftz_get() & 0x8040)
    except (OSError, subprocess.SubprocessError): return False            # only slower without it


ON = enable()
