# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build the CrossSectionScanner case as a parametric FreeCAD document.

Headless (model, STLs and checks):  freecadcmd hardware/case/build_case.py
In the GUI (adds colours):          freecad hardware/case/build_case.py
Colours without a window:           QT_LOGGING_RULES="default.warning=false" CASE_BUILD_QUIT=1 \
                                    QT_QPA_PLATFORM=offscreen freecad hardware/case/build_case.py
(The logging rule stops FreeCAD 1.1 deadlocking offscreen, where its notification
pop-up logs Qt's raise() warning back into itself.)

Every size is a named cell in the Params spreadsheet. Change it there and
recompute (Ctrl+R). Axes: x forward from the tail, y to the left, z up.
Once the .FCStd is edited by hand it becomes the source; don't rebuild over it.

The handle is a closed tube in the main part. The lid covers only the head,
hooks into the handle's front end with a tongue and is screwed at the head.
"""
import math
import os
import sys

import FreeCAD as App
import MeshPart
import Part
from FreeCAD import Rotation, Vector

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.path.join(os.getcwd(), "hardware", "case")
FCSTD = os.path.join(HERE, "scanner_case.FCStd")
STL_DIR = os.path.join(HERE, "stl")
MAG_CLEAR = 60  # fixings nearer the IMU than this must be non-magnetic

# name, value or formula, note
PARAMS = [
    ("wall", 2.4, "shell wall"),
    ("bodyH", 44, "body height, handle and head"),
    ("lidT", 4, "lid thickness"),
    ("handleL", 70, "closed tube, part of the main part"),
    ("handleW", 36, ""),
    ("handleR", 8, "handle edge radius"),
    ("handleEnd", 10, "solid front end of the handle below the wire passage, takes the lid's tongue"),
    # E32R35T board, LCDwiki E32R35T_Size.pdf (docs/). Top end (antenna) forward, USB-C to the rear
    ("boardL", 101.5, ""),
    ("boardW", 55.5, ""),
    ("pcbT", 1.6, ""),
    ("screenT", 4.2, "PCB front face to touch face (tape 0.5, LCD 2.5, touch 1.2)"),
    ("backT", 5.1, "tallest SMD on the back"),
    ("holePitchL", 94.5, "4 holes 3.2"),
    ("holePitchW", 47.9, ""),
    ("padD", 5.6, "hole pads, boss and pillar size"),
    ("rtpL", 84.36, "touch panel outline"),
    ("rtpW", 55.0, ""),
    ("rtpFront", 8.37, "touch outline from the board's top end"),
    ("winL", 77.84, "touch visible area, the window"),
    ("winW", 50.56, ""),
    ("winFront", 10.78, ""),
    ("plugSpace", 4, "beside the plug edge (right) for plugs and wires, measure"),
    ("usbPlugL", 12, "right-angle plug in the board's USB-C, reaches into the handle"),
    ("filmT", 0.2, "screen sealing film between the touch face and the top wall"),
    ("pocketD", 0.5, "pocket in the top wall's inside for the touch outline and film"),
    ("headL", "=boardL + 0.8 + 2 * wall", ""),
    ("headW", "=boardW + plugSpace + 0.6 + 2 * wall", ""),
    ("headR", 3, "head edge radius"),
    ("frontX", "=handleL + headL", "front face of the body"),
    ("axisZ", "=bodyH / 2", "lidar axis height"),
    ("boardX0", "=frontX - wall - 0.3 - boardL", "board's USB-C end"),
    ("boardY0", "=-headW / 2 + wall + 0.3 + plugSpace", "board's plug edge"),
    ("boardYc", "=boardY0 + boardW / 2", ""),
    ("touchZ", "=bodyH - wall + pocketD - filmT", "touch face"),
    ("pcbZ1", "=touchZ - screenT", "PCB front face"),
    ("pcbZ0", "=pcbZ1 - pcbT", "PCB back face"),
    # seals
    ("flangeW", 2.5, "land inside the wall round the main part's open side"),
    ("flangeT", 1.5, ""),
    ("grooveW", 2.0, "lid and plate grooves, 1.5 mm cord"),
    ("grooveD", 1.1, ""),
    ("grooveC", "=(wall + flangeW) / 2", "lid groove centre in from the outside"),
    ("passZ0", "=lidT + flangeT + 1", "wire passage from the handle, lowest point"),
    ("tongueL", 8, "lid tongue into the handle's front end"),
    ("tongueW", 10, ""),
    ("tongueT", 1.6, ""),
    ("tongueZ0", 1.2, ""),
    # lidar plate and cup
    ("plateS", 62, "plate and cup, square"),
    ("plateT", 5, ""),
    ("cupH", 21, "cup height from the plate face, below the optical head"),
    ("cupWall", 2.2, ""),
    ("plateScrewY1", 12, "M3 plate screws, lower pair"),
    ("plateScrewZ1", 10, ""),
    ("plateScrewY2", 20, "M3 plate screws, upper pair"),
    ("plateScrewZ2", 21, ""),
    ("dowelD", 3, "dowel pins locating the plate"),
    ("dowelY", 22, ""),
    ("dowelZ", 9, ""),
    ("dowelDepth", 4, "into the plate, and into the main part"),
    ("dowelBossD", 7, "inside the front wall"),
    ("dowelBossL", 4, ""),
    ("plateGrooveY", 26.5, "plate groove loop centre line, round the screws and dowels"),
    ("plateGrooveZ0", 6, ""),
    ("plateGrooveZ1", 27, ""),
    # lidar cable, out of the left side of the base, back into a PG7 gland
    ("cableD", 5, ""),
    ("cableExitH", 5, "cable centre above the lidar mounting face, measure"),
    ("bootL", 10, "strain relief boot, measure"),
    ("bootD", 8, "measure"),
    ("cableBendR", 10, ""),
    ("glandDist", 35, "cable exit to the gland face"),
    ("cableX", "=frontX + plateT + cableExitH", ""),
    ("glandX", "=cableX - glandDist", "gland face, front of the side pod"),
    ("glandY", "=lidarS / 2 + bootL + cableBendR", "gland axis"),
    ("glandHoleD", 12.7, "PG7, typical sizes, measure"),
    ("glandOutD", 15, ""),
    ("glandOutL", 18, ""),
    ("glandNutD", 17.3, "lock nut across corners"),
    ("glandNutT", 4, ""),
    ("podL", 28, "sealed side pod behind the gland face"),
    ("podY", "=glandY + glandNutD / 2 + wall + 0.5", "outer side of the pod"),
    # RPLIDAR C1, datasheet
    ("lidarS", 55.6, "base square"),
    ("lidarBaseH", 23.1, ""),
    ("lidarHeadH", 18.2, ""),
    ("lidarHeadD", 50, "optical head diameter, measure"),
    ("lidarHole", 43, "M2.5 square pitch"),
    ("laserH", 29.8, "scan plane above the base"),
    # cells and clamping
    ("cellD", 18.5, "18650"),
    ("cellL", 69, "with tabs"),
    ("cellPitch", 20, ""),
    ("frameT", 3, "board frame, cradles the cells, pillars up to the board's holes"),
    ("frameZ0", "=pcbZ0 - backT - 0.5 - frameT", ""),
    ("cellX0", "=frontX - wall - 0.3 - 5 - cellL", "cells forward, away from the IMU"),
    ("cellZc", "=frameZ0 + 0.75 - cellD / 2", "cell axis height"),
    ("strapT", 2, "cell straps"),
    ("strapW", 6, ""),
    ("strapZ0", "=cellZc - cellD / 2 - strapT + 0.25", ""),
    ("clampX1", "=cellX0 + 10", "strap bosses, on the side walls"),
    ("clampX2", "=cellX0 + cellL - 10", ""),
    ("clampY", "=headW / 2 - wall - 2.8", ""),
    ("clampBossD", 6, ""),
    ("clampInsD", 3.6, "M2.5 heat-set insert"),
    # lid fixing, head only
    ("lidBossD", 6, ""),
    ("lidInsD", 4.0, "M3 heat-set insert"),
    ("lidScrewD", 3.4, ""),
    ("lidX1", "=cellX0 + 3.5", ""),
    ("lidX2", "=frontX - 9", ""),
    ("lidY", "=headW / 2 - 5.6", "clear of the groove"),
    # IMU (GY-85) upright on standoffs from the tail end wall
    ("imuL", 22, "upright"),
    ("imuW", 17, "across"),
    ("imuT", 1.6, ""),
    ("imuStand", 3, "standoff length"),
    ("imuX0", "=wall + imuStand", ""),
    ("imuZ0", 15, "above the lanyard block"),
    ("imuPostD", 5, ""),
    # controls, fittings and wiring
    ("btnX", 50, "thumb button on the handle top, clear of the USB plug"),
    ("btnD", 12, "panel switch hole"),
    ("ringOD", 17, "guard ring"),
    ("ringID", 14, ""),
    ("ringH", 2, ""),
    ("usbBodyD", 16, "nut and body inside"),
    ("usbBodyL", 20, ""),
    ("usbX", "=handleL + wall + usbBodyD / 2 + 3", "USB-C screw-cap socket, right side under the board"),
    ("usbZ", 16, ""),
    ("usbD", 12.2, "panel hole, measure the socket"),
    ("boostL", 15, "5 V boost, choose a module this size"),
    ("boostW", 14, ""),
    ("boostT", 6, ""),
    ("boostX0", "=handleL + wall + flangeW + 8", "left side under the board"),
    ("lanyardD", 4, ""),
    ("lanyardBlock", 8, "solid block in the tail for the lanyard hole"),
    ("wireRibY", -9, "wire channel along the handle top, right of the button"),
    ("wireRibH", 6, ""),
    ("wireRibT", 1.2, ""),
]

doc = None


def P(name):
    return f"Params.{name}"


def ex(v):
    return f"({v})"


def setx(obj, prop, expr):
    obj.setExpression(prop, str(expr))


def place(obj, x, y, z):
    setx(obj, ".Placement.Base.x", x)
    setx(obj, ".Placement.Base.y", y)
    setx(obj, ".Placement.Base.z", z)


def box(name, x, y, z, L, W, H):
    o = doc.addObject("Part::Box", name)
    setx(o, "Length", L)
    setx(o, "Width", W)
    setx(o, "Height", H)
    place(o, x, y, z)
    return o


def cyl(name, axis, x, y, z, d, h):
    """Cylinder from (x, y, z) along +axis."""
    o = doc.addObject("Part::Cylinder", name)
    setx(o, "Radius", f"{ex(d)} / 2")
    setx(o, "Height", h)
    if axis == "x":
        o.Placement.Rotation = Rotation(Vector(0, 1, 0), 90)
    elif axis == "y":
        o.Placement.Rotation = Rotation(Vector(1, 0, 0), -90)
    place(o, x, y, z)
    return o


def halfspace(name, sign, c, x0, L):
    """Everything above a 45 degree plane along x: z - y > c (sign 1) or z + y > c (sign -1)."""
    size = 400
    h = size / 2 * math.sqrt(0.5)
    o = doc.addObject("Part::Box", name)
    o.Length = 1
    setx(o, "Length", L)
    o.Width = o.Height = size
    o.Placement.Rotation = Rotation(Vector(1, 0, 0), 45 * sign)
    place(o, x0, -h, f"{ex(c)} {'-' if sign > 0 else '+'} {h}")
    return o


def frustum(name, x0, x1, y0, y1, z0, z1):
    """Hole widening at 45 degrees from the rectangle at z0 up to z1."""
    o = doc.addObject("Part::Wedge", name)
    o.Placement.Rotation = Rotation(Vector(1, 0, 0), 90)  # wedge y is up, wedge z is -y
    grow = f"({ex(z1)} - {ex(z0)})"
    for prop, v in [("Xmin", x0), ("Xmax", x1), ("Ymin", z0), ("Ymax", z1),
                    ("Zmin", f"-{ex(y1)}"), ("Zmax", f"-{ex(y0)}"),
                    ("X2min", f"{ex(x0)} - {grow}"), ("X2max", f"{ex(x1)} + {grow}"),
                    ("Z2min", f"-{ex(y1)} - {grow}"), ("Z2max", f"-{ex(y0)} + {grow}")]:
        setx(o, prop, v)
    return o


def fuse(name, objs):
    o = doc.addObject("Part::MultiFuse", name)
    o.Shapes = objs
    o.Refine = True
    return o


def common(name, objs):
    o = doc.addObject("Part::MultiCommon", name)
    o.Shapes = objs
    return o


def cut(name, base, tool):
    o = doc.addObject("Part::Cut", name)
    o.Base = base
    o.Tool = tool
    o.Refine = True
    return o


def rrect(name, x0, L, W, z0, H, r, yc=0):
    """Prism along x, centred on y = yc, with its four long edges rounded."""
    W, H, r, yc = ex(W), ex(H), ex(r), ex(yc)
    parts = [
        box(f"{name}_a", x0, f"{yc} - ({W} / 2 - {r})", z0, L, f"{W} - 2 * {r}", H),
        box(f"{name}_b", x0, f"{yc} - {W} / 2", f"{ex(z0)} + {r}", L, W, f"{H} - 2 * {r}"),
    ]
    for i, (sy, top) in enumerate([(1, 0), (-1, 0), (1, 1), (-1, 1)]):
        y = f"{yc} + {sy} * ({W} / 2 - {r})"
        z = f"{ex(z0)} + {H} - {r}" if top else f"{ex(z0)} + {r}"
        parts.append(cyl(f"{name}_e{i}", "x", x0, y, z, f"2 * {r}", L))
    return fuse(name, parts)


def make_params():
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    sheet.set("A1", "name")
    sheet.set("B1", "mm")
    sheet.set("C1", "note")
    for row, (name, value, note) in enumerate(PARAMS, start=2):
        sheet.set(f"A{row}", name)
        sheet.set(f"B{row}", str(value))
        sheet.setAlias(f"B{row}", name)
        if note:
            sheet.set(f"C{row}", note)
    sheet.setColumnWidth("C", 360)
    return sheet


def body_outer(prefix):
    handle = rrect(f"{prefix}Handle", 0, P("handleL"), P("handleW"), 0, P("bodyH"), P("handleR"))
    head = rrect(f"{prefix}Head", P("handleL"), P("headL"), P("headW"), 0, P("bodyH"), P("headR"))
    # sealed side pod, the gland in its front face; the cable runs to it in the open
    pod_y0 = f"{P('headW')} / 2 - {P('headR')} - 1"
    pod = rrect(f"{prefix}Pod", f"{P('glandX')} - {P('podL')}", P("podL"),
                f"{P('podY')} - {ex(pod_y0)}", 0, P("bodyH"), P("headR"), f"({P('podY')} + {ex(pod_y0)}) / 2")
    return fuse(f"{prefix}Outer", [handle, head, pod])


def sealed_inset(name, d, z0, h):
    """The lid's sealed outline (head and the pod behind the gland) in plan, moved in by d."""
    head = box(f"{name}_h", f"{P('handleL')} + {ex(d)}", f"-({P('headW')} / 2 - {ex(d)})", z0,
               f"{P('headL')} - 2 * {ex(d)}", f"{P('headW')} - 2 * {ex(d)}", h)
    y0 = f"{P('headW')} / 2 - {P('headR')} - 1"  # inside the head, joins it
    pod = box(f"{name}_p", f"{P('glandX')} - {P('podL')} + {ex(d)}", y0, z0,
              f"{P('podL')} - 2 * {ex(d)}", f"{P('podY')} - {ex(d)} - {ex(y0)}", h)
    return fuse(name, [head, pod])


def side_boss(name, x, y, sign, z0, z1, d):
    """Upright boss on a side wall, its top end cut at 45 degrees towards the wall so it prints unsupported."""
    c = cyl(f"{name}C", "z", x, y, z0, d, f"{ex(z1)} - {ex(z0)}")
    top = f"{ex(z1)} - {P('headW')} / 2 + {P('wall')} - 0.5"  # 45 degrees from the wall at z1
    return cut(name, c, halfspace(f"{name}Cut", sign, top, f"{ex(x)} - 10", 20))


def board_hole_points():
    xs = [f"{P('boardX0')} + ({P('boardL')} - {P('holePitchL')}) / 2",
          f"{P('boardX0')} + ({P('boardL')} + {P('holePitchL')}) / 2"]
    ys = [f"{P('boardYc')} - {P('holePitchW')} / 2", f"{P('boardYc')} + {P('holePitchW')} / 2"]
    return [(x, y) for x in xs for y in ys]


def lid_boss_points():
    """(x, y, sign) of the lid screws on the side walls; the pod screw is separate."""
    return [(P(x), f"{s} * {P('lidY')}", s) for x in ("lidX1", "lidX2") for s in (1, -1)]


def pod_boss_point():
    return f"{P('glandX')} - {P('podL')} + 6", f"{P('podY')} - 6"


def clamp_points():
    return [(P(x), f"{s} * {P('clampY')}", s) for x in ("clampX1", "clampX2") for s in (1, -1)]


def plate_screw_points():
    pts = []
    for y, z in [("plateScrewY1", "plateScrewZ1"), ("plateScrewY2", "plateScrewZ2")]:
        pts += [(P(y), P(z)), (f"-{P(y)}", P(z))]
    return pts


def dowel_points():
    return [(P("dowelY"), P("dowelZ")), (f"-{P('dowelY')}", P("dowelZ"))]


def imu_post_points():
    """(y, z) of the IMU standoffs, diagonal corners; measure the real holes."""
    return [(f"{P('imuW')} / 2 - 3", f"{P('imuZ0')} + 3"),
            (f"-({P('imuW')} / 2 - 3)", f"{P('imuZ0')} + {P('imuL')} - 3")]


def tongue_box(name, grow):
    g = ex(grow)
    return box(name, f"{P('handleL')} - {P('tongueL')} - {g}", f"-({P('tongueW')} / 2 + {g})",
               f"{P('tongueZ0')} - {g}", f"{P('tongueL')} + {g} + 0.5", f"{P('tongueW')} + 2 * {g}",
               f"{P('tongueT')} + 2 * {g}")


def make_main():
    w = P("wall")
    top_in = f"{P('bodyH')} - {w}"
    outer = body_outer("M")
    # the handle keeps its floor (a closed tube); the head is open underneath for the lid
    slab = fuse("MSlab", [box("MSlabHandle", -1, -100, -1, f"{P('handleL')} + 1", 200, f"{P('bodyH')} + 2"),
                          box("MSlabHead", P("handleL"), -100, P("lidT"), f"{P('headL')} + 2",
                              200, f"{P('bodyH')} + 1")])
    shell0 = common("MShell0", [outer, slab])

    # handle cavity, its floor rising at 45 degrees to the sides so it prints without a bridge
    hx1 = f"{P('handleL')} - {P('handleEnd')}"
    in_handle = common("MInHandle", [
        rrect("MInHandleR", w, f"{hx1} - {w}", f"{P('handleW')} - 2 * {w}", w, f"{P('bodyH')} - 2 * {w}",
              f"{P('handleR')} - {w}"),
        halfspace("MInHandleV1", 1, w, -1, P("handleL")), halfspace("MInHandleV2", -1, w, -1, P("handleL"))])
    px0 = f"{hx1} - 1"
    px1 = f"{P('handleL')} + {w} + {P('flangeW')} + 1"
    passage = common("MPassage", [
        box("MPassageB", px0, f"-({P('handleW')} / 2 - {w})", P("passZ0"), f"{px1} - {ex(px0)}",
            f"{P('handleW')} - 2 * {w}", f"{top_in} - {P('passZ0')}"),
        halfspace("MPassageV1", 1, P("passZ0"), px0, 40), halfspace("MPassageV2", -1, P("passZ0"), px0, 40)])
    in_sealed = sealed_inset("MInSealed", w, f"{P('lidT')} - 1", f"{top_in} - {P('lidT')} + 1")
    shell = cut("MShell", shell0, fuse("MInner", [in_handle, passage, in_sealed]))

    # land for the lid's gasket round the open side
    flange = cut("MFlange", sealed_inset("MFlangeO", w, P("lidT"), P("flangeT")),
                 sealed_inset("MFlangeI", f"{w} + {P('flangeW')}", f"{P('lidT')} - 1", f"{P('flangeT')} + 2"))
    adds = [flange]
    for i, (x, y, s) in enumerate(lid_boss_points()):
        adds.append(side_boss(f"MLidBoss{i}", x, y, s, P("lidT"), P("frameZ0"), P("lidBossD")))
    px, py = pod_boss_point()
    adds.append(cyl("MPodBoss", "z", px, py, P("lidT"), P("lidBossD"), f"{top_in} - {P('lidT')} + 0.5"))
    for i, (x, y, s) in enumerate(clamp_points()):
        adds.append(side_boss(f"MClampBoss{i}", x, y, s, f"{P('strapZ0')} + {P('strapT')}", P("frameZ0"),
                              P("clampBossD")))
    for i, (x, y) in enumerate(board_hole_points()):
        adds.append(cyl(f"MBoardBoss{i}", "z", x, y, P("pcbZ1"), P("padD"), f"{top_in} - {P('pcbZ1')} + 0.5"))
    for i, (y, z) in enumerate(imu_post_points()):
        adds.append(cyl(f"MImuPost{i}", "x", f"{w} - 0.5", y, z, P("imuPostD"), f"{P('imuStand')} + 0.5"))
    for i, (y, z) in enumerate(dowel_points()):
        adds.append(cyl(f"MDowelBoss{i}", "x", f"{P('frontX')} - {w} - {P('dowelBossL')}", y, z, P("dowelBossD"),
                        f"{P('dowelBossL')} + 0.5"))
    adds.append(box("MLanyardBlock", f"{w} - 0.5", -20, 0, f"{P('lanyardBlock')} + 0.5", 40,
                    f"{w} + {P('lanyardBlock')}"))
    adds.append(box("MWireRib", f"{P('imuX0')} + {P('imuT')} + 3", f"{P('wireRibY')} - {P('wireRibT')} / 2",
                    f"{top_in} - {P('wireRibH')}", f"{hx1} - {P('imuX0')} - {P('imuT')} - 3", P("wireRibT"),
                    f"{P('wireRibH')} + 0.5"))
    body = common("MBody", [fuse("MAdds", [shell] + adds), shell0])

    ring = cut("MRing", cyl("MRingO", "z", P("btnX"), 0, f"{P('bodyH')} - 0.5", P("ringOD"), f"{P('ringH')} + 0.5"),
               cyl("MRingI", "z", P("btnX"), 0, f"{P('bodyH')} - 1", P("ringID"), f"{P('ringH')} + 2"))
    body = fuse("MBodyRing", [body, ring])

    bx1 = f"{P('boardX0')} + {P('boardL')}"  # board's top end
    holes = [
        # pocket for the touch panel and film inside, window widening outwards for the stylus
        box("MPocket", f"{bx1} - {P('rtpFront')} - {P('rtpL')} - 0.2", f"{P('boardYc')} - {P('rtpW')} / 2 - 0.2",
            f"{top_in} - 0.01", f"{P('rtpL')} + 0.4", f"{P('rtpW')} + 0.4", f"{P('pocketD')} + 0.01"),
        frustum("MWindow", f"{bx1} - {P('winFront')} - {P('winL')}", f"{bx1} - {P('winFront')}",
                f"{P('boardYc')} - {P('winW')} / 2", f"{P('boardYc')} + {P('winW')} / 2",
                f"{top_in} + {P('pocketD')} - 0.01", f"{P('bodyH')} + 0.01"),
        cyl("MBtnHole", "z", P("btnX"), 0, f"{top_in} - 1", P("btnD"), f"{w} + {P('ringH')} + 3"),
        cyl("MUsbHole", "y", P("usbX"), f"-{P('headW')} / 2 - 1", P("usbZ"), P("usbD"), f"{w} + 2"),
        cyl("MGlandHole", "x", f"{P('glandX')} - {w} - 1", P("glandY"), P("axisZ"), P("glandHoleD"), f"{w} + 2"),
        cyl("MLanyardHole", "y", f"{w} + {P('lanyardBlock')} / 2", -30, f"({w} + {P('lanyardBlock')}) / 2",
            P("lanyardD"), 60),
        tongue_box("MTongueSlot", 0.2),
        box("MTongueLift", f"{P('handleL')} - {P('tongueL')} - 0.2", f"-({P('tongueW')} / 2 + 0.2)",
            f"{P('tongueZ0')} + {P('tongueT')}", f"{P('tongueL')} + 0.7", f"{P('tongueW')} + 0.4", 0.6),
    ]
    for i, (y, z) in enumerate(plate_screw_points()):
        holes.append(cyl(f"MPlateScrew{i}", "x", f"{P('frontX')} - {w} - 1", y, z, P("lidScrewD"), f"{w} + 2"))
    for i, (y, z) in enumerate(dowel_points()):
        holes.append(cyl(f"MDowelHole{i}", "x", f"{P('frontX')} - {P('dowelDepth')}", y, z, P("dowelD"),
                         f"{P('dowelDepth')} + 1"))
    for i, (x, y, _) in enumerate(lid_boss_points()):
        holes.append(cyl(f"MLidIns{i}", "z", x, y, f"{P('lidT')} - 1", P("lidInsD"), 7))
    holes.append(cyl("MPodIns", "z", px, py, f"{P('lidT')} - 1", P("lidInsD"), 7))
    for i, (x, y, _) in enumerate(clamp_points()):
        holes.append(cyl(f"MClampIns{i}", "z", x, y, f"{P('strapZ0')} + {P('strapT')} - 1", P("clampInsD"), 5))
    for i, (x, y) in enumerate(board_hole_points()):  # blind, 1 mm short of the outside
        holes.append(cyl(f"MBoardIns{i}", "z", x, y, f"{P('pcbZ1')} - 1", P("lidInsD"),
                         f"{P('bodyH')} - 1 - {P('pcbZ1')} + 1"))
    for i, (y, z) in enumerate(imu_post_points()):  # blind, 1 mm short of the outside
        holes.append(cyl(f"MImuHole{i}", "x", 1, y, z, 2.2, f"{P('imuX0')} - 1 + 1"))
    return cut("MainPart", body, fuse("MHoles", holes)), outer


def make_lid():
    outer = body_outer("L")
    lid0 = common("LLid0", [outer, box("LSlab", P("handleL"), -100, -1,
                                       f"{P('headL')} + 2", 200, f"{P('lidT')} + 1")])
    lid0 = fuse("LLidTongue", [lid0, tongue_box("LTongue", 0)])
    gi = f"{P('grooveC')} - {P('grooveW')} / 2"
    go = f"{P('grooveC')} + {P('grooveW')} / 2"
    groove = cut("LGroove", sealed_inset("LGrooveO", gi, f"{P('lidT')} - {P('grooveD')}", f"{P('grooveD')} + 1"),
                 sealed_inset("LGrooveI", go, f"{P('lidT')} - {P('grooveD')} - 1", f"{P('grooveD')} + 3"))
    holes = [groove]
    pts = [(x, y) for x, y, _ in lid_boss_points()] + [pod_boss_point()]
    for i, (x, y) in enumerate(pts):
        holes.append(cyl(f"LScrew{i}", "z", x, y, -1, P("lidScrewD"), f"{P('lidT')} + 2"))
        holes.append(cyl(f"LHead{i}", "z", x, y, -1, 6, 3))
    return cut("Lid", lid0, fuse("LHoles", holes))


def make_plate():
    fx, s, t = P("frontX"), P("plateS"), P("plateT")
    face = f"{fx} + {t}"
    plate = box("PPlate", fx, f"-{s} / 2", f"{P('axisZ')} - {s} / 2", t, s, s)
    cup_o = box("PCupO", face, f"-{s} / 2", f"{P('axisZ')} - {s} / 2", P("cupH"), s, s)
    inner = f"{s} - 2 * {P('cupWall')}"
    cup_i = box("PCupI", f"{face} - 0.01", f"-{ex(inner)} / 2", f"{P('axisZ')} - {ex(inner)} / 2",
                f"{P('cupH')} + 1", inner, inner)
    body = cut("PBody", fuse("PSolid", [plate, cup_o]), cup_i)
    holes = [  # slot in the left cup wall for the cable boot
        box("PCableSlot", f"{face} - 0.01", f"{s} / 2 - {P('cupWall')} - 0.5", f"{P('axisZ')} - {P('bootD')} / 2 - 0.5",
            f"{P('cableExitH')} + {P('bootD')} / 2 + 0.5", f"{P('cupWall')} + 1", f"{P('bootD')} + 1"),
    ]
    h = f"{P('lidarHole')} / 2"
    for i, (sy, sz) in enumerate([(1, 1), (1, -1), (-1, 1), (-1, -1)]):
        y, z = f"{sy} * {h}", f"{P('axisZ')} + {sz} * {h}"
        holes.append(cyl(f"PLidarHole{i}", "x", f"{fx} - 1", y, z, 2.8, f"{t} + 2"))
        holes.append(cyl(f"PLidarHead{i}", "x", f"{fx} - 1", y, z, 5, 3.5))
    for i, (y, z) in enumerate(plate_screw_points()):
        holes.append(cyl(f"PInsert{i}", "x", f"{fx} - 1", y, z, P("lidInsD"), 5))
    for i, (y, z) in enumerate(dowel_points()):
        holes.append(cyl(f"PDowel{i}", "x", f"{fx} - 1", y, z, P("dowelD"), f"{P('dowelDepth')} + 1"))
    # gasket groove in the back face, round the screws and dowels
    gy, gz0, gz1, gw = P("plateGrooveY"), P("plateGrooveZ0"), P("plateGrooveZ1"), P("grooveW")
    groove_o = box("PGrooveO", f"{fx} - 1", f"-({gy} + {gw} / 2)", f"{gz0} - {gw} / 2", f"{P('grooveD')} + 1",
                   f"2 * {gy} + {gw}", f"{gz1} - {gz0} + {gw}")
    groove_i = box("PGrooveI", f"{fx} - 2", f"-({gy} - {gw} / 2)", f"{gz0} + {gw} / 2", f"{P('grooveD')} + 3",
                   f"2 * {gy} - {gw}", f"{gz1} - {gz0} - {gw}")
    holes.append(cut("PGroove", groove_o, groove_i))
    return cut("LidarPlate", body, fuse("PHoles", holes))


def make_frame():
    w = P("wall")
    y1 = f"{P('headW')} / 2 - {w} - 0.3"
    y0 = f"{P('boardY0')} + 0.5"  # wires from the plug edge pass down beside it
    top = f"{P('frameZ0')} + {P('frameT')}"
    frame = box("FBox", P("boardX0"), y0, P("frameZ0"), f"{P('frontX')} - {w} - 0.3 - {P('boardX0')}",
                f"{y1} - {ex(y0)}", P("frameT"))
    pillars = [cyl(f"FPillar{i}", "z", x, y, f"{top} - 0.01", P("padD"), f"{P('pcbZ0')} - {ex(top)} + 0.01")
               for i, (x, y) in enumerate(board_hole_points())]
    tools = []
    for i, sy in enumerate((1, -1)):
        tools.append(cyl(f"FCradle{i}", "x", f"{P('boardX0')} - 1", f"{sy} * {P('cellPitch')} / 2", P("cellZc"),
                         f"{P('cellD')} + 0.5", f"{P('boardL')} + 2"))
    for i, (x, y) in enumerate(board_hole_points()):
        tools.append(cyl(f"FScrew{i}", "z", x, y, f"{P('frameZ0')} - 1", 3.4, f"{P('pcbZ0')} - {P('frameZ0')} + 2"))
    return cut("BoardFrame", fuse("FSolid", [frame] + pillars), fuse("FTools", tools))


def make_strap(n, x):
    half = f"{P('headW')} / 2 - {P('wall')} - 0.3"
    strap = box(f"S{n}Box", f"{x} - {P('strapW')} / 2", f"-({half})", P("strapZ0"), P("strapW"), f"2 * ({half})",
                P("strapT"))
    tools = [cyl(f"S{n}Cradle{i}", "x", f"{x} - 10", f"{sy} * {P('cellPitch')} / 2", P("cellZc"),
                 f"{P('cellD')} + 0.5", 20) for i, sy in enumerate((1, -1))]
    tools += [cyl(f"S{n}Hole{i}", "z", x, f"{sy} * {P('clampY')}", f"{P('strapZ0')} - 1", 2.8, f"{P('strapT')} + 2")
              for i, sy in enumerate((1, -1))]
    return cut(f"CellStrap{n}", strap, fuse(f"S{n}Tools", tools))


def make_board():
    """E32R35T as blocks: touch panel, PCB, parts on the back, USB-C with its plug, plugs on the right edge."""
    x0, yc, y0 = P("boardX0"), P("boardYc"), P("boardY0")
    x1 = f"{x0} + {P('boardL')}"
    b0 = P("pcbZ0")
    return fuse("Board", [
        box("DScreen", f"{x1} - {P('rtpFront')} - {P('rtpL')}", f"{yc} - {P('rtpW')} / 2", P("pcbZ1"),
            P("rtpL"), P("rtpW"), P("screenT")),
        box("DPcb", x0, y0, b0, P("boardL"), P("boardW"), P("pcbT")),
        box("DBack", f"{x0} + 7", y0, f"{b0} - {P('backT')}", f"{P('boardL')} - 14", P("boardW"), P("backT")),
        box("DUsbC", f"{x0} - 0.5", f"{yc} - 4.5", f"{b0} - 3.3", 8, 9, 3.3),
        box("DUsbPlug", f"{x0} - {P('usbPlugL')}", f"{yc} - 6", f"{b0} - 8", f"{P('usbPlugL')} - 0.5", 12, 9),
        box("DPlugs", f"{x0} + 10", f"{y0} - {P('plugSpace')}", f"{b0} - 5", f"{P('boardL')} - 20",
            f"{P('plugSpace')} + 5", 5),
    ])


def make_dummies():
    fx, t = P("frontX"), P("plateT")
    base_x = f"{fx} + {t}"
    s = P("lidarS")
    lidar = fuse("Lidar", [
        box("DLidarBase", base_x, f"-{s} / 2", f"{P('axisZ')} - {s} / 2", P("lidarBaseH"), s, s),
        cyl("DLidarHead", "x", f"{base_x} + {P('lidarBaseH')}", 0, P("axisZ"), P("lidarHeadD"), P("lidarHeadH")),
    ])
    cells = [cyl(f"Cell{i}", "x", P("cellX0"), f"{sy} * {P('cellPitch')} / 2", P("cellZc"), P("cellD"), P("cellL"))
             for i, sy in enumerate((1, -1))]
    imu = box("IMU", P("imuX0"), f"-{P('imuW')} / 2", P("imuZ0"), P("imuT"), P("imuW"), P("imuL"))
    boost = box("Boost", P("boostX0"), f"{P('headW')} / 2 - {P('wall')} - {P('boostW')} - 1",
                f"{P('frameZ0')} - {P('boostT')} - 0.5", P("boostL"), P("boostW"), P("boostT"))
    usb = cyl("UsbSocket", "y", P("usbX"), f"-{P('headW')} / 2 + {P('wall')}", P("usbZ"), P("usbBodyD"),
              P("usbBodyL"))
    switch = cyl("Switch", "z", P("btnX"), 0, f"{P('bodyH')} - {P('wall')} - 18", f"{P('btnD')} - 0.2", 20)
    w, gx = P("wall"), P("glandX")
    gland = fuse("Gland", [
        cyl("DGlandOut", "x", gx, P("glandY"), P("axisZ"), P("glandOutD"), P("glandOutL")),
        cyl("DGlandThread", "x", f"{gx} - {w}", P("glandY"), P("axisZ"), f"{P('glandHoleD')} - 0.2", w),
        cyl("DGlandNut", "x", f"{gx} - {w} - {P('glandNutT')}", P("glandY"), P("axisZ"), P("glandNutD"),
            P("glandNutT")),
    ])
    boot_end = f"{P('lidarS')} / 2 + {P('bootL')}"
    bend = doc.addObject("Part::Torus", "DCableBend")
    setx(bend, "Radius1", P("cableBendR"))
    setx(bend, "Radius2", f"{P('cableD')} / 2")
    bend.Angle3 = 90
    place(bend, f"{P('cableX')} - {P('cableBendR')}", boot_end, P("axisZ"))
    cable = fuse("Cable", [
        cyl("DCableBoot", "y", P("cableX"), f"{P('lidarS')} / 2", P("axisZ"), P("bootD"), P("bootL")),
        bend,
        cyl("DCableRun", "x", f"{gx} - 12", P("glandY"), P("axisZ"), P("cableD"),
            f"{P('cableX')} - {P('cableBendR')} - {gx} + 12"),
    ])
    return [lidar, make_board(), *cells, imu, boost, usb, switch, gland, cable]


def group(name, objs):
    g = doc.addObject("App::DocumentObjectGroup", name)
    for o in objs:
        g.addObject(o)
    return g


# print orientation: (rotation, about point) for each printed part
def print_shape(obj):
    s = obj.Shape.copy()
    if obj.Name == "MainPart":
        s.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 180)  # screen face on the bed
    elif obj.Name == "LidarPlate":
        s.rotate(Vector(0, 0, 0), Vector(0, 1, 0), -90)  # plate on the bed
    b = s.BoundBox
    s.translate(Vector(-b.XMin, -b.YMin, -b.ZMin))
    return s


