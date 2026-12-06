"""对局状态管理：走棋、悔棋、胜负与和棋判定。"""

from typing import List, Optional
from playsound3 import playsound

from . import rules
from .rules import Move


class SoundEffect:
    @staticmethod
    def play_move():
        playsound(r'./sound/move.wav', block=True)
    
    @staticmethod
    def play_win():
        playsound(r'sound/done.wav', block=True)
    
    @staticmethod
    def play_capture():
        playsound(r'sound/capture.mp3', block=True)


class Game:
    """一局国际跳棋。白方先行。"""

    def __init__(self, board: Optional[List[List[int]]] = None, turn: int = rules.WHITE):
        self.board = rules.copy_board(board) if board is not None else rules.initial_board()
        self.turn = turn
        self.history: List[tuple] = []
        self.positions: List[tuple] = [self._position_key()]
        self.quiet_king_plies = 0
        self.status = "ongoing"  # ongoing / white_wins / black_wins / draw
        self.result_reason = ""
        self.last_move: Optional[Move] = None
        self.cursor_pos: Optional[Tuple[int, int]] = None

    # ---------- 查询 ----------

    def _position_key(self) -> tuple:
        return (tuple(tuple(row) for row in self.board), self.turn)

    def legal_moves(self) -> List[Move]:
        return rules.legal_moves(self.board, self.turn)

    @property
    def is_over(self) -> bool:
        return self.status != "ongoing"

    def status_text(self) -> str:
        if self.status == "white_wins":
            return "白方获胜"
        if self.status == "black_wins":
            return "黑方获胜"
        if self.status == "draw":
            return "和棋"
        return "对局进行中"

    # 移动光标
    def move_cursor(self, direction: str, legal_moves: List[Move]) -> None:
        if self.cursor_pos is None:
            return
        start_pos_list = sorted(list(set([move.start for move in legal_moves])))

        r, c = self.cursor_pos
        tr = r
        tc = c

        if direction == 'i':
            upper_pos = [p for p in start_pos_list if p[0] < tr]
            same_col_pos = [p for p in upper_pos if p[1] == tc]
            if same_col_pos:
                tr, tc = sorted(same_col_pos, key=lambda p: p[0])[-1] # 同一列最接近的
            else:
                if upper_pos:
                    while tr > 0:
                        tr -= 1
                        if tr in (p[0] for p in upper_pos):
                            tc = sorted([(abs(c-p[1]), p[1]) for p in start_pos_list if p[0] == tr])[0][1] # 距离当前点最近的
                            break
        elif direction == 'k':
            lower_pos = [p for p in start_pos_list if p[0] > tr]
            same_col_pos = [p for p in lower_pos if p[1] == tc]
            if same_col_pos:
                tr, tc = sorted(same_col_pos, key=lambda p: p[0])[0] # 同一列最接近的
            else:
                if lower_pos:
                    while tr < 9:
                        tr += 1
                        if tr in (p[0] for p in start_pos_list):
                            tc = sorted([(abs(c-p[1]), p[1]) for p in start_pos_list if p[0] == tr])[0][1] # 距离当前点最近的
                            break
        elif direction == 'j':
            lefter_pos = [p for p in start_pos_list if p[1] < tc]
            same_row_pos = [p for p in lefter_pos if p[0] == tr]
            if same_row_pos:
                tr, tc = sorted(same_row_pos, key=lambda p: p[1])[-1] # 同一行最接近的
            else:
                while tc > 0:
                    tc -= 1
                    if tc in (p[1] for p in start_pos_list):
                        tr = sorted([(abs(r-p[0]), p[0]) for p in start_pos_list if p[1] == tc])[0][1] # 距离当前点最近的
                        break
        elif direction == 'l':
            righter_pos = [p for p in start_pos_list if p[1] > tc]
            same_row_pos = [p for p in righter_pos if p[0] == tr]
            if same_row_pos:
                tr, tc = sorted(same_row_pos, key=lambda p: p[1])[0] # 同一行最接近的
            else:
                while tc < 9:
                    tc += 1
                    if tc in (p[1] for p in start_pos_list):
                        tr = sorted([(abs(r-p[0]), p[0]) for p in start_pos_list if p[1] == tc])[0][1] # 距离当前点最近的
                        break
        if (tr, tc) in start_pos_list:
            self.cursor_pos = (tr, tc)

       # ---------- 走棋 ----------

    def make_move(self, move: Move) -> None:
        if self.is_over:
            raise ValueError("对局已经结束")
        if move not in self.legal_moves():
            raise ValueError("不合法的走法")

        piece = self.board[move.start[0]][move.start[1]]
        self.history.append(self._snapshot())

        rules.apply_move(self.board, move)
        if move.is_capture:
            SoundEffect.play_capture()
        else:
            SoundEffect.play_move()

        # 50 回合规则：连续只有王移动且无吃子、无兵移动
        if move.is_capture or abs(piece) == 1:
            self.quiet_king_plies = 0
        else:
            self.quiet_king_plies += 1

        self.turn = -self.turn
        self.last_move = move
        self.positions.append(self._position_key())
        self._check_end()

    def _check_end(self) -> None:
        if not rules.legal_moves(self.board, self.turn):
            if self.turn == rules.WHITE:
                self.status = "black_wins"
            else:
                self.status = "white_wins"
            self.result_reason = "对方棋子被吃光或全部被堵死，无子可动"
            return
        if self.positions.count(self._position_key()) >= 3:
            self.status = "draw"
            self.result_reason = "同一局面重复出现三次"
            return
        if self.quiet_king_plies >= 50:
            self.status = "draw"
            self.result_reason = "连续 25 回合（50 个半回合）只有王在移动，且无吃子、无兵移动"

    # ---------- 悔棋 ----------

    def _snapshot(self) -> tuple:
        return (
            rules.copy_board(self.board),
            self.turn,
            list(self.positions),
            self.quiet_king_plies,
            self.status,
            self.result_reason,
            self.last_move,
        )

    def undo(self) -> bool:
        """撤销上一步，返回是否成功。"""
        if not self.history:
            return False
        (
            board,
            turn,
            positions,
            quiet_king_plies,
            status,
            reason,
            last_move,
        ) = self.history.pop()
        self.board = board
        self.turn = turn
        self.positions = positions
        self.quiet_king_plies = quiet_king_plies
        self.status = status
        self.result_reason = reason
        self.last_move = last_move
        return True

    # ---------- 结束对局 ----------

    def resign(self, color: int) -> None:
        if self.is_over:
            return
        self.status = "black_wins" if color == rules.WHITE else "white_wins"
        self.result_reason = f"{'白方' if color == rules.WHITE else '黑方'}认输"

    def agree_draw(self) -> None:
        if self.is_over:
            return
        self.status = "draw"
        self.result_reason = "双方协议和棋"
