"""AI估值函数模块：棋型识别与评分"""
from constants import (
    BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS,
    SCORE_FIVE, SCORE_FOUR_LIVE, SCORE_FOUR_RUSH,
    SCORE_THREE_LIVE, SCORE_THREE_SLEEP,
    SCORE_TWO_LIVE, SCORE_TWO_SLEEP,
)


class Evaluation:
    """估值函数类：负责棋型识别和局面评分"""

    def __init__(self, ai_color, human_color, learning):
        self.ai_color = ai_color
        self.human_color = human_color
        self.learning = learning

    def evaluate(self, board):
        """全局局面估值"""
        ai_score = 0
        human_score = 0
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] == self.ai_color:
                    ai_score += self.evaluate_point_fast(board, r, c, self.ai_color)
                    # 成功经验奖励
                    ai_score += self.learning.get_win_bonus(board, r, c)
                elif board[r][c] == self.human_color:
                    human_score += self.evaluate_point_fast(board, r, c, self.human_color)
                    # 失败教训惩罚
                    human_score -= self.learning.get_loss_penalty(board, r, c)

        # 自适应难度调整
        adapt = self.learning.data.get("adapt_level", 0)
        result = ai_score - human_score * (1.1 + adapt * 0.05)

        # 玩家习惯方向加权
        habit_dir = self.learning.get_player_habit_direction()
        if habit_dir:
            result += self.evaluate_habit_threat(board, habit_dir)

        return result

    def evaluate_habit_threat(self, board, habit_dir):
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

    def evaluate_point(self, board, row, col, player):
        """单点估值（标准版）"""
        score = 0
        for dr, dc in DIRECTIONS:
            line = self.get_line(board, row, col, dr, dc, player)
            score += self.score_line(line)
        return score

    def evaluate_point_fast(self, board, row, col, player):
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

    def get_line(self, board, row, col, dr, dc, player):
        """获取某方向上的棋子序列"""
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

    def score_line(self, line):
        """棋型评分"""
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