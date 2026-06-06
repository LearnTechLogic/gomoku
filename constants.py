import os

# 棋盘配置
BOARD_SIZE = 15
CELL_SIZE = 40
MARGIN = 50
BOARD_WIDTH = CELL_SIZE * (BOARD_SIZE - 1) + MARGIN * 2

# 侧边栏宽度
SIDEBAR_WIDTH = 200
WINDOW_WIDTH = BOARD_WIDTH + SIDEBAR_WIDTH
WINDOW_HEIGHT = BOARD_WIDTH

# 存储路径
SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves")

# 棋子标记
EMPTY = 0
BLACK = 1  # 玩家（默认先手）
WHITE = 2  # AI

# 颜色
COLOR_BG = (220, 179, 92)
COLOR_LINE = (0, 0, 0)
COLOR_BLACK = (20, 20, 20)
COLOR_WHITE = (240, 240, 240)
COLOR_HIGHLIGHT = (255, 50, 50)
COLOR_HINT = (50, 200, 50)
COLOR_WIN_LINE = (255, 80, 80)
COLOR_SIDEBAR = (60, 60, 60)
COLOR_TEXT = (255, 255, 255)
COLOR_TEXT_DIM = (180, 180, 180)
COLOR_BUTTON = (80, 80, 80)
COLOR_BUTTON_HOVER = (110, 110, 110)
COLOR_BUTTON_TEXT = (255, 255, 255)
COLOR_TITLE = (255, 215, 0)
COLOR_SELECTED = (50, 150, 50)
COLOR_DARK_BG = (40, 40, 50)
COLOR_PANEL = (55, 55, 68)
COLOR_ACCENT = (100, 180, 255)

# 棋型分值
SCORE_FIVE = 100000
SCORE_FOUR_LIVE = 10000
SCORE_FOUR_RUSH = 5000
SCORE_THREE_LIVE = 2000
SCORE_THREE_SLEEP = 800
SCORE_TWO_LIVE = 200
SCORE_TWO_SLEEP = 50

# 难度配置
DIFFICULTY = {
    "easy": {"depth": 2, "name": "简单", "sort": False, "candidates": 50},
    "medium": {"depth": 4, "name": "中等", "sort": True, "candidates": 20},
    "hard": {"depth": 5, "name": "困难", "sort": True, "candidates": 15},
}

# 方向向量：水平、垂直、右下对角线、左下对角线
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]

# 开局库：天元开局及常见应法
OPENING_BOOK = {
    (): (7, 7),
    ((7, 7), (6, 6)): (8, 8),
    ((7, 7), (6, 7)): (8, 7),
    ((7, 7), (7, 6)): (7, 8),
    ((7, 7), (8, 8)): (6, 6),
    ((7, 7), (8, 7)): (6, 7),
    ((7, 7), (7, 8)): (7, 6),
    ((7, 7), (6, 8)): (8, 6),
    ((7, 7), (8, 6)): (6, 8),
    ((7, 7), (6, 6), (8, 8)): (6, 8),
    ((7, 7), (8, 8), (6, 6)): (8, 6),
    ((7, 7), (6, 7), (8, 7)): (7, 8),
    ((7, 7), (8, 7), (6, 7)): (7, 6),
}
