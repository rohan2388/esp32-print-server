"""Shared helpers for the board scripts (pcbnew API, KiCad 9).

Coordinates are mm from the board's top-left corner, y down. Both boards share the outline,
the mounting holes and the programming-pad positions, so the programmer lines up with the
main board when they are stacked on the same four M3 posts.
"""
import os
import sys
import pcbnew
from pcbnew import VECTOR2I, FromMM

LIB = "/usr/share/kicad/footprints"
LOCAL_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "footprints")  # printlink.pretty
OX, OY = 100.0, 100.0           # board origin on the KiCad page
W, H = 40.0, 52.0               # both boards

# M3 holes: shared by both boards. The programmer uses them as alignment posts.
MOUNT_HOLES = [(3.5, 8.5), (36.5, 20.0), (3.5, 33.0), (3.2, 47.8)]

# Programming pads: B.Cu test pads on the main board, pogo pins on the programmer.
# (net on the main board, label); 2 columns x 3 rows, 2.54 mm pitch, origin = first pad.
PROG_X, PROG_Y, PROG_PITCH = 8.0, 25.0, 2.54
PROG_PADS = [("VBUS_IN", "5V"), ("GND", "GND"),
             ("TXD0", "TX"), ("RXD0", "RX"),
             ("EN", "EN"), ("IO0", "IO0")]

