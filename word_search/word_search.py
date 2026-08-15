from dataclasses import dataclass
from enum import Enum
from random import choice, randint, shuffle
import subprocess
import os
import pickle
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

    WHITE_BG = '\033[107m'
    BRIGHT_YELLOW_BG = '\033[103m'
    BRIGHT_RED_BG = '\033[101m'
    DARK_WHITE_BG = '\033[47m'

    RESET_FG = '\033[0m'


WordCellStatus = Enum('Status', [('normal', 1), ('highlight', 2), ('selected', 3), ('matched', 4)])
class WordCell:
    BORDER_COLOR = (Color.RESET_FG, Color.WHITE_BG, Color.BRIGHT_YELLOW_BG, Color.BRIGHT_RED_BG, Color.DARK_WHITE_BG)
    LETTER_COLOR = (Color.RESET_FG, Color.BLACK_FG, Color.BLUE_FG, Color.BLUE_FG, Color.GREEN_FG)

    def __init__(self, letter: str='*', status=WordCellStatus.normal):
        self.set_letter(letter)
        self.status = status
        self.selected = False
        self.matched = False
    
    def __repr__(self):
        return self.letter
    
    def select(self):
        self.selected = True
        self.set_status(WordCellStatus.selected)

    def deselect(self):
        self.selected = False
        self.set_status(WordCellStatus.normal)

    def set_status(self, status):
        if self.selected and status == WordCellStatus.normal:
            self.status = WordCellStatus.selected
        elif self.matched and status == WordCellStatus.normal:
            self.status = WordCellStatus.matched
        elif self.matched and status == WordCellStatus.selected:
            self.status = WordCellStatus.selected
        else:
            self.status = status
        
        if status == WordCellStatus.matched:
            # once matched, cannot be set to normal status
            self.matched = True
    
    def set_letter(self, letter: str):
        self.letter = letter.upper()
    
    def output(self):
        bcolor = WordCell.BORDER_COLOR[self.status.value]
        lcolor = WordCell.LETTER_COLOR[self.status.value]
        border_cell = bcolor + ' ' + Color.RESET_FG
        letter_cell = f'\033[{bcolor[2:-1]};{lcolor[2:-1]}m' + self.letter + Color.RESET_FG
        tile = [
            [border_cell, border_cell, border_cell],
            [border_cell, letter_cell, border_cell],
            [border_cell, border_cell, border_cell],
        ]
        return tile

