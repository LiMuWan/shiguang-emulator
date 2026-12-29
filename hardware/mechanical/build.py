"""Build a one-piece K21 grip mock-up in mm. No enclosure cavities or moving parts."""
from pathlib import Path
from math import cos, sin, pi, radians
import csv, json, os
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire,
                                BRepBuilderAPI_MakeFace, BRepBuilderAPI_Transform)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Ax1, gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Writer, STEPControl_Reader, STEPControl_AsIs
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
import trimesh

HERE = Path(__file__).resolve().parent
KEYMAP = HERE.parent / "keypad" / "keymap.csv"
W,H,FACE,MAX_Z = 54.,139.,14.5,15.8
AA_X,AA_Y,AA_W,AA_H = 5.4,6.7,43.2,57.6
LENS_X,LENS_Y,LENS_D = 41.65,13.25,12.9
DIRECTIONS = {"UP":90,"DOWN":270,"LEFT":180,"RIGHT":0}
D_CENTER = (27.,86.)
PORT_W,PORT_H,PORT_Z = 9.6,3.6,7.25

def keymap():
    with KEYMAP.open(encoding='utf-8-sig') as stream:
        data = list(csv.DictReader(stream))
    assert [row["ref"] for row in data]==[f"SW{i}" for i in range(1,22)]
    for row in data:
        row['x'],row['y']=float(row['phone_x_mm']),float(row['phone_y_mm'])
        assert (row['x'],row['y'])==(2+float(row['pcb_x_mm']),72+float(row['pcb_y_mm']))
    return data

def pieces(shape, kind):
    exp = TopExp_Explorer(shape,kind)
    while exp.More():
        yield exp.Current()
        exp.Next()

def volume(shape):
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,props)
    return props.Mass()

def solid(shape):
    parts=list(pieces(shape,TopAbs_SOLID))
    assert len(parts)==1, f"{len(parts)} disjoint solids"
    return TopoDS.Solid(parts[0])

def boolean(method, a, b):
    op=method(a,b)
    if not op.IsDone(): raise RuntimeError(method.__name__)
    return solid(op.Shape())

def fillet(shape, radius, mode, z=0, tangent=True):
    maker=BRepFilletAPI_MakeFillet(shape)
    n=0
    for raw in pieces(shape,TopAbs_EDGE):
        edge=TopoDS.Edge(raw)
        curve=BRepAdaptor_Curve(edge)
        start=curve.Value(curve.FirstParameter())
        end=curve.Value(curve.LastParameter())
        if mode=="vertical":
            take=abs(start.Z()-end.Z())>1e-6
        else:
            take=abs(start.Z()-z)<1e-6 and abs(end.Z()-z)<1e-6
        if take and not maker.Contour(edge):
            maker.Add(radius,edge)
            n+=1
            if tangent:break
    assert n>0
    maker.Build()
    if not maker.IsDone(): raise ValueError(f"Fillet {radius} {mode} at z={z}")
    return solid(maker.Shape())

def block(x,y,w,h,b,t,rad,top=0,bottom=0):
    """x,y are the centre viewed from front, y down into the keypad."""
    s=BRepPrimAPI_MakeBox(gp_Pnt(x-w/2,H-y-h/2,b),w,h,t-b).Shape()
    if rad:s=fillet(s,rad,'vertical',tangent=False)
    if top:s=fillet(s,top,'edge',t)
    if bottom:s=fillet(s,bottom,'edge',b)
    return s

def disc(x,y,r,b,t,top=0):
    ax=gp_Ax2(gp_Pnt(x,H-y,b),gp_Dir(0,0,1))
    s=BRepPrimAPI_MakeCylinder(ax,r,t-b).Shape()
    return fillet(s,top,'edge',t) if top else s

def sector(angle):
    """One direction of the 4-part ring. Circular arcs are analytic, not a polygon fan."""
    x,y=D_CENTER[0],H-D_CENTER[1]
    z=FACE-.2
    axis=gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1))
    a,b=radians(angle-42),radians(angle+42)
    def arc(r):
        return BRepBuilderAPI_MakeEdge(gp_Circ(axis,r),a,b).Edge()
    def point(r,t):
        return gp_Pnt(x+r*cos(t),y+r*sin(t),z)
    ro,ri=9.4,5.0
    wire=BRepBuilderAPI_MakeWire()
    wire.Add(arc(ro))
    wire.Add(BRepBuilderAPI_MakeEdge(point(ro,b),point(ri,b)).Edge())
    wire.Add(arc(ri))
    wire.Add(BRepBuilderAPI_MakeEdge(point(ri,a),point(ro,a)).Edge())
    assert wire.IsDone()
    face=BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    height=1.3
    p=BRepPrimAPI_MakePrism(face,gp_Vec(0,0,height)).Shape()
    p=fillet(p,.38,"vertical",tangent=False)
    return fillet(p,.32,"edge",z+height)