def prog_pad_xy(i):
    return PROG_X + (i % 2) * PROG_PITCH, PROG_Y + (i // 2) * PROG_PITCH


class Pcb:
    def __init__(self, out):
        self.out = out
        self.board = pcbnew.BOARD()
        self.nets = {}
        self._rules()
        self._outline()

    # ---------------------------------------------------------- basics
    @staticmethod
    def P(x, y):
        return VECTOR2I(FromMM(OX + x), FromMM(OY + y))

    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def connect(self, fp, pads):
        for pad in fp.Pads():
            n = pads.get(pad.GetNumber())
            if n:
                pad.SetNet(self.net(n))

    def tidy(self, fp, ref_xy=None):
        """Values off the silkscreen; reference upright and small, above the part."""
        fp.Value().SetVisible(False)
        ref = fp.Reference()
        if fp.GetReference().startswith(("H", "FID")):
            ref.SetVisible(False)
            return
        ref.SetTextAngleDegrees(0)
        ref.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
        ref.SetTextThickness(FromMM(0.12))
        if ref_xy:
            ref.SetPosition(self.P(*ref_xy))
            return
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        ref.SetPosition(VECTOR2I(bb.GetCenter().x, bb.GetTop() - FromMM(0.5)))

    def place(self, lib, name, ref, value, x, y, rot=0, pads=None, ref_xy=None):
        base = LOCAL_LIB if lib == "printlink" else LIB
        fp = pcbnew.FootprintLoad(os.path.join(base, lib + ".pretty"), name)
        if fp is None:
            sys.exit(f"footprint not found: {lib}:{name}")
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(self.P(x, y))
        self.board.Add(fp)
        self.tidy(fp, ref_xy)
        self.connect(fp, pads or {})
        return fp

    def seg(self, layer, a, b, width=0.1, parent=None):
        s = pcbnew.PCB_SHAPE(parent or self.board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.P(*a)); s.SetEnd(self.P(*b))
        s.SetLayer(layer); s.SetWidth(FromMM(width))
        (parent or self.board).Add(s)

    def silk(self, text, x, y, size=1.0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(text); t.SetPosition(self.P(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(size * 0.15))
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        self.board.Add(t)

    # ---------------------------------------------------------- custom footprints
    def custom(self, ref, value, fpid, x, y):
        fp = pcbnew.FOOTPRINT(self.board)
        fp.SetReference(ref); fp.SetValue(value)
        fp.SetFPID(pcbnew.LIB_ID("printlink", fpid))
        self.board.Add(fp)
        fp.SetPosition(self.P(x, y))
        return fp

    def add_pad(self, fp, num, x, y, size, drill=None, shape=pcbnew.PAD_SHAPE_CIRCLE, back=False):
        p = pcbnew.PAD(fp)
        p.SetNumber(num)
        p.SetShape(shape)
        p.SetSize(VECTOR2I(FromMM(size), FromMM(size)))
        if drill:
            p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            p.SetDrillSize(VECTOR2I(FromMM(drill), FromMM(drill)))
            p.SetLayerSet(pcbnew.PAD.PTHMask())
        else:
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET()
            for layer in ((pcbnew.B_Cu, pcbnew.B_Mask) if back else (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste)):
                ls.AddLayer(layer)
            p.SetLayerSet(ls)
        fp.Add(p)
        p.SetPosition(self.P(x, y))
        return p

    @staticmethod
    def model(fp, filename, offset=(0, 0, 0), rot=(0, 0, 0)):
        """Replace the footprint's 3D model with one from pcb-design/kicad/3dmodels."""
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/3dmodels/" + filename
        m.m_Offset = pcbnew.VECTOR3D(*offset)
        m.m_Rotation = pcbnew.VECTOR3D(*rot)
        fp.Models().push_back(m)

    def box(self, fp, x0, y0, x1, y1, layer, width):
        for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
            self.seg(layer, a, b, width, parent=fp)

    def mounting_holes(self):
        for i, (x, y) in enumerate(MOUNT_HOLES, 1):
            self.place("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", x, y)

    def fiducials(self, spots):
        for i, (x, y) in enumerate(spots, 1):
            fp = self.place("Fiducial", "Fiducial_1mm_Mask2mm", f"FID{i}", "Fiducial", x, y)
            fp.Reference().SetVisible(False)

    # ---------------------------------------------------------- rules + outline
    def netclass(self, name, width, clearance, members, via=(0.8, 0.4)):
        ns = self.board.GetDesignSettings().m_NetSettings
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(FromMM(width)); nc.SetClearance(FromMM(clearance))
        nc.SetViaDiameter(FromMM(via[0])); nc.SetViaDrill(FromMM(via[1]))
        ns.SetNetclass(name, nc)
        for m in members:
            ns.SetNetclassPatternAssignment(m, name)

    def _rules(self):
        """PCBWay standard 2-layer capability, with margin."""
        ds = self.board.GetDesignSettings()
        ds.m_TrackMinWidth = FromMM(0.15)
        ds.m_MinClearance = FromMM(0.15)
        ds.m_ViasMinSize = FromMM(0.6)
        ds.m_MinThroughDrill = FromMM(0.3)
        ds.m_CopperEdgeClearance = FromMM(0.3)
        ds.m_HoleClearance = FromMM(0.25)
        ds.SetCopperLayerCount(2)
        self.board.SetCopperLayerCount(2)
        d = ds.m_NetSettings.GetDefaultNetclass()
        d.SetClearance(FromMM(0.2)); d.SetTrackWidth(FromMM(0.25))
        d.SetViaDiameter(FromMM(0.6)); d.SetViaDrill(FromMM(0.3))

    def _outline(self, r=1.5):
        E = pcbnew.Edge_Cuts
        self.seg(E, (r, 0), (W - r, 0)); self.seg(E, (W, r), (W, H - r))
        self.seg(E, (W - r, H), (r, H)); self.seg(E, (0, H - r), (0, r))
        for cx, cy, sx, sy in [(r, r, -1, -1), (W - r, r, 1, -1), (W - r, H - r, 1, 1), (r, H - r, -1, 1)]:
            a = pcbnew.PCB_SHAPE(self.board); a.SetShape(pcbnew.SHAPE_T_ARC)
            a.SetLayer(E); a.SetWidth(FromMM(0.1))
            a.SetArcGeometry(self.P(cx + sx * r, cy), self.P(cx + sx * r * 0.7071, cy + sy * r * 0.7071),
                             self.P(cx, cy + sy * r))
            self.board.Add(a)

    def save(self):
        self.board.GetDesignSettings().SetAuxOrigin(self.P(0, H))  # bottom-left: drill + pick-and-place origin
        self.board.Save(self.out)
        print("saved", os.path.basename(self.out), "footprints:", len(self.board.GetFootprints()),
              "nets:", len(self.nets))
