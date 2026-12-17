import datetime, math
import cadquery as cq, ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir, gp_Pln
from OCP.BRepLib import BRepLib
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.TopAbs import TopAbs_REVERSED
from reportlab.pdfbase.pdfmetrics import stringWidth
from titleblock import elements, LOGO

AXES = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]

def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def polylines(edges, uv):
    out = []
    for e in edges:
        n = 1 if e.geomType() == "LINE" else 24
        out.append([uv(e.positionAt(i/n)) for i in range(n+1)])
    return out

def project(shape, normal, xdir):
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*normal), gp_Dir(*xdir))))
    algo.Update()
    algo.Hide()
    res = HLRBRep_HLRToShape(algo)
    edges = []
    for comp in (res.VCompound(), res.OutLineVCompound()):
        if not comp.IsNull():
            BRepLib.BuildCurves3d_s(comp)
            edges += cq.Shape.cast(comp).Edges()
    return polylines(edges, lambda p: (p.x, p.y))

def normalize(lines):
    xs = [p[0] for l in lines for p in l]
    ys = [p[1] for l in lines for p in l]
    x0, y0 = min(xs), min(ys)
    return ([[(x-x0, y-y0) for x, y in l] for l in lines], max(xs)-x0, max(ys)-y0)

def holes(shape, lo, order):
    found = set()
    for f in shape.Faces():
        if f.geomType() != "CYLINDER" or f.wrapped.Orientation() != TopAbs_REVERSED:
            continue
        s = BRepAdaptor_Surface(f.wrapped)
        if s.LastUParameter()-s.FirstUParameter() < 2*math.pi-0.01:
            continue
        cyl, c = s.Cylinder(), f.Center()
        d = cyl.Axis().Direction()
        axis = max(range(3), key=lambda i: abs((d.X(), d.Y(), d.Z())[i]))
        pos = [c.toTuple()[i]-lo[i] for i in order]
        found.add((round(2*cyl.Radius(), 2), "LBH"[order.index(axis)], *[round(v, 2) for v in pos]))
    return sorted(found, key=lambda h: (h[0], h[2]))

def analyse(path):
    shape = cq.importers.importStep(path).val()
    bb = shape.BoundingBox()
    lo = (bb.xmin, bb.ymin, bb.zmin)
    size = (bb.xlen, bb.ylen, bb.zlen)
    order = sorted(range(3), key=lambda i: -size[i])  # Länge, Breite, Höhe
    l, w, h = (AXES[i] for i in order)
    views = {
        "Draufsicht": normalize(project(shape, cross(l, w), l)),
        "Seitenansicht": normalize(project(shape, cross(l, h), l)),
    }
    mid = [lo[i]+size[i]/2 for i in range(3)]
    mid[order[0]] += size[order[0]]*0.013  # nicht genau in der Mitte schneiden
    sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*mid), gp_Dir(*l)))
    sec.Build()
    edges = cq.Shape.cast(sec.Shape()).Edges()
    if edges:
        dot = lambda p, a: sum(x*y for x, y in zip(p.toTuple(), a))
        views["Querschnitt"] = normalize(polylines(edges, lambda p: (dot(p, w), dot(p, h))))
    return views, holes(shape, lo, order), [size[i] for i in order]

def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")

SCALES = (10, 5, 2, 1, .5, .2, .1, .05, .02, .01)
BOXES = {"Draufsicht": (25, 190, 260, 75), "Seitenansicht": (25, 105, 260, 55),
         "Querschnitt": (25, 25, 185, 55)}

def scale_for(name, w, h):
    bw, bh = BOXES[name][2:]
    fit = min(bw/max(w, 1e-6), bh/max(h, 1e-6))
    return next((v for v in SCALES if v <= fit), fit)

def scale_text(s):
    return f"{num(s)}:1" if s >= 1 else f"1:{num(1/s)}"

