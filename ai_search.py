"""AI搜索算法模块：Minimax + α-β剪枝"""
import random
from constants import (
    BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS,
    SCORE_FIVE, DIFFICULTY,
)
from ai_evaluation import Evaluation


class Search:
    """搜索算法类：负责Minimax搜索和候选点生成"""

    def __init__(self, ai_color, human_color, config, learning):
        self.ai_color = ai_color
        self.human_color = human_color
        self.max_depth = config["depth"]
        self.use_sort = config["sort"]
        self.max_candidates = config.get("candidates", 30)
        self.transposition_table = {}
        self.nodes_searched = 0
        self.evaluation = Evaluation(ai_color, human_color, learning)

        # Zobrist 哈希表
        rng = random.Random(42)
        self._zobrist = [[[rng.getrandbits(64) for _ in range(3)]
                          for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    def search(self, game, refresh_callback=None):
        """搜索入口：返回最佳落点"""
        best_move = None
        best_score = -float("inf")

        original_board = [row[:] for row in game.board]
        candidates = self.get_candidate_moves(game.board)
        base_hash = self.board_hash(game.board)

        for i, (row, col) in enumerate(candidates):
            # 模拟落子
            game.board[row][col] = self.ai_color
            child_hash = base_hash ^ self._zobrist[row][col][self.ai_color]
            score = self.minimax(game, self.max_depth - 1, -float("inf"), float("inf"), False, child_hash)
            game.board[row][col] = EMPTY

            if score > best_score:
                best_score = score
                best_move = (row, col)

            # 保持UI响应
            if refresh_callback and (i + 1) % 3 == 0:
                refresh_callback()

        for r in range(BOARD_SIZE):
            game.board[r] = original_board[r]

        return best_move

    def minimax(self, game, depth, alpha, beta, is_max, board_hash):
        """Minimax + α-β剪枝核心算法"""
        self.nodes_searched += 1

        # 置换表查询（记忆化加速）
        if board_hash in self.transposition_table:
            tt_depth, tt_score, tt_flag = self.transposition_table[board_hash]
            if tt_depth >= depth:
                if tt_flag == 0:
                    return tt_score
                elif tt_flag == 1 and tt_score >= beta:
                    return tt_score
                elif tt_flag == -1 and tt_score <= alpha:
                    return tt_score

        # 终止条件：深度为0或无子可下
        if depth == 0:
            score = self.evaluation.evaluate(game.board)
            self.store_tt(board_hash, depth, score, 0)
            return score

        candidates = self.get_candidate_moves(game.board)
        if not candidates:
            return self.evaluation.evaluate(game.board)

        if is_max:  # AI回合：最大化得分
            max_score = -float("inf")
            for row, col in candidates:
                game.board[row][col] = self.ai_color
                new_hash = board_hash ^ self._zobrist[row][col][self.ai_color]
                win = self.check_five(game.board, row, col, self.ai_color)

                # 五连检测（立即返回）
                if win:
                    game.board[row][col] = EMPTY
                    self.store_tt(board_hash, depth, SCORE_FIVE, 0)
                    return SCORE_FIVE

                score = self.minimax(game, depth - 1, alpha, beta, False, new_hash)
                game.board[row][col] = EMPTY
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                if beta <= alpha:  # β剪枝
                    break

            self.store_tt(board_hash, depth, max_score, 1 if max_score >= beta else 0)
            return max_score
        else:  # 玩家回合：最小化得分
            min_score = float("inf")
            for row, col in candidates:
                game.board[row][col] = self.human_color
                new_hash = board_hash ^ self._zobrist[row][col][self.human_color]
                win = self.check_five(game.board, row, col, self.human_color)

                if win:
                    game.board[row][col] = EMPTY
                    self.store_tt(board_hash, depth, -SCORE_FIVE, 0)
                    return -SCORE_FIVE

                score = self.minimax(game, depth - 1, alpha, beta, True, new_hash)
                game.board[row][col] = EMPTY
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:  # α剪枝
                    break

            self.store_tt(board_hash, depth, min_score, -1 if min_score <= alpha else 0)
            return min_score

    def minimax_simple(self, game, depth, alpha, beta, is_max):
        """简化版的 minimax，只使用棋盘状态（无置换表）"""
        self.nodes_searched += 1

        if depth == 0:
            return self.evaluation.evaluate(game.board)

        candidates = self.get_candidate_moves(game.board)
        if not candidates:
            return self.evaluation.evaluate(game.board)

        if is_max:
            max_score = -float("inf")
            for row, col in candidates:
                game.board[row][col] = self.ai_color
                win = self.check_five(game.board, row, col, self.ai_color)
                if win:
                    game.board[row][col] = EMPTY
                    return SCORE_FIVE
                score = self.minimax_simple(game, depth - 1, alpha, beta, False)
                game.board[row][col] = EMPTY
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                if beta <= alpha:
                    break
            return max_score
        else:
            min_score = float("inf")
            for row, col in candidates:
                game.board[row][col] = self.human_color
                win = self.check_five(game.board, row, col, self.human_color)
                if win:
                    game.board[row][col] = EMPTY
                    return -SCORE_FIVE
                score = self.minimax_simple(game, depth - 1, alpha, beta, True)
                game.board[row][col] = EMPTY
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:
                    break
            return min_score

    def check_five(self, board, row, col, player):
        """检查是否形成五连"""
        for dr, dc in DIRECTIONS:
            count = 1
            for i in range(1, 5):
                r, c = row + dr * i, col + dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == player:
                    count += 1
                else:
                    break
            for i in range(1, 5):
                r, c = row - dr * i, col - dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == player:
                    count += 1
                else:
                    break
            if count >= 5:
                return True
        return False

    def get_candidate_moves(self, board):
        """生成候选落点"""
        candidates = set()
        has_piece = False
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] != EMPTY:
                    has_piece = True
                    for dr in range(-2, 3):
                        for dc in range(-2, 3):
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and board[nr][nc] == EMPTY:
                                candidates.add((nr, nc))

        if not has_piece:
            return [(BOARD_SIZE // 2, BOARD_SIZE // 2)]

        # 候选点排序（提高剪枝效率）
        if self.use_sort:
            scored = []
            temp_board = [row[:] for row in board]
            for r, c in candidates:
                temp_board[r][c] = self.ai_color
                score_ai = self.evaluation.evaluate_point_fast(temp_board, r, c, self.ai_color)
                temp_board[r][c] = self.human_color
                score_human = self.evaluation.evaluate_point_fast(temp_board, r, c, self.human_color)
                temp_board[r][c] = EMPTY
                scored.append((r, c, score_ai + score_human))
            scored.sort(key=lambda x: x[2], reverse=True)
            return [(r, c) for r, c, _ in scored[:self.max_candidates]]

        return list(candidates)

    def board_hash(self, board):
        """计算棋盘的Zobrist哈希值"""
        h = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] != EMPTY:
                    h ^= self._zobrist[r][c][board[r][c]]
        return h

    def store_tt(self, key, depth, score, flag):
        """存储置换表"""
        if key not in self.transposition_table or self.transposition_table[key][0] < depth:
            self.transposition_table[key] = (depth, score, flag)

    def clear_tt(self):
        """清空置换表"""
        self.transposition_table.clear()