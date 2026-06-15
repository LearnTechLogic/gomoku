from constants import BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.history = []
        self.current_player = BLACK
        self.game_over = False
        self.winner = None
        self.win_line = None  # 五连珠坐标列表

    def make_move(self, row, col, player=None):
        if player is None:
            player = self.current_player
        if not self.is_valid_move(row, col):
            return False
        self.board[row][col] = player
        self.history.append((row, col, player))
        win_line = self.check_win(row, col)
        if win_line:
            self.game_over = True
            self.winner = player
            self.win_line = win_line
        elif self.is_board_full():
            self.game_over = True
            self.winner = EMPTY
        self.current_player = WHITE if player == BLACK else BLACK
        return True

    def undo_move(self):
        if not self.history:
            return False
        row, col, player = self.history.pop()
        self.board[row][col] = EMPTY
        self.current_player = player
        self.game_over = False
        self.winner = None
        self.win_line = None
        return True

    def undo_two_moves(self):
        if len(self.history) < 2:
            return False
        self.undo_move()
        self.undo_move()
        return True

    def is_valid_move(self, row, col):
        return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE and self.board[row][col] == EMPTY

    def is_board_full(self):
        for row in self.board:
            for cell in row:
                if cell == EMPTY:
                    return False
        return True

    "棋盘胜负判定"
    def check_win(self, row, col):
        """检查是否形成五连，返回五连坐标列表或None。
        只在实际棋盘上判断，与AI搜索评分无关。"""
        player = self.board[row][col]
        if player == EMPTY:
            return None
        for dr, dc in DIRECTIONS:
            line = [(row, col)]
            for i in range(1, 5):
                r, c = row + dr * i, col + dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == player:
                    line.append((r, c))
                else:
                    break
            for i in range(1, 5):
                r, c = row - dr * i, col - dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == player:
                    line.append((r, c))
                else:
                    break
            if len(line) >= 5:
                return line
        return None

    def get_move_count(self):
        return len(self.history)

    def get_game_data(self, difficulty, player_first):
        """导出对局数据用于保存"""
        return {
            "difficulty": difficulty,
            "player_first": player_first,
            "winner": self.winner,
            "move_count": len(self.history),
            "moves": [(r, c, p) for r, c, p in self.history],
        }
