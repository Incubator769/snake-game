"""
Snake Game - A classic snake game built with Pygame
Controls: Arrow Keys to move, P to pause, R to restart
"""

import pygame
import random
import sys
from enum import Enum


# ── Constants ──────────────────────────────────────────────
CELL_SIZE = 20
COLS = 30
ROWS = 20
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = ROWS * CELL_SIZE
FPS = 10

# Colors
COLOR_BG = (20, 20, 30)
COLOR_GRID = (30, 30, 42)
COLOR_SNAKE_HEAD = (100, 220, 100)
COLOR_SNAKE_BODY = (60, 180, 60)
COLOR_FOOD = (255, 80, 80)
COLOR_FOOD_GLOW = (255, 120, 120)
COLOR_TEXT = (220, 220, 220)
COLOR_SCORE = (180, 180, 200)
COLOR_OVERLAY = (0, 0, 0, 180)


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"


class Snake:
    """Represents the snake: its body segments and movement."""

    def __init__(self):
        self.reset()

    def reset(self):
        center_x = COLS // 2
        center_y = ROWS // 2
        self.body = [
            (center_x, center_y),
            (center_x - 1, center_y),
            (center_x - 2, center_y),
        ]
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.growing = False

    @property
    def head(self):
        return self.body[0]

    def set_direction(self, new_dir: Direction):
        """Queue a direction change — prevents 180° reversals."""
        opposite = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        if new_dir != opposite.get(self.direction):
            self.next_direction = new_dir

    def move(self):
        """Move the snake one step. Returns True if collision with self."""
        self.direction = self.next_direction
        dx, dy = self.direction.value
        hx, hy = self.head
        new_head = (hx + dx, hy + dy)
        self.body.insert(0, new_head)
        if not self.growing:
            self.body.pop()
        else:
            self.growing = False
        # self-collision: head in rest of body
        return new_head in self.body[1:]

    def grow(self):
        self.growing = True

    def collides_with_wall(self):
        hx, hy = self.head
        return hx < 0 or hx >= COLS or hy < 0 or hy >= ROWS


class Food:
    """Represents food on the board."""

    def __init__(self):
        self.position = (0, 0)
        self.spawn_time = 0

    def spawn(self, snake_body: list, tick: int):
        """Place food at a random free cell."""
        free = [
            (x, y)
            for x in range(COLS)
            for y in range(ROWS)
            if (x, y) not in snake_body
        ]
        if free:
            self.position = random.choice(free)
            self.spawn_time = tick

    def draw(self, screen, tick):
        """Draw food with a subtle pulsing glow effect."""
        cx = self.position[0] * CELL_SIZE + CELL_SIZE // 2
        cy = self.position[1] * CELL_SIZE + CELL_SIZE // 2
        # Pulse radius
        pulse = abs((tick % 20) - 10) + 3
        # Glow
        glow_surf = pygame.Surface((pulse * 2, pulse * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*COLOR_FOOD_GLOW, 60), (pulse, pulse), pulse)
        screen.blit(glow_surf, (cx - pulse, cy - pulse))
        # Core
        pygame.draw.rect(
            screen, COLOR_FOOD,
            (self.position[0] * CELL_SIZE + 2,
             self.position[1] * CELL_SIZE + 2,
             CELL_SIZE - 4, CELL_SIZE - 4),
            border_radius=6,
        )


