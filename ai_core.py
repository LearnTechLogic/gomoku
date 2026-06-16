"""AI核心模块：决策入口与开局库"""
import time
from constants import DIFFICULTY, OPENING_BOOK, WHITE, BLACK
from learning import Learning
from ai_search import Search


class AI:
    """AI核心类：整合搜索和估值模块"""

    def __init__(self, difficulty="medium", ai_color=WHITE):
        self.difficulty = difficulty
        self.ai_color = ai_color
        self.human_color = BLACK if ai_color == WHITE else WHITE
        self.config = DIFFICULTY[difficulty]
        self.learning = Learning(ai_color)
        self.search = Search(ai_color, self.human_color, self.config, self.learning)

    def get_move(self, game, refresh_callback=None):
        """AI决策入口"""
        self.search.nodes_searched = 0

        # 限制置换表大小防止内存膨胀
        if len(self.search.transposition_table) > 200000:
            self.search.clear_tt()

        # 1. 静态开局库
        move = self._check_opening_book(game)
        if move:
            return move

        # 2. 学习型开局库
        move = self.learning.get_opening_response(game.history)
        if move and game.is_valid_move(move[0], move[1]):
            print(f"AI 学习开局应对: {move}")
            return move

        # 3. Minimax深度搜索
        start = time.time()
        move = self.search.search(game, refresh_callback)
        elapsed = time.time() - start
        stats = self.learning.get_stats()
        print(f"AI 搜索: 深度={self.search.max_depth}, 节点={self.search.nodes_searched}, "
              f"耗时={elapsed:.2f}s, 适应等级={stats.get('level', 0)}")
        return move

    def get_hint(self, game, refresh_callback=None):
        """获取提示落点"""
        return self.search.search(game, refresh_callback)

    def record_game_result(self, game, difficulty, player_first):
        """对局结束后记录学习数据"""
        self.learning.record_game(game, difficulty, player_first)

    def _check_opening_book(self, game):
        """检查静态开局库"""
        move_count = game.get_move_count()
        if move_count == 0:
            return OPENING_BOOK.get(())
        if move_count == 1 or move_count > 4:
            return None
        key = tuple(game.history[i][:2] for i in range(len(game.history)))
        return OPENING_BOOK.get(key)