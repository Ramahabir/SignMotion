"""Step 2 of the Fusion build: import the groups, add joints, export an .f3d.
Reads the groups folder next to this file, written by export_groups.py.
Creates a new design. Open designs are not touched.
"""
import json, math, traceback
from pathlib import Path
from contextlib import contextmanager
import adsk.core as ac
import adsk.fusion as af

HERE = Path(__file__).resolve().parent


def log(work, text):
    with open(work/'fusion.log', 'a', encoding='utf-8') as f:
        f.write(text+'\n')


problems = []


@contextmanager
def attempt(work, what):
    """Record a failed step and carry on, so the file is always exported."""
    try:
        yield
    except Exception as e:
        problems.append(f'{what}: {e}')
        log(work, traceback.format_exc())


def leaves(occ):
    yield occ
    for c in occ.childOccurrences:
        yield from leaves(c)


def find_face(occ, point, axis):
    """Cylindrical face of occ that lies on the joint axis."""
    best = None
    for o in leaves(occ):
        for body in o.bRepBodies:
            for face in body.faces:
                g = ac.Cylinder.cast(face.geometry)
                if not g:
                    continue
                a = g.axis
                a.normalize()
                if abs(a.dotProduct(axis)) < .9999:
                    continue
                d = g.origin.vectorTo(point)
                if d.crossProduct(a).length > .002:
                    continue
                if best is None or g.radius < best[0]:
                    best = (g.radius, face)
    return best and best[1]


def build(app, work, target):
    data = json.loads((work/'joints.json').read_text())
    doc = app.documents.add(ac.DocumentTypes.FusionDesignDocumentType)
    design = af.Design.cast(app.activeProduct)
    try:
        design.designIntent = af.DesignIntentTypes.HybridDesignIntentType
    except Exception as e:
        log(work, f'design intent: {e}')
    root = design.rootComponent
    manager = app.importManager
    occs = {}
    for name in data['order']:
        n = root.occurrences.count
        manager.importToTarget(manager.createSTEPImportOptions(str(work/f'{name}.step')), root)
        assert root.occurrences.count == n+1, name
        occs[name] = root.occurrences.item(n)
        occs[name].component.name = name
        adsk_events()
    log(work, f'imported {len(occs)} groups')
    base = occs['01_Base']
    # Only occurrences directly under the root may be moved, so the board lives there
    n = root.occurrences.count
    manager.importToTarget(manager.createSTEPImportOptions(str(work/data['carrier'])), root)
    board = root.occurrences.item(n)
    board.component.name = '01_Servo_carrier_SM-08B'
    m = ac.Matrix3D.create()
    m.translation = ac.Vector3D.create(*[v/10 for v in data['carrier_move']])
    board.transform2 = m
    if design.snapshots.hasPendingSnapshot:
        design.snapshots.add()
    for name, occ in occs.items():
        kids = ac.ObjectCollection.create()
        for c in occ.component.occurrences:
            kids.add(c)
        if kids.count > 1:
            with attempt(work, 'rigid group '+name):
                occ.component.rigidGroups.add(kids, True).name = 'Fixed parts'
    log(work, 'rigid groups done')
    base.isGrounded = True
    made = {}
    P = lambda v: ac.Point3D.create(*[x/10 for x in v])
    for j in data['joints']:
        with attempt(work, 'joint '+j['name']):
            axis = ac.Vector3D.create(*j['axis'])
            face = find_face(occs[j['child']], P(j['point']), axis) or find_face(occs[j['parent']], P(j['point']), axis)
            assert face, 'no axis face for '+j['name']
            geo = af.JointGeometry.createByNonPlanarFace(face, af.JointKeyPointTypes.MiddleKeyPoint)
            q = root.asBuiltJoints.createInput(occs[j['child']], occs[j['parent']], geo)
            q.setAsRevoluteJointMotion(af.JointDirections.ZAxisJointDirection)
            joint = root.asBuiltJoints.add(q)
            joint.name = j['name']
            motion = joint.jointMotion
            sign = 1 if motion.rotationAxisVector.dotProduct(axis) > 0 else -1
            lo, hi = sorted((sign*math.radians(j['min']), sign*math.radians(j['max'])))
            lim = motion.rotationLimits
            lim.isMinimumValueEnabled = lim.isMaximumValueEnabled = True
            lim.minimumValue, lim.maximumValue = lo, hi
            made[j['name']] = (joint, sign, j)
    a, b = data['fixed']
    for name, one, two in (('Middle_knuckle_fixed', occs[b], occs[a]), ('Servo_carrier_fixed', board, base)):
        with attempt(work, name):
            q = root.asBuiltJoints.createInput(one, two, None)
            q.setAsRigidJointMotion()
            root.asBuiltJoints.add(q).name = name
    log(work, f'{root.asBuiltJoints.count} joints')
    turn = af.JointMotionTypes.RevoluteJointRotateMotionType
    links = 0
    for f in ('Index', 'Middle', 'Ring', 'Pinky'):
        for other in ('_tip_joint', '_drum'):
            with attempt(work, 'link '+f+other):
                one, s1, j1 = made[f+'_base_joint']
                two, s2, j2 = made[f+other]
                q = root.motionLinks.createInput(one, two)
                q.motionOne = q.motionTwo = turn
                q.valueOne = ac.ValueInput.createByReal(math.radians(j1['max']))
                q.valueTwo = ac.ValueInput.createByReal(math.radians(j2['max']))
                q.isReversed = s1 != s2
                root.motionLinks.add(q).name = f+other+'_link'
                links += 1
    log(work, f'{links} motion links')
    return doc, design, made


