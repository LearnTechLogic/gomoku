import pygame
from constants import (
    BOARD_SIZE, CELL_SIZE, MARGIN, BOARD_WIDTH, SIDEBAR_WIDTH,
    WINDOW_WIDTH, WINDOW_HEIGHT, EMPTY, BLACK, WHITE,
    COLOR_BG, COLOR_LINE, COLOR_BLACK, COLOR_WHITE,
    COLOR_HIGHLIGHT, COLOR_HINT, COLOR_WIN_LINE, COLOR_SIDEBAR,
    COLOR_TEXT, COLOR_TEXT_DIM, COLOR_BUTTON, COLOR_BUTTON_HOVER,
    COLOR_TITLE, COLOR_SELECTED, COLOR_DARK_BG, COLOR_PANEL,
    COLOR_ACCENT, DIFFICULTY,
)


class GUI:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("五子棋 AI 对战平台")
        self.font = pygame.font.SysFont("microsoftyahei", 24)
        self.font_small = pygame.font.SysFont("microsoftyahei", 18)
        self.font_mid = pygame.font.SysFont("microsoftyahei", 30)
        self.font_large = pygame.font.SysFont("microsoftyahei", 48)
        self.font_title = pygame.font.SysFont("microsoftyahei", 72)
        self.clock = pygame.time.Clock()

    # ── 棋盘绘制 ──

    def draw_board(self, game, hint_pos=None, last_move=None, ai_stats=None, replay_mode=False, human_color=BLACK):
        self.screen.fill(COLOR_BG)
        self._draw_grid()
        self._draw_pieces(game, last_move, hint_pos)
        self._draw_sidebar(game, ai_stats, replay_mode, human_color)
        pygame.display.flip()

    def _draw_grid(self):
        for i in range(BOARD_SIZE):
            x = MARGIN + i * CELL_SIZE
            y = MARGIN + i * CELL_SIZE
            end = MARGIN + CELL_SIZE * (BOARD_SIZE - 1)
            pygame.draw.line(self.screen, COLOR_LINE, (MARGIN, y), (end, y), 1)
            pygame.draw.line(self.screen, COLOR_LINE, (x, MARGIN), (x, end), 1)
        for r, c in [(3, 3), (3, 11), (7, 7), (11, 3), (11, 11)]:
            pygame.draw.circle(self.screen, COLOR_LINE,
                               (MARGIN + c * CELL_SIZE, MARGIN + r * CELL_SIZE), 4)
        for i in range(BOARD_SIZE):
            self.screen.blit(self.font_small.render(str(i + 1), True, COLOR_LINE),
                             (MARGIN + i * CELL_SIZE - 5, MARGIN - 25))
            self.screen.blit(self.font_small.render(chr(65 + i), True, COLOR_LINE),
                             (MARGIN - 25, MARGIN + i * CELL_SIZE - 8))

    def _draw_pieces(self, game, last_move=None, hint_pos=None):
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if game.board[r][c] != EMPTY:
                    x, y = MARGIN + c * CELL_SIZE, MARGIN + r * CELL_SIZE
                    color = COLOR_BLACK if game.board[r][c] == BLACK else COLOR_WHITE
                    pygame.draw.circle(self.screen, color, (x, y), CELL_SIZE // 2 - 2)
                    if game.board[r][c] == WHITE:
                        pygame.draw.circle(self.screen, COLOR_BLACK, (x, y), CELL_SIZE // 2 - 2, 1)

        # 五连珠高亮
        if game.win_line:
            for r, c in game.win_line:
                x, y = MARGIN + c * CELL_SIZE, MARGIN + r * CELL_SIZE
                pygame.draw.circle(self.screen, COLOR_WIN_LINE, (x, y), CELL_SIZE // 2 + 2, 3)

        if last_move:
            r, c = last_move
            pygame.draw.circle(self.screen, COLOR_HIGHLIGHT,
                               (MARGIN + c * CELL_SIZE, MARGIN + r * CELL_SIZE), 6)

        if hint_pos:
            r, c = hint_pos
            pygame.draw.circle(self.screen, COLOR_HINT,
                               (MARGIN + c * CELL_SIZE, MARGIN + r * CELL_SIZE), CELL_SIZE // 2 - 2, 3)

    def _draw_sidebar(self, game, ai_stats=None, replay_mode=False, human_color=BLACK):
        sx = BOARD_WIDTH
        pygame.draw.rect(self.screen, COLOR_SIDEBAR, (sx, 0, SIDEBAR_WIDTH, WINDOW_HEIGHT))

        ai_color = WHITE if human_color == BLACK else BLACK
        if game.game_over:
            if game.winner == human_color:
                turn_text = "玩家胜利!"
            elif game.winner == ai_color:
                turn_text = "AI 胜利!"
            else:
                turn_text = "平局!"
        elif replay_mode:
            turn_text = "回放中..."
        elif game.current_player == human_color:
            turn_text = "玩家回合"
        else:
            turn_text = "AI 思考中..."

        self.screen.blit(self.font.render(turn_text, True, COLOR_TEXT), (sx + 20, 30))
        self.screen.blit(self.font_small.render(f"手数: {game.get_move_count()}", True, COLOR_TEXT), (sx + 20, 80))

        # AI学习信息
        if ai_stats and ai_stats.get("total", 0) > 0:
            self.screen.blit(self.font_small.render("--- AI 学习 ---", True, COLOR_ACCENT), (sx + 20, 105))
            level = ai_stats.get("level", 0)
            level_text = f"适应等级: {level:+d}"
            self.screen.blit(self.font_small.render(level_text, True, COLOR_TEXT), (sx + 20, 125))
            rate = ai_stats.get("ai_rate", 0)
            self.screen.blit(self.font_small.render(f"AI胜率: {rate:.0%}", True, COLOR_TEXT), (sx + 20, 145))
            self.screen.blit(self.font_small.render(f"已学习: {ai_stats.get('lessons', 0)}条", True, COLOR_TEXT_DIM), (sx + 20, 165))

        self.buttons = {}
        by = 195
        bw, bh = SIDEBAR_WIDTH - 40, 40
        for key, text in [("undo", "悔棋"), ("hint", "提示"), ("restart", "重新开始")]:
            rect = pygame.Rect(sx + 20, by, bw, bh)
            self.buttons[key] = rect
            hover = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(self.screen, COLOR_BUTTON_HOVER if hover else COLOR_BUTTON, rect, border_radius=5)
            lbl = self.font_small.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))
            by += 55

    def get_board_pos(self, mouse_pos):
        x, y = mouse_pos
        col = round((x - MARGIN) / CELL_SIZE)
        row = round((y - MARGIN) / CELL_SIZE)
        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
            bx, by = MARGIN + col * CELL_SIZE, MARGIN + row * CELL_SIZE
            if abs(x - bx) <= CELL_SIZE // 2 and abs(y - by) <= CELL_SIZE // 2:
                return row, col
        return None

    def check_button_click(self, mouse_pos):
        for key, rect in self.buttons.items():
            if rect.collidepoint(mouse_pos):
                return key
        return None

    # ── 主菜单 ──

    def draw_main_menu(self):
        self.screen.fill(COLOR_DARK_BG)
        buttons = {}
        cx = WINDOW_WIDTH // 2

        # 标题
        t1 = self.font_title.render("五子棋", True, COLOR_TITLE)
        t2 = self.font_mid.render("AI 对战平台", True, COLOR_ACCENT)
        self.screen.blit(t1, (cx - t1.get_width() // 2, 80))
        self.screen.blit(t2, (cx - t2.get_width() // 2, 165))

        # 分隔线
        pygame.draw.line(self.screen, COLOR_ACCENT, (cx - 120, 210), (cx + 120, 210), 2)

        # 两个主按钮
        bw, bh = 260, 60
        mouse = pygame.mouse.get_pos()
        for key, text, yoff in [("play", "开始游戏", 270), ("history", "历史记录", 355)]:
            rect = pygame.Rect(cx - bw // 2, yoff, bw, bh)
            buttons[key] = rect
            hover = rect.collidepoint(mouse)
            color = COLOR_ACCENT if hover else COLOR_PANEL
            pygame.draw.rect(self.screen, color, rect, border_radius=12)
            pygame.draw.rect(self.screen, COLOR_TEXT, rect, 2, border_radius=12)
            lbl = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))

        # 底部提示
        tip = self.font_small.render("玩家 vs AI  |  Minimax + αβ 剪枝", True, COLOR_TEXT_DIM)
        self.screen.blit(tip, (cx - tip.get_width() // 2, WINDOW_HEIGHT - 50))

        pygame.display.flip()
        return buttons

    # ── 设置菜单 ──

    def draw_settings_menu(self, selected_diff="medium", player_first=True):
        self.screen.fill(COLOR_DARK_BG)
        buttons = {}
        cx = WINDOW_WIDTH // 2
        bw, bh = 200, 45
        mouse = pygame.mouse.get_pos()

        # 标题
        t = self.font_large.render("游戏设置", True, COLOR_TITLE)
        self.screen.blit(t, (cx - t.get_width() // 2, 40))

        # 难度选择
        y = 150
        self.screen.blit(self.font.render("选择难度", True, COLOR_ACCENT), (cx - 50, y))
        y += 45
        for key, text in [("easy", "简单"), ("medium", "中等"), ("hard", "困难")]:
            rect = pygame.Rect(cx - bw // 2, y, bw, bh)
            buttons[f"diff_{key}"] = rect
            sel = key == selected_diff
            color = COLOR_SELECTED if sel else (COLOR_BUTTON_HOVER if rect.collidepoint(mouse) else COLOR_BUTTON)
            pygame.draw.rect(self.screen, color, rect, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_TEXT, rect, 2, border_radius=8)
            lbl = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))
            y += 55

        # 先手选择
        y += 20
        self.screen.blit(self.font.render("选择先手", True, COLOR_ACCENT), (cx - 50, y))
        y += 45
        for key, text, is_sel in [("player_first", "玩家先手", player_first),
                                   ("ai_first", "AI 先手", not player_first)]:
            rect = pygame.Rect(cx - bw // 2, y, bw, bh)
            buttons[key] = rect
            color = COLOR_SELECTED if is_sel else (COLOR_BUTTON_HOVER if rect.collidepoint(mouse) else COLOR_BUTTON)
            pygame.draw.rect(self.screen, color, rect, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_TEXT, rect, 2, border_radius=8)
            lbl = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))
            y += 55

        # 底部按钮
        y += 30
        for key, text, xoff in [("back", "返回", cx - bw - 15), ("start", "开始对局", cx + 15)]:
            rect = pygame.Rect(xoff, y, bw, bh + 5)
            buttons[key] = rect
            is_primary = key == "start"
            color = COLOR_ACCENT if (is_primary and rect.collidepoint(mouse)) else \
                    (COLOR_BUTTON_HOVER if rect.collidepoint(mouse) else (COLOR_PANEL if is_primary else COLOR_BUTTON))
            pygame.draw.rect(self.screen, color, rect, border_radius=10)
            border_c = COLOR_TITLE if is_primary else COLOR_TEXT
            pygame.draw.rect(self.screen, border_c, rect, 2, border_radius=10)
            lbl = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))

        pygame.display.flip()
        return buttons

    # ── 历史记录 ──

    def draw_history(self, records, selected_idx=0, view_board=None, view_step=None):
        self.screen.fill(COLOR_DARK_BG)
        buttons = {}
        mouse = pygame.mouse.get_pos()

        # 顶部栏：返回按钮 + 标题
        back_rect = pygame.Rect(15, 12, 70, 32)
        buttons["back"] = back_rect
        pygame.draw.rect(self.screen, COLOR_BUTTON_HOVER if back_rect.collidepoint(mouse) else COLOR_BUTTON,
                         back_rect, border_radius=6)
        lbl = self.font_small.render("返回", True, COLOR_TEXT)
        self.screen.blit(lbl, (back_rect.centerx - lbl.get_width() // 2,
                               back_rect.centery - lbl.get_height() // 2))
        t = self.font.render("历史记录", True, COLOR_TITLE)
        self.screen.blit(t, (WINDOW_WIDTH // 2 - t.get_width() // 2, 14))

        if not records:
            tip = self.font.render("暂无历史记录", True, COLOR_TEXT_DIM)
            self.screen.blit(tip, (WINDOW_WIDTH // 2 - tip.get_width() // 2, WINDOW_HEIGHT // 2))
            pygame.display.flip()
            return buttons

        # 左侧列表
        list_x, list_y = 10, 55
        list_w = 240
        list_h = WINDOW_HEIGHT - list_y - 10
        pygame.draw.rect(self.screen, COLOR_PANEL, (list_x, list_y, list_w, list_h), border_radius=8)

        self._history_list_rects = {}
        for i, rec in enumerate(records):
            iy = list_y + 8 + i * 52
            if iy + 48 > list_y + list_h - 5:
                break
            item_rect = pygame.Rect(list_x + 6, iy, list_w - 12, 46)
            self._history_list_rects[i] = item_rect

            sel = i == selected_idx
            color = COLOR_ACCENT if sel else (COLOR_BUTTON_HOVER if item_rect.collidepoint(mouse) else COLOR_PANEL)
            pygame.draw.rect(self.screen, color, item_rect, border_radius=6)

            diff_name = DIFFICULTY.get(rec.get("difficulty", "medium"), {}).get("name", "中等")
            player_first = rec.get("player_first", True)
            if player_first:
                winner_map = {1: "玩家胜", 2: "AI胜", 0: "平局"}
            else:
                winner_map = {1: "AI胜", 2: "玩家胜", 0: "平局"}
            w = rec.get("winner")
            if w is None:
                w_text = "?"
            elif isinstance(w, int):
                w_text = winner_map.get(w, "?")
            else:
                w_text = str(w)
            date_str = rec.get("date", "")

            line1 = self.font_small.render(f"#{i + 1}  {diff_name}  {w_text}", True, COLOR_TEXT)
            line2 = self.font_small.render(f"{date_str}  {rec.get('move_count', 0)}手", True, COLOR_TEXT_DIM)
            self.screen.blit(line1, (item_rect.x + 6, item_rect.y + 4))
            self.screen.blit(line2, (item_rect.x + 6, item_rect.y + 24))

        # 右侧预览区
        preview_x = list_x + list_w + 10
        preview_w = WINDOW_WIDTH - preview_x - 10
        preview_h = list_h
        pygame.draw.rect(self.screen, COLOR_PANEL, (preview_x, list_y, preview_w, preview_h), border_radius=8)

        if view_board is not None and 0 <= selected_idx < len(records):
            rec = records[selected_idx]
            total = rec.get("move_count", 0)

            # 步数信息
            if view_step is not None:
                step_text = f"第 {view_step}/{total} 手"
            else:
                step_text = f"共 {total} 手 (最终)"
            st = self.font_small.render(step_text, True, COLOR_TEXT)
            self.screen.blit(st, (preview_x + 10, list_y + 8))

            # 棋盘预览（留出上下空间给信息和按钮）
            board_y = list_y + 30
            board_h = preview_h - 80
            self._draw_preview_board(view_board, preview_x, board_y, preview_w, board_h)

            # 底部导航按钮（水平均匀分布）
            nav_y = list_y + preview_h - 42
            nav_bw = 50
            gap = 10
            total_btn_w = nav_bw * 4 + gap * 3
            nav_start_x = preview_x + (preview_w - total_btn_w) // 2

            for idx, (key, text) in enumerate([("prev", "<"), ("next", ">"),
                                                ("play_replay", "回放"), ("del", "删除")]):
                nx = nav_start_x + idx * (nav_bw + gap)
                nr = pygame.Rect(nx, nav_y, nav_bw, 30)
                buttons[key] = nr
                pygame.draw.rect(self.screen, COLOR_BUTTON_HOVER if nr.collidepoint(mouse) else COLOR_BUTTON,
                                 nr, border_radius=5)
                nl = self.font_small.render(text, True, COLOR_TEXT)
                self.screen.blit(nl, (nr.centerx - nl.get_width() // 2, nr.centery - nl.get_height() // 2))

        pygame.display.flip()
        return buttons

    def _draw_preview_board(self, board, px, py, pw, ph):
        """在指定区域内绘制缩放棋盘"""
        scale = min((pw - 20) / BOARD_SIZE, (ph - 10) / BOARD_SIZE)
        if scale < 4:
            return
        ox = px + pw // 2 - int(scale * BOARD_SIZE) // 2
        oy = py + 5

        # 棋盘线
        for i in range(BOARD_SIZE):
            x = ox + int(i * scale + scale / 2)
            y = oy + int(i * scale + scale / 2)
            end_x = ox + int((BOARD_SIZE - 1) * scale + scale / 2)
            end_y = oy + int((BOARD_SIZE - 1) * scale + scale / 2)
            pygame.draw.line(self.screen, COLOR_LINE, (ox + int(scale / 2), y), (end_x, y), 1)
            pygame.draw.line(self.screen, COLOR_LINE, (x, oy + int(scale / 2)), (x, end_y), 1)

        # 棋子
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if board[r][c] != EMPTY:
                    x = ox + int(c * scale + scale / 2)
                    y = oy + int(r * scale + scale / 2)
                    radius = max(2, int(scale / 2) - 1)
                    color = COLOR_BLACK if board[r][c] == BLACK else COLOR_WHITE
                    pygame.draw.circle(self.screen, color, (x, y), radius)
                    if board[r][c] == WHITE and radius > 3:
                        pygame.draw.circle(self.screen, COLOR_BLACK, (x, y), radius, 1)

    def get_history_item_click(self, mouse_pos):
        if not hasattr(self, '_history_list_rects'):
            return None
        for idx, rect in self._history_list_rects.items():
            if rect.collidepoint(mouse_pos):
                return idx
        return None

    # ── 游戏结束 ──

    def draw_game_over(self, winner, human_color=BLACK):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))

        ai_color = WHITE if human_color == BLACK else BLACK
        if winner == human_color:
            text = "玩家胜利!"
        elif winner == ai_color:
            text = "AI 胜利!"
        else:
            text = "平局!"

        lbl = self.font_large.render(text, True, COLOR_TITLE)
        self.screen.blit(lbl, (WINDOW_WIDTH // 2 - lbl.get_width() // 2, WINDOW_HEIGHT // 2 - 60))

        buttons = {}
        bw, bh = 160, 45
        for key, text, dx in [("restart", "重新开始", -bw - 10), ("menu", "返回菜单", 10)]:
            rect = pygame.Rect(WINDOW_WIDTH // 2 + dx, WINDOW_HEIGHT // 2 + 20, bw, bh)
            buttons[key] = rect
            hover = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(self.screen, COLOR_BUTTON_HOVER if hover else COLOR_BUTTON, rect, border_radius=8)
            lbl = self.font.render(text, True, COLOR_TEXT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))

        pygame.display.flip()
        return buttons