class Game:
    """Main game controller."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🐍 Snake Game")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.SysFont("consolas", 36, bold=True)
        self.font_medium = pygame.font.SysFont("consolas", 22)
        self.font_small = pygame.font.SysFont("consolas", 14)
        self.snake = Snake()
        self.food = Food()
        self.state = GameState.MENU
        self.score = 0
        self.high_score = 0
        self.tick = 0

    def draw_grid(self):
        """Draw a subtle checkerboard grid."""
        for x in range(COLS):
            for y in range(ROWS):
                if (x + y) % 2 == 0:
                    pygame.draw.rect(
                        self.screen, COLOR_GRID,
                        (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                    )

    def draw_snake(self):
        """Draw the snake with a distinctive head."""
        for i, (sx, sy) in enumerate(self.snake.body):
            rx = sx * CELL_SIZE + 1
            ry = sy * CELL_SIZE + 1
            size = CELL_SIZE - 2
            if i == 0:
                color = COLOR_SNAKE_HEAD
                br = 8
            else:
                # Gradient from bright to darker green
                ratio = i / max(len(self.snake.body) - 1, 1)
                r = int(60 + ratio * 25)
                g = int(180 - ratio * 40)
                b = int(60 + ratio * 20)
                color = (r, g, b)
                br = 5
            pygame.draw.rect(
                self.screen, color,
                (rx, ry, size, size),
                border_radius=br,
            )

    def draw_score(self):
        score_text = self.font_small.render(f"Score: {self.score}", True, COLOR_SCORE)
        high_text = self.font_small.render(f"Best: {self.high_score}", True, COLOR_SCORE)
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(high_text, (WINDOW_WIDTH - high_text.get_width() - 10, 10))

    def draw_overlay(self, title: str, subtitle: str):
        """Draw a centered overlay with title and subtitle."""
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        title_surf = self.font_large.render(title, True, COLOR_TEXT)
        sub_surf = self.font_medium.render(subtitle, True, COLOR_SCORE)
        tx = (WINDOW_WIDTH - title_surf.get_width()) // 2
        ty = (WINDOW_HEIGHT - title_surf.get_height()) // 2 - 20
        self.screen.blit(title_surf, (tx, ty))
        sx = (WINDOW_WIDTH - sub_surf.get_width()) // 2
        sy = ty + title_surf.get_height() + 10
        self.screen.blit(sub_surf, (sx, sy))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.PLAYING:
                    if event.key == pygame.K_UP:
                        self.snake.set_direction(Direction.UP)
                    elif event.key == pygame.K_DOWN:
                        self.snake.set_direction(Direction.DOWN)
                    elif event.key == pygame.K_LEFT:
                        self.snake.set_direction(Direction.LEFT)
                    elif event.key == pygame.K_RIGHT:
                        self.snake.set_direction(Direction.RIGHT)
                    elif event.key == pygame.K_p:
                        self.state = GameState.PAUSED
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_p:
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        return False
                elif self.state == GameState.MENU:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.start_game()
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.start_game()
                    elif event.key == pygame.K_q:
                        return False
                # Global quit
                if event.key == pygame.K_ESCAPE:
                    return False
        return True

    def start_game(self):
        self.snake.reset()
        self.score = 0
        self.tick = 0
        self.food.spawn(self.snake.body, self.tick)
        self.state = GameState.PLAYING

    def update(self):
        if self.state != GameState.PLAYING:
            return
        self.tick += 1
        # Move snake
        collided_self = self.snake.move()
        # Wall collision
        if self.snake.collides_with_wall() or collided_self:
            self.state = GameState.GAME_OVER
            if self.score > self.high_score:
                self.high_score = self.score
            return
        # Food collision
        if self.snake.head == self.food.position:
            self.snake.grow()
            self.score += 10
            self.food.spawn(self.snake.body, self.tick)

    def render(self):
        self.screen.fill(COLOR_BG)
        self.draw_grid()
        self.food.draw(self.screen, self.tick)
        self.draw_snake()
        self.draw_score()
        if self.state == GameState.MENU:
            self.draw_overlay("SNAKE GAME", "Press ENTER to start")
        elif self.state == GameState.PAUSED:
            self.draw_overlay("PAUSED", "Press P to resume | Q to quit")
        elif self.state == GameState.GAME_OVER:
            self.draw_overlay("GAME OVER", f"Score: {self.score} | Press R to restart")
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.render()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
