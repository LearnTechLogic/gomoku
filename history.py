"""历史记录模块：对局查看与回放"""
import pygame
from constants import BLACK, WHITE, DIFFICULTY, WINDOW_WIDTH, WINDOW_HEIGHT
from storage import load_all_records, delete_record, build_board_from_moves
from game import Game


def run_history_viewer(gui):
    """历史记录查看器"""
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