"""Reopen complete loops, including hold frames and both PNG naming conventions."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from transcora.core import animation_input as anim


class AnimationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.frames = [Image.new('RGB', (32, 16), c) for c in ('red', 'green', 'blue')]
        self.ffmpeg = shutil.which('ffmpeg')

    def check_loop(self, path, rate, count):
        with Image.open(path) as image:
            fps, copies = anim._timing(image, lambda: None)
            self.assertEqual((fps, sum(copies)), (rate, count))
            pixels = []
            for index, n in enumerate(copies):
                image.seek(index)
                pixels.extend([image.convert('RGB').tobytes()] * n)
        if self.ffmpeg:
            with anim.video_input(path, self.ffmpeg) as movie:
                self.assertEqual(self.decode(movie), b''.join(pixels))
                with anim.video_input(path, self.ffmpeg) as reopened:
                    self.assertEqual(movie, reopened)

    def decode(self, movie):
        return subprocess.check_output([self.ffmpeg, '-v', 'error', '-nostdin', '-i', str(movie),
                                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-threads', '1', 'pipe:1'])

    def test_loops(self):
        for rate in (10, 15, 20, 25, 30, 60):
            gif = rate <= 25
            path = self.folder / ('wiggle.gif' if gif else 'wiggle.avif')
            tick = 10 if gif else 1
            stops = [round(i * 1000 / rate / tick) * tick for i in (0, 1, 3, 4)]
            self.frames[0].save(path, save_all=True, append_images=self.frames[1:],
                                duration=[b - a for a, b in zip(stops, stops[1:])], loop=0)
            self.assertTrue(anim.is_animation(path))
            self.check_loop(path, rate, 4)

    def test_numbered_frames(self):
        for name, rate in [('a_wiggle_30fps_1080p_model_png', 30), ('b_wiggle_60fps_frames', 60)]:
            folder = self.folder / name
            folder.mkdir()
            paths = [folder / f'{i:06d}.png' for i in (1, 2, 3)]
            for path, frame in reversed(list(zip(paths, self.frames))):
                frame.save(path)
            self.assertEqual(anim.first_frame(paths[2]), paths[0])
            self.assertEqual(anim._inputs(paths[0]), (paths, rate))
            stamp = anim.sequence_stamp(paths[0])
            if self.ffmpeg:
                with anim.video_input(paths[0], self.ffmpeg) as movie:
                    self.assertEqual(self.decode(movie), b''.join(f.tobytes() for f in self.frames))
            paths[1].unlink()
            with self.assertRaises(ValueError):
                with anim.video_input(paths[0], self.ffmpeg):
                    self.fail('accepted discontinuous sequence')
            Image.new('RGB', (31, 16)).save(paths[1])
            self.assertNotEqual(stamp, anim.sequence_stamp(paths[0]))
            if self.ffmpeg:
                with self.assertRaises(ValueError):
                    with anim.video_input(paths[0], self.ffmpeg):
                        self.fail('accepted mixed dimensions')

    def test_still_cancel_and_passthrough(self):
        path = self.folder / 'ordinary.avif'
        self.frames[0].save(path)
        self.assertFalse(anim.is_animation(path))
        with self.assertRaises(ValueError):
            with anim.video_input(path, self.ffmpeg):
                self.fail('accepted still as video')
        with anim.video_input('movie.mp4', None) as movie:
            self.assertEqual(movie, 'movie.mp4')

        def stop():
            raise InterruptedError()
        with self.assertRaises(InterruptedError):
            with anim.video_input(path, None, stop):
                self.fail('ignored cancellation')


if __name__ == '__main__':
    unittest.main()
