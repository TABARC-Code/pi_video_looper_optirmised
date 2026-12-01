# Copyright 2015 Adafruit Industries.
# Author: Tony DiCola
# License: GNU GPLv2, see LICENSE.txt
import subprocess


class HelloVideoPlayer:

    def __init__(self, config):
        """Create an instance of a video player that runs hello_video.bin in the
        background.
        """
        self._process = None
        self._load_config(config)

    def _load_config(self, config):
        self._extensions = config.get('hello_video', 'extensions') \
                                 .translate(str.maketrans('', '', ' \t\r\n.')) \
                                 .split(',')

    def supported_extensions(self):
        """Return list of supported file extensions."""
        return self._extensions

    def play(self, movie, loop=None, **kwargs):
        """Play the provided movied file, optionally looping it repeatedly."""
        self.stop(3)  # Up to 3 second delay to let the old player stop.
        # Assemble list of arguments.
        args = ['hello_video.bin']
        if loop is None:
            loop = movie.repeats
        if loop <= -1:
            args.append('--loop')         # Add loop parameter if necessary.
        elif loop > 0:
            args.append('--loop={0}'.format(loop))
        #loop=0 means no loop

        args.append(movie.target)       # Add movie file path.
        # Run hello_video process and direct standard output to /dev/null.
        self._process = subprocess.Popen(args,
                                         stdout=subprocess.DEVNULL,
                                         close_fds=True)
    def pause(self):
        #todo add pause to HelloVideoPlayer
        print("pausing is not supported in HelloVideoPlayer")
    
    def sendKey(self, key: str):
        print("sendKey not available for hello_video")

    def is_playing(self):
        """Return true if the video player is running, false otherwise."""
        if self._process is None:
            return False
        self._process.poll()
        return self._process.returncode is None

    def stop(self, block_timeout_sec=0):
        process = self._process
        if process is None:
            return
        if process.poll() is None:
            try:
                process.terminate()
                process.wait(timeout=max(0.1, block_timeout_sec))
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            except ProcessLookupError:
                pass
        if self._process is process:
            self._process = None

    @staticmethod
    def can_loop_count():
        return True


def create_player(config, **kwargs):
    """Create new video player based on hello_video."""
    return HelloVideoPlayer(config)
