from dataclasses import dataclass
import subprocess
import os
import random
import keyboard


@dataclass
class Color:
    BLACK_FG = '\033[30m'
    RED_FG = '\033[31m'
    GREEN_FG = '\033[32m'
    YELLOW_FG = '\033[33m'
    BLUE_FG = '\033[34m'
    MAGENTA_FG = '\033[35m'
    CYAN_FG = '\033[36m'
    DARK_WHITE_FG = '\033[37m'

    BRIGHT_BLACK_FG = '\033[90m'
    BRIGHT_RED_FG = '\033[91m'
    BRIGHT_GREEN_FG = '\033[92m'
    BRIGHT_YELLOW_FG = '\033[93m'
    BRIGHT_BLUE_FG = '\033[94m'
    BRIGHT_MAGENTA_FG = '\033[95m'
    BRIGHT_CYAN_FG = '\033[96m'
    WHITE_FG = '\033[97m'

    YELLOW_BG = '\033[103m'

    RESET_FG = '\033[0m'


class Light:
    def __init__(self, status=0):
        self.status = status # 0: off, 1: on
        self.selected = False
    
    def select(self, selected):
        self.selected = selected
    
    def on(self):
        self.status = 1
    
    def off(self):
        self.status = 0

    def output(self):
        array = [
            ['╭ ', '  ' ,' ╮'],
            ['│ ', '██' ,' │'],
            ['╰ ', '  ', ' ╯'],
        ]

        if not self.selected:
            for r in range(3):
                for c in range(3):
                    if r == 0 or c == 0 or r == 2 or c == 2:
                        array[r][c] = '  '
        if self.status == 1:
            array[1][1] = Color.BRIGHT_YELLOW_FG + array[1][1] + Color.RESET_FG
        else:
            array[1][1] = Color.DARK_WHITE_FG + array[1][1] + Color.RESET_FG

        return array


## Online Solution:
## https://www.geogebra.org/m/JexnDJpt#material/asbhnb2w