def adsk_events():
    import adsk
    adsk.doEvents()


def picture(app, path, eye=(-38, -90, 34), aim=(0, -2, 13)):
    v = app.activeViewport
    c = v.camera
    c.isSmoothTransition = False
    c.eye, c.target, c.upVector = ac.Point3D.create(*eye), ac.Point3D.create(*aim), ac.Vector3D.create(0, 0, 1)
    c.isFitView = True
    v.camera = c
    v.refresh()
    adsk_events()
    v.saveAsImageFile(str(path), 1400, 1100)


def main(work, target):
    app = ac.Application.get()
    doc, design, made = build(app, work, target)
    with attempt(work, 'picture'):
        for f in design.rootComponent.asBuiltJoints:
            f.isLightBulbOn = False
        picture(app, work/'rest.png')
    opts = design.exportManager.createFusionArchiveExportOptions(str(target), design.rootComponent)
    assert design.exportManager.execute(opts), 'export failed'
    log(work, 'exported')
    # Drive a few joints to prove that they move the right way
    try:
        for name in ('Thumb_lift', 'Index_base_joint', 'Ring_base_joint', 'Wrist'):
            joint, sign, j = made[name]
            joint.jointMotion.rotationValue = sign*math.radians(j['max'])
            adsk_events()
        for name in ('Index_tip_joint', 'Index_drum', 'Ring_tip_joint', 'Thumb_lift'):
            log(work, f'{name} {math.degrees(made[name][0].jointMotion.rotationValue):.1f}')
        picture(app, work/'moved.png')
        for name in ('Wrist', 'Ring_base_joint', 'Index_base_joint', 'Thumb_lift'):
            made[name][0].jointMotion.rotationValue = 0
    except Exception:
        log(work, 'drive: '+traceback.format_exc())
    return doc


def run(context):
    app = ac.Application.get()
    problems.clear()
    try:
        work = HERE/'groups'
        target = HERE.parent/'SignMotion_R2.f3d'
        (work/'fusion.log').unlink(missing_ok=True)
        main(work, target)
        app.userInterface.messageBox(f'Assembly saved as\n{target}\n\n'+(
            'Steps that failed:\n'+'\n'.join(problems) if problems else 'All joints were created.'))
    except Exception:
        app.userInterface.messageBox(traceback.format_exc())
