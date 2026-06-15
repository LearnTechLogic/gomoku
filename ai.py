import time
import random
from constants import (
    BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS,
    SCORE_FIVE, SCORE_FOUR_LIVE, SCORE_FOUR_RUSH,
    SCORE_THREE_LIVE, SCORE_THREE_SLEEP,
    SCORE_TWO_LIVE, SCORE_TWO_SLEEP,
    DIFFICULTY, OPENING_BOOK,
)
from learning import Learning


class AI:
    def __init__(self, difficulty="medium", ai_color=WHITE):
        self.difficulty = difficulty
        self.ai_color = ai_color
        self.human_color = BLACK if ai_color == WHITE else WHITE
        self.config = DIFFICULTY[difficulty]
        self.max_depth = self.config["depth"]
        self.use_sort = self.config["sort"]
        self.max_candidates = self.config.get("candidates", 30)
        self.transposition_table = {}
        self.nodes_searched = 0
        self.learning = Learning(ai_color)

        # Zobrist 哈希表
        rng = random.Random(42)
        self._zobrist = [[[rng.getrandbits(64) for _ in range(3)]
                          for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    # 落点决策
    def get_move(self, game, refresh_callback=None):
        self.nodes_searched = 0
        # 保留跨步TT，限制大小防止内存膨胀
        if len(self.transposition_table) > 200000:
            self.transposition_table.clear()

        # 1. 静态开局库
        move = self._check_opening_book(game)
        if move:
            return move

        # 2. 学习型开局库
        move = self.learning.get_opening_response(game.history)
        if move and game.is_valid_move(move[0], move[1]):
            print(f"AI 学习开局应对: {move}")
            return move

        start = time.time()
        move = self._search(game, refresh_callback)
        elapsed = time.time() - start
        stats = self.learning.get_stats()
        print(f"AI 搜索: 深度={self.max_depth}, 节点={self.nodes_searched}, "
              f"耗时={elapsed:.2f}s, 适应等级={stats.get('level', 0)}")
        return move

    def record_game_result(self, game, difficulty, player_first):
        """对局结束后记录学习数据"""
        self.learning.record_game(game, difficulty, player_first)

    # 静态开局库
    def _check_opening_book(self, game):
        move_count = game.get_move_count()
        if move_count == 0:
            return OPENING_BOOK.get(())
        if move_count == 1 or move_count > 4:
            return None
        key = tuple(game.history[i][:2] for i in range(len(game.history)))
        return OPENING_BOOK.get(key)

    # 算法搜索
    def _search(self, game, refresh_callback=None):
        best_move = None
        best_score = -float("inf")

        # 生成候选点
        original_board = [row[:] for row in game.board]
        candidates = self._get_candidate_moves(game.board)
        base_hash = self._board_hash(game.board)

        for i, (row, col) in enumerate(candidates):
            # 模拟落子
            game.board[row][col] = self.ai_color

            # 递归评估（Minimax + α-β剪枝）
            child_hash = base_hash ^ self._zobrist[row][col][self.ai_color]
            score = self._minimax(game, self.max_depth - 1, -float("inf"), float("inf"), False, child_hash)
            game.board[row][col] = EMPTY

            # 寻找最佳走法
            if score > best_score:
                best_score = score
                best_move = (row, col)
            # 每处理完一个候选点，刷新UI保持窗口响应
            if refresh_callback and (i + 1) % 3 == 0:
                refresh_callback()

        for r in range(BOARD_SIZE):
            game.board[r] = original_board[r]

        return best_move
    
    def _minimax_simple(self, game, depth, alpha, beta, is_max):
        """简化版的 minimax，只使用棋盘状态"""
        self.nodes_searched += 1

        if depth == 0:
            return self._evaluate(game.board)

        candidates = self._get_candidate_moves(game.board)
        if not candidates:
            return self._evaluate(game.board)

        if is_max:
            max_score = -float("inf")
            for row, col in candidates:
                game.board[row][col] = self.ai_color
                win = self._check_five(game.board, row, col, self.ai_color)
                if win:
                    game.board[row][col] = EMPTY
                    return SCORE_FIVE
                score = self._minimax_simple(game, depth - 1, alpha, beta, False)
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
                win = self._check_five(game.board, row, col, self.human_color)
                if win:
                    game.board[row][col] = EMPTY
                    return -SCORE_FIVE
                score = self._minimax_simple(game, depth - 1, alpha, beta, True)
                game.board[row][col] = EMPTY
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:
                    break
            return min_score

    def _minimax(self, game, depth, alpha, beta, is_max, board_hash):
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
            score = self._evaluate(game.board)
            self._store_tt(board_hash, depth, score, 0)
            return score

        candidates = self._get_candidate_moves(game.board)
        if not candidates:
            return self._evaluate(game.board)

        if is_max:  # AI回合：最大化得分
            max_score = -float("inf")
            for row, col in candidates:
                game.board[row][col] = self.ai_color
                new_hash = board_hash ^ self._zobrist[row][col][self.ai_color]
                win = self._check_five(game.board, row, col, self.ai_color)

                # 五连检测（立即返回）
                if win:
                    game.board[row][col] = EMPTY
                    self._store_tt(board_hash, depth, SCORE_FIVE, 0)
                    return SCORE_FIVE
                score = self._minimax(game, depth - 1, alpha, beta, False, new_hash)
                game.board[row][col] = EMPTY
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                if beta <= alpha:
                    break
            self._store_tt(board_hash, depth, max_score, 1 if max_score >= beta else 0)
            return max_score
        else:   # 玩家回合：最小化得分
            min_score = float("inf")
            for row, col in candidates:
                game.board[row][col] = self.human_color
                new_hash = board_hash ^ self._zobrist[row][col][self.human_color]
                win = self._check_five(game.board, row, col, self.human_color)
                if win:
                    game.board[row][col] = EMPTY
                    self._store_tt(board_hash, depth, -SCORE_FIVE, 0)
                    return -SCORE_FIVE
                score = self._minimax(game, depth - 1, alpha, beta, True, new_hash)
                game.board[row][col] = EMPTY
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:
                    break
            self._store_tt(board_hash, depth, min_score, -1 if min_score <= alpha else 0)
            return min_score

    def _check_five(self, board, row, col, player):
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

    def _store_tt(self, key, depth, score, flag):
        if key not in self.transposition_table or self.transposition_table[key][0] < depth:
            self.transposition_table[key] = (depth, score, flag)

    def _board_hash(self, board):
        h = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] != EMPTY:
                    h ^= self._zobrist[r][c][board[r][c]]
        return h

    def _get_candidate_moves(self, board):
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

        if self.use_sort:
            scored = []
            temp_board = [row[:] for row in board]
            for r, c in candidates:
                temp_board[r][c] = self.ai_color
                score_ai = self._evaluate_point_fast(temp_board, r, c, self.ai_color)
                temp_board[r][c] = self.human_color
                score_human = self._evaluate_point_fast(temp_board, r, c, self.human_color)
                temp_board[r][c] = EMPTY
                scored.append((r, c, score_ai + score_human))
            scored.sort(key=lambda x: x[2], reverse=True)
            return [(r, c) for r, c, _ in scored[:self.max_candidates]]
        return list(candidates)

    def _evaluate_point(self, board, row, col, player):
        score = 0
        for dr, dc in DIRECTIONS:
            line = self._get_line(board, row, col, dr, dc, player)
            score += self._score_line(line)
        return score

    def _evaluate(self, board):
        ai_score = 0
        human_score = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] == self.ai_color:
                    ai_score += self._evaluate_point_fast(board, r, c, self.ai_color)
                    # 成功经验奖励
                    ai_score += self.learning.get_win_bonus(board, r, c)
                elif board[r][c] == self.human_color:
                    human_score += self._evaluate_point_fast(board, r, c, self.human_color)
                    # 失败教训惩罚
                    human_score -= self.learning.get_loss_penalty(board, r, c)

        adapt = self.learning.data.get("adapt_level", 0)
        result = ai_score - human_score * (1.1 + adapt * 0.05)

        # 玩家习惯方向加权
        habit_dir = self.learning.get_player_habit_direction()
        if habit_dir:
            result += self._evaluate_habit_threat(board, habit_dir)

        return result

    def _evaluate_habit_threat(self, board, habit_dir):
        """根据玩家习惯方向评估威胁并加权"""
        dir_map = {"h": (0, 1), "v": (1, 0), "d1": (1, 1), "d2": (1, -1)}
        dr, dc = dir_map.get(habit_dir, (0, 1))
        bonus = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] == self.human_color:
                    count = 1
                    for i in range(1, 5):
                        nr, nc = r + dr * i, c + dc * i
                        if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and board[nr][nc] == self.human_color:
                            count += 1
                        else:
                            break
                    if count >= 3:
                        bonus -= count * 150
        return bonus

    def _get_line(self, board, row, col, dr, dc, player):
        line = [player]
        for i in range(1, 5):
            r, c = row + dr * i, col + dc * i
            if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                line.append(board[r][c])
            else:
                break
        for i in range(1, 5):
            r, c = row - dr * i, col - dc * i
            if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                line.insert(0, board[r][c])
            else:
                break
        return line

    def _score_line(self, line):
        score = 0
        n = len(line)
        i = 0
        while i < n:
            if line[i] == EMPTY:
                i += 1
                continue
            player = line[i]
            count = 0
            j = i
            while j < n and line[j] == player:
                count += 1
                j += 1

            left_open = (i > 0 and line[i - 1] == EMPTY)
            right_open = (j < n and line[j] == EMPTY)

            if count >= 5:
                score += SCORE_FIVE
            elif count == 4:
                if left_open and right_open:
                    score += SCORE_FOUR_LIVE
                elif left_open or right_open:
                    score += SCORE_FOUR_RUSH
            elif count == 3:
                if left_open and right_open:
                    score += SCORE_THREE_LIVE
                elif left_open or right_open:
                    score += SCORE_THREE_SLEEP
            elif count == 2:
                if left_open and right_open:
                    score += SCORE_TWO_LIVE
                elif left_open or right_open:
                    score += SCORE_TWO_SLEEP

            i = j
        return score

    def _evaluate_point_fast(self, board, row, col, player):
        """快速版估值：避免 list 创建，直接在固定数组上计分"""
        score = 0
        for dr, dc in DIRECTIONS:
            # 收集方向上的棋子到固定数组
            n = 0
            cells = [0] * 9
            cells[n] = player
            n += 1
            for i in range(1, 5):
                r, c = row + dr * i, col + dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                    cells[n] = board[r][c]
                    n += 1
                else:
                    break
            right_end = n
            for i in range(1, 5):
                r, c = row - dr * i, col - dc * i
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                    # 需要在前面插入，用临时空间
                    cells[n] = board[r][c]
                    n += 1
                else:
                    break
            # 重建为从左到右的顺序
            left_count = n - right_end
            line = [0] * n
            for k in range(left_count):
                line[k] = cells[right_end + left_count - 1 - k]
            for k in range(right_end):
                line[left_count + k] = cells[k]
            # 计分
            i = 0
            while i < n:
                if line[i] == EMPTY:
                    i += 1
                    continue
                p = line[i]
                count = 0
                j = i
                while j < n and line[j] == p:
                    count += 1
                    j += 1
                left_open = (i > 0 and line[i - 1] == EMPTY)
                right_open = (j < n and line[j] == EMPTY)
                if count >= 5:
                    score += SCORE_FIVE
                elif count == 4:
                    if left_open and right_open:
                        score += SCORE_FOUR_LIVE
                    elif left_open or right_open:
                        score += SCORE_FOUR_RUSH
                elif count == 3:
                    if left_open and right_open:
                        score += SCORE_THREE_LIVE
                    elif left_open or right_open:
                        score += SCORE_THREE_SLEEP
                elif count == 2:
                    if left_open and right_open:
                        score += SCORE_TWO_LIVE
                    elif left_open or right_open:
                        score += SCORE_TWO_SLEEP
                i = j
        return score

    def get_hint(self, game, refresh_callback=None):
        return self._search(game, refresh_callback)
