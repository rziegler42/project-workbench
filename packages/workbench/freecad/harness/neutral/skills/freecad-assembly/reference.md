# Reference: Assembly examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. Each starts its own document. The solver prints `MbD: Assembling system` lines to the console on
every solve; they are not errors. The two examples share a helper, written out in each so that each stands alone.

## The structure, a Fixed joint chosen by geometry, and a wrong reference

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher
import JointObject

V = App.Vector
JT_FIXED, JT_REVOLUTE = 0, 1                         # indices into JointObject.JointTypes


def make_part(doc, name, w, d, h):
    """A Body holding a rectangular Pad named 'Pad'."""
    body = doc.addObject("PartDesign::Body", name)
    xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")
    sk = body.newObject("Sketcher::SketchObject", "Sketch")
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    pts = [(0, 0), (w, 0), (w, d), (0, d)]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
    for i in range(4):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = h
    doc.recompute()
    return body


def face_and_vertex(body, want_face, want_vertex):
    """('FaceN', 'VertexM'): a face matching want_face and a vertex of that face matching want_vertex."""
    shape = body.Shape
    fi = next(i for i, f in enumerate(shape.Faces) if want_face(f))
    face = shape.Faces[fi]
    vi = next(i for i, v in enumerate(shape.Vertexes)
              if want_vertex(v.Point) and any(v.Point.distanceToPoint(fv.Point) < 1e-6 for fv in face.Vertexes))
    return "Face%d" % (fi + 1), "Vertex%d" % (vi + 1)


top = lambda f: abs(f.CenterOfMass.z - 10) < 1e-6 and f.normalAt(0, 0).z > 0.9
bottom = lambda f: abs(f.CenterOfMass.z) < 1e-6 and f.normalAt(0, 0).z < -0.9
at_origin = lambda p: abs(p.x) < 1e-6 and abs(p.y) < 1e-6


def two_parts(doc):
    """An assembly with a grounded Base and a Block, and the data needed to join them."""
    base = make_part(doc, "Base", 40, 40, 10)
    block = make_part(doc, "Block", 20, 20, 10)
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    asm.Type = "Assembly"
    joints = asm.newObject("Assembly::JointGroup", "Joints")
    base_link = asm.newObject("App::Link", "BaseLink")
    base_link.LinkedObject = base
    block_link = asm.newObject("App::Link", "BlockLink")
    block_link.LinkedObject = block
    block_link.Placement.Base = V(100, 50, 0)         # a starting position; the solver moves it
    ground = joints.newObject("App::FeaturePython", "GroundedJoint")
    JointObject.GroundedJoint(ground, base_link)      # the fixed reference part
    doc.recompute()
    return base, block, asm, joints, base_link, block_link


def add_joint(joints, kind, name, moving_link, moving_refs, fixed_link, fixed_refs):
    joint = joints.newObject("App::FeaturePython", name)
    JointObject.Joint(joint, kind)
    joint.Proxy.setJointConnectors(joint, [[moving_link, moving_refs], [fixed_link, fixed_refs]])   # moving part first
    return joint

doc = App.newDocument("Fixed")
base, block, asm, joints, base_link, block_link = two_parts(doc)
assert (asm.TypeId, asm.Type, joints.TypeId) == ("Assembly::AssemblyObject", "Assembly", "Assembly::JointGroup")
assert [o.Name for o in asm.Group] == ["Joints", "BaseLink", "BlockLink", "GroundedJoint"]   # the group and the links
assert (base_link.LinkedObject.Name, block_link.LinkedObject.Name) == ("Base", "Block")
assert JointObject.JointTypes == ["Fixed", "Revolute", "Cylindrical", "Slider", "Ball", "Distance", "Parallel",
                                  "Perpendicular", "Angle", "RackPinion", "Screw", "Gears", "Belt"]

fa, va = face_and_vertex(base, top, at_origin)        # the top of Base, the corner at the origin
fb, vb = face_and_vertex(block, bottom, at_origin)    # the bottom of Block, the same corner
joint = add_joint(joints, JT_FIXED, "Fixed", block_link, ["Block.Pad." + fb, "Block.Pad." + vb],
                  base_link, ["Base.Pad." + fa, "Base.Pad." + va])
