import time
from constants import (
    BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS,
    SCORE_FIVE, SCORE_FOUR_LIVE, SCORE_FOUR_RUSH,
    SCORE_THREE_LIVE, SCORE_THREE_SLEEP,
    SCORE_TWO_LIVE, SCORE_TWO_SLEEP,
    DIFFICULTY, OPENING_BOOK,
)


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

    def get_move(self, game):
        self.nodes_searched = 0
        self.transposition_table.clear()

        # 开局库查询
        move = self._check_opening_book(game)
        if move:
            return move

        start = time.time()
        move = self._search(game)
        elapsed = time.time() - start
        print(f"AI 搜索完成: 深度={self.max_depth}, 节点={self.nodes_searched}, 耗时={elapsed:.2f}s")
        return move

    def _check_opening_book(self, game):
        move_count = game.get_move_count()
        if move_count == 0:
            return OPENING_BOOK.get(())
        if move_count > 4:
            return None
        key = tuple(game.history[i][:2] for i in range(len(game.history)))
        return OPENING_BOOK.get(key)

    def _search(self, game):
        best_move = None
        best_score = -float("inf")
        candidates = self._get_candidate_moves(game.board)

        for row, col in candidates:
            game.board[row][col] = self.ai_color
            score = self._minimax(game, self.max_depth - 1, -float("inf"), float("inf"), False)
            game.board[row][col] = EMPTY
            if score > best_score:
                best_score = score
                best_move = (row, col)

        return best_move

    def _minimax(self, game, depth, alpha, beta, is_max):
        self.nodes_searched += 1

        # 置换表查询
        board_key = self._board_hash(game.board)
        if board_key in self.transposition_table:
            tt_depth, tt_score, tt_flag = self.transposition_table[board_key]
            if tt_depth >= depth:
                if tt_flag == 0:
                    return tt_score
                elif tt_flag == 1 and tt_score >= beta:
                    return tt_score
                elif tt_flag == -1 and tt_score <= alpha:
                    return tt_score

        if depth == 0:
            score = self._evaluate(game.board)
            self._store_tt(board_key, depth, score, 0)
            return score

        candidates = self._get_candidate_moves(game.board)
        if not candidates:
            return self._evaluate(game.board)

        if is_max:
            max_score = -float("inf")
            for row, col in candidates:
                game.board[row][col] = self.ai_color
                if self._check_five(game.board, row, col, self.ai_color):
                    game.board[row][col] = EMPTY
                    self._store_tt(board_key, depth, SCORE_FIVE, 0)
                    return SCORE_FIVE
                score = self._minimax(game, depth - 1, alpha, beta, False)
                game.board[row][col] = EMPTY
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                if beta <= alpha:
                    break
            self._store_tt(board_key, depth, max_score, 1 if max_score >= beta else 0)
            return max_score
        else:
            min_score = float("inf")
            for row, col in candidates:
                game.board[row][col] = self.human_color
                if self._check_five(game.board, row, col, self.human_color):
                    game.board[row][col] = EMPTY
                    self._store_tt(board_key, depth, -SCORE_FIVE, 0)
                    return -SCORE_FIVE
                score = self._minimax(game, depth - 1, alpha, beta, True)
                game.board[row][col] = EMPTY
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:
                    break
            self._store_tt(board_key, depth, min_score, -1 if min_score <= alpha else 0)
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
        return tuple(tuple(row) for row in board)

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
            for r, c in candidates:
                board[r][c] = self.ai_color
                score_ai = self._evaluate_point(board, r, c, self.ai_color)
                board[r][c] = self.human_color
                score_human = self._evaluate_point(board, r, c, self.human_color)
                board[r][c] = EMPTY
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
                    ai_score += self._evaluate_point(board, r, c, self.ai_color)
                elif board[r][c] == self.human_color:
                    human_score += self._evaluate_point(board, r, c, self.human_color)
        return ai_score - human_score * 1.1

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

    def get_hint(self, game):
        move = self._search(game)
        return move
