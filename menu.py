"""菜单模块：主菜单和设置菜单"""
import pygame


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
                    return "history"
        gui.clock.tick(60)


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