doc.recompute()
assert asm.solve() == 0                               # the solver ran
doc.recompute()
bb = block_link.Shape.BoundBox
assert (bb.ZMin, bb.ZMax) == (10.0, 20.0)             # Block rests on top of Base
assert joint.Placement1.Base == V(0, 0, 10) and joint.Placement2.Base == V(0, 0, 0)   # the reference resolved

# A wrong reference form is accepted without an error.
wrong = App.newDocument("WrongForm")
base, block, asm, joints, base_link, block_link = two_parts(wrong)
fa, va = face_and_vertex(base, top, at_origin)
fb, vb = face_and_vertex(block, bottom, at_origin)
joint = add_joint(joints, JT_FIXED, "Fixed", block_link, ["Pad." + fb + ".", "Pad." + vb + "."],     # missing the Body name
                  base_link, ["Pad." + fa + ".", "Pad." + va + "."])
wrong.recompute()
assert asm.solve() == 0                               # the solver reports its own success
wrong.recompute()
assert joint.Placement1.Base == V(0, 0, 0) and joint.Placement2.Base == V(0, 0, 0)    # identity: nothing resolved
bb = block_link.Shape.BoundBox
assert (bb.ZMin, bb.ZMax) == (0.0, 10.0)              # inside Base; the correct form gives 10.0 and 20.0
```

## Flip, offset, expressions, Revolute and Rigid Group joints

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher
import JointObject

V = App.Vector
JT_FIXED, JT_REVOLUTE = 0, 1                         # indices into JointObject.JointTypes


def make_part(doc, name, w, d, h):
    """A Body holding a rectangular Pad named 'Pad'."""
    body = doc.addObject("PartDesign::Body", name)
    xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")
    sk = body.newObject("Sketcher::SketchObject", "Sketch")
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    pts = [(0, 0), (w, 0), (w, d), (0, d)]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
    for i in range(4):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = h
    doc.recompute()
    return body


def face_and_vertex(body, want_face, want_vertex):
    """('FaceN', 'VertexM'): a face matching want_face and a vertex of that face matching want_vertex."""
    shape = body.Shape
    fi = next(i for i, f in enumerate(shape.Faces) if want_face(f))
    face = shape.Faces[fi]
    vi = next(i for i, v in enumerate(shape.Vertexes)
              if want_vertex(v.Point) and any(v.Point.distanceToPoint(fv.Point) < 1e-6 for fv in face.Vertexes))
    return "Face%d" % (fi + 1), "Vertex%d" % (vi + 1)


top = lambda f: abs(f.CenterOfMass.z - 10) < 1e-6 and f.normalAt(0, 0).z > 0.9
bottom = lambda f: abs(f.CenterOfMass.z) < 1e-6 and f.normalAt(0, 0).z < -0.9
at_origin = lambda p: abs(p.x) < 1e-6 and abs(p.y) < 1e-6


def two_parts(doc):
    """An assembly with a grounded Base and a Block, and the data needed to join them."""
    base = make_part(doc, "Base", 40, 40, 10)
    block = make_part(doc, "Block", 20, 20, 10)
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    asm.Type = "Assembly"
    joints = asm.newObject("Assembly::JointGroup", "Joints")
    base_link = asm.newObject("App::Link", "BaseLink")
    base_link.LinkedObject = base
    block_link = asm.newObject("App::Link", "BlockLink")
    block_link.LinkedObject = block
    block_link.Placement.Base = V(100, 50, 0)         # a starting position; the solver moves it
    ground = joints.newObject("App::FeaturePython", "GroundedJoint")
    JointObject.GroundedJoint(ground, base_link)      # the fixed reference part
    doc.recompute()
    return base, block, asm, joints, base_link, block_link


def add_joint(joints, kind, name, moving_link, moving_refs, fixed_link, fixed_refs):
    joint = joints.newObject("App::FeaturePython", name)
    JointObject.Joint(joint, kind)
    joint.Proxy.setJointConnectors(joint, [[moving_link, moving_refs], [fixed_link, fixed_refs]])   # moving part first
    return joint

doc = App.newDocument("Adjust")
base, block, asm, joints, base_link, block_link = two_parts(doc)
fa, va = face_and_vertex(base, top, at_origin)
fb, vb = face_and_vertex(block, bottom, at_origin)
joint = add_joint(joints, JT_FIXED, "Fixed", block_link, ["Block.Pad." + fb, "Block.Pad." + vb],
                  base_link, ["Base.Pad." + fa, "Base.Pad." + va])
doc.recompute()
asm.solve()
doc.recompute()


def resolve():
    doc.recompute()
    asm.solve()
    doc.recompute()


def z_range():
    bb = block_link.Shape.BoundBox
    return round(bb.ZMin, 3), round(bb.ZMax, 3)


assert z_range() == (10.0, 20.0)
joint.Proxy.flipOnePart(joint)
resolve()
assert z_range() == (0.0, 10.0)                       # flipped, into Base
joint.Proxy.flipOnePart(joint)                        # a second flip returns to the original
resolve()
assert z_range() == (10.0, 20.0)

joint.Offset2 = App.Placement(V(5, 0, 0), App.Rotation())
resolve()
assert round(block_link.Shape.BoundBox.XMin, 3) == -5.0         # the mate moved 5 mm, to the NEGATIVE side

varset = doc.addObject("App::VarSet", "Dims")
varset.addProperty("App::PropertyLength", "Shift", "Dimensions", "Shift")
varset.Shift = 8
joint.setExpression("Offset2.Base.x", "Dims.Shift")   # a joint property driven by a named value
resolve()
assert round(block_link.Shape.BoundBox.XMin, 3) == -8.0
varset.Shift = 12
resolve()
assert round(block_link.Shape.BoundBox.XMin, 3) == -12.0

# A Revolute joint leaves its rotation free.
rev = App.newDocument("Revolute")
base, block, asm, joints, base_link, block_link = two_parts(rev)
fa, va = face_and_vertex(base, top, at_origin)
fb, vb = face_and_vertex(block, bottom, at_origin)
hinge = add_joint(joints, JT_REVOLUTE, "Revolute", block_link, ["Block.Pad." + fb, "Block.Pad." + vb],
                  base_link, ["Base.Pad." + fa, "Base.Pad." + va])
rev.recompute()
assert asm.solve() == 0
rev.recompute()
before = block_link.Placement.Rotation.Angle
hinge.Angle = 45
rev.recompute()
asm.solve()
rev.recompute()
assert round(hinge.Angle, 3) == 45.0 and round(block_link.Placement.Rotation.Angle - before, 6) == 0.0   # no turn

# A Rigid Group joint makes parts move together. The class is JointObject.RigidGroupJoint.
for grouped in (True, False):
    rg_doc = App.newDocument("Group%s" % grouped)
    base, block, asm, joints, base_link, block_link = two_parts(rg_doc)
    third = make_part(rg_doc, "Third", 10, 10, 10)
    third_link = asm.newObject("App::Link", "ThirdLink")
    third_link.LinkedObject = third
    third_link.Placement.Base = V(100, 50, 40)
    rg_doc.recompute()
    fa, va = face_and_vertex(base, top, at_origin)
    fb, vb = face_and_vertex(block, bottom, at_origin)
    fixed = add_joint(joints, JT_FIXED, "Fixed", block_link, ["Block.Pad." + fb, "Block.Pad." + vb],
                      base_link, ["Base.Pad." + fa, "Base.Pad." + va])
    if grouped:
        group = joints.newObject("App::FeaturePython", "RigidGroupJoint")
        JointObject.RigidGroupJoint(group, [block_link, third_link])    # creating it logs a harmless AttributeError
        assert [o.Name for o in group.ObjectsToRigidGroup] == ["BlockLink", "ThirdLink"]
    rg_doc.recompute()
    asm.solve()
    rg_doc.recompute()
    start = V(third_link.Placement.Base)
    fixed.Offset2 = App.Placement(V(5, 0, 0), App.Rotation())            # moves the block 5 mm in -X
    asm.solve()
    rg_doc.recompute()
    moved = third_link.Placement.Base - start
    assert (round(moved.x, 3) if grouped else moved.Length) == (-5.0 if grouped else 0.0)   # grouped follows; free stays
```
