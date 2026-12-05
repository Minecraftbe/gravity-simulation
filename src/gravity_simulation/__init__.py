from typing import Any

import pygame


class CelestialBody(pygame.sprite.Sprite):
    def update(self, *args: Any, **kwargs: Any) -> None:
        return super().update(*args, **kwargs)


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
    while not done:
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                done = True

        # 填充窗口颜色
        screen.fill((255, 255, 255))

        # 更新窗口
        pygame.display.update()


# 退出Pygame
