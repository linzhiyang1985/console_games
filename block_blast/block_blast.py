#!/usr/bin/env python3
"""
Block Blast - 放置式方块消除游戏
"""

import random
import sys
import json
import time
import threading
from pathlib import Path

# ==============================================================================
# 常量
# ==============================================================================

BOARD_SIZE = 10
MAX_PIECES_PER_BATCH = 3
BEST_SCORE_FILE = Path(__file__).parent / "best_score.json"

# 方块盒尺寸 (用于可选方块托盘的固定大小)
BOX_COLS = 8          # 每个方块盒的单元宽度
BOX_ROWS_PIECE = 5    # 方块显示区的行数
BOX_ROWS_LABEL = 1    # 标签行数
BOX_ROWS = BOX_ROWS_PIECE + BOX_ROWS_LABEL  # 总 6 行
CELL_W = 2            # 每个单元的可见字符宽度 (██)
BOX_VISIBLE_W = BOX_COLS * CELL_W  # 每盒可见宽度: 16 字符

# ==============================================================================
# 方块形状定义 (每个形状是 [行, 列] 偏移列表)
# ==============================================================================

SHAPES = [
    # 1x1
    [[0, 0]],
    # 1x2 / 2x1
    [[0, 0], [0, 1]],
    [[0, 0], [1, 0]],
    # 1x3 / 3x1
    [[0, 0], [0, 1], [0, 2]],
    [[0, 0], [1, 0], [2, 0]],
    # 1x4 / 4x1
    [[0, 0], [0, 1], [0, 2], [0, 3]],
    [[0, 0], [1, 0], [2, 0], [3, 0]],
    # 1x5 / 5x1
    [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4]],
    [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0]],
    # 2x2 方块
    [[0, 0], [0, 1], [1, 0], [1, 1]],
    # 3x3 方块
    [[0, 0], [0, 1], [0, 2],
     [1, 0], [1, 1], [1, 2],
     [2, 0], [2, 1], [2, 2]],
    # 小 L (3 格)
    [[0, 0], [1, 0], [1, 1]],
    [[0, 0], [0, 1], [1, 1]],
    [[0, 1], [1, 0], [1, 1]],
    [[0, 0], [0, 1], [1, 0]],
    # 大 L (5 格)
    [[0, 0], [0, 1], [0, 2], [1, 0], [2, 0]],
    [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2]],
    [[0, 0], [1, 0], [2, 0], [2, 1], [2, 2]],
    [[0, 2], [1, 2], [2, 0], [2, 1], [2, 2]],
    # T 型 (4 格)
    [[0, 0], [0, 1], [0, 2], [1, 1]],
    [[0, 1], [1, 0], [1, 1], [1, 2]],
    [[0, 1], [1, 0], [1, 1], [2, 1]],
    [[0, 0], [0, 1], [0, 2], [1, 0]],
    # S/Z 型 (4 格)
    [[0, 1], [0, 2], [1, 0], [1, 1]],
    [[0, 0], [0, 1], [1, 1], [1, 2]],
    # 复合形状 (5 格)
    [[0, 0], [0, 1], [1, 0], [1, 1], [2, 0]],
    [[0, 0], [0, 1], [0, 2], [1, 1], [2, 1]],
    [[0, 0], [0, 1], [1, 0], [1, 1], [2, 1]],
    [[0, 1], [0, 2], [1, 0], [1, 1], [1, 2]],
]


def normalize_shape(shape):
    min_r = min(r for r, c in shape)
    min_c = min(c for r, c in shape)
    return [[r - min_r, c - min_c] for r, c in shape]


def random_shape():
    shape = random.choice(SHAPES)
    return normalize_shape([list(x) for x in shape])


def shape_bounds(shape):
    max_r = max(r for r, c in shape)
    max_c = max(c for r, c in shape)
    return max_r + 1, max_c + 1


# ==============================================================================
# 游戏状态
# ==============================================================================

