import sys
import random
import json
import os

# --- Constants ---
SCREEN_WIDTH, SCREEN_HEIGHT = 500, 380
GRID_SIZE = 25
GRID_TOP = 50
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = (SCREEN_HEIGHT - GRID_TOP) // GRID_SIZE
SNAKE_COLOR = (0, 255, 127)
SNAKE_HEAD_COLOR = (0, 255, 255)
FOOD_COLOR = (255, 99, 71)
BG_COLOR = (24, 24, 36)
GRID_COLOR = (50, 50, 80)
TEXT_COLOR = (255, 255, 255)
GAME_OVER_FLASH = (255, 0, 80)
LEADERBOARD_FILE = "leaderboard.json"
MAX_LEADERS = 5

pygame.init()
FONT = pygame.font.SysFont("consolas", 22, bold=True)
BIG_FONT = pygame.font.SysFont("consolas", 48, bold=True)
SMALL_FONT = pygame.font.SysFont("consolas", 16)

# --- Classes ---

class Snake:
    def __init__(self):
        self.positions = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = random.choice([(0, -1), (0, 1), (1, 0), (-1, 0)])
        self.grow = False

    def get_head(self):
        return self.positions[0]

    def turn(self, dir):
        if (dir[0] * -1, dir[1] * -1) == self.direction:
            return
        self.direction = dir

    def move(self):
        head_x, head_y = self.get_head()
        dx, dy = self.direction
        new_head = ((head_x + dx) % GRID_WIDTH, (head_y + dy) % GRID_HEIGHT)
        if self.grow:
            self.positions = [new_head] + self.positions
            self.grow = False
        else:
            self.positions = [new_head] + self.positions[:-1]

    def eat(self):
        self.grow = True

    def collides_with_self(self):
        return self.get_head() in self.positions[1:]

    def draw(self, surface):
        for pos in self.positions[1:]:
            rect = pygame.Rect(
                pos[0]*GRID_SIZE,
                GRID_TOP + pos[1]*GRID_SIZE,
                GRID_SIZE,
                GRID_SIZE
            )
            pygame.draw.rect(surface, SNAKE_COLOR, rect, border_radius=8)
        head = self.get_head()
        rect = pygame.Rect(
            head[0]*GRID_SIZE,
            GRID_TOP + head[1]*GRID_SIZE,
            GRID_SIZE,
            GRID_SIZE
        )
        pygame.draw.rect(surface, SNAKE_HEAD_COLOR, rect, border_radius=12)
        pygame.draw.rect(surface, (0, 100, 0), rect, 2, border_radius=12)

