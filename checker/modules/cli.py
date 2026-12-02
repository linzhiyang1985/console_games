"""命令行界面：人机对战与双人对战。"""

import re
from typing import List, Optional, Tuple

from . import rules
from .ai import choose_move
from .game import Game
from .rules import Move

MODE_AI = "ai"
MODE_PVP = "pvp"
HUMAN_COLOR = rules.WHITE
AI_COLOR = rules.BLACK

# SYMBOLS = {
#     rules.WHITE_MAN: "w",
#     rules.WHITE_KING: "W",
#     rules.BLACK_MAN: "b",
#     rules.BLACK_KING: "B",
#     rules.EMPTY: ".",
# }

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

def render_board(board: List[List[int]], last_move: Optional[Move]=None, cursor_pos: Optional[Tuple[int, int]]=None) -> str:
    lines = []

    if last_move:
        moved_pos_list = [last_move.start, *last_move.path]
    else:
        moved_pos_list = []

    head_border = ['   ╔'] + ['═' * 3, '╤'] * (rules.SIZE - 1) + ['═' * 3, '╗']
    tail_border = ['   ╚'] + ['═' * 3, '╧'] * (rules.SIZE - 1) + ['═' * 3, '╝']
    
    lines.append(''.join(head_border))
    for r in range(rules.SIZE):
        cells1 = []
        cells2 = []
        for c in range(rules.SIZE):
            if rules.is_dark(r, c):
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

    # board = [
    #     ['╔', '═', '╤', '═', '╤', '═', '╤', '═', '╤', '═', '╗'],
    #     # ['║', '⭒', '│', '⭑', '│', '⭒', '│', '⭑', '│', '⭒', '║'], # '〇'
    #     ['║', '✩', '│', '✬', '│', '✩', '│', '✬', '│', '✩', '║'],
    #     ['╟', '─', '┼', '─', '┼', '─', '┼', '─', '┼', '─', '╢'],
    #     ['║', '♔', '│', '♚', '│', '♔', '│', '♚', '│', '♔', '║'],
    #     ['╚', '═', '╧', '═', '╧', '═', '╧', '═', '╧', '═', '╝'],
    # ]
    # if True:
    #     for r in board:
    #         print(render(''.join(r), Colors.BG_BRIGHT_BLACK))
    #     for r in board:
    #         print(render(''.join(r), Colors.BG_DARK_WHITE))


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
  输入编号（如 3）或坐标（如 c3-d4、c3xe5xg7）走棋。
  吃子为强制，且必须选择吃子数量最多的路线；数量相同时可自由选择。
  undo    悔棋（人机模式会连同 AI 的应手一起撤销，回到你的回合）
  resign  认输
  draw    提议和棋（双人模式需对方确认；人机模式下 AI 可拒绝）
  help    显示本帮助
  quit    退出

棋盘符号：w 白兵，W 白王，b 黑兵，B 黑王，. 深色空格。
坐标：a-j 为列，1-10 为行（a1 在左下角）。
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
        raw = InputHandler.read("请输入走法编号/坐标（undo/u 悔棋，help/h/? 帮助）：")
        if raw is None:
            return "quit"
        if not raw:
            continue
        
        command = raw.lower()
        if command in ("quit", "exit", "q"):
            return "quit"
        elif command in ("undo", "u"): #悔棋
            if undo_for_human(game, mode):
                print("已悔棋。")
                return "undo"
            print("没有可悔的棋。")
            continue
        elif command in ("help", "h", "?"):
            show_help()
            continue
        elif command == "resign": #认输
            loser = game.turn
            game.resign(loser)
            print(f"{side_name(loser)}认输。")
            return "resign"
        elif command == "draw": #和棋
            if try_draw(game, mode):
                return "draw"
            continue
        elif command in ('i', 'k', 'j', 'l'): # 移动光标，对应 上，下，左，右
            game.move_cursor(command, legal_moves)

            print()
            print(render_board(game.board, game.last_move, game.cursor_pos))
            continue

        move, error = parse_move_input(raw, legal_moves)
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
            legal_moves = game.legal_moves()
            start_pos_list = sorted(list(set([move.start for move in legal_moves])))
            if start_pos_list:
                game.cursor_pos = start_pos_list[0]

            print()
            print(render_board(game.board, game.last_move, game.cursor_pos))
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
