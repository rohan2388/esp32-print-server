#!/usr/bin/env python3
"""Offscreen PNG render of a coloured STEP assembly (OCP + VTK, both ship with cadquery).
Usage: render_step.py in.step out.png [azimuth] [elevation]"""
import sys
import vtk
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDF import TDF_LabelSequence
from OCP.Quantity import Quantity_Color
from OCP.TopLoc import TopLoc_Location

src, out = sys.argv[1], sys.argv[2]
az = float(sys.argv[3]) if len(sys.argv) > 3 else 30
el = float(sys.argv[4]) if len(sys.argv) > 4 else 35

doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
r = STEPCAFControl_Reader(); r.SetColorMode(True)
r.ReadFile(src); r.Transfer(doc)
shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

def color_of(label):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if colors.GetColor_s(label, t, c):
            return (c.Red(), c.Green(), c.Blue())
    return None

parts = []          # (TopoDS_Shape with location, rgb)
def walk(label, loc, inherited):
    rgb = color_of(label) or inherited
    if shapes.IsReference_s(label):
        ref = label.__class__()
        shapes.GetReferredShape_s(label, ref)
        walk(ref, loc.Multiplied(shapes.GetLocation_s(label)), rgb)
        return
    if shapes.IsAssembly_s(label):
        kids = TDF_LabelSequence(); shapes.GetComponents_s(label, kids)
        for i in range(kids.Length()):
            walk(kids.Value(i + 1), loc, rgb)
        return
    subs = TDF_LabelSequence(); shapes.GetSubShapes_s(label, subs)
    coloured = [(subs.Value(i + 1), color_of(subs.Value(i + 1))) for i in range(subs.Length())]
    coloured = [(s, c) for s, c in coloured if c]
    base = shapes.GetShape_s(label)
    if coloured:
        # draw coloured faces/solids individually; the parent shape would paint over them
        for s, c in coloured:
            parts.append((shapes.GetShape_s(s).Moved(loc), c))
        return
    parts.append((base.Moved(loc), rgb or (0.6, 0.6, 0.6)))

top = TDF_LabelSequence(); shapes.GetFreeShapes(top)
for i in range(top.Length()):
    walk(top.Value(i + 1), TopLoc_Location(), None)

ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
for shp, rgb in parts:
    verts, tris = cq.Shape.cast(shp).tessellate(0.05, 0.3)
    if not tris:
        continue
    pts = vtk.vtkPoints()
    for v in verts:
        pts.InsertNextPoint(v.x, v.y, v.z)
    cells = vtk.vtkCellArray()
    for t in tris:
        cells.InsertNextCell(3, t)
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    nrm = vtk.vtkPolyDataNormals(); nrm.SetInputData(pd); nrm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nrm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*rgb)
    a.GetProperty().SetSpecular(0.2)
    ren.AddActor(a)

rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(ren); rw.SetSize(1400, 1100)
rw.SetMultiSamples(8)
ren.ResetCamera(); cam = ren.GetActiveCamera()
cam.Elevation(-90 + el); cam.OrthogonalizeViewUp(); cam.Azimuth(az); cam.OrthogonalizeViewUp()
ren.ResetCamera(); cam.Zoom(1.3)
light = vtk.vtkLightKit(); light.AddLightsToRenderer(ren)
rw.Render()
w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
p = vtk.vtkPNGWriter(); p.SetFileName(out); p.SetInputConnection(w.GetOutputPort()); p.Write()
print("wrote", out, "parts", len(parts))