class Food:
    def __init__(self, snake):
        self.position = self.random_position(snake)

    def random_position(self, snake):
        positions = set((x, y) for x in range(GRID_WIDTH) for y in range(GRID_HEIGHT))
        snake_positions = set(snake.positions)
        available = list(positions - snake_positions)
        return random.choice(available)

    def respawn(self, snake):
        self.position = self.random_position(snake)

    def draw(self, surface):
        x, y = self.position
        center = (x * GRID_SIZE + GRID_SIZE // 2, GRID_TOP + y * GRID_SIZE + GRID_SIZE // 2)
        pygame.draw.circle(surface, FOOD_COLOR, center, GRID_SIZE // 2 - 2)
        pygame.draw.circle(surface, (255, 255, 255), center, 4)

class Leaderboard:
    def __init__(self, filename=LEADERBOARD_FILE):
        self.filename = filename
        self.scores = self.load()

    def load(self):
        if os.path.exists(self.filename):
            with open(self.filename, "r") as f:
                return json.load(f)
        return []

    def save(self):
        with open(self.filename, "w") as f:
            json.dump(self.scores, f, indent=2)

    def is_high_score(self, score):
        if len(self.scores) < MAX_LEADERS:
            return True
        return any(score > entry['score'] for entry in self.scores)

    def add_score(self, name, score):
        self.scores.append({"name": name, "score": score})
        self.scores = sorted(self.scores, key=lambda x: x['score'], reverse=True)[:MAX_LEADERS]
        self.save()

    def reset(self):
        self.scores = []
        self.save()

    def draw(self, surface):
        y = 100
        title = FONT.render("Leaderboard (Top 5)", True, TEXT_COLOR)
        surface.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 50))
        for idx, entry in enumerate(self.scores):
            text = SMALL_FONT.render(f"{idx+1}. {entry['name']} - {entry['score']}", True, TEXT_COLOR)
            surface.blit(text, (SCREEN_WIDTH//2 - text.get_width()//2, y))
            y += 28

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("🐍 Neon Snake")
        self.clock = pygame.time.Clock()
        self.leaderboard = Leaderboard()
        self.reset()
        self.state = "ENTER_NAME"
        self.player_name = ""
        self.name_recorded = False
        self.flash_timer = 0

    def reset(self):
        self.snake = Snake()
        self.food = Food(self.snake)
        self.score = 0
        self.speed = 10
        self.paused = False
        self.flash_timer = 0

    def draw_grid(self):
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, GRID_COLOR, (x, GRID_TOP), (x, SCREEN_HEIGHT), 1)
        for y in range(GRID_TOP, SCREEN_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y), (SCREEN_WIDTH, y), 1)

    def draw_score(self):
        score_text = FONT.render(f"Score: {self.score}", True, (255, 255, 128))
        self.screen.blit(score_text, (12, 12))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if self.state == "ENTER_NAME":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN and self.player_name:
                        self.name_recorded = True
                        self.state = "NAME_RECORDED"
                    elif event.key == pygame.K_BACKSPACE:
                        self.player_name = self.player_name[:-1]
                    elif len(self.player_name) < 12 and event.unicode.isprintable():
                        self.player_name += event.unicode
            elif self.state == "NAME_RECORDED":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_m:
                        self.state = "MENU"
                    elif event.key == pygame.K_q:
                        pygame.quit()
                        sys.exit()
            elif self.state == "RUNNING":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        self.snake.turn((0, -1))
                    elif event.key == pygame.K_DOWN:
                        self.snake.turn((0, 1))
                    elif event.key == pygame.K_LEFT:
                        self.snake.turn((-1, 0))
                    elif event.key == pygame.K_RIGHT:
                        self.snake.turn((1, 0))
                    elif event.key == pygame.K_SPACE:
                        self.paused = not self.paused
                        self.state = "PAUSED" if self.paused else "RUNNING"
            elif self.state == "PAUSED":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    self.paused = False
                    self.state = "RUNNING"
            elif self.state == "MENU":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_1:
                        self.reset()
                        self.state = "RUNNING"
                    elif event.key == pygame.K_2:
                        self.state = "LEADERBOARD"
                    elif event.key == pygame.K_3:
                        pygame.quit()
                        sys.exit()
            elif self.state == "GAME_OVER":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        self.reset()
                        self.state = "RUNNING"
                    elif event.key == pygame.K_m:
                        self.state = "MENU"
                # Add score to leaderboard if it's a high score and not already present
                if self.leaderboard.is_high_score(self.score):
                    # Only add if not already present for this score and name
                    already = any(
                        entry['name'] == self.player_name and entry['score'] == self.score
                        for entry in self.leaderboard.scores
                    )
                    if not already:
                        self.leaderboard.add_score(self.player_name, self.score)
            elif self.state == "LEADERBOARD":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_m:
                        self.state = "MENU"
                    elif event.key == pygame.K_r:
                        self.leaderboard.reset()

    def update(self):
        if self.state == "RUNNING" and not self.paused:
            self.snake.move()
            if self.snake.get_head() == self.food.position:
                self.snake.eat()
                self.score += 10
                self.food.respawn(self.snake)
                self.speed = min(25, 8 + len(self.snake.positions)//3)
            if self.snake.collides_with_self():
                self.state = "GAME_OVER"
                self.flash_timer = pygame.time.get_ticks()

    def draw_menu(self):
        self.screen.fill(BG_COLOR)
        title = BIG_FONT.render("NEON SNAKE", True, (0, 255, 255))
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 70))
        opt1 = FONT.render("1. Start Game", True, (255, 255, 128))
        opt2 = FONT.render("2. View Leaderboard", True, (255, 255, 128))
        opt3 = FONT.render("3. Quit", True, (255, 255, 128))
        self.screen.blit(opt1, (SCREEN_WIDTH//2 - opt1.get_width()//2, 170))
        self.screen.blit(opt2, (SCREEN_WIDTH//2 - opt2.get_width()//2, 220))
        self.screen.blit(opt3, (SCREEN_WIDTH//2 - opt3.get_width()//2, 270))
        pygame.display.flip()

    def draw_game_over(self):
        if (pygame.time.get_ticks() - self.flash_timer) % 500 < 250:
            self.screen.fill(GAME_OVER_FLASH)
        else:
            self.screen.fill(BG_COLOR)
        over = BIG_FONT.render("GAME OVER", True, (255, 255, 255))
        score = FONT.render(f"Your Score: {self.score}", True, (255, 255, 128))
        restart = FONT.render("Press R to Restart or M for Menu", True, (255, 255, 128))
        self.screen.blit(over, (SCREEN_WIDTH//2 - over.get_width()//2, 120))
        self.screen.blit(score, (SCREEN_WIDTH//2 - score.get_width()//2, 200))
        self.screen.blit(restart, (SCREEN_WIDTH//2 - restart.get_width()//2, 260))
        pygame.display.flip()

    def draw_enter_name(self):
        self.screen.fill(BG_COLOR)
        prompt = FONT.render("Enter your name:", True, (0, 255, 255))
        name_text = FONT.render(self.player_name + "|", True, (255, 255, 128))
        self.screen.blit(prompt, (SCREEN_WIDTH//2 - prompt.get_width()//2, 140))
        self.screen.blit(name_text, (SCREEN_WIDTH//2 - name_text.get_width()//2, 200))
        pygame.display.flip()

    def draw_name_recorded(self):
        self.screen.fill(BG_COLOR)
        msg = FONT.render("Name recorded successfully!", True, (0, 255, 0))
        info = SMALL_FONT.render("Press M for Menu or Q to Quit", True, (255, 255, 128))
        self.screen.blit(msg, (SCREEN_WIDTH//2 - msg.get_width()//2, SCREEN_HEIGHT//2 - 30))
        self.screen.blit(info, (SCREEN_WIDTH//2 - info.get_width()//2, SCREEN_HEIGHT//2 + 20))
        pygame.display.flip()

    def draw_leaderboard(self):
        self.screen.fill(BG_COLOR)
        self.leaderboard.draw(self.screen)
        back = SMALL_FONT.render("Press M for Menu | Press R to Reset Leaderboard", True, (0, 255, 255))
        self.screen.blit(back, (SCREEN_WIDTH//2 - back.get_width()//2, SCREEN_HEIGHT - 40))
        pygame.display.flip()

    def draw_pause(self):
        pause = BIG_FONT.render("PAUSED", True, (255, 255, 0))
        self.screen.blit(pause, (SCREEN_WIDTH//2 - pause.get_width()//2, SCREEN_HEIGHT//2 - 40))
        pygame.display.flip()

    def run(self):
        while True:
            self.handle_events()
            if self.state == "ENTER_NAME":
                self.draw_enter_name()
                self.clock.tick(15)
            elif self.state == "NAME_RECORDED":
                self.draw_name_recorded()
                self.clock.tick(10)
            elif self.state == "RUNNING":
                self.update()
                self.screen.fill(BG_COLOR)
                self.draw_score()
                self.draw_grid()
                self.food.draw(self.screen)
                self.snake.draw(self.screen)
                pygame.display.flip()
                self.clock.tick(self.speed)
            elif self.state == "MENU":
                self.draw_menu()
                self.clock.tick(15)
            elif self.state == "GAME_OVER":
                self.draw_game_over()
                self.clock.tick(5)
            elif self.state == "LEADERBOARD":
                self.draw_leaderboard()
                self.clock.tick(10)
            elif self.state == "PAUSED":
                self.draw_pause()
                self.clock.tick(5)

if __name__ == "__main__":
    Game().run()
