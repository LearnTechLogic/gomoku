"""五子棋 AI 对战平台 - 主入口"""
import pygame
from gui import GUI
from menu import run_main_menu
from history import run_history_viewer
from game_flow import run_game


def main():
    """程序主入口"""
    gui = GUI()

    while True:
        result = run_main_menu(gui)
        if result is None:
            break

        if result == "history":
            run_history_viewer(gui)
            continue

        difficulty, player_first = result
        game_result = run_game(gui, difficulty, player_first)
        if game_result == "quit":
            break

    pygame.quit()


if __name__ == "__main__":
    main()