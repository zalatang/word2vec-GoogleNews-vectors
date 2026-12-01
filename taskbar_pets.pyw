"""
작업표시줄 펫 — 고양이, 원숭이, 돼지, 양이 작업표시줄 위를 왔다갔다 합니다.
처음에는 회색 고등어, 치즈 태비, 흰 양이 나옵니다.

  클릭        : 하트
  더블클릭    : Claude 실행
  트리플클릭  : 그 펫이 사라짐 (모두 사라지면 프로그램 종료)
  드래그      : 들어 올렸다가 놓으면 떨어짐 (던지면 날아감)
  오른쪽 클릭 : 메뉴 (랜덤 친구 추가 / 골라서 추가 / Claude 실행 / 숨기기 / 모두 종료)

  ★ 히든: "랜덤 친구 추가"를 하다 보면 아주 가끔(5%) 반짝이는 "희귀한 흰양"이 나타납니다.

필요한 것: Windows + Python 3 (추가 설치 없음). 파일을 더블클릭하면 콘솔 없이 실행됩니다.
"""
import math
import os
import random
import subprocess
import sys
import time
import tkinter as tk
import webbrowser

# ---- 설정 ---------------------------------------------------------------
PIXEL = 4          # 픽셀 한 칸 크기 (화면 배율에 맞춰 자동으로 곱해짐)
FPS = 30
CLAUDE_PATH = ""   # Claude 실행 파일을 직접 지정하려면 여기에 경로 입력
GRAVITY = 2600     # 떨어지는 가속도 (px/s²)
MAX_PETS = 15      # 한 번에 나올 수 있는 최대 마리 수
START_PETS = ["회색 고등어", "치즈 태비", "흰 양"]   # 처음 나오는 친구들

IS_WIN = sys.platform == "win32"
if IS_WIN:
    import ctypes
    from ctypes import wintypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

KEY = "#ff00fe"    # 투명 처리되는 색 (그림에 쓰지 말 것)

# ---- 스프라이트 (모두 오른쪽을 보는 모양, '.' = 투명) --------------------
# 다리 모양 (L/M = 다리 색, K = 발굽)
CAT_LEGS = {
    "walk": [["...LL.....LL....", "...LL.....LL...."],
             ["..L..L...L..L...", "..L..L...L..L..."]],
    "idle": ["..LL.LL..LL.LL..", "..LL.LL..LL.LL.."],
    "hang": ["...L.L....L.L...", "...L.L....L.L..."],
}
MONKEY_LEGS = {
    "walk": [["....LL.....LL...", "....LL.....LL..."],
             ["...L..L...L..L..", "...L..L...L..L.."]],
    "idle": ["....LL.....LL...", "....LL.....LL..."],
    "hang": ["....L.L....L.L..", "....L.L....L.L.."],
}
SHEEP_LEGS = {
    "walk": [[".....M.L.......M.L..........", ".....M.L.......M.L..........",
              ".....M.L.......M.L..........", "....M...L.......L...........",
              "....K...K.......K..........."],
             [".....M.L.......M.L..........", ".....M.L.......M.L..........",
              ".....M.L.......M.L..........", "......L.......M...L.........",
              "......K.......K...K........."]],
    "idle": [".....M.L.......M.L..........", ".....M.L.......M.L..........",
             ".....M.L.......M.L..........", ".....M.L.......M.L..........",
             ".....K.K.......K.K.........."],
    "hang": [".....M.L.......M.L..........", ".....M.L.......M.L..........",
             ".....M.L.......M.L..........", "......M.L.......M.L.........",
             "......K.K.......K.K........."],
}