class Game:
    def __init__(self, size=3):
        self.size = size
        self.need_help = False
        self.board = [[Light() for _ in range(size)] for _ in range(size)]
        self.init_lights()
        
        while not self.is_lights_out_solvable():
            self.reset_board()
            self.init_lights()

        self.cursor_pos = (0, 0)
        self.board[0][0].select(True)
        self.check_solvable = None

    def reset_board(self):
        for r in self.board:
            for c in r:
                c.off()

    def init_lights(self):
        turn_on_count = random.randint(self.size * self.size // 4, self.size * self.size)
        while turn_on_count > 0:
            r, c = random.randint(0, self.size - 1), random.randint(0, self.size - 1)
            if self.board[r][c].status == 0:
                self.toggle_light(r, c)
                turn_on_count -= 1

    def board_status(self):
        return [[c.status for c in r] for r in self.board]

    def is_lights_out_solvable(self):
        """
        判断Lights‑Out局面是否可解
        :param board: 二维列表 0灭 1亮
        :return: True(有解) / False(无解)
        """
        board = self.board_status()
        rows = len(board)
        cols = len(board[0])
        n = rows * cols
        dirs = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))

        # 构造增广矩阵:每行是整数，二进制位存系数，最后一位是右端b
        aug = [[0] * (n + 1) for _ in range(n)]

        for r in range(rows):
            for c in range(cols):
                eq_row = r * cols + c
                # 遍历每一个点击位置(x,y)，看它是否影响灯(r,c)
                for x in range(rows):
                    for y in range(cols):
                        for dr, dc in dirs:
                            nr = x + dr
                            nc = y + dc
                            if nr == r and nc == c:
                                var_idx = x * cols + y
                                aug[eq_row][var_idx] ^= 1
                                break
                aug[eq_row][n] = board[r][c]

        # ========= GF(2) 高斯消元 =========
        rank = 0
        for col in range(n):
            # 找主元
            pivot = -1
            for r in range(rank, n):
                if aug[r][col] == 1:
                    pivot = r
                    break
            if pivot == -1:
                continue
            # 交换
            aug[rank], aug[pivot] = aug[pivot], aug[rank]
            # 消元
            for r in range(n):
                if r != rank and aug[r][col] == 1:
                    for k in range(col, n + 1):
                        aug[r][k] ^= aug[rank][k]
            rank += 1

        # 检查矛盾行：0x = 1 → 无解
        for r in range(rank, n):
            if aug[r][n] == 1:
                return False
        return True

    def output(self):
        board_arr = []
        for r in self.board:
            row_arr = [''] * len(r)
            for c in r:
                cell_arr = c.output()
                for i, cell_row in enumerate(cell_arr):
                    row_arr[i] += ''.join(cell_row)
            board_arr.extend(row_arr)
        return board_arr

    def is_valid_pos(self, r, c):
        return 0 <= r < self.size and 0 <= c < self.size

    def move_cursor(self, delta_r, delta_c):
        new_pos = (self.cursor_pos[0] + delta_r, self.cursor_pos[1] + delta_c)
        if self.is_valid_pos(new_pos[0], new_pos[1]):
            self.board[self.cursor_pos[0]][self.cursor_pos[1]].select(False)
            self.board[new_pos[0]][new_pos[1]].select(True)
            self.cursor_pos = new_pos
    
    def get_user_input(self):
        accepted_keys_and_map = {
            'left': 'left',
            'right': 'right',
            'up': 'up',
            'down': 'down',
            'c': 'check', # check if solvable
            'q': 'quit',
            'esc': 'quit',
            'h': 'help',
            'r': 'restart',
            't': 'toggle',
            'space': 'toggle',
            'enter': 'toggle',
        }
        while True:
            event = keyboard.read_event(suppress=True)
            if event.event_type == keyboard.KEY_DOWN and event.name in accepted_keys_and_map:
                return accepted_keys_and_map[event.name]

    def toggle_light(self, r, c):
        if self.board[r][c].status == 0:
            self.board[r][c].on()
        else:
            self.board[r][c].off()

    def toggle(self):
        ## rules:
        # 1. 点按一盏灯会切换它以及它上下左右相邻的灯。
        # 2. 每次点按最多影响五盏灯，所以要提前规划。
        # 3. 把所有灯都关掉即获胜。

        # toggle light at cursor and its neighbors
        for r in range(-1, 2):
            for c in range(-1, 2):
                if (r ==0 or c == 0) and self.is_valid_pos(self.cursor_pos[0] + r, self.cursor_pos[1] + c):
                    ## 本身位置， 或上下左右相邻位置， 斜方位四个不操作
                    self.toggle_light(self.cursor_pos[0] + r, self.cursor_pos[1] + c)

    def check_win(self):
        # target: 关掉所有的灯
        return all([all([c.status == 0 for c in r]) for r in self.board])

    def handle_input(self, cmd:str):
        if cmd == 'quit':
            return False
        elif cmd == 'help':
            self.need_help = True
        elif cmd == 'up':
            self.move_cursor(-1, 0)
        elif cmd == 'down':
            self.move_cursor(1, 0)
        elif cmd == 'left':
            self.move_cursor(0, -1)
        elif cmd == 'right':
            self.move_cursor(0, 1)
        elif cmd == 'toggle':
            self.toggle()
            if self.check_win():
                self.refresh_screen()
                print('恭喜你赢了(Congratulations, You win!')
                choose = input('继续下一轮？(Play next round?) (y/n)').lower()
                if choose == 'n':
                    return False
                else:
                    return True
        elif cmd == 'check':
            self.check_solvable = self.is_lights_out_solvable()
        elif cmd == 'restart':
            return True

        return None

    @staticmethod
    def clear():
        subprocess.run('cls' if (os.name == 'nt') else 'clear', shell=True)
    
    def output_title(self):
        return '=== 关灯游戏 (Light Out) ==='
    
    def output_hints(self):
        return ['1. 点按一盏灯会切换它以及它上下左右相邻的灯。', '2. 每次点按最多影响五盏灯，所以要提前规划。', '3. 把所有灯都关掉即获胜。']

    def refresh_screen(self):
        self.clear()
        print(self.output_title() + (('(Solvable)' if self.check_solvable else '(Unsolvable)') if self.check_solvable is not None else '') )
        
        if self.check_solvable is not None:
            self.check_solvable = None # 重置检查结果

        if self.need_help:
            self.need_help = False
            print('\n'.join(self.output_hints()))
        
        print('\n'.join([''.join(row) for row in self.output()]))

    def play(self):
        self.refresh_screen()
        
        while True:
            cmd = self.get_user_input()
            resp = self.handle_input(cmd)
            self.refresh_screen()
            if resp is None:
                continue
            else:
                return resp


if __name__ == '__main__':
    difficulty = 0
    while True:
        game = Game(3 + difficulty)
        resp = game.play()
        if resp:
            difficulty = (difficulty + 1) % 4
            continue
        else:
            print('感谢游玩本游戏，再见！\nThanks for playing, good bye!')
            exit(0)