class GameState:
    def __init__(self):
        self.board = [[False] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.score = 0
        self.best_score = self._load_best_score()
        self.pieces = []
        self.selected_piece_idx = None
        self.cursor_row = 0
        self.cursor_col = 0
        self.game_over = False
        self.history = []
        self._generate_batch()

    def _load_best_score(self):
        if BEST_SCORE_FILE.exists():
            try:
                with open(BEST_SCORE_FILE, "r") as f:
                    return json.load(f).get("best", 0)
            except (json.JSONDecodeError, IOError):
                pass
        return 0

    def _save_best_score(self):
        try:
            with open(BEST_SCORE_FILE, "w") as f:
                json.dump({"best": self.best_score}, f)
        except IOError:
            pass

    def _snapshot(self):
        self.history.append((
            [row[:] for row in self.board],
            self.score,
            [piece[:] for piece in self.pieces],
            self.selected_piece_idx
        ))
        if len(self.history) > 100:
            self.history.pop(0)

    def undo(self):
        if not self.history:
            return
        board, score, pieces, selected = self.history.pop()
        self.board = board
        self.score = score
        self.pieces = pieces
        self.selected_piece_idx = selected
        self.game_over = False

    def _generate_batch(self):
        self.pieces = [random_shape() for _ in range(MAX_PIECES_PER_BATCH)]
        self.selected_piece_idx = 0

    def can_place(self, piece_idx, row, col):
        if piece_idx is None or piece_idx >= len(self.pieces):
            return False
        piece = self.pieces[piece_idx]
        for dr, dc in piece:
            r, c = row + dr, col + dc
            if r < 0 or r >= BOARD_SIZE or c < 0 or c >= BOARD_SIZE:
                return False
            if self.board[r][c]:
                return False
        return True

    def place_piece(self, piece_idx, row, col):
        if not self.can_place(piece_idx, row, col):
            return False
        self._snapshot()
        piece = self.pieces[piece_idx]
        for dr, dc in piece:
            self.board[row + dr][col + dc] = True
        self.score += len(piece)
        rows_to_clear = [r for r in range(BOARD_SIZE)
                        if all(self.board[r][c] for c in range(BOARD_SIZE))]
        cols_to_clear = [c for c in range(BOARD_SIZE)
                        if all(self.board[r][c] for r in range(BOARD_SIZE))]
        for r in rows_to_clear:
            for c in range(BOARD_SIZE):
                self.board[r][c] = False
        for c in cols_to_clear:
            for r in range(BOARD_SIZE):
                self.board[r][c] = False
        lines_cleared = len(rows_to_clear) + len(cols_to_clear)
        if lines_cleared > 0:
            self.score += lines_cleared * 15 + (lines_cleared - 1) * 10
        self.pieces.pop(piece_idx)
        if len(self.pieces) == 0:
            self._generate_batch()
        if self.selected_piece_idx is not None and self.selected_piece_idx >= len(self.pieces):
            self.selected_piece_idx = len(self.pieces) - 1 if self.pieces else None
        self.game_over = self._is_game_over()
        if self.score > self.best_score:
            self.best_score = self.score
            self._save_best_score()
        return True

    def _is_game_over(self):
        for piece_idx in range(len(self.pieces)):
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if self.can_place(piece_idx, r, c):
                        return False
        return True

    def select_piece(self, idx):
        if 0 <= idx < len(self.pieces):
            self.selected_piece_idx = idx

    def reset(self):
        self.board = [[False] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.score = 0
        self.pieces = []
        self.selected_piece_idx = None
        self.cursor_row = 0
        self.cursor_col = 0
        self.game_over = False
        self.history = []
        self._generate_batch()


# ==============================================================================
# ANSI 颜色
# ==============================================================================

COLOR = {
    "RESET":   "\033[0m",
    "BOLD":    "\033[1m",
    "DIM":     "\033[2m",

    "FG_WHITE":  "\033[97m",
    "FG_BLACK":  "\033[30m",
    "FG_GRAY":   "\033[90m",
    "FG_CYAN":   "\033[96m",
    "FG_YELLOW": "\033[93m",
    "FG_RED":    "\033[91m",
    "FG_GREEN":  "\033[92m",

    "BG_BOARD":  "\033[48;5;252m",   # 棋盘背景 (浅灰)
    "BG_CELL":   "\033[48;5;248m",   # 空格子 (稍深灰)
    "BG_BLOCK":  "\033[48;5;235m",   # 已填充方块 (深灰/黑)
    "BG_GOOD":   "\033[48;5;114m",   # 可放置幽灵 (绿)
    "BG_BAD":    "\033[48;5;174m",   # 不可放置幽灵 (红)
    "BG_OVERLAP": "\033[48;5;117m",   # 不可放置且重叠 (青)
    "BG_SEL_BOX":"\033[48;5;220m",   # 选中方块盒 (黄)
    "BG_BOX":    "\033[48;5;238m",   # 未选方块盒 (深灰)
    "BG_EMPTY":  "\033[48;5;250m",   # 空托盘 (中灰)
    "BG_TITLE":  "\033[48;5;25m",    # 标题栏 (深蓝)
}


def cell(fg, bg, txt):
    return f"{fg}{bg}{txt}{COLOR['RESET']}"


# ==============================================================================
# 渲染
# ==============================================================================

def render(state):
    """渲染整个游戏界面, 返回字符串。"""
    out = []

    # 标题栏
    out.append(f"{COLOR['BOLD']}{COLOR['FG_CYAN']}{COLOR['BG_TITLE']}  Block Blast  {COLOR['RESET']}")
    out.append("")

    # 分数栏
    out.append(
        f"  {COLOR['BOLD']}分数:{COLOR['RESET']} {COLOR['FG_YELLOW']}{state.score:<6}{COLOR['RESET']}"
        f"{'':>8}"
        f"{COLOR['BOLD']}最佳:{COLOR['RESET']} {COLOR['FG_GREEN']}{state.best_score}{COLOR['RESET']}"
    )
    out.append("")

    # 游戏棋盘
    out.extend(_render_board(state))
    out.append("")

    # 可选方块托盘
    out.append(f"  {COLOR['BOLD']}可选方块:{COLOR['RESET']}")
    out.append("")
    out.extend(_render_tray(state))
    out.append("")

    # 操作提示
    out.append(f"  {COLOR['DIM']}操作: 1/2/3 选方块 | 方向键/WASD 移动 | Space/Enter 放置 | U 撤销 | R 重置 | Q 退出{COLOR['RESET']}")
    out.append("")

    # 游戏结束提示
    if state.game_over:
        out.append(f"  {COLOR['BOLD']}{COLOR['FG_RED']}═══ 游戏结束! ═══{COLOR['RESET']}")
        out.append(f"  {COLOR['BOLD']}{COLOR['FG_YELLOW']}最终得分: {state.score}{COLOR['RESET']}")
        out.append(f"  {COLOR['DIM']}按 R 重新开始, 按 Q 退出{COLOR['RESET']}")
        out.append("")

    return "\n".join(out)


def _render_board(state):
    """渲染 8x8 棋盘。"""
    lines = []
    # 幽灵预览
    ghost = set()
    g_ok = False
    if state.selected_piece_idx is not None and state.selected_piece_idx < len(state.pieces):
        piece = state.pieces[state.selected_piece_idx]
        g_ok = state.can_place(state.selected_piece_idx, state.cursor_row, state.cursor_col)
        for dr, dc in piece:
            r, c = state.cursor_row + dr, state.cursor_col + dc
            if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                ghost.add((r, c))

    lines.append("  ┌" + "─" * (BOARD_SIZE * 2) + "┐")
    for r in range(BOARD_SIZE):
        cells = []
        for c in range(BOARD_SIZE):
            if (r, c) in ghost:
                if g_ok:
                    cells.append(cell(COLOR["FG_GREEN"], COLOR["BG_GOOD"], "██"))
                else:
                    if state.board[r][c]:
                        cells.append(cell(COLOR["FG_BLACK"], COLOR["BG_OVERLAP"], "▒▒"))
                    else:
                        cells.append(cell(COLOR["FG_RED"], COLOR["BG_BAD"], "██"))
            elif state.board[r][c]:
                cells.append(cell(COLOR["FG_WHITE"], COLOR["BG_BLOCK"], "██"))
            else:
                cells.append(cell(COLOR["FG_GRAY"], COLOR["BG_CELL"], "  "))
        lines.append("  │" + "".join(cells) + "│")
    lines.append("  └" + "─" * (BOARD_SIZE * 2) + "┘")
    return lines


def _render_tray(state):
    """渲染 3 个可选方块的托盘。
    每个方块在一个固定大小的盒子中显示, 盒子宽度完全相同。
    颜色策略: 整盒共享背景色 (选中=黄, 未选=深灰), 盒内空格=纯空格(带背景),
    盒内实心格=██ (相同背景, 深色前景), 标签行=居中数字。
    """
    gap = 2   # 盒间可见空格
    boxes = []  # 每个元素是 (box_bg, [visible_rows], is_selected, label_num)

    for idx in range(MAX_PIECES_PER_BATCH):
        if idx < len(state.pieces):
            piece = state.pieces[idx]
            selected = (idx == state.selected_piece_idx)
            box_bg = COLOR["BG_SEL_BOX"] if selected else COLOR["BG_BOX"]
            block_fg = COLOR["FG_BLACK"] if selected else COLOR["FG_WHITE"]

            h, w = shape_bounds(piece)
            pad_top = max(0, (BOX_ROWS_PIECE - h) // 2)
            pad_left = max(0, (BOX_COLS - w) // 2)
            piece_cells = set()
            for r, c in piece:
                piece_cells.add((r + pad_top, c + pad_left))

            # 生成可见文本 (纯文本, 不含 ANSI)
            visible_rows = []
            for r in range(BOX_ROWS_PIECE):
                line_chars = []
                for c in range(BOX_COLS):
                    if (r, c) in piece_cells:
                        line_chars.append("██")
                    else:
                        line_chars.append("  ")
                visible_rows.append("".join(line_chars))
            # 标签行
            label = f"{idx + 1}"
            pad_ch = (BOX_VISIBLE_W - len(label)) // 2
            label_line = " " * pad_ch + label + " " * (BOX_VISIBLE_W - pad_ch - len(label))
            visible_rows.append(label_line)

            boxes.append((box_bg, block_fg, visible_rows, selected, idx + 1))
        else:
            # 空槽位
            box_bg = COLOR["BG_EMPTY"]
            block_fg = COLOR["FG_GRAY"]
            visible_rows = []
            for r in range(BOX_ROWS_PIECE):
                visible_rows.append(" " * BOX_VISIBLE_W)
            label = f"{idx + 1}"
            pad_ch = (BOX_VISIBLE_W - len(label)) // 2
            label_line = " " * pad_ch + label + " " * (BOX_VISIBLE_W - pad_ch - len(label))
            visible_rows.append(label_line)
            boxes.append((box_bg, block_fg, visible_rows, False, idx + 1))

    # 按行组装: 每盒相同可见宽度, 直接 join 即可对齐
    result_lines = []
    for row_idx in range(BOX_ROWS):
        parts = []
        for box_idx, (box_bg, block_fg, vis_rows, selected, num) in enumerate(boxes):
            text = vis_rows[row_idx]
            if row_idx == BOX_ROWS - 1:
                # 标签行: 选中的加 BOLD + 黑字, 其他灰色
                if selected:
                    colored = f"{COLOR['BOLD']}{COLOR['FG_BLACK']}{box_bg}{text}{COLOR['RESET']}"
                else:
                    colored = f"{COLOR['DIM']}{COLOR['FG_GRAY']}{box_bg}{text}{COLOR['RESET']}"
            else:
                colored = f"{block_fg}{box_bg}{text}{COLOR['RESET']}"
            parts.append(colored)
        result_lines.append("  " + (" " * gap).join(parts))

    return result_lines


# ==============================================================================
# 键盘输入处理
# 优先使用 keyboard 库, 若在 Linux 非 root 环境权限不足则自动回退 termios
# ==============================================================================

class InputHandler:
    """键盘输入处理。
    优先使用 keyboard 库, 若在 Linux 非 root 环境需要权限则自动回退到 termios 标准输入。
    """
    def __init__(self, state):
        self.state = state
        self.running = False
        self._queue = []
        self._lock = threading.Lock()
        self._use_termios = False
        self._tty_fd = None
        self._tty_old = None

    def start(self):
        self.running = True
        # 尝试 keyboard 库, 在 Linux 非 root 时会因权限失败, 自动回退 termios
        try:
            import keyboard
            keyboard.on_press(self._on_key)
        except Exception:
            self._use_termios = True
            self._setup_termios()

    def stop(self):
        self.running = False
        if not self._use_termios:
            try:
                import keyboard
                keyboard.unhook_all()
            except Exception:
                pass
        else:
            self._restore_termios()

    # ── termios 回退方案 (Linux 非 root 环境) ──────────────────────
    def _setup_termios(self):
        import termios
        import tty
        self._tty_fd = sys.stdin.fileno()
        self._tty_old = termios.tcgetattr(self._tty_fd)
        tty.setcbreak(self._tty_fd)

    def _restore_termios(self):
        if self._tty_fd is not None and self._tty_old is not None:
            import termios
            termios.tcsetattr(self._tty_fd, termios.TCSADRAIN, self._tty_old)
            self._tty_fd = None
            self._tty_old = None

    def _poll_key_termios(self):
        import select
        dr, _, _ = select.select([sys.stdin], [], [], 0.03)
        if not dr:
            return None
        ch = sys.stdin.read(1)
        if ch == '\x1b':  # Escape 序列: 方向键等
            ch2 = sys.stdin.read(1)
            if ch2 == '[':
                ch3 = sys.stdin.read(1)
                return {'A': 'up', 'B': 'down', 'C': 'right', 'D': 'left'}.get(ch3)
            return 'escape'
        if ch == ' ':
            return 'space'
        if ch in ('\r', '\n'):
            return 'enter'
        if ch == '\x03':  # Ctrl+C
            return 'q'
        return ch.lower()

    # ── keyboard 库回调 ────────────────────────────────────────────
    def _on_key(self, event):
        self._lock.acquire()
        try:
            self._queue.append(event.name)
        finally:
            self._lock.release()

    # ── 轮询按键 ───────────────────────────────────────────────────
    def poll_key(self):
        self._lock.acquire()
        try:
            if self._queue:
                return self._queue.pop(0)
        finally:
            self._lock.release()
        if self._use_termios:
            return self._poll_key_termios()
        time.sleep(0.005)
        return None

    def handle_key(self, key):
        if key is None:
            return
        s = self.state
        if s.game_over:
            if key in ('r', 'R'):
                s.reset()
            elif key in ('q', 'Q', 'escape'):
                self.running = False
            return
        if key in ('q', 'Q', 'escape'):
            self.running = False
            return
        if key in ('r', 'R'):
            s.reset()
            return
        if key in ('u', 'U'):
            s.undo()
            return
        if key in ('1', '2', '3'):
            s.select_piece(int(key) - 1)
            return
        if s.selected_piece_idx is None:
            return
        if key in ('up', 'w', 'W'):
            s.cursor_row = max(0, s.cursor_row - 1)
        elif key in ('down', 's', 'S'):
            s.cursor_row = min(BOARD_SIZE - 1, s.cursor_row + 1)
        elif key in ('left', 'a', 'A'):
            s.cursor_col = max(0, s.cursor_col - 1)
        elif key in ('right', 'd', 'D'):
            s.cursor_col = min(BOARD_SIZE - 1, s.cursor_col + 1)
        elif key in ('space', 'enter'):
            if s.can_place(s.selected_piece_idx, s.cursor_row, s.cursor_col):
                s.place_piece(s.selected_piece_idx, s.cursor_row, s.cursor_col)

    def run(self):
        self.start()
        try:
            while self.running:
                key = self.poll_key()
                if key:
                    self.handle_key(key)
                sys.stdout.write("\033[2J\033[H")
                sys.stdout.write(render(self.state))
                sys.stdout.flush()
        finally:
            self.stop()


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    print(f"""
{COLOR['BOLD']}{COLOR['FG_CYAN']}
╔══════════════════════════════════════════════╗
║         Block Blast  方块消除游戏            ║
╠══════════════════════════════════════════════╣
║                                              ║
║  规则:                                       ║
║  • 从 3 个方块中选一个放到棋盘               ║
║  • 方块不可旋转, 按原样放置                  ║
║  • 填满一行或一列即消除得分                  ║
║  • 放完全部 3 个后刷新下一批                 ║
║  • 所有方块都无法放置时游戏结束              ║
║                                              ║
║  操作:                                       ║
║  1/2/3  选择方块   ↑↓←→  移动光标            ║
║  Space 放置方块   U 撤销   R 重置   Q 退出   ║
║                                              ║
╚══════════════════════════════════════════════╝
{COLOR['RESET']}
""")
    try:
        input("按回车键开始游戏...")
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)

    state = GameState()
    InputHandler(state).run()


if __name__ == "__main__":
    main()