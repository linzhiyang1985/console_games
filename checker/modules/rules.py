"""国际跳棋（100 格）规则实现。

棋盘坐标采用内部表示：row 0 在最上方（第 10 横线），row 9 在最下方（第 1 横线），
col 0 对应 a 列。深色格满足 (row + col) % 2 == 1，因此 a1、b10 均为深色格。
"""

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

SIZE = 10
EMPTY = 0
WHITE_MAN = 1
WHITE_KING = 2
BLACK_MAN = -1
BLACK_KING = -2
WHITE = 1
BLACK = -1

DIRECTIONS = ((-1, -1), (-1, 1), (1, -1), (1, 1))

Pos = Tuple[int, int]


@dataclass(frozen=True)
class Move:
    """一次完整走法（含连跳全程）。"""

    start: Pos
    path: Tuple[Pos, ...]  # 落点序列（不含起点）
    captures: Tuple[Pos, ...] = ()  # 依次被吃掉的敌子位置

    @property
    def destination(self) -> Pos:
        return self.path[-1]

    @property
    def is_capture(self) -> bool:
        return bool(self.captures)


def inside(r: int, c: int) -> bool:
    return 0 <= r < SIZE and 0 <= c < SIZE


def is_dark(r: int, c: int) -> bool:
    return (r + c) % 2 == 1


def color_of(piece: int) -> int:
    if piece > 0:
        return WHITE
    if piece < 0:
        return BLACK
    return 0


def is_king(piece: int) -> bool:
    return abs(piece) == 2


def piece_for(color: int, king: bool = False) -> int:
    if color == WHITE:
        return WHITE_KING if king else WHITE_MAN
    return BLACK_KING if king else BLACK_MAN


def promo_row(color: int) -> int:
    return 0 if color == WHITE else SIZE - 1


def initial_board() -> List[List[int]]:
    """初始局面：黑方在上方 4 排，白方在下方 4 排，白方先行。"""
    board = [[EMPTY] * SIZE for _ in range(SIZE)]
    for r in range(4):
        for c in range(SIZE):
            if is_dark(r, c):
                board[r][c] = BLACK_MAN
    for r in range(SIZE - 4, SIZE):
        for c in range(SIZE):
            if is_dark(r, c):
                board[r][c] = WHITE_MAN
    return board


def copy_board(board: List[List[int]]) -> List[List[int]]:
    return [row[:] for row in board]


def count_pieces(board: List[List[int]]) -> Tuple[int, int, int, int]:
    """返回 (白兵, 白王, 黑兵, 黑王) 数量。"""
    wm = wk = bm = bk = 0
    for row in board:
        for p in row:
            if p == WHITE_MAN:
                wm += 1
            elif p == WHITE_KING:
                wk += 1
            elif p == BLACK_MAN:
                bm += 1
            elif p == BLACK_KING:
                bk += 1
    return wm, wk, bm, bk


def _capture_sequences(
    board: List[List[int]],
    r: int,
    c: int,
    piece: int,
    color: int,
    captured: set,
    path: List[Pos],
    caps: List[Pos],
    out: List[Move],
) -> bool:
    """递归收集从 (r, c) 出发的所有吃子序列，返回是否还能继续吃子。

    被吃掉的棋子暂时留在棋盘上（起阻挡作用），直到整轮连跳结束。
    """
    found = False
    king = is_king(piece)
    if king:
        dirs = DIRECTIONS
    else:
        # 兵只能向前斜吃：白方 row 减小（向上），黑方 row 增大（向下）
        forward = -1 if color == WHITE else 1
        dirs = ((forward, -1), (forward, 1))

    for dr, dc in dirs:
        if king:
            # 飞行王：沿斜线寻找第一个阻挡物
            er, ec = r + dr, c + dc
            while inside(er, ec) and board[er][ec] == EMPTY:
                er += dr
                ec += dc
            if not inside(er, ec):
                continue
            target = board[er][ec]
            if target == EMPTY or color_of(target) != -color:
                continue
            if (er, ec) in captured:
                continue
            # 被吃子之后的任意空格都可作为落点
            lr, lc = er + dr, ec + dc
            while inside(lr, lc) and board[lr][lc] == EMPTY:
                board[r][c] = EMPTY
                board[lr][lc] = piece
                captured.add((er, ec))
                sub = _capture_sequences(
                    board,
                    lr,
                    lc,
                    piece,
                    color,
                    captured,
                    path + [(lr, lc)],
                    caps + [(er, ec)],
                    out,
                )
                captured.discard((er, ec))
                board[lr][lc] = EMPTY
                board[r][c] = piece
                if not sub:
                    out.append(
                        Move(path[0], tuple(path[1:] + [(lr, lc)]), tuple(caps + [(er, ec)]))
                    )
                found = True
                lr += dr
                lc += dc
        else:
            # 兵：斜前方或斜后方紧邻一格有敌子，其后再一格为空
            er, ec = r + dr, c + dc
            if not inside(er, ec):
                continue
            target = board[er][ec]
            if target == EMPTY or color_of(target) != -color:
                continue
            if (er, ec) in captured:
                continue
            lr, lc = er + dr, ec + dc
            if not inside(lr, lc) or board[lr][lc] != EMPTY:
                continue
            # 兵在连跳中到达底线立即升变为王，并以王继续吃子
            new_piece = piece_for(color, True) if lr == promo_row(color) else piece
            board[r][c] = EMPTY
            board[lr][lc] = new_piece
            captured.add((er, ec))
            sub = _capture_sequences(
                board,
                lr,
                lc,
                new_piece,
                color,
                captured,
                path + [(lr, lc)],
                caps + [(er, ec)],
                out,
            )
            captured.discard((er, ec))
            board[lr][lc] = EMPTY
            board[r][c] = piece
            if not sub:
                out.append(
                    Move(path[0], tuple(path[1:] + [(lr, lc)]), tuple(caps + [(er, ec)]))
                )
            found = True

    return found


