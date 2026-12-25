import math
from random import randint

import pygame
from pygame import FRect, Surface, Vector2
from pygame.sprite import Group, Sprite

from gravity_simulation.celestial import (
    CelestialBody,
    CelestialBodyGroup,
    TrajectoryManager,
)
from gravity_simulation.constants import TICK_DT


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
    stride: float = 10000  # sec/sec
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