CAT_SHAPE_1 = [   # 회색 고등어 모양
    ".........G....G.",
    ".........GK..KG.",
    "G........GSGGSG.",
    "G........GEGGEG.",
    ".G.......GGGWWN.",
    ".GSGGSGGSGGGGG..",
    "..GSGGSGGSGGGW..",
    "..GGGGGGGGGGGW..",
    "..GGGGGGGGGGGG..",
]
SHEEP_PLAIN = [
    "..................122112....",
    ".....11111111111.113212F....",
    "..1211211211211111GGGGFEF...",
    ".2311231343242232G323GGFFF..",
    "312112112112412124222GGGFF..",
    "3132231132232123343224GGFF..",
    ".42244331332333242334.GGGFN.",
    ".11241222322322232212...GN..",
    ".22342232323332242222.......",
    "...4223444244242234.........",
    "....2322322212222L..........",
    ".....M.2..2212.M.L..........",
]
SHEEP_HORN = [
    "..................1HH112....",
    ".....11111111111.1HH2H2F....",
    "..121121121121111HHGGHFEF...",
    ".2311231343242232GJ2JJGFFF..",
    "312112112112412124J22GGGFF..",
    "3132231132232123343224GGFF..",
    ".42244331332333242334.GGGFN.",
    ".11241222322322232212...GN..",
    ".22342232323332242222.......",
    "...4223444244242234.........",
    "....2322322212222L..........",
    ".....M.2..2212.M.L..........",
]
PIG_SHAPE = [
    "..........D..D..",
    ".........PPPPPP.",
    ".........PPPPPP.",
    ".C.......PEPPEPS",
    "C.C......PPPPPSN",
    ".CPPPPPPPPPPPPS.",
    "..PPPPPPPPPPPPP.",
    "..PPPPPPPPPPPPP.",
    "...PPPPPPPPPPP..",
]


def critter(name, body, legs, colors, speed, eye_row, scale=1.0):
    return {
        "name": name, "body": body, **legs, "colors": colors, "speed": speed,
        "blink": {(eye_row, "E"): "Z"}, "happy": {(eye_row, "E"): "Z"},
        "scale": scale,
    }