def scan_plane(sheet):
    """Thin disc in the scan plane, for the clearance check only."""
    x = sheet.frontX + sheet.plateT + sheet.laserH - 0.1
    return Part.makeCylinder(200, 0.2, Vector(x, 0, sheet.axisZ), Vector(1, 0, 0))


def fixings(sheet):
    """(name, point) of every screw, insert and pin, for the distance from the IMU."""
    def v(expr):
        return eval(expr.replace("Params.", "S."), {"S": sheet}) if isinstance(expr, str) else expr

    pts = []
    for i, (x, y, _) in enumerate(lid_boss_points()):
        pts.append((f"lid screw {i}", Vector(v(x), v(y), sheet.lidT)))
    for i, (x, y, _) in enumerate(clamp_points()):
        pts.append((f"strap screw {i}", Vector(v(x), v(y), sheet.strapZ0)))
    for i, (x, y) in enumerate(board_hole_points()):
        pts.append((f"board screw {i}", Vector(v(x), v(y), sheet.pcbZ0)))
    for i, (y, z) in enumerate(plate_screw_points() + dowel_points()):
        pts.append((f"plate screw or dowel {i}", Vector(sheet.frontX, v(y), v(z))))
    return pts


def checks(printed, dummies, sheet):
    out = []
    ok = True
    for o in printed:
        b = print_shape(o).BoundBox
        fits = max(b.XLength, b.YLength) <= 195 and b.ZLength <= 195
        ok &= fits
        out.append(f"{'ok  ' if fits else 'FAIL'} {o.Name}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} as printed, "
                   f"{o.Shape.Volume / 1000:.1f} cm3, valid {o.Shape.isValid()}")
    meant = {frozenset(("Cable", "Gland"))}  # the cable runs through the gland
    pairs = [(a, b) for i, a in enumerate(printed + dummies) for b in (printed + dummies)[i + 1:]
             if frozenset((a.Name, b.Name)) not in meant]
    for a, b in pairs:
        v = a.Shape.common(b.Shape).Volume
        if v > 0.01:
            ok = False
            out.append(f"FAIL {a.Name} overlaps {b.Name} by {v:.2f} mm3")
    for o in printed:
        v = o.Shape.common(scan_plane(sheet)).Volume
        if v > 0.0001:
            ok = False
            out.append(f"FAIL scan plane crosses {o.Name}")
    imu_shape = doc.getObject("IMU").Shape
    imu = imu_shape.BoundBox.Center
    motor = Vector(sheet.frontX + sheet.plateT + sheet.lidarBaseH / 2, 0, sheet.axisZ)
    out.append(f"info IMU to lidar motor {(motor - imu).Length:.0f} mm")
    for name in ("Cell0", "Boost", "UsbSocket", "Switch", "Gland", "Board"):
        d = doc.getObject(name).Shape.distToShape(imu_shape)[0]
        out.append(f"info IMU to {name} {d:.0f} mm (nearest)")
    near = sorted((Part.Vertex(p).distToShape(imu_shape)[0], n) for n, p in fixings(sheet))
    out.append(f"info nearest fixing to the IMU: {near[0][1]} {near[0][0]:.0f} mm")
    for d, n in near:
        if d < MAG_CLEAR:
            out.append(f"info non-magnetic needed: {n} {d:.0f} mm from the IMU")
    length = doc.getObject("Lidar").Shape.BoundBox.XMax
    out.append(f"info overall length {length:.1f} mm")
    b = doc.getObject("MainPart").Shape.BoundBox
    out.append(f"info main part width {b.YLength:.1f} mm (y {b.YMin:.1f} to {b.YMax:.1f})")
    return ok, out


