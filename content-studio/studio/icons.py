"""Simple line drawings for the cards. Each draws inside a box of size s centred on (cx, cy)."""
INK, RED, PAPER, GREY, SKIN = "#1B1B1B", "#C8321F", "#F6F1E4", "#8A8371", "#EBCBB0"


class Pen:
    def __init__(self, dr, cx, cy, s):
        self.d, self.cx, self.cy, self.u, self.w = dr, cx, cy, s/100, max(3, int(s/38))

    def p(self, x, y): return (self.cx + (x-50)*self.u, self.cy + (y-50)*self.u)
    def rect(self, a, b, c, e, r=3, fill=None, line=INK):
        self.d.rounded_rectangle([self.p(a, b), self.p(c, e)], radius=r*self.u, fill=fill, outline=line, width=self.w)
    def oval(self, a, b, c, e, fill=None, line=INK):
        self.d.ellipse([self.p(a, b), self.p(c, e)], fill=fill, outline=line, width=self.w)
    def line(self, *xy, fill=INK, k=1):
        self.d.line([self.p(*q) for q in xy], fill=fill, width=int(self.w*k), joint="curve")
    def poly(self, *xy, fill=INK): self.d.polygon([self.p(*q) for q in xy], fill=fill, outline=INK, width=self.w)
    def arc(self, a, b, c, e, s, t, fill=INK, k=1):
        self.d.arc([self.p(a, b), self.p(c, e)], s, t, fill=fill, width=int(self.w*k))


def smile(q):
    """An older man with a mouth that smiles and eyes that do not."""
    q.poly((18, 100), (26, 84), (42, 78), (58, 78), (74, 84), (82, 100), fill="#7C93A8")
    q.oval(17, 40, 27, 58, SKIN); q.oval(73, 40, 83, 58, SKIN)
    q.oval(22, 10, 78, 84, SKIN)
    q.d.pieslice([q.p(23, 34), q.p(77, 85)], 12, 168, fill="#E9E9E6", outline=INK, width=q.w)
    q.d.pieslice([q.p(35, 50), q.p(65, 74)], 0, 180, fill="white", outline=INK, width=q.w)
    q.line((35, 62), (65, 62))
    q.arc(41, 40, 59, 58, 30, 150)
    for x in (31, 55):
        q.oval(x, 38, x+14, 46, "white")
        q.d.ellipse([q.p(x+5, 39), q.p(x+9.5, 45)], fill=INK)
        q.arc(x, 43, x+14, 52, 20, 160, GREY)
    q.line((30, 35), (45, 30), k=1.4); q.line((70, 35), (55, 30), k=1.4)
    q.d.pieslice([q.p(22, 8), q.p(78, 60)], 195, 345, fill="#E9E9E6", outline=INK, width=q.w)

def camera(q):
    q.rect(10, 30, 90, 80, 6, "white"); q.rect(35, 19, 65, 31, 3, INK); q.oval(33, 36, 67, 72, PAPER)
    q.oval(41, 44, 59, 64, INK); q.oval(77, 36, 83, 42, RED, RED)
def laptop(q):
    q.rect(18, 20, 82, 66, 3, "white"); q.poly((8, 80), (18, 67), (82, 67), (92, 80)); q.line((28, 34), (60, 34), k=1.4)
    q.line((28, 45), (72, 45), fill=GREY); q.line((28, 54), (52, 54), fill=GREY)
def search(q):
    q.oval(16, 12, 66, 62, "white"); q.line((60, 58), (86, 86), fill=RED, k=4); q.arc(25, 21, 57, 53, 190, 265, GREY)
def photo(q):
    q.rect(12, 18, 88, 82, 2, "white"); q.poly((18, 74), (40, 42), (56, 62), (66, 52), (82, 74), fill=INK); q.oval(62, 27, 74, 39, RED, RED)
def globe(q):
    q.oval(14, 14, 86, 86, "white"); q.oval(34, 14, 66, 86); q.line((14, 50), (86, 50)); q.arc(18, -8, 82, 34, 30, 150); q.arc(18, 66, 82, 108, 210, 330)
def speech(q):
    q.poly((28, 62), (28, 86), (50, 62), fill="white"); q.rect(10, 18, 90, 66, 12, "white"); q.line((26, 36), (74, 36), k=1.4); q.line((26, 49), (56, 49), fill=RED, k=1.4)
def ballot(q):
    q.rect(34, 8, 66, 52, 1, "white"); q.line((41, 28), (48, 37), (60, 17), fill=RED, k=2); q.rect(14, 46, 86, 90, 3, INK); q.line((28, 52), (72, 52), fill=PAPER, k=1.5)
def house(q):
    q.rect(22, 44, 78, 88, 1, "white"); q.poly((12, 46), (50, 12), (88, 46)); q.rect(43, 62, 57, 88, 1, RED)
def clock(q):
    q.oval(14, 14, 86, 86, "white"); q.line((50, 50), (50, 26), k=1.8); q.line((50, 50), (68, 58), fill=RED, k=1.8)
def money(q):
    q.rect(8, 28, 92, 74, 3, "white"); q.oval(37, 36, 63, 66, PAPER); q.line((50, 42), (50, 60), fill=RED, k=1.6); q.oval(15, 47, 22, 55, INK); q.oval(78, 47, 85, 55, INK)
def rules(q):
    q.rect(20, 10, 80, 90, 3, "white")
    for y in (28, 48, 68): q.line((29, y), (37, y+8), fill=RED, k=1.4); q.line((37, y), (29, y+8), fill=RED, k=1.4); q.line((46, y+4), (71, y+4), k=1.4)
def stage(q):
    q.oval(41, 12, 59, 42, INK); q.arc(33, 20, 67, 54, 0, 180); q.line((50, 54), (50, 84)); q.line((32, 86), (68, 86), fill=RED, k=2)
def tools(q):
    q.oval(22, 22, 78, 78, INK); q.oval(38, 38, 62, 62, PAPER)
    for a, b in (((50, 8), (50, 24)), ((50, 76), (50, 92)), ((8, 50), (24, 50)), ((76, 50), (92, 50)), ((20, 20), (31, 31)), ((69, 69), (80, 80)), ((80, 20), (69, 31)), ((31, 69), (20, 80))): q.line(a, b, k=4)
def flame(q):
    q.poly((50, 6), (72, 38), (80, 64), (66, 90), (34, 90), (20, 64), (34, 48), (38, 58), fill=RED); q.poly((50, 48), (62, 72), (56, 90), (44, 90), (38, 72), fill=PAPER)
def people(q):
    for x, c in ((26, GREY), (74, GREY), (50, INK)):
        q.d.pieslice([q.p(x-20, 56), q.p(x+20, 116)], 180, 360, fill=c, outline=INK, width=q.w); q.oval(x-11, 28, x+11, 52, PAPER)


ICONS = {f.__name__: f for f in (smile, camera, laptop, search, photo, globe, speech, ballot, house, clock, money, rules, stage, tools, flame, people)}


def draw(name, dr, cx, cy, s):
    ICONS[name](Pen(dr, cx, cy, s))