def write_dxf(views, data, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("KONTUR", color=7)
    doc.layers.add("MASSE", color=3)
    doc.layers.add("KOPF", color=7)
    msp = doc.modelspace()
    main = next(iter(views))
    k = 1/scale_for(main, *views[main][1:])  # Kopf passend zur Hauptansicht (1:1-Geometrie)
    y = 0
    for name, (lines, w, h) in views.items():
        for l in lines:
            msp.add_lwpolyline([(px, py+y) for px, py in l], dxfattribs={"layer": "KONTUR"})
        t = 2.5*k if name != "Querschnitt" else max(2.5, h/25)
        style = {"dimtxt": t, "dimasz": t, "dimdec": 2}
        msp.add_text(name, height=t*1.4, dxfattribs={"layer": "MASSE"}).set_placement((0, y+h+t*2))
        for dim in (msp.add_linear_dim(base=(0, y-4*t), p1=(0, y), p2=(w, y), override=style, dxfattribs={"layer": "MASSE"}),
                    msp.add_linear_dim(base=(-4*t, y), p1=(0, y), p2=(0, y+h), angle=90, override=style, dxfattribs={"layer": "MASSE"})):
            dim.render()
        y -= h + 14*t
    width = max(w for _, w, _ in views.values())
    lines, texts, (lx, ly, lw, lh) = elements(data, max(0, width-180*k), y-50*k, k)
    for a, b in lines:
        msp.add_line(a, b, dxfattribs={"layer": "KOPF"})
    for p, txt, size in texts + [((lx+3*k, ly+lh/2), "MBM DOBLER METALLBAU", 2.4*k)]:
        msp.add_text(txt, height=size*0.8, dxfattribs={"layer": "KOPF"}).set_placement((p[0], p[1]))
    doc.saveas(path)

def write_pdf(views, hole_list, size, data, path):
    c = canvas.Canvas(path, pagesize=(420*mm, 297*mm))
    c.setLineWidth(.5*mm)
    c.rect(10*mm, 10*mm, 400*mm, 277*mm)
    for name, (lines, w, h) in views.items():
        bx, by = BOXES[name][:2]
        s = scale_for(name, w, h)
        c.setLineWidth(.25*mm)
        for l in lines:
            p = c.beginPath()
            p.moveTo((bx+l[0][0]*s)*mm, (by+l[0][1]*s)*mm)
            for x, y in l[1:]:
                p.lineTo((bx+x*s)*mm, (by+y*s)*mm)
            c.drawPath(p)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(bx*mm, (by+h*s+4)*mm, f"{name}  M {scale_text(s)}")
        c.setFont("Helvetica", 8)
        c.setLineWidth(.13*mm)
        c.line(bx*mm, (by-5)*mm, (bx+w*s)*mm, (by-5)*mm)
        c.drawCentredString((bx+w*s/2)*mm, (by-4)*mm, num(w))
        c.line((bx-5)*mm, by*mm, (bx-5)*mm, (by+h*s)*mm)
        c.saveState()
        c.translate((bx-6)*mm, (by+h*s/2)*mm)
        c.rotate(90)
        c.drawCentredString(0, 0, num(h))
        c.restoreState()
    c.setFont("Helvetica-Bold", 8)
    c.drawString(300*mm, 279*mm, "Bohrungen (Ø, Achse, L / B / H)")
    c.setFont("Helvetica", 7)
    for i, (d, a, x, y, z) in enumerate(hole_list[:45]):
        c.drawString(300*mm, (274-i*4.4)*mm, f"Ø{num(d)}   {a}   {num(x)} / {num(y)} / {num(z)}")
    if len(hole_list) > 45:
        c.drawString(300*mm, 74*mm, f"... {len(hole_list)-45} weitere nicht gelistet")
    c.drawString(230*mm, 62*mm, f"Werkstoff: {data.get('material') or '-'}   Maße in mm: " + " x ".join(map(num, size)))
    lines, texts, logo = elements(data, 230, 10)
    c.setLineWidth(.2*mm)
    for a, b in lines:
        c.line(a[0]*mm, a[1]*mm, b[0]*mm, b[1]*mm)
    c.drawImage(LOGO, *(v*mm for v in logo))
    for (x, y), txt, height in texts:
        pts = height*mm
        room = (410-x-1)*mm
        pts = min(pts, pts*room/max(stringWidth(txt, "Helvetica", pts), 1))
        c.setFont("Helvetica", pts)
        c.drawString(x*mm, y*mm, txt)
    c.save()