CHARACTERS = [
    critter("회색 고등어", CAT_SHAPE_1, CAT_LEGS,
            {"G": "#8a8f9c", "S": "#5a5e69", "W": "#eceef2", "K": "#f2a7b8", "E": "#d8e04a",
             "N": "#e98aa0", "Z": "#3c3f47", "L": "#8a8f9c"}, 55, 3),
    critter("치즈 태비", [
        ".........O....O.",
        ".........OK..KO.",
        "O........ORORRO.",
        "R........OEOOEO.",
        ".O.......OOOWWN.",
        ".OROOROOROOOOO..",
        "..OROOROOROOOW..",
        "..OOOOOOOOOOWW..",
        "..OOWWWWWWWWWO..",
    ], CAT_LEGS,
        {"O": "#f0a04b", "R": "#c96f22", "W": "#fff6e8", "K": "#f7b3a5", "E": "#5fae4c",
         "N": "#e9849a", "Z": "#7a4612", "L": "#fff6e8"}, 48, 3),
    critter("턱시도", [
        ".........B....B.",
        ".........BK..KB.",
        "B........BBBBBB.",
        "B........BEBBEB.",
        ".B.......BBWWWN.",
        ".BBBBBBBBBBBBW..",
        "..BBBBBBBBBBWW..",
        "..BBBBBBBBBBWW..",
        "..BBWWWWWWWWWB..",
    ], CAT_LEGS,
        {"B": "#3a3a44", "W": "#f4f4f6", "K": "#f2a7b8", "E": "#b6e04a", "N": "#e98aa0",
         "Z": "#8a8a96", "L": "#f4f4f6"}, 60, 3),
    critter("삼색이", [
        ".........B....O.",
        ".........BK..KO.",
        "O........BBWWOO.",
        "O........BEWWEO.",
        ".O.......WWWWWN.",
        ".OOOWWWBBBWWWW..",
        "..OOOWWBBBWWWW..",
        "..WWWWWWWWOOWW..",
        "..WWWWWWWWOOWW..",
    ], CAT_LEGS,
        {"O": "#e8913f", "B": "#2f2a28", "W": "#faf6ef", "K": "#f2a7b8", "E": "#e0a030",
         "N": "#e98aa0", "Z": "#6e5a48", "L": "#faf6ef"}, 45, 3),
    critter("샴", [
        ".........P....P.",
        ".........PP..PP.",
        "P........CCCCCC.",
        "P........CEPPEC.",
        ".P.......CPPPPN.",
        ".PCCCCCCCCCCCC..",
        "..CCCCCCCCCCCC..",
        "..CCCCCCCCCCCC..",
        "..CCCCCCCCCCCC..",
    ], CAT_LEGS,
        {"C": "#efe3cf", "P": "#5a4033", "E": "#5fa8e8", "N": "#3a2a22", "Z": "#3a2a22",
         "L": "#5a4033"}, 50, 3),
    critter("갈색 원숭이", [
        "..........BBBB..",
        ".........BBBBBB.",
        ".TT.....FBFFFFB.",
        "T..T....FBFEFEF.",
        "T..T.....BFFFFFF",
        ".TT.T....BBFFFF.",
        "....TBBBBBBBBB..",
        "....BBBBBBBFFB..",
        "....BBBBBBBBBB..",
    ], MONKEY_LEGS,
        {"B": "#8b5a3c", "T": "#8b5a3c", "F": "#ecc9a0", "E": "#2a1a12", "Z": "#8b5a3c",
         "L": "#8b5a3c"}, 62, 3),
    critter("일본원숭이", [
        "..........BBBB..",
        ".........BBBBBB.",
        "........FBFFFFB.",
        "........FBFEFEF.",
        ".........BFFFFFF",
        ".........BBFFFF.",
        "...TBBBBBBBBBB..",
        "....BBBBBBBBBB..",
        "....BBBBBBBBBB..",
    ], MONKEY_LEGS,
        {"B": "#a89a8a", "T": "#a89a8a", "F": "#e2736b", "E": "#2a1a12", "Z": "#9c4a44",
         "L": "#a89a8a"}, 58, 3),
    critter("분홍 돼지", PIG_SHAPE, CAT_LEGS,
            {"P": "#f6b3be", "C": "#f6b3be", "D": "#e0899a", "S": "#ec98a8", "N": "#c46677",
             "E": "#2a1a1a", "Z": "#c46677", "L": "#e0899a"}, 40, 3),
    critter("제주 흑돼지", PIG_SHAPE, CAT_LEGS,
            {"P": "#5e5a66", "C": "#5e5a66", "D": "#3e3b44", "S": "#8c8694", "N": "#3e3b44",
             "E": "#141218", "Z": "#3e3b44", "L": "#3e3b44"}, 40, 3),
    critter("흰 양", SHEEP_PLAIN, SHEEP_LEGS,
            {"1": "#ffffff", "2": "#efede6", "3": "#d3cfc4", "4": "#aca698", "F": "#f1e4d8",
             "G": "#d2bcab", "E": "#1b1210", "N": "#9a6e60", "L": "#ddd5c9", "M": "#b8ae9f",
             "K": "#4a3f38", "Z": "#d2bcab"}, 34, 2, scale=0.75),
    critter("붉은 양", SHEEP_HORN, SHEEP_LEGS,
            {"1": "#e8665a", "2": "#c43a30", "3": "#962723", "4": "#641818", "F": "#f1dcc4",
             "G": "#d6b796", "E": "#1b1210", "N": "#7a4a3a", "H": "#e8c36a", "J": "#b88a32",
             "L": "#4a352c", "M": "#33241e", "K": "#1d1412", "Z": "#d6b796"}, 34, 2, scale=0.75),
    critter("적갈색 양", SHEEP_PLAIN, SHEEP_LEGS,
            {"1": "#d99a6c", "2": "#b5683d", "3": "#8a4a2a", "4": "#5c2f1c", "F": "#a8553a",
             "G": "#7f3c28", "E": "#140c0a", "N": "#3a1d14", "L": "#5a2c1e", "M": "#3e1e14",
             "K": "#1d1412", "Z": "#7f3c28"}, 34, 2, scale=0.75),
]
BY_NAME = {c["name"]: c for c in CHARACTERS}


