#!/usr/bin/env python3
"""Offscreen PNG renders from KiCad GLB exports (full colours/materials), using VTK.

  render_glb.py board  in.glb out.png [azimuth] [elevation]
  render_glb.py jig    programmer.glb main.glb out.png [azimuth] [elevation]

`jig` stacks the main board 4 mm above the programmer on four M3 hex standoffs
under the programmer (its pogo sockets stick out 14 mm below). Same
stack as assemble_jig.py writes to STEP.
"""
import ast
import os
import sys
import vtk

HERE = os.path.dirname(os.path.abspath(__file__))
T, GAP = 1.6, 4.0   # M3 x 4 mm standoffs; 5 mm SMD pogo pins


def shared(*names):
    vals = {}
    for node in ast.parse(open(os.path.join(HERE, "common.py")).read()).body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    vals[t.id] = ast.literal_eval(node.value)
                elif isinstance(t, ast.Tuple) and isinstance(node.value, ast.Tuple):
                    for n, v in zip(t.elts, node.value.elts):
                        if n.id in names:
                            vals[n.id] = ast.literal_eval(v)
    return [vals[n] for n in names]


def load(glb, ren, z_mm=0.0):
    """Import a GLB into `ren`, converted to mm and lifted by z_mm."""
    tmp = vtk.vtkRenderer()
    imp = vtk.vtkGLTFImporter(); imp.SetFileName(glb)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(tmp)
    imp.SetRenderWindow(rw); imp.Update()
    acts = tmp.GetActors(); acts.InitTraversal()
    bounds = []
    for _ in range(acts.GetNumberOfItems()):
        a = acts.GetNextActor()
        tmp.RemoveActor(a)
        bounds.append(a.GetBounds())
        ren.AddActor(a)
        yield a
    # caller applies transforms


def add_board(glb, ren, z_mm):
    actors = list(load(glb, ren))
    # KiCad GLB: metres, +Y up (glTF). Convert to mm, Z up.
    for a in actors:
        t = vtk.vtkTransform(); t.PostMultiply()
        if a.GetUserMatrix():
            t.SetMatrix(a.GetUserMatrix())
        t.Scale(1000, 1000, 1000)
        t.RotateX(90)
        t.Translate(0, 0, z_mm)
        a.SetUserMatrix(t.GetMatrix())
    return actors


def hexpost(ren, x, y, z0, h, rgb):
    c = vtk.vtkCylinderSource(); c.SetResolution(6); c.SetRadius(5.5 / 2 / 0.866); c.SetHeight(h)
    c.CappingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(c.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*rgb)
    t = vtk.vtkTransform(); t.Translate(x, y, z0 + h / 2); t.RotateX(90)
    a.SetUserTransform(t); ren.AddActor(a)


def screw_head(ren, x, y, z, up, rgb=(0.15, 0.15, 0.17)):
    c = vtk.vtkCylinderSource(); c.SetResolution(32); c.SetRadius(2.75); c.SetHeight(1.8)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(c.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*rgb)
    t = vtk.vtkTransform(); t.Translate(x, y, z + (0.9 if up else -0.9)); t.RotateX(90)
    a.SetUserTransform(t); ren.AddActor(a)


def shoot(ren, out, az, el, size=(1600, 1200)):
    ren.SetBackground(0.96, 0.96, 0.95)
    ren.SetBackground2(0.82, 0.84, 0.86); ren.GradientBackgroundOn()
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(ren)
    rw.SetSize(*size); rw.SetMultiSamples(8)
    ren.ResetCamera()
    cam = ren.GetActiveCamera()
    # start looking at the board from the front (-y), then orbit
    fp = cam.GetFocalPoint(); d = cam.GetDistance()
    cam.SetPosition(fp[0], fp[1] - d, fp[2]); cam.SetViewUp(0, 0, 1)
    cam.Elevation(el); cam.Azimuth(az); cam.OrthogonalizeViewUp()
    ren.ResetCamera(); cam.Zoom(1.35)
    lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(ren)
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    p = vtk.vtkPNGWriter(); p.SetFileName(out); p.SetInputConnection(w.GetOutputPort()); p.Write()
    print("wrote", out)


if __name__ == "__main__":
    mode = sys.argv[1]
    ren = vtk.vtkRenderer()
    if mode == "board":
        glb, out = sys.argv[2], sys.argv[3]
        rest = sys.argv[4:]
        add_board(glb, ren, 0)
    else:
        prog, main, out = sys.argv[2], sys.argv[3], sys.argv[4]
        rest = sys.argv[5:]
        holes, H = shared("MOUNT_HOLES", "H")
        add_board(prog, ren, 0)
        add_board(main, ren, T + GAP)
        for x, y in holes:
            hexpost(ren, x, H - y, T, GAP, (0.80, 0.65, 0.30))
            screw_head(ren, x, H - y, 2 * T + GAP, True)
    az = float(rest[0]) if rest else -30
    el = float(rest[1]) if len(rest) > 1 else 35
    shoot(ren, out, az, el)