def generate_captures(board: List[List[int]], color: int) -> List[Move]:
    moves: List[Move] = []
    for r in range(SIZE):
        for c in range(SIZE):
            piece = board[r][c]
            if color_of(piece) != color:
                continue
            _capture_sequences(
                board, r, c, piece, color, set(), [(r, c)], [], moves
            )
    return moves


def generate_simple_moves(board: List[List[int]], color: int) -> List[Move]:
    moves: List[Move] = []
    forward = -1 if color == WHITE else 1
    for r in range(SIZE):
        for c in range(SIZE):
            piece = board[r][c]
            if color_of(piece) != color:
                continue
            if is_king(piece):
                for dr, dc in DIRECTIONS:
                    nr, nc = r + dr, c + dc
                    while inside(nr, nc) and board[nr][nc] == EMPTY:
                        moves.append(Move((r, c), ((nr, nc),)))
                        nr += dr
                        nc += dc
            else:
                for dc in (-1, 1):
                    nr, nc = r + forward, c + dc
                    if inside(nr, nc) and board[nr][nc] == EMPTY:
                        moves.append(Move((r, c), ((nr, nc),)))
    return moves


def legal_moves(board: List[List[int]], color: int) -> List[Move]:
    """返回合法走法。有吃子时必须吃，且只能选择吃子数量最多的路线。"""
    captures = generate_captures(board, color)
    if captures:
        most = max(len(m.captures) for m in captures)
        return [m for m in captures if len(m.captures) == most]
    return generate_simple_moves(board, color)


def apply_move(board: List[List[int]], move: Move) -> None:
    """在棋盘上执行走法（原地修改）。"""
    sr, sc = move.start
    piece = board[sr][sc]
    color = color_of(piece)
    board[sr][sc] = EMPTY
    for er, ec in move.captures:
        board[er][ec] = EMPTY
    dest_r, dest_c = move.destination
    # 兵在本次走法（含连跳中途）到达底线即升变为王
    if abs(piece) == 1 and any(r == promo_row(color) for r, _ in move.path):
        board[dest_r][dest_c] = piece_for(color, True)
    else:
        board[dest_r][dest_c] = piece


def make_board(board: List[List[int]], move: Move) -> List[List[int]]:
    """返回执行走法后的新棋盘，不修改原棋盘。"""
    new_board = copy_board(board)
    apply_move(new_board, move)
    return new_board


def square_name(pos: Pos) -> str:
    r, c = pos
    return f"{chr(ord('a') + c)}{SIZE - r}"


_SQUARE_RE = re.compile(r"^([a-j])(10|[1-9])$")


def parse_square(text: str) -> Optional[Pos]:
    match = _SQUARE_RE.match(text.strip().lower())
    if not match:
        return None
    c = ord(match.group(1)) - ord("a")
    r = SIZE - int(match.group(2))
    return (r, c)


def move_text(move: Move) -> str:
    sep = "x" if move.is_capture else "-"
    squares = [move.start] + list(move.path)
    return sep.join(square_name(p) for p in squares)
