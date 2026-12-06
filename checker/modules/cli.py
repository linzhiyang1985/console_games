"""命令行界面：人机对战与双人对战。"""

import re
from typing import List, Optional, Tuple
# import threading
# import time

from . import rules
from .ai import choose_move
from .game import Game, SoundEffect
from .rules import Move

MODE_AI = "ai"
MODE_PVP = "pvp"

HUMAN_COLOR = rules.WHITE
AI_COLOR = rules.BLACK

SYMBOLS = {
    rules.WHITE_MAN: "☆", #✩
    rules.WHITE_KING: "❀", #♔
    rules.BLACK_MAN: "★", #✬
    rules.BLACK_KING: "✿", #♚
    rules.EMPTY: " ",
}

# ========== 颜色定义 ==========
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    DARK_WHITE = '\033[37m'

    GRAY = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    WHITE = '\033[97m'

    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_DARK_WHITE = '\033[47m'

    BG_BRIGHT_BLACK = '\033[100m'
    BG_BRIGHT_RED = '\033[101m'
    BG_BRIGHT_GREEN = '\033[102m'
    BG_BRIGHT_YELLOW = '\033[103m'
    BG_BRIGHT_BLUE = '\033[104m'
    BG_BRIGHT_MAGENTA = '\033[105m'
    BG_BRIGHT_CYAN = '\033[106m'
    BG_WHITE = '\033[107m'

class InputHandler:
    """命令行输入处理。
    统一封装所有 input() 调用，集中处理 EOFError / KeyboardInterrupt，
    避免在业务逻辑中散落重复的 try/except 样板代码。
    """

    # def __init__(self):
    #     self._queue = []
    #     self._lock = threading.Lock()
    #     self.running = False

    # def start(self):
    #     self.running = True
    #     self._queue.clear()
    #     try:
    #         import keyboard
    #         keyboard.on_press(self._on_key)
    #         self._use_termios = False
    #     except Exception as e:
    #         print(f"初始化键盘库失败：{e}")
    #         self._use_termios = True
    #         self._setup_termios()

    # def stop(self):
    #     self.running = False
    #     if not self._use_termios:
    #         try:
    #             import keyboard
    #             keyboard.unhook_all()
    #         except Exception:
    #             pass
    #     else:
    #         self._restore_termios()

    # def _on_key(self, event):
    #         self._lock.acquire()
    #         try:
    #             self._queue.append(event.name)
    #             print(event.name)
    #         finally:
    #             self._lock.release()

    # def poll_key(self):
    #         self._lock.acquire()
    #         try:
    #             if self._queue:
    #                 return self._queue.pop(0)
    #         finally:
    #             self._lock.release()
    #         if self._use_termios:
    #             return self._poll_key_termios()
    #         time.sleep(0.005)
    #         return None
    
    # def get_command(self):
    #     self.start()
    #     command = ''
    #     raw_cache = ""
    #     while True:
    #         raw = self.poll_key()
    #         if raw is None:
    #             continue
    #         else:
    #             raw = raw.lower()
                
    #             if raw in ('q', 'u', 's', 'd', 'h') or \
    #                 raw in ('i', 'k', 'j', 'l'):
    #                 command = raw
    #                 raw_cache = ""
    #                 break
    #             elif raw.isdigit():
    #                 raw_cache += raw
    #                 continue
    #             elif raw == 'delete':
    #                 raw_cache = raw_cache[:-1]
    #                 continue
    #             elif raw == 'enter':
    #                 command = raw_cache
    #                 raw_cache = ""
    #                 break
    #             else:
    #                 raw_cache = ""
    #                 continue
    #     self.stop()
    #     return command
        

    @staticmethod
    def read(prompt: str = "") -> Optional[str]:
        """读取一行输入并去除首尾空白。

        返回值约定：
          - 正常输入（含空行）→ 返回对应的字符串（空行返回 ""）；
          - 遇到 EOF / Ctrl+C → 返回 None。
        调用方通过 `is None` 判断是否被中断，空串与中断可明确区分。
        """
        try:
            return input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

def side_name(color: int) -> str:
    return "白方" if color == rules.WHITE else "黑方"

def render(text, color):
    """带颜色的文本"""
    return f"{color}{text}{Colors.RESET}"

