"""計測専用。envにこの完全修飾名を明示した場合だけ使用する。"""
from ASRCAISim1.core import Entity, Fighter
from src.terminal_score_probe import probed_environment_class
from .ASRCAISim1 import Environment as OriginalEnvironment

Environment = probed_environment_class(
    OriginalEnvironment, fighter_type=Fighter, weapon_from_json=Entity.from_json,
)
