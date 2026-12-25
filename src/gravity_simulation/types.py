from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pygame.sprite import AbstractGroup, Sprite

    type GroupOrGroups[T: Sprite = Any] = (
        AbstractGroup[T] | Iterable[GroupOrGroups[T]]
    )
    type Color = tuple[int, int, int]
