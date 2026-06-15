import os
import json
import datetime
import pygame
from game import Game
from ai import AI
from gui import GUI
from constants import BLACK, WHITE, EMPTY, SAVE_DIR, BOARD_SIZE, DIFFICULTY, WINDOW_WIDTH, WINDOW_HEIGHT


# ── 存储管理 ──

def ensure_save_dir():
    os.makedirs(SAVE_DIR, exist_ok=True)


def save_game(game_data):
    ensure_save_dir()
    now = datetime.datetime.now()
    ts = now.strftime("%Y%m%d_%H%M%S_%f")
    path = os.path.join(SAVE_DIR, f"game_{ts}.json")
    game_data["date"] = now.strftime("%Y-%m-%d %H:%M")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(game_data, f, ensure_ascii=False, indent=2)


def load_all_records():
    ensure_save_dir()
    records = []
    for fname in sorted(os.listdir(SAVE_DIR), reverse=True):
        if fname.startswith("game_") and fname.endswith(".json"):
            path = os.path.join(SAVE_DIR, fname)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    rec = json.load(f)
                    rec["_file"] = fname
                    records.append(rec)
            except (json.JSONDecodeError, IOError):
                pass
    return records


def delete_record(rec):
    path = os.path.join(SAVE_DIR, rec.get("_file", ""))
    if os.path.exists(path):
        os.remove(path)


def build_board_from_moves(moves, up_to=None):
    """从落子记录重建棋盘状态，up_to=None表示全部"""
    board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    end = len(moves) if up_to is None else min(up_to, len(moves))
    for i in range(end):
        r, c, p = moves[i]
        board[r][c] = p
    return board


# ── 主菜单 ──

def run_main_menu(gui):
    """主菜单：开始游戏 / 历史记录"""
    while True:
        buttons = gui.draw_main_menu()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN:
                if buttons["play"].collidepoint(event.pos):
                    result = run_settings_menu(gui)
                    if result:
                        return result
                elif buttons["history"].collidepoint(event.pos):
                    run_history_viewer(gui)
        gui.clock.tick(60)


# ── 设置菜单 ──

def run_settings_menu(gui):
    """设置菜单：难度和先手选择"""
    selected_diff = "medium"
    player_first = True

    while True:
        buttons = gui.draw_settings_menu(selected_diff, player_first)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                for key, rect in buttons.items():
                    if rect.collidepoint(pos):
                        if key.startswith("diff_"):
                            selected_diff = key[5:]
                        elif key == "player_first":
                            player_first = True
                        elif key == "ai_first":
                            player_first = False
                        elif key == "start":
                            return selected_diff, player_first
                        elif key == "back":
                            return None
        gui.clock.tick(30)


# ── 历史记录查看器 ──

def run_history_viewer(gui):
    records = load_all_records()
    selected_idx = 0
    view_step = None  # None = 显示最终状态

    while True:
        # 构建预览棋盘
        view_board = None
        if records and 0 <= selected_idx < len(records):
            rec = records[selected_idx]
            moves = [tuple(m) for m in rec.get("moves", [])]
            if view_step is not None:
                view_board = build_board_from_moves(moves, view_step)
            else:
                view_board = build_board_from_moves(moves)

        buttons = gui.draw_history(records, selected_idx, view_board, view_step)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos

                # 返回
                if buttons.get("back") and buttons["back"].collidepoint(pos):
                    return

                # 列表点击
                item_idx = gui.get_history_item_click(pos)
                if item_idx is not None and 0 <= item_idx < len(records):
                    selected_idx = item_idx
                    view_step = None
                    continue

                # 导航按钮
                if records and 0 <= selected_idx < len(records):
                    rec = records[selected_idx]
                    total = rec.get("move_count", 0)

                    if buttons.get("prev") and buttons["prev"].collidepoint(pos):
                        if view_step is None:
                            view_step = max(1, total)
                        else:
                            view_step = max(1, view_step - 1)

                    elif buttons.get("next") and buttons["next"].collidepoint(pos):
                        if view_step is not None and view_step < total:
                            view_step += 1
                        else:
                            view_step = None  # 显示最终

                    elif buttons.get("play_replay") and buttons["play_replay"].collidepoint(pos):
                        run_replay(gui, rec)

                    elif buttons.get("del") and buttons["del"].collidepoint(pos):
                        delete_record(rec)
                        records = load_all_records()
                        if selected_idx >= len(records):
                            selected_idx = max(0, len(records) - 1)
                        view_step = None

        gui.clock.tick(30)


