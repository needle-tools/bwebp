"""bwebp and libwebp in this process, through adversarial.c. Times are processor time in nanoseconds."""
import ctypes, os, subprocess, tempfile

here = os.path.dirname(os.path.abspath(__file__))
lib = None
Bytes = ctypes.POINTER(ctypes.c_uint8)


def open_library(path):
    """Compile adversarial.c if needed and load `path`, a bwebp library made from bwebp.main."""
    global lib
    if lib: return
    made, source = os.path.join(tempfile.gettempdir(), f'bwebp_adversarial_{os.getuid()}.dylib'), os.path.join(here, 'adversarial.c')
    if not os.path.exists(made) or os.path.getmtime(made) < os.path.getmtime(source):
        flags = subprocess.run(['pkg-config', '--cflags', '--libs', 'libwebp', 'libwebpdemux', 'libwebpmux'], capture_output=True, text=True, check=True).stdout.split()
        subprocess.run(['cc', '-O2', '-shared', '-o', f'{made}.{os.getpid()}', source, *flags], check=True)
        os.replace(f'{made}.{os.getpid()}', made)
    lib = ctypes.CDLL(made)
    for name in ('ours', 'theirs', 'read', 'read_film', 'read_ours', 'ours_film', 'theirs_film'): getattr(lib, 'adv_' + name).restype = ctypes.c_size_t
    if not lib.adv_open(os.path.abspath(path).encode()): raise SystemExit(f'{path} is not a bwebp library')


def take(p, n):
    data = ctypes.string_at(p, n) if n and p else b''
    if p: lib.adv_free(p)
    return data


def call(name, *args):
    out, ns = Bytes(), ctypes.c_uint64()
    n = getattr(lib, 'adv_' + name)(*args, ctypes.byref(out), ctypes.byref(ns))
    return take(out, n), ns.value


size = ctypes.c_size_t


def ours(a, quality=101, effort=1, exact=True): return call('ours', a.tobytes(), a.shape[1], a.shape[0], quality, effort, int(exact))


def theirs(a, quality=75, lossless=True, method=4, exact=True): return call('theirs', a.tobytes(), a.shape[1], a.shape[0], quality, int(lossless), method, int(exact))


def read(data): return call('read', data, size(len(data)))


def read_ours(data, room, wide=False): return call('read_ours', data, size(len(data)), size(room + 65536), int(wide))


def ours_film(a, ms=50, quality=101, effort=1, exact=True): return call('ours_film', a.tobytes(), a.shape[2], a.shape[1], a.shape[0], ms, quality, effort, int(exact))


def theirs_film(a, ms=50, quality=75, lossless=True, method=4, exact=True): return call('theirs_film', a.tobytes(), a.shape[2], a.shape[1], a.shape[0], ms, quality, int(lossless), method, int(exact))


def read_film(data):
    """The frames libwebp makes of a film, one after the other, and when each ends."""
    out, count, times = Bytes(), ctypes.c_int(), (ctypes.c_int * 10000)()
    n = lib.adv_read_film(data, size(len(data)), ctypes.byref(out), times, 10000, ctypes.byref(count))
    return take(out, n), list(times[:count.value])
