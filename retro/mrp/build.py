"""Emit original, deterministic, offline MRPG cartridges. No SDK assets, native code or network."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into
from zlib import crc32

ROOT = Path(__file__).resolve().parent
JMP, EQ, CALL, RET, CLOSURE = 20, 21, 25, 27, 34
LOADK, GET, SET, ADD, SUB = 1, 5, 7, 12, 13

def word(value):
    return pack("<I", value)

def string(text):
    raw = text.encode("ascii") + b"\0"
    return word(len(raw)) + raw

class Chunk:
    def __init__(self, args=0):
        self.args = args
        self.code = []
        self.constants = []
        self.children = []

    def const(self, key):
        if key not in self.constants:
            self.constants.append(key)
        return self.constants.index(key)

    def abx(self, op, a, bx):
        assert 0 <= bx < 262144
        self.code.append(word(op | (a << 24) | (bx << 6)))

    def abc(self, op, a, b, c=0):
        assert 0 <= b < 512 and 0 <= c < 512
        self.abx(op, a, (b << 9) | c)

    def save(self, name, value):
        self.abx(LOADK, 3, self.const(value))
        self.abx(SET, 3, self.const(name))

    def toggle(self, name):
        self.abx(GET, 3, self.const(name))
        self.abc(SUB, 3, 250+self.const(1), 3)
        self.abx(SET, 3, self.const(name))

    @contextmanager
    def when(self, register, value):
        self.abc(EQ, 0, register, 250+self.const(value))
        jump = len(self.code)
        self.code.append(None)
        yield
        delta = len(self.code) - jump - 1
        self.code[jump] = word(JMP | ((131071 + delta) << 6))

    def call(self, function, *args):
        self.abx(GET, 4, self.const(function))
        for i, arg in enumerate(args):
            self.abx(LOADK, 5+i, self.const(arg))
        self.abc(CALL, 4, len(args)+1, 1)

    def text(self, title, x, y, color=(234,248,242)):
        self.call("_drawText", title, x, y, *color)

    def rect(self, x, y, width, height, color):
        self.call("_drawRect", x, y, width, height, *color)

    def refresh(self):
        self.call("_dispUpEx", 0, 0, 240, 320)

    def finish(self, event):
        self.children.append(event)
        self.abx(CLOSURE, 3, 0)
        self.abx(SET, 3, self.const("dealevent"))
        return b"\x1bMRP\x80\x01" + self.binary()

    def binary(self):
        self.abc(RET, 0, 1)
        metadata = string("@start.mr") + word(0) + bytes([0, self.args, 0, 16])
        metadata += word(0)*3  # no source lines, locals or upvalues
        constants = b"".join(b"\x04"+string(k) if isinstance(k, str)
                             else b"\x03"+pack("<i", k) for k in self.constants)
        children = b"".join(child.binary() for child in self.children)
        assert len(self.constants) <= 256 and len(self.code) <= 2048
        return (metadata + word(len(self.constants)) + constants +
                word(len(self.children)) + children + word(len(self.code)) + b"".join(self.code))

DARK = (13,34,48)
TEAL = (135,229,197)
BOX = (34,69,86)

def keylab():
    root, event = Chunk(), Chunk(3)
    root.call("_clearScr", *DARK)
    root.text("K21  /  KEY LAB", 10, 8, TEAL)
    root.text("RIGHT SOFT  /  EXIT", 10, 294, TEAL)
    keys = [(17, "L"),(12, "UP"),(18, "R"),(14, "<"),(20, "OK"),(15, ">"),(13, "DN")]
    keys += [(n, str(n)) for n in range(1,10)] + [(10,"*"), (0,"0"), (11,"#")]
    for i, (key, label) in enumerate(keys):
        slot = i if i<6 else 7 if i==6 else i+2
        x, y = 7 + (slot%3)*76, 37 + (slot//3)*36
        def tile(c, on):
            c.rect(x, y, 72, 32, TEAL if on else BOX)
            c.text(label, x+36-4*len(label), y+8, DARK if on else (255,255,255))
        tile(root, False)
        with event.when(1, key):
            with event.when(0, 0):
                tile(event, True)
            with event.when(0, 1):
                tile(event, False)
                if key == 18:
                    event.call("_exit")
            event.refresh()
    root.refresh()
    return root.finish(event)

def neighbors(key):
    for other in range(1,10):
        if abs((key-1)//3-(other-1)//3) + abs((key-1)%3-(other-1)%3) <= 1:
            yield other

def lights():
    root, event = Chunk(), Chunk(3)
    names = ["tile"+str(i) for i in range(1,10)]
    def reset(code):
        for name in names:
            code.save(name, 1)
        for key in (1, 5, 8):
            for near in neighbors(key):
                code.toggle(names[near-1])
    def render(code):
        code.call("_clearScr", *DARK)
        code.text("K21  /  NINE LIGHTS", 12, 9, TEAL)
        code.abx(LOADK, 2, code.const(0))
        for i, name in enumerate(names):
            code.abx(GET, 3, code.const(name))
            code.abc(ADD, 2, 2, 3)
            x, y = 13 + (i%3)*73, 43 + (i//3)*70
            for state in (0,1):
                with code.when(3, state):
                    code.rect(x, y, 67, 64, (252,184,70) if state else BOX)
                    code.text(str(i+1), x+30, y+23, DARK if state else TEAL)
        code.text("1-9  LIGHT THE GRID", 13, 256)
        with code.when(2, 9):
            code.rect(0, 252, 240, 29, TEAL)
            code.text("ALL NINE LIT !", 59, 257, DARK)
        code.text("#  RESET     *  EXIT", 13, 290, TEAL)
        code.refresh()
    reset(root)
    render(root)
    with event.when(0, 0):
        for key in (10, 18):
            with event.when(1, key):
                event.call("_exit")
        with event.when(1, 11):
            reset(event)
        for key in range(1,10):
            with event.when(1, key):
                for near in neighbors(key):
                    event.toggle(names[near-1])
        render(event)
    return root.finish(event)

def package(stem, program, appid):
    filename = b"start.mr\0"
    label = stem.encode("ascii")
    index_start = 240
    records = index_start + 16 + len(filename)
    payload = records + 8 + len(filename)
    data = bytearray(240)
    pack_into("<4sIII", data, 0, b"MRPG", records-8, payload+len(program), index_start)
    pack_into("<12s24s", data, 16, label[:7]+b".mrp", label)
    pack_into("<IIII", data, 68, appid, 1, 1, 10002)
    pack_into("<40s64s", data, 88, b"K21", b"K21 offline demo")
    pack_into(">II", data, 192, appid, 1)
    data[208] = 1
    data += word(len(filename))+filename+word(payload)+word(len(program))+word(0)
    data += word(len(filename))+filename+word(len(program))+program
    pack_into("<I", data, 84, crc32(data))
    (ROOT/(stem+".mrp")).write_bytes(data)
    print(stem, len(data), sha256(data).hexdigest())

if __name__ == "__main__":
    package("KeyLab", keylab(), 21001)
    package("NineLights", lights(), 21002)
