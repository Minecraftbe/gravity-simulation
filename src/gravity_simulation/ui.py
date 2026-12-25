from typing import Any

from pygame.sprite import Sprite

from gravity_simulation.types import GroupOrGroups


class Button(Sprite):
    def __init__(self, *groups: GroupOrGroups[Any]) -> None:
        super().__init__(*groups)