class WordBoard:
    WORD_POOL = {}
    TARGET_WORD_COUNT = 6

    @staticmethod
    def load_word_pool():
        if os.path.exists('voc.pickle'):
            with open('voc.pickle', 'rb') as f:
                return pickle.load(f)
        else:
            with open('voc.txt', 'r') as f:
                voc = dict(line.strip().split('：') for line in f.readlines())
                with open('voc.pickle', 'wb') as f:
                    pickle.dump(voc, f)
                return voc

    @staticmethod
    def load_word_pool_from_file(file_path: str):
        with open(file_path, 'r') as f:
            lines = f.readlines()
            return [line.strip() for line in lines]

    def __init__(self, board_size: int = 10):
        # singleton pattern
        if not WordBoard.WORD_POOL:
            WordBoard.WORD_POOL = WordBoard.load_word_pool()
        ###

        self.board_size = board_size
        self.target_words = []
        self.target_words_upper = []
        self.matched_words = []
        self.init_board()
        self.start_cell = None
        self.end_cell = None
    
    def init_board(self):
        self.board = [[WordCell() for _ in range(self.board_size)] for _ in range(self.board_size)]
        words = list(self.WORD_POOL.keys())
        shuffle(words)
        
        for word in words:
            if self.place_word(word):
                self.target_words.append(word)
                if len(self.target_words) >= WordBoard.TARGET_WORD_COUNT:
                    self.target_words_upper = [word.upper() for word in self.target_words]
                    break
        self.fill_empty_cells()
        self.board[0][0].set_status(WordCellStatus.highlight)


    def place_word(self, word):
        directions = [[0, 1], [1, 0], [1, 1], [-1, 1]] # (delta_x, delta_y)
        retries = 100
        while retries > 0:
            dir = choice(directions)
            r, c = randint(0, self.board_size - 1), randint(0, self.board_size - 1)
            if self.can_place(word, r, c, dir):
                for i in range(len(word)):
                    nr = r + i * dir[1]
                    nc = c + i * dir[0]
                    self.set_letter(nr, nc, word[i])
                    # self.set_status(nr, nc, WordCellStatus.matched) # for debug
                return True
            else:
                retries -= 1
        return False
    
    def is_valid_position(self, x: int, y: int):
        return 0 <= x < self.board_size and 0 <= y < self.board_size

    def can_place(self, word, r, c, dir):
        length = len(word)
        for i in range(length):
            nr = r + i * dir[1] # delta_y
            nc = c + i * dir[0] # delta_x
            if not self.is_valid_position(nr, nc) or \
               (self.board[nr][nc].letter != '*' and self.board[nr][nc].letter != word[i]):
                return False
        return True

    def fill_empty_cells(self):
        for x in range(self.board_size):
            for y in range(self.board_size):
                if self.board[x][y].letter == '*':
                    self.set_letter(x, y, chr(97 + randint(0, 25)))

    def set_letter(self, x: int, y: int, letter: str):
        self.board[x][y].set_letter(letter)
    
    def set_status(self, x: int, y: int, status: WordCellStatus):
        self.board[x][y].set_status(status)
    
    @staticmethod
    def is_in_line(x1: int, y1: int, x2: int, y2: int):
        if x1 == x2 or y1 == y2:
            # vertically or horizontally in line
            return True
        # diagonally in line
        if abs(x1 - x2) == abs(y1 - y2):
            return True
        return False
    
    def extract_word(self, r1, c1, r2, c2):
        # possible word directions = [[0, 1], [1, 0], [1, 1], [-1, 1]]
        # left-right, up-down, top-left -> bottom-right, top-right -> bottom-left
        word = ''
        positions = []
        if r1 == r2 and c1 <= c2:
            # left-right
            positions = [(r1, y) for y in range(c1, c2 + 1)]
        elif c1 == c2 and r1 <= r2:
            # up-down
            positions = [(x, c1) for x in range(r1, r2 + 1)]
        elif r1 <= r2 and c1 <= c2:
            # top-right -> bottom-left
            x = r1
            y = c1
            while x <= r2 and y <= c2:
                positions.append((x, y))
                x += 1
                y += 1
        elif r1 <= r2 and c1 >= c2:
            # top-left -> bottom-right
            x = r1
            y = c1
            while x <= r2 and y >= c2 and self.is_valid_position(x, y):
                positions.append((x, y))
                x += 1
                y -= 1
        if positions:
            word = ''.join([self.board[x][y].letter for x, y in positions])
        return word, positions

    def select_cell(self, x: int, y: int):
        if self.start_cell is None:
            self.start_cell = (x, y)
            self.board[x][y].select()
        else:
            self.end_cell = (x, y)
            ## check is in line, check match word
            if self.is_in_line(self.start_cell[0], self.start_cell[1], self.end_cell[0], self.end_cell[1]):
                extracted_word_upper, positions = self.extract_word(self.start_cell[0], self.start_cell[1], self.end_cell[0], self.end_cell[1])
                if positions:
                    if extracted_word_upper in self.target_words_upper:
                        self.matched_words.append(self.target_words[self.target_words_upper.index(extracted_word_upper)])
                        for x, y in positions:
                            self.board[x][y].set_status(WordCellStatus.matched)
            ## reset
            self.board[self.start_cell[0]][self.start_cell[1]].deselect()
            self.start_cell = None
            self.end_cell = None
    
    def get_target_words(self):
        return self.target_words
    
    def get_matched_words(self):
        return self.matched_words

    def output(self):
        output_array = []
        for row in self.board:
            rows = ['','','']
            for cell in row:
                cell_tiles = cell.output()
                for index, cells_in_row in enumerate(cell_tiles):
                    rows[index] += ''.join(cells_in_row)
            output_array.extend(rows)
        return output_array