# ---- 히든 캐릭터: 희귀한 흰양 ---------------------------------------------
# "랜덤 친구 추가"를 누를 때 RARE_CHANCE 확률로만 등장. 주변에 반짝이가 날리고
# 클릭하면 하트 대신 별이 뜬다. 한 번 만나면 "골라서 추가" 목록에 나타남.
RARE_CHANCE = 0.05
RARE_SHEEP = {
    "name": "★ 희귀한 흰양",
    "rare": True,
    "body": [
        '..............O111OOOO....',
        '...........OOO11122111O...',
        '..........O111112231122O..',
        '.........O1112222311223O..',
        '.....OOO.O11223234122311O.',
        '....O111O1113311111231123O',
        '...O111121HHH111FFF22123HO',
        '..O111122H1HH1FFFFFFF23HHO',
        '..O111223I2JHFFQEFFQEFI3JO',
        '.O1122331IJ3IFFEEFFEEFFJJO',
        'O111223122JJFFFEEFFEEFFOO.',
        'O112221222223BBFFFFFFBBO..',
        'O122232222333FFFFMMFFF4O..',
        'O2233422233334GGGGGGG4O...',
        '.O1122223333223GGGGG4O....',
        '.O22343223443344444OO.....',
        '.O3344333444444ONLO.......',
        '..O44443444444L.NL........',
        '...OONLO444OONL.NL........',
    ],
    "idle": [
        '.....NL..NL..NL.NL........',
        '.....NL..NL..NL.NL........',
        '.....KK..KK..KK.KK........',
    ],
    "walk": [[
            '.....NL..NL..NL.NL........',
            '.....KK..NL..NL.KK........',
            '.........KK..KK...........',
        ],
             [
            '.....NL..NL..NL.NL........',
            '.....NL..KK..KK.NL........',
            '.....KK.........KK........',
        ]],
    "hang": [
        '.....NL..NL..NL.NL........',
        '.....KK..KK..KK.KK........',
        '..........................',
    ],
    "colors": {'1': '#ffffff', '2': '#fbf6f4', '3': '#ede2e3', '4': '#d8c8cd', 'O': '#b9a3ad', 'F': '#fde6d6', 'G': '#f6d3c0', 'E': '#2b1f22', 'Q': '#ffffff', 'B': '#f7a3b2', 'M': '#c47a72', 'H': '#ffe08a', 'I': '#f2bd4c', 'J': '#c98d2c', 'L': '#f6dccb', 'N': '#e6c4b2', 'K': '#9a7466', 'Z': '#2b1f22'},
    "blink": {(8, "Q"): "F", (8, "E"): "F", (9, "E"): "F"},
    "happy": {(8, "Q"): "E", (9, "E"): "F", (10, "E"): "F"},
    "speed": 30,
    "scale": 0.75,
}
BY_NAME[RARE_SHEEP["name"]] = RARE_SHEEP

HEART = [".O.O.", "OOOOO", "OOOOO", ".OOO.", "..O.."]
STAR = ["..O..", ".OOO.", "OOOOO", ".OOO.", ".O.O."]
TOP_ROWS = 4       # 하트가 뜰 공간


# ---- Claude 실행 --------------------------------------------------------
def launch_claude():
    cands = [CLAUDE_PATH] if CLAUDE_PATH else []
    if IS_WIN:
        env = os.path.expandvars
        cands += [
            env(r"%LOCALAPPDATA%\AnthropicClaude\claude.exe"),
            env(r"%LOCALAPPDATA%\Programs\Claude\Claude.exe"),
            env(r"%ProgramFiles%\Claude\Claude.exe"),
        ]
    for p in cands:
        if p and os.path.exists(p):
            subprocess.Popen([p], close_fds=True)
            return
    if IS_WIN:
        try:  # Claude 데스크톱 앱이 등록한 claude:// 링크
            import winreg
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "claude"))
            os.startfile("claude://")
            return
        except OSError:
            pass
    webbrowser.open("https://claude.ai")


def work_area(root):
    """작업표시줄을 뺀 화면 영역 (left, top, right, bottom). bottom = 작업표시줄 윗변."""
    if IS_WIN:
        r = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
        return r.left, r.top, r.right, r.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


