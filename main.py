import pygame
import random
import sys
import time

# ----------------------------
# Config
# ----------------------------
WIDTH, HEIGHT = 960, 540
FPS = 60

BG = (10, 16, 28)
PANEL = (18, 28, 48)
PANEL_2 = (24, 40, 70)
ACCENT = (80, 220, 200)
ACCENT_2 = (255, 210, 80)
TEXT = (220, 235, 255)
MUTED = (140, 170, 210)
RED = (255, 90, 110)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Rapid Math + Pattern Detector (Pygame)")
clock = pygame.time.Clock()

font_big = pygame.font.SysFont("consolas", 36, bold=True)
font_med = pygame.font.SysFont("consolas", 24, bold=True)
font_small = pygame.font.SysFont("consolas", 18)

# ----------------------------
# UI Helpers
# ----------------------------
def draw_round_rect(surf, rect, color, radius=12, border=0, border_color=(0,0,0)):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, color, r, border_radius=radius)
    if border > 0:
        pygame.draw.rect(surf, border_color, r, width=border, border_radius=radius)

class Button:
    def __init__(self, rect, label, *, fill=PANEL_2, outline=(90,120,170), text_color=TEXT):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.fill = fill
        self.outline = outline
        self.text_color = text_color

    def draw(self, surf, hover=False):
        fill = tuple(min(255, c + 18) for c in self.fill) if hover else self.fill
        draw_round_rect(surf, self.rect, fill, radius=14, border=2, border_color=self.outline)
        txt = font_med.render(self.label, True, self.text_color)
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)

