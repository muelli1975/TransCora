"""One loop of a Wiggle animation as a lossless, seekable SDR video.

Keep the selected file as the project / queue identity. Only the decoder sees
the private clip. Shared by TransCora, Scalerina and DiaDoris.
"""
from contextlib import contextmanager
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
from weakref import finalize


EXTENSIONS = {'.png', '.avif', '.gif'}
_FOLDER = re.compile(r'_wiggle_(30|60)fps_(?:frames|\d+p_.+_png)$', re.I)
_FRAME = re.compile(r'(\d{6})\.png$', re.I)
_lock = Lock()
_recent = {}


class _Clip:
    def __init__(self):
        folder = TemporaryDirectory(prefix='wiggle-', ignore_cleanup_errors=True)
        self.path = Path(folder.name) / 'video.mov'
        # An evicted clip can still be open in a reader on another thread.
        self.cleanup = finalize(self, folder.cleanup)


def is_sequence(path):
    path = Path(path)
    return bool(_FRAME.fullmatch(path.name) and _FOLDER.search(path.parent.name))


def first_frame(path):
    path = Path(path)
    if is_sequence(path):
        return path.with_name('000001' + path.suffix)
    return path


def is_animation(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == '.png':
        return is_sequence(path)
    if suffix not in EXTENSIONS:
        return False
    from PIL import Image
    try:
        with Image.open(path) as image:
            return getattr(image, 'is_animated', False)
    except (OSError, ValueError, SyntaxError):
        return False


def _inputs(path):
    if path.suffix.lower() != '.png':
        return [path], None
    if not is_sequence(path):
        raise ValueError('Wiggle-PNG-Ordner mit Bildrate erforderlich / Expected a Wiggle PNG folder with frame rate')
    frames = sorted((p for p in path.parent.iterdir() if _FRAME.fullmatch(p.name)),
                    key=lambda p: p.name.lower())
    if len(frames) < 2 or any(int(p.stem) != i for i, p in enumerate(frames, 1)):
        raise ValueError('Unvollständige PNG-Folge / Missing or duplicate PNG frames')
    return frames, int(_FOLDER.search(path.parent.name)[1])


def _signature(paths):
    result = []
    for path in paths:
        stat = path.stat()
        result.append((path, stat.st_mtime_ns, stat.st_size))
    return tuple(result)


def _timing(image, check):
    from PIL import ImageSequence
    ends = []
    elapsed = 0
    for frame in ImageSequence.Iterator(image):
        check()
        frame.load()  # AVIF timestamps become available after decoding.
        duration = frame.info.get('duration', 0)
        if duration <= 0:
            raise ValueError('Fehlende Bilddauer / Missing frame duration')
        elapsed += duration
        ends.append(elapsed)
    if len(ends) < 2:
        raise ValueError('Einzelbild statt Animation / Expected an animation')
    # GIF records centiseconds and may coalesce equal adjacent frames.
    # Recover the original grid from cumulative timestamps, never from a
    # single rounded duration or the count of distinct frames.
    gif = image.format == 'GIF'
    for fps in ((10, 15, 20, 25, 100) if gif else (30, 60)):
        stops = [round(t * fps / 1000) for t in ends]
        counts = [b - a for a, b in zip([0] + stops, stops)]
        if min(counts) > 0 and all(abs(n * 1000 / fps - t) <= (5 if gif else 1)
                                   for n, t in zip(stops, ends)):
            return fps, counts
    raise ValueError('Unbekannte Bildrate / Unsupported animation timing')


def _encode(paths, rate, dest, ffmpeg, check):
    from PIL import Image
    with Image.open(paths[0]) as image:
        if rate is None:
            rate, counts = _timing(image, check)
        else:
            counts = None
        width, height = image.size
        args = [str(ffmpeg), '-v', 'error', '-nostdin', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                '-video_size', f'{width}x{height}', '-framerate', str(rate), '-i', 'pipe:0',
                '-an', '-c:v', 'png', '-threads', '2', '-pix_fmt', 'rgb24', '-color_range', 'pc',
                '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'rgb',
                '-movflags', '+write_colr', str(dest)]
        with (dest.parent / 'encoder.log').open('w+b') as log:
            proc = subprocess.Popen(args, stdin=subprocess.PIPE, stderr=log,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                if counts is None:
                    for path in paths:
                        check()
                        with Image.open(path) as frame:
                            if frame.size != image.size or getattr(frame, 'is_animated', False):
                                raise ValueError('Ungültige PNG-Folge / Inconsistent PNG sequence')
                            proc.stdin.write(frame.convert('RGB').tobytes())
                else:
                    for i, copies in enumerate(counts):
                        check()
                        image.seek(i)
                        pixels = image.convert('RGB').tobytes()
                        for _ in range(copies):
                            check()
                            proc.stdin.write(pixels)
                proc.stdin.close()
                if proc.wait(timeout=60):
                    raise BrokenPipeError()
            except BrokenPipeError as error:
                log.seek(0)
                raise ValueError('FFmpeg: ' + log.read(500).decode('utf-8', 'replace')) from error
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                try:
                    proc.stdin.close()
                except BrokenPipeError:
                    pass


@contextmanager
def video_input(path, ffmpeg, check=lambda: None):
    """Reuse up to two previews. Active readers retain their directory until close."""
    if Path(path).suffix.lower() not in EXTENSIONS:
        yield path
        return
    check()
    source = Path(path).resolve()
    paths, rate = _inputs(source)
    key = _signature(paths)
    while not _lock.acquire(timeout=.1):
        check()
    try:
        check()
        folder = _recent.pop(key, None)
        if folder is None:
            folder = _Clip()
            try:
                _encode(paths, rate, folder.path, ffmpeg, check)
                check()
                if key != _signature(_inputs(source)[0]):
                    raise ValueError('Quelle verändert / Source changed')
            except BaseException:
                folder.cleanup()
                raise
        _recent[key] = folder
        if len(_recent) > 2:
            del _recent[next(iter(_recent))]
    finally:
        _lock.release()
    yield folder.path


def sequence_stamp(path):
    if is_sequence(path):
        return [(p.name, t, size) for p, t, size in _signature(_inputs(Path(path))[0])]
    return None
