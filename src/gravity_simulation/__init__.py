from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations
from typing import TYPE_CHECKING, Any, override

import pygame
from pygame import FRect, Vector2
from pygame.sprite import Group, Sprite

if TYPE_CHECKING:
    from pygame.sprite import AbstractGroup

    type _GroupOrGroups[T: Sprite = Any] = (
        AbstractGroup[T] | Iterable[_GroupOrGroups[T]]
    )

TICK_DT = 1 / 20
DENSITY = 2000  # kg/m^3
G = 0.000000000066743  # N·m²/kg²  0.000000000066743


def _calculate_radius(mass: int, density: int) -> int:
    volume = mass // density
    return round((volume // 4) ** (1 / 3))


class CelestialBody(Sprite):
    @dataclass(slots=True)
    class _Snapshot:
        pos: Vector2
        vol: Vector2

    def __init__(
        self,
        mass: int,
        center_x: float = 0,
        center_y: float = 0,
        initial_velocity: Vector2 = Vector2(),
        density: int = DENSITY,
        groups: _GroupOrGroups = (),
    ) -> None:
        super().__init__(*groups)
        self.mass: int = mass
        self.density: int = density
        self.radius: int = _calculate_radius(mass, density)
        diameter = self.radius * 2
        self.rect = FRect(
            center_x - self.radius, center_y - self.radius, diameter, diameter
        )
        self.velocity: Vector2 = initial_velocity
        self._snapshot: CelestialBody._Snapshot = CelestialBody._Snapshot(
            Vector2(center_x, center_y), initial_velocity.copy()
        )

    @override
    def update(self, other: CelestialBody, dt: float) -> None:
        gravity = (self.mass * other.mass * G) / (
            self._snapshot.pos - other._snapshot.pos
        )
        s_acc = gravity / self.mass
        o_acc = gravity / other.mass
        self.nonnull_rect.center += self._snapshot.vol * dt + (s_acc * dt**2) / 2
        other.nonnull_rect.center += other._snapshot.vol * dt + (o_acc * dt**2) / 2

    def update_snapshot(self) -> None:
        self._snapshot.pos.update(self.center_pos)
        self._snapshot.vol.update(self.velocity)

    def _merge(self, other: CelestialBody) -> None:
        self.mass += other.mass
        self.density = (self.density + other.density) // 2
        self.radius = _calculate_radius(self.mass, self.density)
        self.velocity += other.velocity
        other.kill()

    @staticmethod
    def merge(cb_1: CelestialBody, cb_2: CelestialBody):
        if cb_1.mass >= cb_2.mass:
            cb_1._merge(cb_2)
        else:
            cb_2._merge(cb_1)

    @property
    def nonnull_rect(self):
        assert isinstance(self.rect, FRect)
        return self.rect

    @property
    def center_pos(self):
        return self.nonnull_rect.center

    def collide_circle(self, other: CelestialBody):
        return (
            (self.nonnull_rect.centerx - other.nonnull_rect.centerx) ** 2
            + (self.nonnull_rect.centery - other.nonnull_rect.centery) ** 2
        ) < (self.radius + other.radius) ** 2


class CelestialBodyGroup(Group[CelestialBody]):
    @override
    def update(self, dt: float) -> None:
        for s1, s2 in combinations(self.sprites(), 2):
            s1.update(s2, dt)

        for s1, s2 in combinations(self.sprites(), 2):
            if not pygame.sprite.collide_rect(s1, s2) and not s1.collide_circle(s2):
                continue
            if not s1.alive() or not s2.alive():
                continue
            s1.update_snapshot()
            s2.update_snapshot()
            CelestialBody.merge(s1, s2)


def main() -> None:
    print("Hello from pvz-py!")

    # 初始化Pygame
    pygame.init()

    # 设置窗口大小
    size = (700, 500)
    screen = pygame.display.set_mode(size)
    clock = pygame.Clock()

    # 设置窗口标题
    pygame.display.set_caption("My Game")

    # 游戏循环
    done = False
    accumulator = 0
    # stride: float = 1  # sec/sec
    while not done:
        accumulator += clock.tick() / 1000
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                done = True

        while accumulator >= TICK_DT:
            # sim()
            if accumulator >= TICK_DT * 5:
                print(f"Can't keep up! Running {accumulator * 1000:.0f}ms behind")
                break
            accumulator -= TICK_DT

        # 填充窗口颜色
        screen.fill((0, 0, 0))
        # render()

        # 更新窗口
        pygame.display.update()


# 退出Pygame
