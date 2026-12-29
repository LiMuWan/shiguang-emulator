"""Rebuild a small, two-layer, direct-wire keypad. All dimensions are in mm.

Run 'python board.py'. No external packages. Use KiCad CLI for independent DRC.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path

BASE = Path(__file__).resolve().parent
PART = "SKRPAKE010"
URL = "https://tech.alpsalpine.com/c/products/detail/SKRPAKE010/"
FP_SW, FP_J = "SW_SKRP_4P", "FPC_Solder_24P_1mm"
NETS = ["GND"] + [f"K{i:02d}" for i in range(1, 22)]
PINS = {i: "GND" if i in (1, 13, 24) else NETS[i - (1 if i < 13 else 2)] for i in range(1, 25)}
FPITCH, PAD_X, PAD_Y = 1.0, 2.075, 1.075
F, B = "F.Cu", "B.Cu"
VIA_DIA, VIA_DRILL, Y_J, Y_LAUNCH = 0.60, 0.30, 1.60, 3.40
WIDTH, HEIGHT = 50, 61


@dataclass(frozen=True)
class Key:
    number: int
    name: str
    title: str
    x: int
    y: int
    lane: float

    @property
    def ref(self):
        return f"SW{self.number}"

    @property
    def net(self):
        return NETS[self.number]

    @property
    def port(self):
        return f"P{(self.number - 1) // 8}{(self.number - 1) % 8}"

    @property
    def pin(self):
        return self.number + (1 if self.number <= 11 else 2)


KEYS = [
    Key(1, "LEFT_SOFT", "左软键", 8, 9, 6.4),
    Key(2, "BACK", "返回", 42, 9, 4.4),
    Key(3, "CALL", "接听", 8, 19, 16.5),
    Key(4, "END", "挂断", 42, 19, 16.5),
    Key(5, "UP", "上", 25, 7, 5.3),
    Key(6, "DOWN", "下", 25, 21, 18.3),
    Key(7, "LEFT", "左", 18, 14, 11.8),
    Key(8, "RIGHT", "右", 32, 14, 11.1),
    Key(9, "OK", "确定", 25, 14, 11.9),
]
for n, name in enumerate([*map(str, range(1, 10)), "STAR", "0", "HASH"]):
    row, col = divmod(n, 3)
    y = 29 + 9 * row
    title = {"STAR": "*", "HASH": "#"}.get(name, name)
    KEYS.append(Key(10 + n, name, title, 9 + col * 16, y, y - (3.5 if row > 0 and col == 0 else 2.5)))


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "keypad-rev-a/" + name))


def write(name, data):
    path = BASE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data + "\n", encoding="utf-8", newline="\n")


def table(name, rows):
    with (BASE / name).open("w", encoding="utf-8-sig", newline="") as fp:
        csv.writer(fp).writerows(rows)


def jx(pin):
    return 25 + (pin - 12.5) * FPITCH


def netname(net):
    # Named local labels on a KiCad root sheet are scoped with '/'.
    return "/" + net


def netid(net):
    return NETS.index(net) + 1


@dataclass(frozen=True)
class Pad:
    ref: str
    pin: int
    x: float
    y: float
    w: float
    h: float
    net: str


@dataclass(frozen=True)
class Track:
    layer: str
    net: str
    x1: float
    y1: float
    x2: float
    y2: float
    width: float


@dataclass(frozen=True)
class Via:
    net: str
    x: float
    y: float


@dataclass
class Board:
    pads: list[Pad] = field(default_factory=list)
    tracks: list[Track] = field(default_factory=list)
    vias: list[Via] = field(default_factory=list)

    def path(self, layer, net, *points, width=0.2):
        for p, q in itertools.pairwise(points):
            if p != q:
                assert p[0] == q[0] or p[1] == q[1], (p, q)
                self.tracks.append(Track(layer, net, *p, *q, width))

    def build(self):
        # All contacts are individually accessible at J1. The switch diagram
        # shorts 1-2 (upper edge) and 3-4 (lower edge) even when released.
        for pin, net in PINS.items():
            x = jx(pin)
            self.pads.append(Pad("J1", pin, x, Y_J, 0.6, 2, net))
            self.path(F, net, (x, Y_J), (x, Y_LAUNCH))
            self.vias.append(Via(net, x, Y_LAUNCH))
        for k in KEYS:
            x, y, start, lane = k.x, k.y, jx(k.pin), k.lane
            for p in range(1, 5):
                self.pads.append(
                    Pad(
                        k.ref,
                        p,
                        x + (-PAD_X if p % 2 else PAD_X),
                        y + (-PAD_Y if p < 3 else PAD_Y),
                        1.05,
                        0.65,
                        k.net if p < 3 else "GND",
                    )
                )
            self.path(B, k.net, (start, Y_LAUNCH), (start, lane))
            self.vias.append(Via(k.net, start, lane))
            self.path(F, k.net, (start, lane), (x, lane), (x, y - PAD_Y))
            self.path(F, k.net, (x - PAD_X, y - PAD_Y), (x, y - PAD_Y), (x + PAD_X, y - PAD_Y))

        # Independent left and right returns, tied to the center conductor
        # on the back at the FPC. No copper zones requiring a refill.
        for pin in (1, 13, 24):
            self.path(B, "GND", (jx(pin), Y_LAUNCH), (jx(pin), Y_J), width=0.3)
        self.path(B, "GND", *((jx(i), Y_J) for i in (1, 13, 24)), width=0.3)
        for x, pin in [(3, 1), (47, 24)]:
            self.path(
                F,
                "GND",
                (jx(pin), Y_J),
                (x, Y_J),
                *((x, y + PAD_Y) for y in (9, 14, 19, 21, 29, 38, 47, 56)),
                width=0.3,
            )

        def line(y, *xs):
            self.path(F, "GND", *((x, y + PAD_Y) for x in xs), width=0.3)

        def ends(x):
            return x - PAD_X, x + PAD_X

        line(7, 25 - PAD_X, 25, 25 + PAD_X)
        self.path(F, "GND", (25, 7 + PAD_Y), (25, 9 + PAD_Y), width=0.3)
        line(9, 3, *ends(8), 25, *ends(42), 47)
        line(14, 3, *ends(18), *ends(25), *ends(32), 47)
        line(19, 3, *ends(8))
        line(19, *ends(42), 47)
        line(21, 3, *ends(25), 47)
        for y in (29, 38, 47, 56):
            line(y, 3, *ends(9), *ends(25), *ends(41), 47)
        return self

    def verify(self):
        """Conservative spacing by bounding boxes, continuity by centerlines.

        Spacing may be underestimated around a circular via or track end.
        Every edge that joins the connectivity graph crosses a center point
        or centerline, excluding false connections at box corners.
        """
        objects = [*self.pads, *self.vias, *self.tracks]
        boxes, centers, layers = [], [], []
        for obj in objects:
            if isinstance(obj, Track):
                x, X = sorted((obj.x1, obj.x2))
                y, Y = sorted((obj.y1, obj.y2))
                dx = dy = obj.width / 2
                layers.append({obj.layer})
            else:
                x = X = obj.x
                y = Y = obj.y
                if isinstance(obj, Pad):
                    dx, dy = obj.w / 2, obj.h / 2
                    layers.append({F})
                else:
                    dx = dy = VIA_DIA / 2
                    layers.append({F, B})
            centers.append((x, y, X, Y))
            boxes.append((x - dx, y - dy, X + dx, Y + dy))

        def gap(a, b):
            return math.hypot(max(0.0, a[0] - b[2], b[0] - a[2]), max(0.0, a[1] - b[3], b[1] - a[3]))

        edge = min(min(x, y, WIDTH - X, HEIGHT - Y) for x, y, X, Y in boxes)
        assert edge >= 0.49
        links = [set() for _ in objects]
        minimum = math.inf
        for a, b in itertools.combinations(range(len(objects)), 2):
            if not layers[a] & layers[b]:
                continue
            first, second = objects[a], objects[b]
            space = gap(boxes[a], boxes[b])
            if first.net != second.net:
                minimum = min(minimum, space)
                assert space >= 0.19999, (first, second, space)
            elif gap(centers[a], centers[b]) < 1e-8:
                links[a].add(b)
                links[b].add(a)
            if isinstance(first, Pad) and isinstance(second, Via):
                assert space >= 0.19999, (first, second, space)
        assert len(KEYS) == 21 and len(self.pads) == 24 + 21 * 4
        # Check the physical incidence without referencing the routing policy.
        for p in self.pads:
            if p.ref == "J1":
                expected = ["GND", *NETS[1:12], "GND", *NETS[12:], "GND"][p.pin - 1]
            else:
                expected = "GND" if p.pin in (3, 4) else f"K{int(p.ref[2:]):02d}"
            assert p.net == expected, p
        for net in NETS:
            nodes = {i for i, obj in enumerate(objects) if obj.net == net}
            pending, seen = [min(nodes)], set()
            while pending:
                index = pending.pop()
                if index not in seen:
                    seen.add(index)
                    pending.extend(links[index] - seen)
            assert nodes == seen, (net, [objects[i] for i in nodes - seen])
        return {
            "net_count": len(NETS),
            "smd_pads": len(self.pads),
            "through_vias": len(self.vias),
            "segments": len(self.tracks),
            "min_clearance_lower_bound_mm": round(minimum, 4),
            "min_edge_clearance_mm": round(edge, 4),
            "connected_nets": len(NETS),
            "electrical_graph": "PASS",
        }


def pcb_footprint(board, key=None, library=False):
    if key is None:
        fp, ref, value, x, y, label = FP_J, "J1", "FPC24", 25, Y_J, (-14, 0)
    else:
        fp, ref, value, x, y, label = FP_SW, key.ref, PART, key.x, key.y, (0, 2.45)
    if library:
        head = f'(footprint "{fp}" (version 20240108) (generator "pcbnew") (layer "F.Cu")'
    else:
        head = f'(footprint "Keys:{fp}" (layer "F.Cu") (uuid "{uid(ref + "-fp")}") (at {x} {y})'
    lines = [
        head,
        (
            f'(property "Reference" "{"REF**" if library else ref}" '
            f'(at {label[0]} {label[1]} 0) (layer "F.SilkS") '
            f"(effects (font (size .86 .86) (thickness .13))))"
        ),
        (
            f'(property "Value" "{value}" (at 0 0 0) (layer "F.Fab") (hide yes) '
            "(effects (font (size 1 1) (thickness .15))))"
        ),
    ]
    if not library:
        lines += [f'(path "/{uid(ref)}")', '(sheetname "Root")', '(sheetfile "keypad.kicad_sch")']
    lines.append("(attr smd)" if key else "(attr smd exclude_from_pos_files)")
    if key:
        lines += [
            (
                "(fp_rect (start -2.10 -1.60) (end 2.10 1.60) "
                '(stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))'
            ),
            (
                "(fp_circle (center 0 0) (end .9 0) "
                '(stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))'
            ),
            (
                "(fp_rect (start -2.85 -1.85) (end 2.85 1.85) "
                '(stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))'
            ),
            (
                "(fp_line (start -2.10 -1.80) (end 2.10 -1.80) "
                '(stroke (width .13) (type default)) (layer "F.SilkS"))'
            ),
            (
                "(fp_line (start -2.10 1.80) (end 2.10 1.80) "
                '(stroke (width .13) (type default)) (layer "F.SilkS"))'
            ),
            (
                "(fp_circle (center -2.95 -1.10) (end -2.85 -1.10) "
                '(stroke (width .16) (type default)) (fill solid) (layer "F.SilkS"))'
            ),
        ]
    else:
        lines += [
            (
                "(fp_rect (start -12.05 -1.25) (end 12.05 1.25) "
                '(stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))'
            ),
            (
                "(fp_circle (center -12.3 -.6) (end -12.15 -.6) "
                '(stroke (width .15) (type default)) (fill solid) (layer "F.SilkS"))'
            ),
        ]
    for pad in board.pads:
        if pad.ref != ref:
            continue
        layers = '"F.Cu" "F.Paste" "F.Mask"' if key else '"F.Cu" "F.Mask"'
        details = (
            ""
            if library
            else (
                f'(net {netid(pad.net)} "{netname(pad.net)}") (pintype "passive") '
                f'(uuid "{uid(f"{ref}-pad-{pad.pin}")}")'
            )
        )
        lines.append(
            f'(pad "{pad.pin}" smd rect (at {pad.x - x:g} {pad.y - y:g}) '
            f"(size {pad.w} {pad.h}) (layers {layers}) {details})"
        )
    return "\n".join(lines + [")"])


def pcb(board):
    lines = [
        """(kicad_pcb (version 20240108) (generator "pcbnew")
 (general (thickness 0.8))
 (paper "A4")
 (title_block (title "21-key direct-wire keypad") (rev "A"))
 (layers
  (0 "F.Cu" signal) (31 "B.Cu" signal)
  (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive")
  (34 "B.Paste" user) (35 "F.Paste" user)
  (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
  (38 "B.Mask" user) (39 "F.Mask" user)
  (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")
  (42 "Eco1.User" user "User.Eco1") (43 "Eco2.User" user "User.Eco2")
  (44 "Edge.Cuts" user) (45 "Margin" user)
  (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")
  (48 "B.Fab" user) (49 "F.Fab" user))
 (setup (pad_to_mask_clearance 0))
 (net 0 "")"""
    ]
    for net in NETS:
        lines.append(f'(net {netid(net)} "{netname(net)}")')
    for key in [None, *KEYS]:
        lines.append(pcb_footprint(board, key))
    lines.append(
        f"(gr_rect (start 0 0) (end {WIDTH} {HEIGHT}) "
        '(stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))'
    )
    lines.append(
        '(gr_text "KP21  A" (at 43 1.6) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))'
    )
    for i, s in enumerate(board.tracks):
        lines.append(
            f"(segment (start {s.x1:g} {s.y1:g}) (end {s.x2:g} {s.y2:g}) "
            f'(width {s.width}) (layer "{s.layer}") (net {netid(s.net)}) '
            f'(uuid "{uid("seg-" + str(i))}"))'
        )
    for i, v in enumerate(board.vias):
        lines.append(
            f"(via (at {v.x} {v.y}) (size {VIA_DIA}) (drill {VIA_DRILL}) "
            f'(layers "F.Cu" "B.Cu") (net {netid(v.net)}) '
            f'(uuid "{uid("via-" + str(i))}"))'
        )
    write("keypad.kicad_pcb", "\n".join(lines + [")"]))
    write(f"Keys.pretty/{FP_SW}.kicad_mod", pcb_footprint(board, KEYS[0], True))
    write(f"Keys.pretty/{FP_J}.kicad_mod", pcb_footprint(board, None, True))
    write(
        "fp-lib-table",
        """(fp_lib_table
  (version 7)
  (lib (name "Keys")(type "KiCad")(uri "${KIPRJMOD}/Keys.pretty")(options "")(descr "Direct keypad"))
)""",
    )
    config = {
        "board": {
            "design_settings": {
                "meta": {"version": 2},
                "rules": {
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.4,
                    "min_track_width": 0.2,
                    "min_through_hole_diameter": 0.3,
                    "min_via_diameter": 0.6,
                    "min_via_annular_width": 0.13,
                    "min_hole_clearance": 0.2,
                },
            }
        },
        "meta": {"filename": "keypad.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.2,
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                }
            ],
            "meta": {"version": 3},
        },
        "sheets": [[uid("root"), ""]],
    }
    write("keypad.kicad_pro", json.dumps(config, indent=2))


def prop(name, value, x, y, size=1.1, hidden=False):
    return (
        f'(property "{name}" "{value}" (at {x:g} {y:g} 0) '
        f"(effects (font (size {size} {size})) {'(hide yes)' if hidden else ''}))"
    )


def symbol_lib(switch, prefix=""):
    name = PART if switch else "FPC24"
    fp = FP_SW if switch else FP_J
    lines = [
        f'(symbol "{prefix}{name}" (pin_names (offset .7)) (in_bom yes) (on_board yes)',
        prop("Reference", "SW" if switch else "J", 0, 3.81),
        prop("Value", name, 0, -3.81 if switch else -180.34),
        prop("Footprint", "Keys:" + fp, 0, 0, hidden=True),
        prop("Datasheet", URL if switch else "", 0, 0, hidden=True),
        f'(symbol "{name}_0_1"',
    ]
    if switch:
        for x in (-2.54, 2.54):
            lines.append(
                f"(circle (center {x} 0) (radius .35) "
                "(stroke (width .23) (type default)) (fill (type none)))"
            )
        lines.append(
            "(polyline (pts (xy -2.19 0) (xy 2.54 1.52)) "
            "(stroke (width .3) (type default)) (fill (type none)))"
        )
    else:
        lines.append(
            "(rectangle (start -12.7 2.54) (end 12.7 -177.8) "
            "(stroke (width .25) (type default)) (fill (type background)))"
        )
    lines += [")", f'(symbol "{name}_1_1"']
    for n in range(1, 5 if switch else 25):
        if switch:
            x, y, angle = (-5.08, 0, 0) if n <= 2 else (5.08, 0, 180)
            hidden, label = n % 2 == 0, "~"
        else:
            x, y, angle = 15.24, -7.62 * (n - 1), 180
            hidden, label = False, PINS[n]
        lines.append(
            f"(pin passive line (at {x:g} {y:g} {angle}) (length 2.54) "
            f'{"hide" if hidden else ""} (name "{label}" (effects (font (size 1 1)))) '
            f'(number "{n}" (effects (font (size 1 1)))))'
        )
    return "\n".join(lines + ["))"])


def symbol_instance(ref, x, y):
    switch = ref != "J1"
    name = PART if switch else "FPC24"
    fp = FP_SW if switch else FP_J
    lines = [
        (
            f'(symbol (lib_id "Keys:{name}") (at {x:g} {y:g} 0) (unit 1) '
            f'(in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")'
        ),
        prop("Reference", ref, x, y - (2.54 if switch else 5.08)),
        prop("Value", name, x, y + (2.54 if switch else 181.61)),
        prop("Footprint", "Keys:" + fp, x, y, hidden=True),
        prop("Datasheet", URL if switch else "", x, y, hidden=True),
    ]
    for n in range(1, 5 if switch else 25):
        lines.append(f'(pin "{n}" (uuid "{uid(f"{ref}-pin-{n}")}"))')
    lines.append(
        f'(instances (project "keypad" (path "/{uid("root")}" (reference "{ref}") (unit 1)))))'
    )
    return "\n".join(lines)


def schematic():
    write(
        "Keys.kicad_sym",
        "\n".join(
            [
                '(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")',
                symbol_lib(True),
                symbol_lib(False),
                ")",
            ]
        ),
    )
    write(
        "sym-lib-table",
        """(sym_lib_table
  (version 7)
  (lib (name "Keys")(type "KiCad")(uri "${KIPRJMOD}/Keys.kicad_sym")(options "")(descr "Direct keypad"))
)""",
    )
    lines = [
        '(kicad_sch (version 20231120) (generator "eeschema")',
        f'(uuid "{uid("root")}") (paper "A3")',
        '(title_block (title "KP21 | Independent active-low keys") (rev "A"))',
        "(lib_symbols",
        symbol_lib(True, "Keys:"),
        symbol_lib(False, "Keys:"),
        ")",
    ]

    def wire(x1, y1, x2, y2):
        lines.append(
            f"(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})) "
            f'(stroke (width 0.24) (type solid)) (uuid "{uid(str(len(lines)))}"))'
        )

    def label(name, x, y):
        lines.append(
            f'(label "{name}" (at {x:g} {y:g} 0) '
            f"(effects (font (size 1.27 1.27)) (justify left bottom)) "
            f'(uuid "{uid(name + "-label")}"))'
        )

    def note(text, x, y, size=1.65):
        lines.append(
            f'(text "{text}" (exclude_from_sim no) (at {x:g} {y:g} 0) '
            f"(effects (font (size {size} {size})) (justify left)) "
            f'(uuid "{uid("note" + str(len(lines)))}"))'
        )

    note("KP21   /   独立按键板    ·    21 KEYS", 30.48, 20.32, 3.81)
    note("J1     1 mm 软排线焊盘", 30.48, 29.21)
    note("1、2 脚同网    /    3、4 脚同网", 114.3, 29.21)
    note("端口", 182.88, 29.21)
    note("键名", 203.2, 29.21)
    note("装配与联调", 264.16, 29.21, 2.54)
    notes = [
        "正视键帽面，J1 从左到右编号 1 至 24。圆点指示 1 脚。",
        "三个 GND 全接。其余 21 线各经主板上拉，按下为低。",
        "板上无电源和有源器件。禁止把 J1 当作通用 FFC 口。",
        "SW1 至 SW21 都使用顶按常开开关，四脚分两组。",
        "图中 2、4 脚分别叠于 1、3 脚，板上以铜线并联。",
        "TCA6424A 的端口名仅表示主板侧约定，详见 keymap.csv。",
        "装机前逐键检查短路、组合键和回弹。先测量再选去抖窗。",
        "单板 50 × 61 mm，厚 0.8 mm。开关标称高度 2.5 mm。",
        "样机 A 版   /   需经实体打样与结构确认。",
    ]
    for i, text in enumerate(notes):
        note(text, 264.16, 43.18 + 8.89 * i)
    lines.append(symbol_instance("J1", 50.8, 40.64))
    for pin, net in PINS.items():
        y = 40.64 + (pin - 1) * 7.62
        if pin != 1:
            wire(165.1, y - 7.62, 165.1, y)
        if 1 < pin < 24:
            lines.append(
                f"(junction (at 165.1 {y:g}) (diameter 0) (color 0 0 0 0) "
                f'(uuid "{uid("junction" + str(pin))}"))'
            )
        if net == "GND":
            wire(66.04, y, 165.1, y)
            if pin == 1:
                label(net, 80.01, y)
            note("GND", 182.88, y)
            continue
        key = KEYS[int(net[1:]) - 1]
        wire(66.04, y, 134.62, y)
        wire(144.78, y, 165.1, y)
        label(net, 80.01, y)
        lines.append(symbol_instance(key.ref, 139.7, y))
        note(key.port, 182.88, y)
        note(key.title + ("  /  " + key.name if key.name != key.title else ""), 203.2, y)
    lines.append('(sheet_instances (path "/" (page "1")))')
    write("keypad.kicad_sch", "\n".join(lines + [")"]))


def tables():
    table(
        "keymap.csv",
        [
            [
                "ref",
                "net",
                "J1_pin",
                "TCA6424A_port",
                "key",
                "legend",
                "pcb_x_mm",
                "pcb_y_mm",
                "phone_x_mm",
                "phone_y_mm",
            ],
            *[
                [k.ref, k.net, k.pin, k.port, k.name, k.title, k.x, k.y, k.x + 2, k.y + 72]
                for k in KEYS
            ],
        ],
    )
    table(
        "bom.csv",
        [
            ["Reference", "Part", "Quantity", "Supplier", "Supplier code", "Notes"],
            [
                "SW1-SW21",
                PART,
                21,
                "ALPS Alpine",
                "LCSC C19724062",
                "顶按，4.2 × 3.2 × 2.5 mm，1.0 N，常开",
            ],
            ["PCB", "KP21 A", 1, "定制", "", "50 × 61 × 0.8 mm，2 层，双面阻焊，正面丝印"],
            [
                "J1",
                "24P-1.00 热压或手焊 FPC",
                1,
                "定制",
                "",
                "仅焊盘。柔性排线裸铜端尺寸、接触面、长度和应力释放待联调，不装插座",
            ],
        ],
    )
    table(
        "placement.csv",
        [
            ["Designator", "Part", "X_mm_right", "Y_mm_down", "Layer", "deg_ccw", "Pin1"],
            *[[k.ref, PART, k.x, k.y, "Top", 0, "upper-left"] for k in KEYS],
        ],
    )


def cap(k, fill="none", stroke="#364c54"):
    paint = f'fill="{fill}" stroke="{stroke}" stroke-width=".12"'
    if k.number == 9:
        return f'<circle cx="{k.x}" cy="{k.y}" r="4.35" {paint}/>'
    if 5 <= k.number <= 8:
        angle = math.atan2(k.y - 14, k.x - 25)

        def point(radius, sign):
            theta = angle + sign * math.radians(42)
            return f"{25 + radius * math.cos(theta):.4f} {14 + radius * math.sin(theta):.4f}"

        return (
            f'<path d="M{point(5, -1)} L{point(9.4, -1)} A9.4 9.4 0 0 1 {point(9.4, 1)} '
            f'L{point(5, 1)} A5 5 0 0 0 {point(5, -1)} Z" {paint}/>'
        )
    w, h, r = (12.6, 8.1, 2.2) if k.number <= 4 else (14.7, 7.3, 1.8)
    return f'<rect x="{k.x - w / 2}" y="{k.y - h / 2}" width="{w}" height="{h}" rx="{r}" {paint}/>'


def assembly(board):
    """A4 print at 100% for checking pitch, cap clearance and actuator positions."""
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
    <title>KP21 实尺寸装配核对</title>
    <style>
        text {font-family:"Segoe UI","Microsoft YaHei",sans-serif;fill:#183039}
        @page {size:A4 portrait;margin:0}
    </style>
    <rect x="0" y="0" width="210" height="297" fill="#fff"/>"""
    ]

    def text(x, y, label, size=3, weight=450, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{label}</text>'
        )

    def rect(x, y, w, h, radius=0, fill="none", border="#364c54", stroke=0.14):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{border}" stroke-width="{stroke}"/>'
        )

    def view(x, y, scale, mode):
        svg.append(f'<g transform="translate({x} {y}) scale({scale})">')
        rect(0, 0, WIDTH, HEIGHT, 0, "#fff", "#15313a", 0.16)
        if mode != "cap":
            for p in board.pads:
                rect(p.x - p.w / 2, p.y - p.h / 2, p.w, p.h, 0, "#93633a", "none")
            text(8, 2, "J1   1 ›", 1.35, 650)
            text(37.5, 2, "24", 1.35, 650)
        else:
            text(25, 2.15, "KP21   /   A", 1.5, 500, "middle")
        for k in KEYS:
            a, b = k.x, k.y
            if mode != "switch":
                svg.append(cap(k))
            if mode == "cap":
                text(a, b + 0.87, k.title, 2.25 if k.number < 10 else 2.85, 600, "middle")
                if k.title == "5":
                    rect(a - 1.45, b + 1.875, 2.9, 0.85, 0.4, "#142f37", "none")
                continue
            rect(a - 2.1, b - 1.6, 4.2, 3.2, 0.1, "none", "#077861", 0.13)
            svg.append(
                f'<path d="M{a - 0.8} {b} h1.6 M{a} {b - 0.8} v1.6" stroke="#077861" stroke-width=".12"/>'
            )
            if mode == "overlay" and k.number not in (5, 6, 7, 8):
                text(a, b + 2.62, k.net, 1.02, 550, "middle")
        svg.append("</g>")

    text(17, 19, "KP21    /    键板装配核对", 6.6, 700)
    text(193, 18, "A4     ·     REV A", 3.4, 600, "end")
    text(17, 28, "选实际大小或 100%，关闭页眉页脚及适应纸张。量准校验线后再试按。", 3.3)
    text(17, 41, "01   键帽试按   1∶1", 3.4, 650)
    text(81, 41, "02   开关核对   1∶1", 3.4, 650)
    text(143, 41, "03   校验线", 3.4, 650)
    view(17, 46, 1, "cap")
    view(81, 46, 1, "switch")
    svg.append('<path d="M143 53 h50 M143 50 v6 M193 50 v6" stroke="#17323c" stroke-width=".2"/>')
    text(168, 61, "50 mm", 3.4, 500, "middle")
    for i, item in enumerate(
        [
            "键帽板贴在薄卡纸上，",
            "以单手拇指试触各键。",
            "重点试斜向加数字 5，",
            "再试盲按返回和挂断。",
            "纸样只能核对位置。",
            "力度与回弹需用实物测。",
        ]
    ):
        text(143, 71 + i * 6.5, item, 3.1)
    text(17, 127, "04   开关与键帽轮廓   2∶1", 4, 650)
    view(17, 134, 2, "overlay")
    text(129, 141, "板左上角为原点", 3.8, 650)
    for i, item in enumerate(
        [
            "从正面看，向右为 +X，向下为 +Y。",
            "机身偏移量为 (+2, +72) mm。",
            "十字交点是开关中心。",
            "棕色矩形为正面焊盘。",
            "绿色轮廓为开关本体。",
            "深色轮廓为键帽外缘。",
            "上侧 J1 为软排线焊接区。",
        ]
    ):
        text(129, 150 + i * 7.1, item, 3)
    text(129, 208, "关键尺寸   /   mm", 3.8, 650)
    for i, label in enumerate(
        [
            "外形  50 × 61 × 0.8",
            "方向键距中心  7",
            "数字键横距  16    纵距  9",
            "开关本体  4.2 × 3.2 × 2.5",
            "焊接区  24 路，间距 1.00",
            "J1 首脚中心  (13.5, 1.6)",
        ]
    ):
        text(129, 217 + i * 7.1, label, 3)
    text(17, 273, "开关料号   SKRPAKE010     /     位置表   keymap.csv     /     正视元件面", 3.25, 600)
    text(17, 281, "保留开关中心与导向柱同轴。量产前另核对键帽裙边、公差、软排线弯折与装配干涉。", 3.1)
    write("print-1to1.svg", "\n".join(svg + ["</svg>"]))


def layout(board):
    """Dimensioned top-view assembly sheet. Copper is drawn in actual board units."""
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1450" height="890" viewBox="0 0 1450 890">
  <title>KP21 直连键板｜装配与配线</title>
  <style>text { font-family: "Segoe UI", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif }
    .mono { font-family: Consolas, monospace }</style>
  <rect width="1450" height="890" fill="#f5f6f3"/>"""
    ]

    def rect(x, y, w, h, fill, r=0, border="none", sw=0.1):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{r}" fill="{fill}" stroke="{border}" stroke-width="{sw}"/>'
        )

    def text(x, y, label, size, ink="#172c30", weight=500, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'font-weight="{weight}" fill="{ink}">{label}</text>'
        )

    teal, gray = "#067564", "#586d72"
    text(42, 55, "KP21    /    直连键板", 33, weight=700)
    text(43, 87, "21 个独立常开触点    ·    低电平按下    ·    双层板 50 × 61 × 0.8 mm", 17, gray)
    text(1408, 54, "REV   A     /     样机评审", 19, teal, 650, "end")
    text(1408, 85, "正视图    ·    单位 mm    ·    非 1∶1 出图", 15, gray, 500, "end")
    for x, w, title in [
        (40, 500, "01    按键中心"),
        (560, 500, "02    铜层叠视"),
        (1080, 330, "03    J1 线序"),
    ]:
        rect(x, 116, w, 730, "#fff", 15)
        text(x + 24, 160, title, 21, weight=700)

    svg.append('<g transform="translate(65 202) scale(9)">')
    rect(0, 0, WIDTH, HEIGHT, "#e9efed", 0, "#a2b8b2")
    text(25, 2.3, "J1    ·    24P    /    1.00", 1.35, gray, 550, "middle")
    for k in KEYS:
        button = {3: teal, 4: "#ad4434", 9: "#f5c14c"}.get(k.number, "#fff")
        ink = "#fff" if k.number in (3, 4) else "#203639"
        svg.append(cap(k, button, "#c5d3cf"))
        if 5 <= k.number <= 8:
            text(k.x, k.y + 0.84, k.title, 2.25, ink, 650, "middle")
            continue
        text(k.x, k.y + 0.08, k.title, 2.28 if k.number <= 9 else 2.96, ink, 650, "middle")
        text(k.x, k.y + 2, k.net, 1.2, ink, 450, "middle")
    svg.append("</g>")
    text(66, 795, "机身坐标 = 板坐标 + (2, 72)", 16, gray)
    text(66, 823, "键帽轮廓为提案。定位以开关中心为准。", 15, gray)

    svg.append('<g transform="translate(585 202) scale(9)">')
    rect(0, 0, WIDTH, HEIGHT, "#102d35")
    for layer in (B, F):
        for t in board.tracks:
            if layer != t.layer:
                continue
            color = "#628ce9" if layer == B else "#81e0bd" if t.net == "GND" else "#f29a55"
            svg.append(
                f'<path d="M{t.x1} {t.y1} L{t.x2} {t.y2}" stroke="{color}" '
                f'stroke-width="{t.width}" stroke-linecap="round" fill="none"/>'
            )
    for v in board.vias:
        svg.append(
            f'<circle cx="{v.x}" cy="{v.y}" r=".23" stroke="#f8c870" '
            'stroke-width=".14" fill="#142126"/>'
        )
    for p in board.pads:
        rect(p.x - p.w / 2, p.y - p.h / 2, p.w, p.h, "#ffd673")
    for k in KEYS:
        rect(k.x - 2.1, k.y - 1.6, 4.2, 3.2, "#203c46", 0.2, "#d7e3dc")
        text(k.x, k.y + 0.4, k.net, 1.28, "white", 650, "middle")
    text(12.5, 2.1, "1", 1.3, "#ffd673", 650, "end")
    text(37.5, 2.1, "24", 1.3, "#ffd673", 650)
    svg.append("</g>")
    for x, color, label in [
        (585, "#f29a55", "正面信号"),
        (745, "#628ce9", "背面走线"),
        (900, "#81e0bd", "正面地线"),
    ]:
        rect(x, 782, 18, 10, color, 2)
        text(x + 25, 793, label, 15, gray)
    text(585, 823, "顶按开关 SKRPAKE010    ·    1.0 N    /    0.15 mm", 15, gray)
    for x, label in [(1104, "脚"), (1165, "网络"), (1240, "端口"), (1320, "键名")]:
        text(x, 199, label, 15, gray)
    for pin, net in PINS.items():
        k = None if net == "GND" else KEYS[int(net[1:]) - 1]
        y = 224 + (pin - 1) * 25.75
        if k is None:
            rect(1093, y - 18, 305, 24, "#e2f3ed", 3)
        elif pin % 2 == 0:
            rect(1093, y - 18, 305, 24, "#f5f7f6", 3)
        for x, item in [
            (1104, f"{pin:02d}"),
            (1165, net),
            (1240, k.port if k else "—"),
            (1320, k.title if k else "接地"),
        ]:
            text(x, y, item, 15.5, "#172c30" if k else teal, 600 if x == 1165 else 450)
    write("layout.svg", "\n".join(svg + ["</svg>"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to retain assertions.")
    board = Board().build()
    summary = board.verify()
    pcb(board)
    schematic()
    tables()
    layout(board)
    assembly(board)
    write("geometry.json", json.dumps(summary, indent=2))
    print(summary)
