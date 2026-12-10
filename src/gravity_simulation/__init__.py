import math
from collections.abc import Iterable
from itertools import combinations
from random import randint
from typing import TYPE_CHECKING, Any, Literal, override

import numpy as np
import pygame
from numpy.typing import NDArray
from pygame import FRect, Surface, Vector2
from pygame.sprite import Group, Sprite

if TYPE_CHECKING:
    from pygame.sprite import AbstractGroup

    type _GroupOrGroups[T: Sprite = Any] = (
        AbstractGroup[T] | Iterable[_GroupOrGroups[T]]
    )

type _Segments = np.ndarray[tuple[int, Literal[2], Literal[2]], np.dtype[np.float64]]
type _Segment = np.ndarray[tuple[Literal[2], Literal[2]], np.dtype[np.float64]]
type _Color = tuple[int, int, int]

TPS = 20
TICK_DT = 1 / TPS
DENSITY = 2000  # kg/m^3
G = 0.000000000066743  # N·m²/kg²  0.000000000066743


def _calculate_radius(mass: int, density: int) -> int:
    volume = mass // density
    return round((volume // 4) ** (1 / 3))


def _random_color() -> _Color:
    return (randint(20, 235), randint(20, 235), randint(20, 235))


class Trajectory:
    def __init__(
        self, capacity: int = TPS * 100, mgr: TrajectoryManager | None = None
    ) -> None:
        assert capacity > 0
        self._capacity = capacity
        self._length = 0
        self._pts = np.empty((capacity, 2), dtype=np.float64)
        self._seg_buf = np.empty((capacity - 1, 2, 2), dtype=np.float64)
        self._mgr: TrajectoryManager | None = mgr
        self.color: _Color = (0, 0, 0)

        if mgr is not None:
            mgr.add(self)

    def __len__(self):
        return self._length

    def add(self, x: float, y: float):
        length = self._length
        arr = self._pts
        if length < self._capacity:
            arr[length] = x, y
            self._length += 1
        else:
            arr[:-1] = arr[1:]
            arr[-1] = x, y

    def __array__(self, *args: Any, **kwargs: Any) -> NDArray[Any]:
        return np.array(self._pts, *args, **kwargs)

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def points(self) -> NDArray[np.float64]:
        return self._pts[: self._length].copy()

    def segments(self) -> _Segments:
        length = self._length
        if length < 2:
            return np.empty([0, 2, 2])
        arr = self._pts[:length]
        return np.stack((arr[:-1], arr[1:]), axis=1)

    def kill(self):
        if self._mgr is not None:
            self._mgr.remove(self)
            self._mgr = None


class CelestialBody(Sprite):
    def __init__(
        self,
        mass: int,
        center_x: float = 0,
        center_y: float = 0,
        initial_velocity: Vector2 = Vector2(),
        density: int = DENSITY,
        trajectory_mgr: TrajectoryManager | None = None,
        groups: _GroupOrGroups = (),
    ) -> None:
        super().__init__(*groups)
        self.mass: int = mass
        self.density: int = density
        self.radius: int = _calculate_radius(mass, density)
        diameter = self.radius * 2
        self.rect = FRect(
            center_x - self.radius,
            center_y - self.radius,
            diameter,
            diameter,
        )
        self.velocity: Vector2 = initial_velocity
        self._pos_snapshot = Vector2(center_x, center_y)
        """这是一个快照，不要直接更新这个属性，更新self._nonnull_rect.center"""
        self.trajectory = Trajectory(mgr=trajectory_mgr)
        self.trajectory.add(center_x, center_y)
        self.trajectory.color = self.color = _random_color()

    def simulate_gravity(self, other: CelestialBody, dt: float) -> None:
        distance_sq = self._pos_snapshot.distance_squared_to(other._pos_snapshot)
        if distance_sq > 0:
            f = (self.mass * other.mass * G) / distance_sq
            gravity = (self._pos_snapshot - other._pos_snapshot).normalize() * f
            s_acc = -gravity / self.mass
            o_acc = gravity / other.mass
            self.velocity += s_acc * dt
            other.velocity += o_acc * dt

    @override
    def update(self, dt: float) -> None:
        self._nonnull_rect.center += self.velocity * dt
        x, y = self._nonnull_rect.centerx, self._nonnull_rect.centery
        self._pos_snapshot.update(x, y)
        self.trajectory.add(x, y)

    @override
    def kill(self) -> None:
        self.trajectory.kill()
        return super().kill()

    def _merge(self, other: CelestialBody) -> None:
        self.velocity = (self.velocity * self.mass + other.velocity * other.mass) / (
            self.mass + other.mass
        )
        self.density = (self.density * self.mass + other.density * other.mass) // (
            self.mass + other.mass
        )
        self.mass += other.mass
        self.radius = _calculate_radius(self.mass, self.density)
        other.kill()

    @staticmethod
    def merge(cb_1: CelestialBody, cb_2: CelestialBody) -> CelestialBody:
        if cb_1.mass >= cb_2.mass:
            cb_1._merge(cb_2)
            return cb_1
        else:
            cb_2._merge(cb_1)
            return cb_2

    @property
    def _nonnull_rect(self) -> FRect:
        assert isinstance(self.rect, FRect)
        return self.rect

    @property
    def center_pos(self) -> tuple[float, float]:
        return self._nonnull_rect.center

    def collide_circle(self, other: CelestialBody) -> bool:
        return (
            (self._nonnull_rect.centerx - other._nonnull_rect.centerx) ** 2
            + (self._nonnull_rect.centery - other._nonnull_rect.centery) ** 2
        ) < (self.radius + other.radius) ** 2


class TrajectoryManager:
    def __init__(self) -> None:
        self._t: set[Trajectory] = set()

    def add(self, trajectory: Trajectory):
        self._t.add(trajectory)

    def remove(self, trajectory: Trajectory):
        self._t.remove(trajectory)

    def segments(self) -> list[tuple[_Color, _Segments]]:
        return [(t.color, t.segments()) for t in self._t]

    def points(self) -> list[tuple[_Color, NDArray[np.float64]]]:
        return [(t.color, t.points) for t in self._t]

    def filter_segments_in_region(
        self, region: FRect
    ) -> list[tuple[_Color, _Segments]]:
        (x1, y1), (x2, y2) = region.topleft, region.bottomright
        ret: list[tuple[_Color, _Segments]] = []
        for trajectory in self._t:
            segments = trajectory.segments()
            seg_min = segments.min(axis=1)
            seg_max = segments.max(axis=1)
            mask = (
                (seg_max[:, 0] >= x1)
                & (seg_min[:, 0] <= x2)
                & (seg_max[:, 1] >= y1)
                & (seg_min[:, 1] <= y2)
            )
            in_region = segments[mask]
            if in_region.size == 0:
                continue
            ret.append((trajectory.color, in_region))
        return ret


class CelestialBodyGroup[T: CelestialBody = CelestialBody](Group[T]):
    @override
    def update(self, dt: float) -> None:
        for s1, s2 in combinations(self.sprites(), 2):
            s1.simulate_gravity(s2, dt)

        for s1, s2 in combinations(self.sprites(), 2):
            if not pygame.sprite.collide_rect(s1, s2):
                continue
            if not s1.collide_circle(s2):
                continue
            if not s1.alive() or not s2.alive():
                continue
            CelestialBody.merge(s1, s2)

        for s in self.spritedict:
            s.update(dt)

    @override
    def draw(
        self,
        surface: pygame.Surface,
        bgd: pygame.Surface | None = None,
        special_flags: int = 0,
    ) -> list[FRect | pygame.Rect]:
        return super().draw(surface, bgd, special_flags)


class Camera:
    class _Plane(FRect):
        @property
        def rect(self) -> FRect:
            return self

    def __init__(self, v_FOV: float, aspect: float, distance: int) -> None:
        assert distance > 0
        self.v_FOV = v_FOV
        self.aspect = aspect
        self._distance = distance
        self.focus: Sprite | None = None

    def focus_on(self, obj: Sprite | None):
        self.focus = obj

    def draw(
        self, to: Surface, group: Group[CelestialBody], trajectories: TrajectoryManager
    ):
        assert math.isclose(to.width / to.height, self.aspect)
        screen_w, screen_h = to.width, to.height

        half_h = self._distance * math.tan(self.v_FOV / 2)
        half_w = half_h * self.aspect
        cam_w = 2 * half_w
        cam_h = 2 * half_h
        if self.focus is None:
            cx, cy = (0, 0)
        else:
            assert self.focus.rect is not None
            cx, cy = self.focus.rect.center
        plane = Camera._Plane(cx - (cam_w / 2), cy - (cam_h / 2), cam_w, cam_h)

        scale = (to.height / 2) / half_h

        for color, lines in trajectories.points():
            if lines.size >= 2 * 2:
                lines[..., 0] = (lines[..., 0] - cx) * scale + screen_w / 2
                lines[..., 1] = -(lines[..., 1] - cy) * scale + screen_h / 2
                pygame.draw.lines(to, color, False, lines)

        for spr in pygame.sprite.spritecollide(
            plane, group, False, pygame.sprite.collide_rect
        ):
            if spr.rect is None:
                continue

            radius, (px, py) = spr.radius, spr.center_pos
            px = screen_w / 2 + (px - cx) * scale
            py = screen_h / 2 - (py - cy) * scale
            radius = radius * scale
            pygame.draw.circle(to, spr.color, (px, py), radius)


def main() -> None:
    print("Hello world!")

    # 初始化Pygame
    pygame.init()

    v_FOV = math.radians(60)
    # 设置窗口大小
    size = (700, 500)
    aspect = size[0] / size[1]
    screen = pygame.display.set_mode(size, flags=pygame.RESIZABLE)
    clock = pygame.Clock()

    # 设置窗口标题
    pygame.display.set_caption("My Game")

    # 生成
    def rand(range: tuple[int, int]) -> int:
        return randint(range[0], range[1])

    MASS_RANGE = (int(1e15), int(1e16))
    camera = Camera(v_FOV, aspect, 1000000)
    star = CelestialBody(int(1e18))
    camera.focus_on(star)
    BIRTH_RANGE = (-star.radius * 10, star.radius * 10)
    mgr = TrajectoryManager()
    group = CelestialBodyGroup(
        star,
        *[
            CelestialBody(
                rand(MASS_RANGE),
                rand(BIRTH_RANGE),
                rand(BIRTH_RANGE),
                Vector2(randint(-10, 10), randint(-10, 10)),
                trajectory_mgr=mgr,
            )
            for _ in range(100)
        ],
    )

    # 游戏循环
    done = False
    accumulator = 0
    stride: float = 1000  # sec/sec
    while not done:
        accumulator += clock.tick() / 1000
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                done = True
            elif event.type == pygame.VIDEORESIZE:
                if screen.height > 0:
                    aspect = screen.width / screen.height
                    camera.aspect = aspect

        while accumulator >= TICK_DT:
            # sim()
            group.update(TICK_DT * stride)
            if accumulator >= TICK_DT * 5:
                print(f"Can't keep up! Running {accumulator * 1000:.0f}ms behind")
                accumulator = 0
                break
            accumulator -= TICK_DT

        # 填充窗口颜色
        screen.fill((0, 0, 0))
        # render()
        camera.draw(screen, group, mgr)

        # 更新窗口
        pygame.display.update()
        pygame.display.set_caption(f"My Game | FPS: {clock.get_fps():.1f}")


# 退出Pygame

if __name__ == "__main__":
    main()