def render_board(board: List[List[int]], last_move: Optional[Move]=None, cursor_pos: Optional[Tuple[int, int]]=None, moves: List[Move]=[]) -> str:
    lines = []

    if last_move:
        moved_pos_list = [last_move.start, *last_move.path]
    else:
        moved_pos_list = []
    
    mark_options = {}
    if cursor_pos and moves:
        move_hints = [(i, m.path) for i, m in enumerate(moves, 1) if m.start==cursor_pos]
        for i, path_list in move_hints:
            for r, c in path_list:
                mark_options[(r, c)] = i


    head_border = ['   ╔'] + ['═' * 3, '╤'] * (rules.SIZE - 1) + ['═' * 3, '╗']
    tail_border = ['   ╚'] + ['═' * 3, '╧'] * (rules.SIZE - 1) + ['═' * 3, '╝']
    
    lines.append(''.join(head_border))
    for r in range(rules.SIZE):
        cells1 = []
        cells2 = []
        for c in range(rules.SIZE):
            if rules.is_dark(r, c):
                if (r, c) in mark_options:
                    cells1.append(render(f' {mark_options[(r, c)]:<2}', Colors.BG_BRIGHT_YELLOW+Colors.BOLD) + ('│' if c < rules.SIZE - 1 else '║'))
                else:
                    cells1.append(render(' ' + SYMBOLS[board[r][c]] + ' ', 
                                        Colors.BG_BRIGHT_GREEN if (r, c) in moved_pos_list else \
                                            (Colors.BG_BRIGHT_YELLOW if (r,c)==cursor_pos else Colors.BG_WHITE)) + ('│' if c < rules.SIZE - 1 else '║'))
            else:
                cells1.append(' ' * 3 + ('│' if c < rules.SIZE - 1 else '║'))
            cells2.append('─' * 3 + ('┼' if c < rules.SIZE - 1 else '╢'))
        lines.append(f"{rules.SIZE - r:2d} " + '║' + ''.join(cells1))
        if r < rules.SIZE - 1:
            lines.append(f" " * 3 + '╟' + ''.join(cells2))
    lines.append(''.join(tail_border))

    coordinates = "     " + "   ".join(chr(ord("a") + c) for c in range(rules.SIZE))
    lines.append(coordinates)

    return("\n".join(lines))

def print_material(board: List[List[int]]) -> None:
    wm, wk, bm, bk = rules.count_pieces(board)
    print(f"白方：兵 {wm} 王 {wk}    黑方：兵 {bm} 王 {bk}")


def show_moves(moves: List[Move], bold_pos: Optional[Tuple[int, int]]=None) -> None:
    entries = [render(f"{i:2d}. {rules.move_text(m)}", Colors.BOLD) if bold_pos and bold_pos == m.start else f"{i:2d}. {rules.move_text(m)}" for i, m in enumerate(moves, 1)]
    print("合法走法（请输入编号或坐标，例如 c3-d4、c3xe5xg7）：")
    for start in range(0, len(entries), 3):
        chunk = entries[start:start + 3]
        print("   " + "   ".join((f"{e:<26}" if '\x1b' in e else f"{e:<18}") for e in chunk))


def parse_move_input(text: str, moves: List[Move]) -> Tuple[Optional[Move], Optional[str]]:
    cleaned = text.strip().lower()
    if cleaned.isdigit():
        index = int(cleaned)
        if 1 <= index <= len(moves):
            return moves[index - 1], None
        return None, "编号超出范围。"

    squares = re.findall(r"[a-j](?:10|[1-9])", cleaned)
    if len(squares) < 2:
        return None, "无法识别，请输入走法编号或类似 c3-d4 / c3xe5xg7 的坐标。"

    positions = [rules.parse_square(s) for s in squares]
    if any(p is None for p in positions):
        return None, "坐标格式不正确。"

    start = positions[0]
    path = tuple(positions[1:])
    for move in moves:
        if move.start == start and move.path == path:
            return move, None

    # 只输入起点和终点时，若只有一条路线匹配则自动采用
    if len(positions) == 2:
        candidates = [
            m for m in moves if m.start == start and m.destination == positions[1]
        ]
        if len(candidates) == 1:
            return candidates[0], None
        if len(candidates) > 1:
            return None, "该起点到终点存在多条路线，请输入完整路径或编号。"

    return None, "该走法不合法（注意：有吃子时必须吃，且必须吃最多）。"


def show_help() -> None:
    print(
        """
帮助：
  输入走棋编号并回车确认走棋。唯一加粗选项可直接回车。
  吃子为强制，且必须选择吃子数量最多的路线；数量相同时可自由选择。
  棋盘坐标说明：a-j 为列，1-10 为行（a1 在左下角）。
  当前光标位置显色黄色底，其对应走法编号显示黄底加粗。
  上一步走位显示绿色底。
  其他指令：
  移动光标  i上，k下，j左，l右
  u(ndo)    悔棋（人机模式会连同 AI 的应手一起撤销，回到你的回合）
  r(esign)  认输
  d(raw)    提议和棋（双人模式需对方确认；人机模式下 AI 可拒绝）
  h(elp)    显示本帮助
  q(uit)    退出
  
""".strip()
    )


def undo_for_human(game: Game, mode: str) -> bool:
    if not game.history:
        return False
    game.undo()
    if mode == MODE_AI:
        while game.turn != HUMAN_COLOR and game.history:
            game.undo()
    return True


def try_draw(game: Game, mode: str) -> bool:
    if mode == MODE_AI:
        print("AI 拒绝了和棋请求。")
        return False
    other = -game.turn
    answer = InputHandler.read(f"请{side_name(other)}确认是否同意和棋 (y/N)：")
    if answer is None:
        return False
    answer = answer.lower()
    if answer in ("y", "yes"):
        game.agree_draw()
        print("双方协议和棋。")
        return True
    print("和棋请求被拒绝。")
    return False


