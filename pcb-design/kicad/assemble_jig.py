#!/usr/bin/env python3
"""Stack the two board STEPs into the programming jig: programmer at the bottom, four M3 x 4 mm
hex standoffs with screws, main board on top with its bottom pads on the pogo pins.
Writes fab/printlink-jig.step, keeping each board's colours.

Works on the OpenCascade document directly (OCP, ships with cadquery): cadquery's own assembly
importer rejects the Espressif module model, which repeats part names.
"""
import ast
import os
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone

HERE = os.path.dirname(os.path.abspath(__file__))
FAB = os.path.join(HERE, "..", "fab")
T = 1.6            # board thickness
GAP = 4.0          # M3 x 4 mm standoffs: 5 mm SMD pogo pins compress ~1 mm against the main board


def shared(*names):
    """Constants from common.py, read without importing it (that needs pcbnew; this needs OCP)."""
    vals = {}
    for node in ast.parse(open(os.path.join(HERE, "common.py")).read()).body:
        if not isinstance(node, ast.Assign):
            continue
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id in names:
                vals[t.id] = ast.literal_eval(node.value)
            elif isinstance(t, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for n, v in zip(t.elts, node.value.elts):
                    if n.id in names:
                        vals[n.id] = ast.literal_eval(v)
    return [vals[n] for n in names]


MOUNT_HOLES, H = shared("MOUNT_HOLES", "H")

doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
root = shapes.NewShape()
TDataStd_Name.Set_s(root, TCollection_ExtendedString("printlink-jig"))


def loc(z=0.0, x=0.0, y=0.0):
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(x, y, z))
    return TopLoc_Location(t)


def add_step(path, z):
    """Read a STEP into this document and place its top-level shapes in the jig at height z."""
    before = TDF_LabelSequence()
    shapes.GetFreeShapes(before)
    r = STEPCAFControl_Reader()
    r.SetColorMode(True); r.SetNameMode(True)
    if r.ReadFile(path) != IFSelect_RetDone:
        raise SystemExit(f"cannot read {path}")
    r.Transfer(doc)
    after = TDF_LabelSequence()
    shapes.GetFreeShapes(after)
    old = {before.Value(i + 1).Tag() for i in range(before.Length())}
    for i in range(after.Length()):
        lab = after.Value(i + 1)
        if lab.Tag() not in old and lab.Tag() != root.Tag():
            shapes.AddComponent(root, lab, loc(z))


def add_part(name, wp, rgb):
    lab = shapes.AddShape(wp.val().wrapped, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(name))
    colors.SetColor(lab, Quantity_Color(*rgb, Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    shapes.AddComponent(root, lab, loc())


add_step(os.path.join(FAB, "printlink-programmer", "printlink-programmer.step"), 0.0)
add_step(os.path.join(FAB, "printlink-s2", "printlink-s2.step"), T + GAP)

for i, (x, y) in enumerate(MOUNT_HOLES, 1):
    sx, sy = x, H - y                     # STEP frame: origin bottom-left, +y up the board
    standoff = (cq.Workplane("XY").polygon(6, 5.5 / 0.866).extrude(GAP)
                .faces(">Z").workplane().hole(3.0).translate((sx, sy, T)))
    top = 2 * T + GAP
    screw = (cq.Workplane("XY").circle(2.75).extrude(1.8).translate((sx, sy, top))
             .union(cq.Workplane("XY").circle(1.45).extrude(top).translate((sx, sy, 0))))
    add_part(f"standoff{i}", standoff, (0.80, 0.65, 0.30))
    add_part(f"screw{i}", screw, (0.20, 0.20, 0.22))

shapes.UpdateAssemblies()
out = os.path.join(FAB, "printlink-jig.step")
w = STEPCAFControl_Writer()
w.SetColorMode(True); w.SetNameMode(True)
w.Transfer(doc, STEPControl_AsIs)
w.Write(out)
print("wrote", os.path.normpath(out))
