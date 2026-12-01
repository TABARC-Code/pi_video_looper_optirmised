import os
import signal
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from Adafruit_Video_Looper import model, omxplayer
from Adafruit_Video_Looper.playlist_builders import build_playlist_m3u


class PlaylistTests(unittest.TestCase):
    def setUp(self):
        self.a = model.Movie('/media/a.mp4')
        self.b = model.Movie('/media/b.mp4')
        self.playlist = model.Playlist([self.a, self.b])

    def test_wrap_and_jump(self):
        self.assertIs(self.playlist.get_next(False), self.a)
        self.playlist.set_next(self.b)
        self.assertIs(self.playlist.get_next(False), self.b)
        self.assertIs(self.playlist.get_next(False), self.a)
        self.playlist.set_next(2)
        self.assertIs(self.playlist.get_next(False), self.b)

    def test_empty_and_uninitialised(self):
        empty = model.Playlist([])
        empty.seek(1)
        empty.set_next(0)
        self.assertIsNone(empty.get_next(False))
        self.playlist.seek(1)
        self.assertIs(self.playlist.get_next(False), self.b)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as root:
            state = Path(root) / 'playlist_index.txt'
            with patch.object(model, '_resume_state_path', return_value=str(state)):
                for value in ('', 'invalid', '-4', '99'):
                    state.write_text(value)
                    p = model.Playlist([self.a, self.b])
                    self.assertIs(p.get_next(False, True), self.a)
                    self.assertEqual(state.read_text(), '0')
                p.set_next(self.b)
                self.assertIs(p.get_next(False, True), self.b)
                self.assertEqual(state.read_text(), '1')
                self.assertIs(model.Playlist([self.a, self.b]).get_next(False, True), self.b)

    def test_m3u_blank_lines(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'list.m3u'
            path.write_text('#EXTM3U\n\nclip.mp4\n  \n')
            playlist = build_playlist_m3u(str(path))
            self.assertEqual(playlist.length(), 1)
            self.assertEqual(playlist.get_next(False).target, str(Path(root) / 'clip.mp4'))


class PlaybackTests(unittest.TestCase):
    def test_omx_player_owns_process_group(self):
        p = omxplayer.OMXPlayer.__new__(omxplayer.OMXPlayer)
        p._process = None
        p._temp_directory = None
        p._sound = 'hdmi'
        p._extra_args = []
        p._show_titles = False
        process = Mock(pid=123)
        process.poll.return_value = None
        with patch.object(subprocess, 'Popen', return_value=process) as launch, patch.object(os, 'killpg') as kill:
            p.play(model.Movie('/media/a.mp4'))
            self.assertTrue(launch.call_args[1]['start_new_session'])
            p.stop(1)
            kill.assert_called_once_with(123, signal.SIGTERM)
            self.assertIsNone(p._process)
            self.assertFalse(p.can_loop_count())

    def test_looper_methods_and_preflight(self):
        rpi = types.ModuleType('RPi')
        rpi.GPIO = types.ModuleType('RPi.GPIO')
        with patch.dict(sys.modules, {'pygame': Mock(), 'RPi': rpi, 'RPi.GPIO': rpi.GPIO}):
            from Adafruit_Video_Looper.video_looper import VideoLooper
            self.assertTrue(callable(VideoLooper.run))
            self.assertTrue(callable(VideoLooper.quit))
            self.assertTrue(callable(VideoLooper.signal_quit))
            p = VideoLooper.__new__(VideoLooper)
            p._preflight_media = True
            p._player = Mock()
            p._player.supported_extensions.return_value = ['h264']
            with tempfile.TemporaryDirectory() as root:
                clip = Path(root) / 'clip.h264'
                clip.touch()
                self.assertFalse(p._preflight_ok(str(clip)))
                clip.write_bytes(b'video')
                self.assertTrue(p._preflight_ok(str(clip)))
                self.assertFalse(p._preflight_ok(root))


if __name__ == '__main__':
    unittest.main()
