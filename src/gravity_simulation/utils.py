from random import randint
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gravity_simulation.types import Color


def random_color() -> Color:
    return randint(20, 235), randint(20, 235), randint(20, 235)
