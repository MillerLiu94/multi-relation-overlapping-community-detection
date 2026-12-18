"""三類別人物的同步關係縮放、多輪固定點與一輪對照候選。"""
from .rounds import run_rounds
from .snapshot import build_snapshot, run_first_round

__all__ = ["build_snapshot", "run_first_round", "run_rounds"]