def heart_points(cx, cy, size=10):
    # Simple heart polygon (not perfect, but looks okay)
    s = size
    return [
        (cx, cy + s),
        (cx - s, cy),
        (cx - s, cy - s),
        (cx, cy - s//2),
        (cx + s, cy - s),
        (cx + s, cy),
    ]

def draw_hearts(surf, x, y, lives):
    for i in range(lives):
        pts = heart_points(x + i*24, y, 10)
        pygame.draw.polygon(surf, (255, 90, 120), pts)
        pygame.draw.polygon(surf, (255, 140, 160), pts, 2)

# ----------------------------
# Game Logic: Rapid Math
# ----------------------------
def make_math_question(level=1):
    # Level can scale ranges a bit
    ops = ["+", "-", "*"]
    op = random.choice(ops if level >= 2 else ["+", "-"])
    a = random.randint(2, 9 + level*3)
    b = random.randint(2, 9 + level*3)
    if op == "-":
        a, b = max(a, b), min(a, b)
    if op == "*":
        a = random.randint(2, 6 + level)
        b = random.randint(2, 6 + level)

    expr = f"{a} {op} {b}"
    ans = eval(expr)

    # Create 4 options
    options = {ans}
    while len(options) < 4:
        options.add(ans + random.choice([-10,-6,-4,-3,-2,-1,1,2,3,4,6,10]))
    options = list(options)
    random.shuffle(options)

    return expr, ans, options

# ----------------------------
# Game Logic: Pattern Detector
# ----------------------------
def make_pattern():
    # A few simple pattern types
    kind = random.choice(["add", "add_inc", "mul", "alt"])
    start = random.randint(1, 10)
    length = 4

    if kind == "add":
        step = random.choice([2, 3, 4, 5, 6])
        seq = [start + i*step for i in range(length)]
        nxt = seq[-1] + step

    elif kind == "add_inc":
        # step increases each time: +2, +4, +6...
        base = random.choice([1, 2, 3])
        seq = [start]
        step = base * 2
        for i in range(1, length):
            seq.append(seq[-1] + step)
            step += base * 2
        nxt = seq[-1] + step

    elif kind == "mul":
        mul = random.choice([2, 3])
        seq = [start]
        for _ in range(length-1):
            seq.append(seq[-1] * mul)
        nxt = seq[-1] * mul

    else:  # alt
        # alternate +a, +b
        a = random.choice([2, 3, 4])
        b = random.choice([5, 6, 7])
        seq = [start]
        for i in range(1, length):
            seq.append(seq[-1] + (a if i % 2 == 1 else b))
        nxt = seq[-1] + (a if length % 2 == 1 else b)

    # Options
    options = {nxt}
    while len(options) < 4:
        options.add(nxt + random.choice([-12,-8,-6,-4,-3,-2,-1,1,2,3,4,6,8,12]))
    options = list(options)
    random.shuffle(options)

    return seq, nxt, options

# ----------------------------
# Main App State
# ----------------------------
MODE_MATH = "RAPID MATH"
MODE_PATTERN = "PATTERN"
mode = MODE_MATH

score = 0
lives = 3
level = 1

# timers (seconds)
math_time_limit = 12
pattern_time_limit = 16
question_start = time.time()

# current question
math_expr, math_ans, math_opts = make_math_question(level)
pat_seq, pat_ans, pat_opts = make_pattern()

message = ""
message_until = 0

def set_message(txt, seconds=1.2):
    global message, message_until
    message = txt
    message_until = time.time() + seconds

def reset_round(new_mode=None):
    global mode, question_start, math_expr, math_ans, math_opts, pat_seq, pat_ans, pat_opts
    if new_mode:
        mode = new_mode
    question_start = time.time()
    if mode == MODE_MATH:
        math_expr, math_ans, math_opts = make_math_question(level)
    else:
        pat_seq, pat_ans, pat_opts = make_pattern()

def lose_life():
    global lives
    lives -= 1
    set_message("Wrong! -1 life", 1.0)

def gain_score(points=1):
    global score, level
    score += points
    # simple leveling: every 6 points
    level = 1 + score // 6

# ----------------------------
# Layout
# ----------------------------
top_bar = pygame.Rect(20, 20, WIDTH-40, 90)
content = pygame.Rect(20, 130, WIDTH-40, HEIGHT-150)

btn_math = Button((30, 40, 190, 50), "RAPID MATH", fill=(20, 60, 90))
btn_pat  = Button((230, 40, 220, 50), "PATTERN", fill=(20, 60, 90))

# Option buttons (reused)
opt_buttons = [
    Button((content.x + 80,  content.y + 240, 180, 60), "A"),
    Button((content.x + 300, content.y + 240, 180, 60), "B"),
    Button((content.x + 520, content.y + 240, 180, 60), "C"),
    Button((content.x + 740, content.y + 240, 180, 60), "D"),
]

def current_time_left():
    limit = math_time_limit if mode == MODE_MATH else pattern_time_limit
    elapsed = time.time() - question_start
    return max(0.0, limit - elapsed), limit

# ----------------------------
# Main Loop
# ----------------------------
running = True
while running:
    dt = clock.tick(FPS) / 1000.0
    mouse = pygame.mouse.get_pos()

    # --- events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if btn_math.hit(mouse):
                reset_round(MODE_MATH)
            elif btn_pat.hit(mouse):
                reset_round(MODE_PATTERN)
            else:
                # options
                # map current options to buttons
                if mode == MODE_MATH:
                    opts = math_opts
                    correct = math_ans
                else:
                    opts = pat_opts
                    correct = pat_ans

                for i, b in enumerate(opt_buttons):
                    if b.hit(mouse):
                        chosen = opts[i]
                        if chosen == correct:
                            gain_score(1)
                            set_message("Correct! +1", 0.9)
                        else:
                            lose_life()
                        reset_round()
                        break

    # --- timer check
    time_left, limit = current_time_left()
    if time_left <= 0:
        lose_life()
        reset_round()

    # --- game over reset
    if lives <= 0:
        # quick reset (basic)
        score = 0
        level = 1
        lives = 3
        set_message("Game Over! Resetting...", 1.4)
        reset_round(mode)

    # ----------------------------
    # Draw
    # ----------------------------
    screen.fill(BG)

    # Top bar
    draw_round_rect(screen, top_bar, PANEL, radius=16, border=2, border_color=(40, 70, 120))

    # Buttons
    btn_math.draw(screen, hover=btn_math.hit(mouse))
    btn_pat.draw(screen, hover=btn_pat.hit(mouse))

    # HUD text
    mode_txt = font_med.render(f"MODE: {mode}", True, TEXT)
    screen.blit(mode_txt, (470, 36))

    time_txt = font_med.render(f"TIME: {int(time_left):02d}s", True, ACCENT_2)
    screen.blit(time_txt, (470, 66))

    lvl_txt = font_med.render(f"LEVEL: {level}", True, ACCENT)
    screen.blit(lvl_txt, (680, 36))

    score_txt = font_med.render(f"SCORE: {score}", True, TEXT)
    screen.blit(score_txt, (680, 66))

    draw_hearts(screen, 860, 52, lives)

    # Content panel
    draw_round_rect(screen, content, (14, 22, 40), radius=18, border=2, border_color=(30, 60, 110))

    # Title
    title = font_big.render("WHAT COMES NEXT?" if mode == MODE_PATTERN else "SOLVE QUICK!", True, TEXT)
    screen.blit(title, (content.x + 30, content.y + 25))

    # Question display
    if mode == MODE_MATH:
        q = f"{math_expr} = ?"
        q2 = "Pick the correct answer before time runs out."
        opts = math_opts
    else:
        seq_str = "   ".join(str(x) for x in pat_seq)
        q = f"{seq_str}   →   ?"
        q2 = "Find the pattern and choose the next number."
        opts = pat_opts

    qsurf = font_big.render(q, True, ACCENT)
    screen.blit(qsurf, qsurf.get_rect(center=(content.centerx, content.y + 150)))

    q2surf = font_small.render(q2, True, MUTED)
    screen.blit(q2surf, q2surf.get_rect(center=(content.centerx, content.y + 190)))

    # Option buttons
    labels = ["A", "B", "C", "D"]
    for i, b in enumerate(opt_buttons):
        b.label = f"{labels[i]}. {opts[i]}"
        b.draw(screen, hover=b.hit(mouse))

    # Message
    if time.time() < message_until:
        msg = font_med.render(message, True, (255, 255, 255))
        draw_round_rect(screen, (content.x + 30, content.bottom - 70, 360, 45), (30, 50, 90), radius=12, border=2, border_color=(80,120,200))
        screen.blit(msg, (content.x + 45, content.bottom - 62))

    pygame.display.flip()

pygame.quit()
sys.exit()