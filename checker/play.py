"""国际跳棋（100 格）命令行游戏包。"""

from modules.cli import main
import threading
import time
from playsound3 import playsound

class LoopPlayer(threading.Thread):
    def __init__(self):
        super().__init__()
        self.sound_file = r'sound/bg.mp3'
        self.sound_handle = None
        self.is_stop = False
        
    def run(self):
        self.sound_handle = playsound(self.sound_file, block=False)
        start_time = time.time()
        while not self.is_stop:
            if time.time() - start_time >= 198: # whole sound duration
                # loop the sound
                self.sound_handle.stop()
                self.sound_handle = playsound(self.sound_file, block=False)
                start_time = time.time()
            time.sleep(1)
        self.sound_handle.stop()
    
    def stop(self):
        self.is_stop = True

background_player = None
if __name__ == "__main__":
    try:
        background_player = LoopPlayer()
        background_player.start()

        main()
    except Exception:
        pass
    except KeyboardInterrupt:
        pass
    finally:
        if background_player:
            background_player.stop()

