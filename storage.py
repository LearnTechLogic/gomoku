"""存储管理模块：对局记录的保存与加载"""
import os
import json
import datetime
from constants import SAVE_DIR, BOARD_SIZE, EMPTY


def ensure_save_dir():
    """确保存档目录存在"""
    os.makedirs(SAVE_DIR, exist_ok=True)


def save_game(game_data):
    """保存对局记录"""
    ensure_save_dir()
    now = datetime.datetime.now()
    ts = now.strftime("%Y%m%d_%H%M%S_%f")
    path = os.path.join(SAVE_DIR, f"game_{ts}.json")
    game_data["date"] = now.strftime("%Y-%m-%d %H:%M")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(game_data, f, ensure_ascii=False, indent=2)


def load_all_records():
    """加载所有对局记录"""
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
    """删除对局记录"""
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