def colour(objs, rgb, transparency=0):
    if not App.GuiUp:
        return
    for o in objs:
        o.ViewObject.ShapeColor = rgb
        o.ViewObject.Transparency = transparency


def build():
    global doc
    doc = App.newDocument("scanner_case")
    sheet = make_params()
    doc.recompute()

    main, _ = make_main()
    lid = make_lid()
    plate = make_plate()
    frame = make_frame()
    straps = [make_strap(1, P("clampX1")), make_strap(2, P("clampX2"))]
    dummies = make_dummies()
    doc.recompute()

    printed = [main, lid, plate, frame, *straps]
    tops = printed + dummies + [sheet]
    construction = [o for o in doc.Objects if o not in tops]
    for o in construction:
        o.Visibility = False
    group("Printed", printed)
    group("NotPrinted", dummies)
    group("Construction", construction)

    # outer parts see-through so the inside shows; set Transparency to 0 for solid
    colour([main], (0.80, 0.82, 0.80), 60)
    colour([lid], (0.45, 0.50, 0.48), 60)
    colour([plate], (0.90, 0.55, 0.20))
    colour([frame, *straps], (0.95, 0.80, 0.30))
    colour([doc.Lidar], (0.20, 0.20, 0.22))
    colour([doc.Board], (0.20, 0.30, 0.75))
    colour([doc.Cell0, doc.Cell1], (0.20, 0.60, 0.30))
    colour([doc.IMU], (0.10, 0.45, 0.85))
    colour([doc.Boost, doc.UsbSocket, doc.Switch], (0.55, 0.55, 0.55))
    colour([doc.Gland], (0.80, 0.65, 0.25))
    colour([doc.Cable], (0.10, 0.10, 0.10))

    ok, report = checks(printed, dummies, sheet)
    print("\n".join(report))

    os.makedirs(STL_DIR, exist_ok=True)
    for o in printed:
        mesh = MeshPart.meshFromShape(Shape=print_shape(o), LinearDeflection=0.05, AngularDeflection=math.radians(10))
        mesh.write(os.path.join(STL_DIR, f"{o.Name}.stl"))
    doc.saveAs(FCSTD)
    print(f"saved {FCSTD}, STLs in {STL_DIR}")
    print("all checks passed" if ok else "SOME CHECKS FAILED")
    return ok


ok = build()
if App.GuiUp:
    import FreeCADGui as Gui
    if os.environ.get("CASE_BUILD_QUIT"):  # build with colours, then close
        os._exit(0 if ok else 1)
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")
elif __name__ == "__main__":
    sys.exit(0 if ok else 1)
