"""简单的人机 AI：Alpha-Beta 搜索 + 迭代加深。"""

import random
import time
from typing import List, Optional, Tuple

from . import rules
from .rules import Move

INF = 10 ** 9
MATE = 10 ** 8
MAN_VALUE = 100
KING_VALUE = 320


class _Timeout(Exception):
    pass


def evaluate(board: List[List[int]], color: int) -> int:
    """从 color 视角评估局面。"""
    score = 0
    for r in range(rules.SIZE):
        for c in range(rules.SIZE):
            piece = board[r][c]
            if piece == rules.WHITE_MAN:
                score += MAN_VALUE + (rules.SIZE - 1 - r) * 4
            elif piece == rules.WHITE_KING:
                score += KING_VALUE
            elif piece == rules.BLACK_MAN:
                score -= MAN_VALUE + r * 4
            elif piece == rules.BLACK_KING:
                score -= KING_VALUE
    return score if color == rules.WHITE else -score


def _negamax(
    board: List[List[int]],
    color: int,
    depth: int,
    alpha: int,
    beta: int,
    deadline: float,
    nodes: List[int],
    ply: int,
) -> Tuple[int, Optional[Move]]:
    nodes[0] += 1
    if nodes[0] % 512 == 0 and time.time() > deadline:
        raise _Timeout

    moves = rules.legal_moves(board, color)
    if not moves:
        return -MATE + ply, None
    if depth == 0:
        return evaluate(board, color), None

    random.shuffle(moves)
    moves.sort(key=lambda m: len(m.captures), reverse=True)

    best_score = -INF
    best_move: Optional[Move] = None
    for move in moves:
        child = rules.make_board(board, move)
        score, _ = _negamax(
            child, -color, depth - 1, -beta, -alpha, deadline, nodes, ply + 1
        )
        score = -score
        if score > best_score:
            best_score = score
            best_move = move
            if score > alpha:
                alpha = score
            if alpha >= beta:
                break
    return best_score, best_move


def choose_move(
    board: List[List[int]],
    color: int,
    time_limit: float = 1.5,
    max_depth: int = 6,
) -> Optional[Move]:
    """在时间限制内迭代加深，返回选定的走法。"""
    moves = rules.legal_moves(board, color)
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]

    deadline = time.time() + time_limit
    nodes = [0]
    best_move: Optional[Move] = moves[0]

    for depth in range(1, max_depth + 1):
        try:
            score, move = _negamax(
                board, color, depth, -INF, INF, deadline, nodes, 0
            )
        except _Timeout:
            break
        if move is not None:
            best_move = move
        if abs(score) > MATE // 2:
            break
        if time.time() > deadline:
            break

    return best_move