def human_turn(game: Game, mode: str, legal_moves:List[Move]) -> str:
    """处理人类玩家的一个回合，返回动作：move/undo/resign/draw/quit。"""
    while True:
        print()
        print(f"===== 轮到 {side_name(game.turn)} =====")
        show_moves(legal_moves, game.cursor_pos)
        prompt = "请输入走棋编号并回车，其他指令包括：i、k、j、l移动光标，u悔棋，s认输，d议和棋，h显示帮助， q退出）："

        # print(prompt, end="")
        # command = InputHandler().get_command()

        command = InputHandler.read(prompt)
        if command is None:
            continue

        command = command.lower()

        if command == "":
            # 检查当前位置可走的选项
            move_hints = [i for i, m in enumerate(legal_moves, 1) if m.start == game.cursor_pos]
            if len(move_hints) == 1: ## 唯一一个加粗显示的选项
                command = str(move_hints[0]) # 支持直接回车默认选它，快捷修正command值
        elif command == "q": #退出
            return "quit"
        elif command == "u": #悔棋
            if undo_for_human(game, mode):
                print("已悔棋。")
                return "undo"
            print("没有可悔的棋。")
            continue
        elif command == "h": #显示帮助
            show_help()
            continue
        elif command == "s": #认输
            loser = game.turn
            game.resign(loser)
            print(f"{side_name(loser)}认输。")
            return "resign"
        elif command == "d": #和棋
            if try_draw(game, mode):
                return "draw"
            continue
        elif command in ('i', 'k', 'j', 'l'): # 移动光标，对应 上，下，左，右
            game.move_cursor(command, legal_moves)

            print()
            print(render_board(game.board, game.last_move, game.cursor_pos, legal_moves))
            continue

        move, error = parse_move_input(command, legal_moves)
        if error:
            print(error)
            continue
        mover = game.turn
        game.make_move(move)
        print(f"{side_name(mover)}走：{rules.move_text(move)}")
        return "move"


def ask_mode() -> Optional[str]:
    print("=" * 46)
    print("        国际跳棋（100 格）命令行版")
    print("=" * 46)
    while True:
        print("请选择模式：")
        print("  1) 人机对战（你执白先行，AI 执黑）")
        print("  2) 双人对战（同一终端轮流走棋）")
        print("  q) 退出")
        choice = InputHandler.read("> ")
        if choice is None:
            return None
        choice = choice.lower()
        if choice in ("1", "ai", "人机"):
            return MODE_AI
        if choice in ("2", "pvp", "双人"):
            return MODE_PVP
        if choice in ("q", "quit", "exit"):
            return None
        print("无效选择，请重新输入。")


def play(mode: str) -> bool:
    """进行一局游戏。返回 True 表示再来一局，False 表示退出。"""
    game = Game()
    if mode == MODE_AI:
        print("你执白方（w/W），AI 执黑方（b/B）。白方先行。")
    else:
        print("双人对战：白方（w/W）先行，黑方（b/B）后行。")
    print("随时输入 help 查看帮助。")

    while True:
        while not game.is_over:

            print()
            if mode == MODE_AI and game.turn == AI_COLOR:
                print(render_board(game.board, game.last_move))
            else:
                legal_moves = game.legal_moves()
                start_pos_list = sorted(list(set([move.start for move in legal_moves])))
                if start_pos_list:
                    game.cursor_pos = start_pos_list[0]
                print(render_board(game.board, game.last_move, game.cursor_pos, legal_moves))
            
            print_material(game.board)
            if game.last_move is not None:
                print(f"上一步：{rules.move_text(game.last_move)}")
            print(f"轮到 {side_name(game.turn)} 行棋。")

            if mode == MODE_AI and game.turn == AI_COLOR:
                print("AI 思考中……")
                move = choose_move(game.board, AI_COLOR, time_limit=1.5)
                if move is None:
                    break
                game.make_move(move)
                print(f"AI（黑方）走：{rules.move_text(move)}")
            else:
                action = human_turn(game, mode, legal_moves)
                if action == "quit":
                    return False

        SoundEffect.play_win()
        print()
        print("=" * 46)
        print(f"对局结束：{game.status_text()}")
        if game.result_reason:
            print(f"原因：{game.result_reason}")
        print("=" * 46)
        print(render_board(game.board))

        while True:
            choice = InputHandler.read(
                "回车再来一局；输入 undo 悔棋继续；输入 quit 退出："
            )
            if choice is None:
                return False
            choice = choice.lower()
            if choice == "":
                return True
            if choice in ("quit", "exit", "q"):
                return False
            if choice in ("undo", "u", "悔棋"):
                if undo_for_human(game, mode):
                    print("已悔棋，继续对局。")
                    break
                print("没有可悔的棋。")
                continue
            print("无效输入。")


def main() -> None:
    try:
        while True:
            mode = ask_mode()
            if mode is None:
                break
            if not play(mode):
                break
    except KeyboardInterrupt:
        pass
    print("再见！")
