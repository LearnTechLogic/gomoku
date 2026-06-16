"""游戏流程模块：游戏主循环与结束处理"""
import pygame
from constants import BLACK, WHITE
from game import Game
from ai import AI
from storage import save_game


def run_game(gui, difficulty, player_first):
    """游戏主循环"""
    game = Game()
    ai_color = WHITE if player_first else BLACK
    human_color = BLACK if player_first else WHITE
    ai = AI(difficulty=difficulty, ai_color=ai_color)

    hint_pos = None
    last_move = None

    # AI先手处理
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
    """游戏结束处理"""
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