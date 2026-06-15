import os
import json
import ast
from collections import defaultdict
from constants import BOARD_SIZE, EMPTY, BLACK, WHITE, DIRECTIONS, SAVE_DIR


class Learning:
    """AI学习模块：从对局中积累经验，逐步适应玩家风格。"""

    def __init__(self, ai_color=WHITE):
        self.ai_color = ai_color
        self.human_color = BLACK if ai_color == WHITE else WHITE
        self.data_path = os.path.join(SAVE_DIR, "learning.json")
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.data_path):
            try:
                with open(self.data_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {
            "total_games": 0,
            "ai_wins": 0,
            "human_wins": 0,
            "draws": 0,
            # 开局应对：{开局面板hash: {response_move: [win, total]}}
            "opening_responses": {},
            # 失败教训：[{pattern_key, move, weight}, ...]
            "loss_lessons": [],
            # 成功经验：[{pattern_key, move, weight}, ...]
            "win_lessons": [],
            # 玩家习惯：{方向: 落子次数}
            "player_habits": {"h": 0, "v": 0, "d1": 0, "d2": 0},
            # AI适应等级
            "adapt_level": 0,
        }

    def _save(self):
        os.makedirs(SAVE_DIR, exist_ok=True)
        with open(self.data_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    # 对局结束后进行学习
    def record_game(self, game, difficulty, player_first):
        """对局结束后记录学习数据"""
        self.data["total_games"] += 1
        if game.winner == self.ai_color:
            self.data["ai_wins"] += 1
        elif game.winner == self.human_color:
            self.data["human_wins"] += 1
        else:
            self.data["draws"] += 1

        moves = game.history
        if len(moves) >= 2:
            self._learn_opening(moves, game.winner)
        if game.winner == self.human_color:
            self._learn_from_loss(game)
        elif game.winner == self.ai_color:
            self._learn_from_win(game)

        self._learn_player_habits(moves)
        self._update_adapt_level()
        self._save()

    def _learn_opening(self, moves, winner):
        """学习开局应对：只记录AI走法的胜利积分"""
        end = min(4, len(moves))
        for i in range(1, end):
            # 只记录AI的走法响应
            if moves[i][2] != self.ai_color:
                continue
            prefix = tuple((m[0], m[1]) for m in moves[:i])
            response = (moves[i][0], moves[i][1])
            key = str(prefix)
            if key not in self.data["opening_responses"]:
                self.data["opening_responses"][key] = {}
            resp_key = str(response)
            if resp_key not in self.data["opening_responses"][key]:
                self.data["opening_responses"][key][resp_key] = [0, 0]
            self.data["opening_responses"][key][resp_key][1] += 1
            if winner == self.ai_color:
                self.data["opening_responses"][key][resp_key][0] += 1

    def _learn_from_loss(self, game):
        """从失败中学习：只记录最后几步的关键教训"""
        moves = game.history
        if len(moves) < 4:
            return

        total = len(moves)
        # 只记录最后10步中的AI走法（越近权重越高）
        start = max(0, total - 10)
        board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        for i, (r, c, p) in enumerate(moves):
            board[r][c] = p
            if i < start or p != self.ai_color:
                continue
            pattern = self._extract_pattern(board, r, c)
            # 距离结尾越近权重越高
            lesson = {
                "pattern": pattern,
                "move": [r, c],
                "weight": max(1, 10 - (total - 1 - i)),
            }
            self.data["loss_lessons"].append(lesson)

        self.data["loss_lessons"].sort(key=lambda x: x["weight"], reverse=True)
        self.data["loss_lessons"] = self.data["loss_lessons"][:200]

    def _learn_from_win(self, game):
        """从胜利中学习：只记录最后几步的关键经验"""
        moves = game.history
        if len(moves) < 4:
            return

        total = len(moves)
        start = max(0, total - 8)
        board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        for i, (r, c, p) in enumerate(moves):
            board[r][c] = p
            if i < start or p != self.ai_color:
                continue
            pattern = self._extract_pattern(board, r, c)
            lesson = {
                "pattern": pattern,
                "move": [r, c],
                "weight": max(1, 8 - (total - 1 - i)),
            }
            self.data["win_lessons"].append(lesson)

        self.data["win_lessons"].sort(key=lambda x: x["weight"], reverse=True)
        self.data["win_lessons"] = self.data["win_lessons"][:200]

    def _learn_player_habits(self, moves):
        """分析玩家的落子习惯（与玩家自己的上一步比较）"""
        last_human = None
        for r, c, p in moves:
            if p == self.human_color:
                if last_human is not None:
                    pr, pc = last_human
                    dr, dc = r - pr, c - pc
                    if dr == 0 and dc != 0:
                        self.data["player_habits"]["h"] += 1
                    elif dc == 0 and dr != 0:
                        self.data["player_habits"]["v"] += 1
                    elif dr == dc:
                        self.data["player_habits"]["d1"] += 1
                    elif dr == -dc:
                        self.data["player_habits"]["d2"] += 1
                last_human = (r, c)

    def _update_adapt_level(self):
        """根据胜率更新适应等级"""
        total = self.data["total_games"]
        if total < 3:
            self.data["adapt_level"] = 0
            return
        ai_rate = self.data["ai_wins"] / total
        if ai_rate > 0.7:
            self.data["adapt_level"] = min(5, self.data["adapt_level"] + 1)
        elif ai_rate < 0.3:
            self.data["adapt_level"] = max(-3, self.data["adapt_level"] - 1)

    def _extract_pattern(self, board, row, col, radius=3):
        """提取落子位置周围的棋型模式"""
        pattern = []
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                r, c = row + dr, col + dc
                if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE:
                    pattern.append(board[r][c])
                else:
                    pattern.append(-1)  # 边界
        return pattern

    def get_opening_response(self, history):
        """查询开局库中的最佳应对"""
        if len(history) >= 4 or len(history) == 0:
            return None
        prefix = tuple((m[0], m[1]) for m in history)
        key = str(prefix)
        if key not in self.data["opening_responses"]:
            return None

        responses = self.data["opening_responses"][key]
        best_move = None
        best_rate = -1
        for resp_key, (wins, total) in responses.items():
            if total >= 1:
                rate = wins / total
                if rate > best_rate:
                    best_rate = rate
                    resp = ast.literal_eval(resp_key)
                    best_move = (resp[0], resp[1])
        return best_move

    def get_loss_penalty(self, board, row, col):
        """根据历史失败教训计算惩罚分"""
        if not self.data["loss_lessons"]:
            return 0
        pattern = self._extract_pattern(board, row, col)
        penalty = 0
        for lesson in self.data["loss_lessons"][:50]:
            if lesson["move"] == [row, col]:
                similarity = self._pattern_similarity(pattern, lesson["pattern"])
                if similarity > 0.7:
                    penalty += int(lesson["weight"] * 100 * similarity)
        return penalty

    def get_win_bonus(self, board, row, col):
        """根据历史成功经验计算奖励分"""
        if not self.data["win_lessons"]:
            return 0
        pattern = self._extract_pattern(board, row, col)
        bonus = 0
        for lesson in self.data["win_lessons"][:50]:
            if lesson["move"] == [row, col]:
                similarity = self._pattern_similarity(pattern, lesson["pattern"])
                if similarity > 0.7:
                    bonus += int(lesson["weight"] * 80 * similarity)
        return bonus

    def _pattern_similarity(self, p1, p2):
        """计算两个棋型模式的相似度"""
        if len(p1) != len(p2):
            return 0
        match = sum(1 for a, b in zip(p1, p2) if a == b)
        return match / len(p1)

    def get_player_habit_direction(self):
        """返回玩家最习惯的落子方向"""
        habits = self.data["player_habits"]
        if not habits or max(habits.values()) == 0:
            return None
        return max(habits, key=habits.get)

    def get_stats(self):
        """返回学习统计信息"""
        total = self.data["total_games"]
        if total == 0:
            return {"total": 0, "ai_rate": 0, "level": 0}
        return {
            "total": total,
            "ai_wins": self.data["ai_wins"],
            "human_wins": self.data["human_wins"],
            "draws": self.data["draws"],
            "ai_rate": self.data["ai_wins"] / total,
            "level": self.data["adapt_level"],
            "lessons": len(self.data["loss_lessons"]) + len(self.data["win_lessons"]),
        }