def keycap(row):
    key,x,y=row['key'],row['x'],row['y']
    z=FACE-.2
    if key in DIRECTIONS:
        return sector(DIRECTIONS[key])
    if key=='OK':
        return disc(x,y,4.35,z,MAX_Z,.6)
    if key in {'BACK','LEFT_SOFT','CALL','END'}:
        return block(x,y,12.6,8.1,z,15.6,2.2,.58)
    cap=block(x,y,14.7,7.3,z,15.55,1.8,.58)
    if key=='5':
        bump=block(x,y+2.3,2.9,.85,15.42,MAX_Z,.40,.18)
        cap=boolean(BRepAlgoAPI_Fuse,cap,bump)
    return cap

def port():
    # Rotate the through-thickness axis from +Z to +Y (in from bottom).
    cutter=block(27,H-PORT_Z,PORT_W,PORT_H,-.2,4,1.76)
    turn=gp_Trsf()
    turn.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(1,0,0)),pi/2)
    return BRepBuilderAPI_Transform(cutter,turn,True).Shape()

def body_and_details():
    body=block(W/2,H/2,W,H,0,FACE,7.9,1.95,3.5)
    # All apertures are blind cosmetic impressions. Rear remains flat to print.
    outer=disc(LENS_X,LENS_Y,LENS_D/2,-.2,.5)
    inner=disc(LENS_X,LENS_Y,5.8,-.4,.75)
    outer_ring=boolean(BRepAlgoAPI_Cut,outer,inner)
    tools=[
        block(27,AA_Y+AA_H/2,AA_W,AA_H,FACE-.45,FACE+.2,.9),
        block(27,3.55,13,1.1,FACE-.82,FACE+.2,.52),
        disc(27,135.65,.55,FACE-.75,FACE+.2),
        outer_ring,disc(LENS_X,LENS_Y,5.12,-.2,.26),disc(LENS_X,LENS_Y,3.3,-.2,.72),
        block(27,128.75,17.8,1.1,-.2,.8,.52),port()
    ]
    for tool in tools:body=boolean(BRepAlgoAPI_Cut,body,tool)
    return body

def make():
    rows=keymap()
    body=body_and_details()
    caps=[]
    gaps=[]
    for row in rows:
        cap=keycap(row)
        # A switch plunger at the PCB centre must be directly under its cap.
        pin=disc(row['x'],row['y'],.45,FACE+.05,FACE+.65)
        overlap=volume(BRepAlgoAPI_Common(cap,pin).Shape())
        assert abs(overlap-volume(pin))<1e-5,row['key']
        for i,other in enumerate(caps):
            distance=BRepExtrema_DistShapeShape(other,cap)
            assert distance.IsDone()
            gaps.append((distance.Value(),rows[i]['ref'],row['ref']))
        caps.append(cap)
        body=boolean(BRepAlgoAPI_Fuse,body,cap)
    assert BRepCheck_Analyzer(body).IsValid()
    assert len(gaps)==210 and min(gaps)[0]>.5
    return body,rows,min(gaps)

def export(body,gap):
    step='K21-grip.step'
    stl='K21-grip.stl'
    writer=STEPControl_Writer()
    assert writer.Transfer(body,STEPControl_AsIs)==IFSelect_RetDone
    assert writer.Write(step)==IFSelect_RetDone
    reader=STEPControl_Reader()
    assert reader.ReadFile(step)==IFSelect_RetDone
    reader.TransferRoots()
    reread=solid(reader.OneShape())
    assert BRepCheck_Analyzer(reread).IsValid()
    assert abs(volume(reread)-volume(body))<.01
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(reread,box,False,False)
    dims=box.CornerMin().Coord()+box.CornerMax().Coord()
    assert all(abs(a-b)<1e-4 for a,b in zip(dims,[0,0,0,W,H,MAX_Z]))
    mesh=BRepMesh_IncrementalMesh(body,.025,False,.16,True)
    assert mesh.IsDone()
    sw=StlAPI_Writer()
    sw.ASCIIMode=False
    assert sw.Write(body,stl)
    loaded=trimesh.load_mesh(stl)
    assert loaded.is_watertight and loaded.is_winding_consistent and loaded.is_volume
    assert loaded.euler_number==2
    assert all(abs(a-b)<1e-4 for a,b in zip(loaded.extents,[W,H,MAX_Z]))
    assert abs(loaded.volume-volume(body))/volume(body)<.001
    report={"step_solid_count":1,"step_valid":True,"step_volume_mm3":round(volume(reread),3),
            "stl_bounds_mm":[round(float(n),3) for n in loaded.extents],"stl_watertight":True,
            "stl_winding_consistent":True,"stl_triangle_count":len(loaded.faces),
            "stl_volume_mm3":float(round(loaded.volume,3)),"key_center_probe_hits":21,
            "stl_euler_number":int(loaded.euler_number),
            "key_pairs_checked":210,"min_cap_gap_mm":round(gap[0],4),
            "closest_pair":[gap[1],gap[2]]}
    Path('verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(report)

if __name__=='__main__':
    os.chdir(HERE)
    body,rows,gap=make()
    export(body,gap)
    from drawing import draw
    draw(rows)