def run_replay(gui, rec):
    """自动回放对局"""
    moves = [tuple(m) for m in rec.get("moves", [])]
    if not moves:
        return

    human_color = BLACK if rec.get("player_first", True) else WHITE
    step = 0
    auto_play = True
    last_tick = pygame.time.get_ticks()

    while True:
        # 自动推进
        now = pygame.time.get_ticks()
        if auto_play and now - last_tick > 600:
            if step < len(moves):
                step += 1
                last_tick = now
            else:
                auto_play = False

        board = build_board_from_moves(moves, step)
        # 构造临时Game对象用于draw_board
        tmp_game = Game()
        tmp_game.board = board
        tmp_game.history = moves[:step]
        if step < len(moves):
            tmp_game.current_player = moves[step][2]
        if step > 0:
            last_r, last_c, _ = moves[step - 1]
            # 检查是否有人赢了
            tmp_game.board = board
            win = tmp_game.check_win(last_r, last_c)
            if win:
                tmp_game.game_over = True
                tmp_game.winner = moves[step - 1][2]
                tmp_game.win_line = win

        diff_name = DIFFICULTY.get(rec.get("difficulty", "medium"), {}).get("name", "中等")
        status = f"回放  {diff_name}  第{step}/{len(moves)}手"
        if step >= len(moves):
            status += "  [结束]"

        gui.draw_board(tmp_game, last_move=moves[step - 1][:2] if step > 0 else None, replay_mode=True, human_color=human_color)

        # 绘制状态栏
        pygame.draw.rect(gui.screen, (0, 0, 0), (0, WINDOW_HEIGHT - 35, WINDOW_WIDTH, 35))
        lbl = gui.font_small.render(status + "    空格:暂停/播放  ←→:步进  ESC:返回", True, (255, 255, 255))
        gui.screen.blit(lbl, (10, WINDOW_HEIGHT - 28))
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                elif event.key == pygame.K_SPACE:
                    auto_play = not auto_play
                    last_tick = pygame.time.get_ticks()
                elif event.key == pygame.K_LEFT:
                    step = max(0, step - 1)
                    auto_play = False
                elif event.key == pygame.K_RIGHT:
                    step = min(len(moves), step + 1)
                    auto_play = False

        gui.clock.tick(30)


# ── 游戏主循环 ──

def run_game(gui, difficulty, player_first):
    game = Game()
    ai_color = WHITE if player_first else BLACK
    human_color = BLACK if player_first else WHITE
    ai = AI(difficulty=difficulty, ai_color=ai_color)

    hint_pos = None
    last_move = None

    if not player_first:
        ai_move = ai.get_move(game)
        if ai_move:
            game.make_move(ai_move[0], ai_move[1], ai_color)
            last_move = ai_move

    def draw():
        ai_stats = ai.learning.get_stats()
        gui.draw_board(game, hint_pos=hint_pos, last_move=last_move, ai_stats=ai_stats, human_color=human_color)

    draw()
    while True:
        # 1) 游戏结束 → 退出
        if game.game_over:
            save_game(game.get_game_data(difficulty, player_first))
            ai.record_game_result(game, difficulty, player_first)
            result = run_game_over(gui, game, human_color)
            if result == "restart":
                return "restart"
            elif result == "menu":
                return "menu"
            return "quit"

        # 2) AI 回合
        if game.current_player == ai_color:
            draw()  # "AI思考中..."

            def ai_refresh():
                pygame.event.get()
                pygame.display.flip()
                gui.clock.tick(60)

            ai_move = ai.get_move(game, refresh_callback=ai_refresh)
            
            if ai_move:
                game.make_move(ai_move[0], ai_move[1], ai_color)
                last_move = ai_move
                hint_pos = None
            
            draw()  # AI落子后刷新，显示结果
            gui.clock.tick(30)
            continue  # 回到顶部检查 game_over

        # 3) 玩家回合：处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"

            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos

                btn = gui.check_button_click(pos)
                if btn == "undo":
                    if game.undo_two_moves():
                        last_move = game.history[-1][:2] if game.history else None
                        hint_pos = None
                        draw()
                    continue
                elif btn == "hint":
                    hint_pos = ai.get_hint(game, refresh_callback=lambda: (pygame.event.get(), gui.clock.tick(60)))
                    draw()
                    continue
                elif btn == "restart":
                    return "restart"

                # 玩家落子
                board_pos = gui.get_board_pos(pos)
                if board_pos:
                    row, col = board_pos
                    if game.make_move(row, col):
                        last_move = (row, col)
                        hint_pos = None
                        draw()  # 立即刷新

        gui.clock.tick(30)


def run_game_over(gui, game, human_color=BLACK):
    while True:
        buttons = gui.draw_game_over(game.winner, human_color)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                for key, rect in buttons.items():
                    if rect.collidepoint(pos):
                        if key == "restart":
                            return "restart"
                        elif key == "menu":
                            return "menu"
        gui.clock.tick(30)


# ── 入口 ──

def main():
    gui = GUI()

    while True:
        result = run_main_menu(gui)
        if result is None:
            break

        difficulty, player_first = result
        game_result = run_game(gui, difficulty, player_first)
        if game_result == "quit":
            break

    pygame.quit()


if __name__ == "__main__":
    main()