class Game:
    def __init__(self, board_size: int = 10):
        self.board = WordBoard(board_size)
        self.target_words = self.board.get_target_words()
        self.matched_words = self.board.get_matched_words()
        self.cursor_pos = (0, 0)
    
    @staticmethod
    def clear():
        subprocess.run('cls' if (os.name == 'nt') else 'clear', shell=True)

    def refresh_screen(self):
        self.clear()
        print(self.output_title())
        print(self.output_target_words())
        print(self.output_hint())
        
        render_arr = self.board.output()
        for row in render_arr:
            for cell in row:
                print(cell, end='')
            print()

    def get_user_input(self):
        accepted_keys_and_map = {
            'left': 'left',
            'right': 'right',
            'up': 'up',
            'down': 'down',
            's': 'select',
            'enter': 'select',
            'space': 'select',
            'esc': 'quit',
        }
        while True:
            event = keyboard.read_event(suppress=True)
            if event.event_type == keyboard.KEY_DOWN and event.name in accepted_keys_and_map:
                return accepted_keys_and_map[event.name]
    
    def move_cursor(self, direction):
        if direction == 'left':
            new_pos = (self.cursor_pos[0], self.cursor_pos[1] - 1)
        elif direction == 'right':
            new_pos = (self.cursor_pos[0], self.cursor_pos[1] + 1)
        elif direction == 'up':
            new_pos = (self.cursor_pos[0] - 1, self.cursor_pos[1])
        elif direction == 'down':
            new_pos = (self.cursor_pos[0] + 1, self.cursor_pos[1])
        if self.board.is_valid_position(*new_pos):
            self.board.set_status(*self.cursor_pos, WordCellStatus.normal)
            self.cursor_pos = new_pos
            self.board.set_status(*new_pos, WordCellStatus.highlight)

    def select_cursor(self):
        self.board.select_cell(*self.cursor_pos)

    def play(self):
        self.refresh_screen()

        while True:
            command = self.get_user_input()
            if command == 'quit':
                return False
            elif command in ('left', 'right', 'up', 'down'):
                self.move_cursor(command)
            elif command == 'select':
                self.select_cursor()
            
            self.refresh_screen()
            
            if len(self.matched_words) == len(self.target_words):
                return True

    def output_title(self):
        return f'=== 单词搜索 Word Search ==='
    
    def output_target_words(self):
        matched_color = Color.WHITE_FG
        return '目标单词: ' + '  '.join([matched_color + f'{w}({self.board.WORD_POOL[w]})' + Color.RESET_FG if w in self.matched_words else w for w in self.target_words])

    def output_hint(self):
        return '\n'.join(('提示: 寻找某个目标单词，点击开始字母，然后点击结束字母来选中。', '单词可以横、竖或斜向排列。'))


if __name__ == '__main__':
    game = Game()

    # game.move_cursor('right')
    # game.move_cursor('down')
    # game.select_cursor()
    # game.refresh_screen()
    # input('按任意键继续...')

    # game.move_cursor('right')
    # game.move_cursor('right')
    # game.move_cursor('down')
    # game.move_cursor('down')
    # game.select_cursor()
    # game.refresh_screen()
    # input('按任意键继续...')

    next_action = game.play()
    if not next_action:
        print('感谢游玩本游戏，再见！\nThanks for playing, good bye!')
    else:
        print('恭喜你，你成功找到了所有的单词！\nCongratulations, you found all the words!')