# ---- 펫 ------------------------------------------------------------------
class Pet:
    def __init__(self, app, sprite, x, drop=False):
        self.app, self.sp = app, sprite
        self.s = max(2, round(app.px * sprite.get("scale", 1.0)))
        self.cols = len(sprite["body"][0])
        self.W = self.cols * self.s
        self.H = (len(sprite["body"]) + len(sprite["idle"]) + TOP_ROWS) * self.s

        self.top = tk.Toplevel(app.root)
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        if IS_WIN:
            self.top.attributes("-transparentcolor", KEY)
        self.c = tk.Canvas(self.top, width=self.W, height=self.H, bg=KEY,
                           highlightthickness=0, bd=0, cursor="hand2")
        self.c.pack()

        left, top, right, _ = app.area
        self.x = float(min(max(x, left), right - self.W))
        self.y = float(top if drop else self.ground())
        self.vx = self.vy = 0.0
        self.dir = random.choice((-1, 1))
        self.state, self.timer = ("fall" if drop else "walk"), random.uniform(3, 8)
        self.t, self.blink, self.happy, self.poof = 0.0, 2.0, 0.0, 0.0
        self.dragging, self.hist, self.pending = False, [], None
        self.rare = sprite.get("rare", False)
        self.sparks, self.spark_t = [], 0.0          # 희귀 캐릭터 반짝이
        self.burst = 1.5 if self.rare else 0.0       # 등장할 때 반짝이 폭발

        c = self.c
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_motion)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Double-Button-1>", self.on_double)
        c.bind("<Triple-Button-1>", self.on_triple)
        c.bind("<Button-3>", self.on_menu)
        self.place()

    # 위치 ------------------------------------------------------------------
    def ground(self):
        return self.app.area[3] - self.H

    def place(self):
        self.top.geometry(f"{self.W}x{self.H}+{int(self.x)}+{int(self.y)}")

    # 마우스 ----------------------------------------------------------------
    def on_press(self, e):
        self.press = (e.x_root, e.y_root)
        self.grab = (e.x_root - self.x, e.y_root - self.y)
        self.dragging, self.hist = False, []

    def on_motion(self, e):
        if not self.dragging and math.hypot(e.x_root - self.press[0], e.y_root - self.press[1]) > 5:
            self.dragging, self.state = True, "drag"
        if self.dragging:
            self.x, self.y = e.x_root - self.grab[0], e.y_root - self.grab[1]
            self.hist = (self.hist + [(time.perf_counter(), self.x, self.y)])[-6:]
            self.place()

    def on_release(self, e):
        if self.dragging:
            self.dragging = False
            self.vx = self.vy = 0.0
            if len(self.hist) >= 2:  # 던진 속도
                (t0, x0, y0), (t1, x1, y1) = self.hist[0], self.hist[-1]
                if t1 - t0 > 0:
                    self.vx = max(-2500, min(2500, (x1 - x0) / (t1 - t0)))
                    self.vy = max(-2500, min(2500, (y1 - y0) / (t1 - t0)))
            self.state = "fall"
        elif self.state != "poof":
            self.happy = 1.0

    def on_double(self, e):
        if self.pending:
            self.app.root.after_cancel(self.pending)
        # 세 번째 클릭이 올 수 있으니 잠깐 기다렸다가 실행
        self.pending = self.app.root.after(380, self._do_launch)

    def _do_launch(self):
        self.pending = None
        self.happy = 1.0
        launch_claude()

    def on_triple(self, e):
        if self.pending:
            self.app.root.after_cancel(self.pending)
            self.pending = None
        self.vanish()

    def on_menu(self, e):
        m = tk.Menu(self.top, tearoff=0)
        full = self.app.alive() >= MAX_PETS
        m.add_command(label="랜덤 친구 추가", command=self.app.add_random,
                      state="disabled" if full else "normal")
        pick = tk.Menu(m, tearoff=0)
        for ch in CHARACTERS:
            pick.add_command(label=ch["name"], command=lambda ch=ch: self.app.add(ch))
        if self.app.found_rare:
            pick.add_separator()
            pick.add_command(label=RARE_SHEEP["name"], command=lambda: self.app.add(RARE_SHEEP))
        m.add_cascade(label="골라서 추가", menu=pick, state="disabled" if full else "normal")
        m.add_separator()
        m.add_command(label="Claude 실행", command=launch_claude)
        m.add_command(label=f"{self.sp['name']} 숨기기", command=self.vanish)
        m.add_separator()
        m.add_command(label="모두 종료", command=self.app.root.destroy)
        m.tk_popup(e.x_root, e.y_root)

    def vanish(self):
        if self.state != "poof":
            self.state, self.poof = "poof", 0.5

    # 움직임 ----------------------------------------------------------------
    def tick(self, dt):
        self.t += dt
        self.blink -= dt
        if self.blink < 0:
            self.blink = random.uniform(2, 6)
        self.happy = max(0.0, self.happy - dt)
        if self.rare:
            self.burst = max(0.0, self.burst - dt)
            self.spark_t -= dt
            if self.spark_t < 0:
                self.spark_t = 0.08 if self.burst > 0 else random.uniform(0.18, 0.4)
                self.sparks.append([random.uniform(0, self.W), random.uniform(0, self.H * 0.85),
                                    0.0, random.choice(("#ffe08a", "#ffffff", "#ffc2d1", "#bfe6ff"))])
            for sp_ in self.sparks:
                sp_[2] += dt
            self.sparks = [sp_ for sp_ in self.sparks if sp_[2] < 0.9]
        left, _, right, _ = self.app.area
        g = self.ground()

        if self.state == "poof":
            self.poof -= dt
            if self.poof <= 0:
                self.state = "gone"
                self.top.destroy()
                self.app.check_all_gone()
                return
        elif self.state == "walk":
            if self.happy < 0.5:
                self.x += self.dir * self.sp["speed"] * self.app.scale * dt
            if self.x < left:
                self.x, self.dir = left, 1
            elif self.x > right - self.W:
                self.x, self.dir = right - self.W, -1
            self.y = g
            self.timer -= dt
            if self.timer < 0:
                self.state, self.timer = "idle", random.uniform(1.5, 5)
        elif self.state == "idle":
            self.y = g
            self.timer -= dt
            if self.timer < 0:
                self.state, self.timer = "walk", random.uniform(4, 12)
                if random.random() < 0.5:
                    self.dir *= -1
        elif self.state == "fall":
            self.vy += GRAVITY * dt
            self.vx *= 0.995
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.x < left or self.x > right - self.W:   # 화면 가장자리에서 튕김
                self.x = min(max(self.x, left), right - self.W)
                self.vx = -self.vx * 0.5
            if self.y < self.app.area[1]:                   # 화면 위쪽에서 튕김
                self.y = self.app.area[1]
                self.vy = abs(self.vy) * 0.4
            if self.y >= g:
                self.y = g
                if self.vy > 500:          # 통통 튀기
                    self.vy *= -0.35
                    self.vx *= 0.6
                else:
                    self.vx = self.vy = 0.0
                    self.state, self.timer = "idle", 1.2
                    self.happy = 1.0
        if self.vx:
            self.dir = 1 if self.vx > 0 else -1
        self.place()
        self.draw()

    # 그리기 ----------------------------------------------------------------
    def draw(self):
        c, s, sp = self.c, self.s, self.sp
        c.delete("all")
        if self.state == "poof":
            k = 1 - self.poof / 0.5
            for i in range(8):
                a = i * math.pi / 4
                r = (self.W / 4) + k * self.W / 2
                cx = self.W / 2 + math.cos(a) * r * 0.8
                cy = self.H * 0.6 + math.sin(a) * r * 0.5
                c.create_rectangle(cx - s, cy - s, cx + s, cy + s, fill="#ffe08a", outline="")
            return

        walking = self.state == "walk" and self.happy < 0.5
        if self.state in ("drag", "fall"):
            legs = sp["hang"]
        elif walking:
            legs = sp["walk"][int(self.t * 8) % 2]
        else:
            legs = sp["idle"]
        rows = sp["body"] + legs
        bob = -s // 2 if walking and math.sin(self.t * 16) > 0 else 0
        hop = -s * 2 if self.happy > 0.6 and self.state in ("walk", "idle") else 0
        top = TOP_ROWS * s + bob + hop

        for j, row in enumerate(rows):
            for i in range(self.cols):
                src = i if self.dir > 0 else self.cols - 1 - i
                ch = row[src]
                if ch == ".":
                    continue
                if self.happy > 0 and (j, ch) in sp["happy"]:
                    ch = sp["happy"][(j, ch)]
                elif self.blink < 0.12 and (j, ch) in sp["blink"]:
                    ch = sp["blink"][(j, ch)]
                x, y = i * s, top + j * s
                c.create_rectangle(x, y, x + s, y + s, fill=sp["colors"][ch], outline="")

        if self.rare:
            for (sx, sy, age, col) in self.sparks:
                k = 1 - abs(age / 0.9 * 2 - 1)        # 0 → 1 → 0 으로 반짝
                arm = max(1, round(k * 2))
                u = max(2, s // 2 + 1)
                c.create_rectangle(sx - u / 2, sy - u / 2 - arm * u, sx + u / 2, sy + u / 2 + arm * u, fill=col, outline="")
                c.create_rectangle(sx - u / 2 - arm * u, sy - u / 2, sx + u / 2 + arm * u, sy + u / 2, fill=col, outline="")

        if self.happy > 0:
            hs = max(2, int(s * 0.7))
            rise = (1 - self.happy) * s * 3
            for j, row in enumerate(STAR if self.rare else HEART):
                for i, ch in enumerate(row):
                    if ch == "O":
                        x = self.W / 2 + (i - 2.5) * hs
                        y = s * 0.5 - rise + j * hs + s * 2
                        c.create_rectangle(x, y, x + hs, y + hs,
                                           fill="#ffd34d" if self.rare else "#ff6b6b", outline="")


# ---- 앱 ------------------------------------------------------------------
class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.scale = max(1.0, self.root.winfo_fpixels("1i") / 96)
        self.px = max(2, round(PIXEL * self.scale))
        self.area = work_area(self.root)
        left, _, right, _ = self.area
        self.pets = []
        self.found_rare = False
        n = len(START_PETS)
        for k, name in enumerate(START_PETS):
            if name in BY_NAME:
                x = left + (right - left) * (0.3 + 0.4 * k / max(1, n - 1))
                self.pets.append(Pet(self, BY_NAME[name], x))
        self.last = time.perf_counter()
        self.frames = 0
        self.loop()

    def alive(self):
        return sum(1 for p in self.pets if p.state != "gone")

    def add(self, sprite):
        """새 친구가 하늘에서 떨어져서 작업표시줄에 착지."""
        if self.alive() >= MAX_PETS:
            return
        left, _, right, _ = self.area
        self.pets.append(Pet(self, sprite, random.uniform(left + 40, right - 160), drop=True))

    def add_random(self):
        rare_here = any(p.rare and p.state != "gone" for p in self.pets)
        if not rare_here and random.random() < RARE_CHANCE:
            self.found_rare = True
            self.add(RARE_SHEEP)
        else:
            self.add(random.choice(CHARACTERS))

    def check_all_gone(self):
        self.pets = [p for p in self.pets if p.state != "gone"]
        if not self.pets:
            self.root.destroy()

    def loop(self):
        now = time.perf_counter()
        dt, self.last = min(now - self.last, 0.05), now
        self.frames += 1
        try:
            if self.frames % (FPS * 2) == 0:      # 2초마다: 작업표시줄 위치 갱신 + 맨 앞으로
                self.area = work_area(self.root)
                for p in self.pets:
                    if p.state != "gone":
                        p.top.attributes("-topmost", True)
                        p.top.lift()
            for p in list(self.pets):
                if p.state != "gone" and not p.dragging:
                    p.tick(dt)
            self.root.after(int(1000 / FPS), self.loop)
        except tk.TclError:   # 종료된 뒤
            pass


if __name__ == "__main__":
    App().root.mainloop()
