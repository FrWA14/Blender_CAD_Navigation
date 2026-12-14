# Navigation CAD pendant la fabrication d'une figurine : sculpture, pieces
# cachees, vue locale, poils (courbes), rig. Compare au comportement natif.
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
from simlib import *

S = os.environ.get("M_OUT", os.path.dirname(os.path.abspath(__file__)))
TAG = os.environ.get("M_TAG", "fig")
HAS_CAD = 'frwa_cad_navigation' in bpy.context.preferences.addons
DENSE = int(os.environ.get("M_DENSE", "1000"))


def reset_view(loc=(0, 0, 0), dist=6, rot=(75, 0, 20)):
    w, a, r, rv = v3d()
    rv.view_perspective = 'PERSP'
    rv.view_rotation = Euler([math.radians(v) for v in rot]).to_quaternion()
    rv.view_location = loc
    rv.view_distance = dist
    rv.is_orthographic_side_view = False


def orbite(kind, dx=90, dy=0):
    x, y = STATE['mx'], STATE['my']
    if kind == 'cad':
        yield from cad_orbit(dx, dy)
    else:
        ev('LEFTMOUSE', 'PRESS', alt=True); yield
        yield from move_to(x + dx, y + dy, steps=8)
        ev('LEFTMOUSE', 'RELEASE', alt=True); yield
        yield from wait(4)


def vider():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        with ctx():
            bpy.ops.object.mode_set(mode='OBJECT')
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def seul(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def mode(m):
    with ctx():
        bpy.ops.object.mode_set(mode=m)


def sphere(nom, r=1.0, loc=(0, 0, 0), seg=32, centre_mesh=(0, 0, 0)):
    with ctx():
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg // 2), radius=r, location=loc)
    o = bpy.context.object
    o.name = nom
    if any(centre_mesh):
        for v in o.data.vertices:
            v.co += Vector(centre_mesh)
        o.data.update()
    return o


def derive(nom, kind, point, dx=90, dy=0):
    """Un point qui sert de pivot ne bouge pas a l'ecran."""
    s0 = to_win(point)
    yield from orbite(kind, dx, dy)
    s1 = to_win(point)
    d = math.hypot(s1[0] - s0[0], s1[1] - s0[1]) if s0 and s1 else 1e9
    if kind == 'cad':
        check(f"{nom}", d < 5, f"{d:.1f} px")
    else:
        log(f"     (natif) {nom} : {d:.1f} px")


def genres():
    return (['cad'] if HAS_CAD else []) + ['nat']


def main():
    yield from wait(25)
    x0, y0, rw, rh = region_rect()
    STATE['mx'], STATE['my'] = center()
    yield from move_to(x0 + 150, y0 + 150)
    yield from click('LEFTMOUSE')
    yield from wait(5)
    ip = bpy.context.preferences.inputs
    bpy.context.scene.unit_settings.scale_length = 1.0
    log("Blender", bpy.app.version_string, "CAD", HAS_CAD)

    # F1 : "Orbit Around Selection", objet dont l'origine est aux pieds
    ip.use_rotate_around_active = True
    ip.use_mouse_depth_navigate = False
    for k in genres():
        vider()
        o = sphere("Corps", .5, centre_mesh=(0, 0, 1.6))
        seul(o); reset_view((0, 0, .8))
        yield from wait(3); yield from move_to(*center())
        yield from derive("F1 origine aux pieds : pivot au milieu du corps", k, Vector((0, 0, 1.6)), 60, 50)

    # F2 : mode Pose, l'os selectionne sert de pivot
    for k in genres():
        vider()
        with ctx():
            bpy.ops.object.armature_add(location=(0, 0, 0))
        a = bpy.context.object
        mode('EDIT')
        b = a.data.edit_bones.new("Main"); b.head = (1.2, 0, 1.2); b.tail = (1.5, 0, 1.2)
        mode('POSE')
        for pb in a.pose.bones:
            if hasattr(pb, "select"):
                pb.select = pb.name == "Main"
            else:
                pb.bone.select = pb.name == "Main"
        a.data.bones.active = a.data.bones["Main"]
        reset_view((.5, 0, .6)); yield from wait(3); yield from move_to(*center())
        tete, queue = Vector((1.2, 0, 1.2)), Vector((1.5, 0, 1.2))
        s = [to_win(tete), to_win(queue)]
        yield from orbite(k)
        s2 = [to_win(tete), to_win(queue)]
        d = min(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(s, s2))
        if k == 'cad':
            check("F2 mode Pose : pivot sur l'os choisi", d < 5, f"{d:.1f} px")
        else:
            log(f"     (natif) F2 : {d:.1f} px")

    # F3 : armature en mode Edition
    for k in genres():
        vider()
        with ctx():
            bpy.ops.object.armature_add(location=(0, 0, 0))
        a = bpy.context.object
        mode('EDIT')
        b = a.data.edit_bones.new("Main"); b.head = (1.2, 0, 1.2); b.tail = (1.5, 0, 1.2)
        for e in a.data.edit_bones:
            e.select = e.select_head = e.select_tail = e.name == "Main"
        reset_view((.5, 0, .6)); yield from wait(3); yield from move_to(*center())
        yield from derive("F3 armature en edition : pivot sur l'os choisi", k, Vector((1.35, 0, 1.2)))

    # F4 : sculpture, pivot = dernier coup de brosse (comme Blender)
    for k in genres():
        vider()
        o = sphere("Argile", 1.0, loc=(2, 0, 0), seg=64)
        seul(o); reset_view((2, 0, 0), 5)
        for v in o.data.vertices:
            pass
        mode('SCULPT'); yield from wait(6)
        cx, cy = center(); vise = (cx + 90, cy + 60)
        yield from move_to(*vise)
        ev('LEFTMOUSE', 'PRESS'); yield
        yield from move_to(vise[0] + 6, vise[1] + 3, 4)
        ev('LEFTMOUSE', 'RELEASE'); yield
        yield from wait(4)
        w, a, r, rv = v3d()
        from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
        co = (STATE['mx'] - r.x, STATE['my'] - r.y)
        og, dr = region_2d_to_origin_3d(r, rv, co), region_2d_to_vector_3d(r, rv, co)
        oc = og - Vector((2, 0, 0)); bb = oc.dot(dr); cc = oc.dot(oc) - 1.0
        touche = og + dr * (-bb - math.sqrt(max(0, bb * bb - cc)))
        s0 = to_win(touche)
        yield from orbite(k)
        s1 = to_win(touche); d = math.hypot(s1[0] - s0[0], s1[1] - s0[1])
        if k == 'cad':
            check("F4 sculpture : pivot sur le dernier coup de brosse", d < 25, f"{d:.1f} px")
        else:
            log(f"     (natif) F4 : {d:.1f} px")
    ip.use_rotate_around_active = False

    # F5 : Auto Depth, des faces cachees (H en sculpture) ne doivent pas etre visees
    ip.use_mouse_depth_navigate = True
    for k in genres():
        vider()
        o = sphere("Tete", 1.0, seg=32)
        with ctx():
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=2.2)
        c = bpy.context.object; c.name = "Cheveux"
        o.select_set(True); c.select_set(True); bpy.context.view_layer.objects.active = o
        with ctx():
            bpy.ops.object.join()
        for p in o.data.polygons:
            p.hide = p.center.length > 1.5
        hv = o.data.attributes.get(".hide_vert") or o.data.attributes.new(".hide_vert", 'BOOLEAN', 'POINT')
        for v in o.data.vertices:
            hv.data[v.index].value = v.co.length > 1.5
        o.data.update()
        mode('SCULPT'); reset_view((0, 0, 0), 8); yield from wait(6); yield from move_to(*center())
        w, a, r, rv = v3d()
        avant = rv.view_rotation @ Vector((0, 0, 1))
        yield from derive("F5 faces cachees : pivot sur la tete visible", k, avant * 1.0)

    # F6 : vue locale (isoler une piece)
    for k in genres():
        vider()
        grand = sphere("Manteau", 2.2)
        o = sphere("Main", .6)
        seul(o); reset_view((0, 0, 0), 8); yield from wait(3)
        with ctx():
            bpy.ops.view3d.localview(frame_selected=False)
        yield from wait(10); yield from move_to(*center())
        w, a, r, rv = v3d()
        avant = rv.view_rotation @ Vector((0, 0, 1))
        yield from derive("F6 vue locale : pivot sur la piece isolee", k, avant * .6)
        with ctx():
            bpy.ops.view3d.localview(frame_selected=False)
        yield from wait(6)

    # F7 : objet affiche en fil de fer devant (cage, patron de tissu)
    for k in genres():
        vider()
        g = sphere("Cage", 2.2); g.display_type = 'WIRE'
        o = sphere("Main", .6)
        seul(o); reset_view((0, 0, 0), 8); yield from wait(6); yield from move_to(*center())
        w, a, r, rv = v3d()
        avant = rv.view_rotation @ Vector((0, 0, 1))
        yield from derive("F7 cage en fil de fer : pivot sur la piece pleine", k, avant * .6)

    # F8 : sculpture dense, temps perdu au debut du geste apres un coup de brosse
    ip.use_mouse_depth_navigate = True
    vider()
    o = sphere("Dense", 1.0, seg=DENSE)
    seul(o); mode('SCULPT'); reset_view((0, 0, 0), 5); yield from wait(10)
    log("     facettes :", len(o.data.polygons))
    for k in genres():
        T = []
        for i in range(3):
            cx, cy = center(); yield from move_to(cx + 20 * i, cy + 30)
            ev('LEFTMOUSE', 'PRESS'); yield
            yield from move_to(cx + 20 * i + 12, cy + 34, 4)
            ev('LEFTMOUSE', 'RELEASE'); yield
            yield from wait(6)
            t = time.perf_counter(); yield from wait(3); base = time.perf_counter() - t
            t = time.perf_counter()
            if k == 'cad':
                ev('MIDDLEMOUSE', 'PRESS'); yield
                yield; yield
                T.append(time.perf_counter() - t - base)
                yield from move_to(cx + 60, cy + 30)
                ev('MIDDLEMOUSE', 'RELEASE'); yield
            else:
                ev('LEFTMOUSE', 'PRESS', alt=True); yield
                yield; yield
                T.append(time.perf_counter() - t - base)
                yield from move_to(cx + 60, cy + 30)
                ev('LEFTMOUSE', 'RELEASE', alt=True); yield
            yield from wait(4)
        ms = 1000 * sorted(T)[1]
        if k == 'cad':
            check("F8 sculpture dense : le geste demarre sans attente (< 80 ms)", ms < 80, f"{ms:.0f} ms")
        else:
            log(f"     (natif) F8 : {ms:.0f} ms")

    # F9 : naviguer en sculpture ne sculpte rien
    if HAS_CAD:
        from hashlib import md5
        import numpy as np
        def emp():
            n = np.empty(len(o.data.vertices) * 3, np.float32)
            mode('OBJECT'); o.data.vertices.foreach_get("co", n); mode('SCULPT'); return md5(n.tobytes()).hexdigest()
        a0 = emp(); yield from wait(4); yield from move_to(*center())
        for g in (cad_pan, cad_orbit, cad_zoom, shift_orbit):
            yield from g()
        a1 = emp()
        check("F9 sculpture : pan, orbite et zoom ne sculptent rien", a0 == a1)

    # F10 : le curseur 3D n'est pas deplace par un geste
    if HAS_CAD:
        bpy.context.scene.cursor.location = (.3, .2, .1)
        yield from move_to(*center()); yield from cad_orbit(); yield from cad_pan()
        check("F10 le curseur 3D ne bouge pas", (bpy.context.scene.cursor.location - Vector((.3, .2, .1))).length < 1e-6)


run(main, os.path.join(S, f"log_figurine_{TAG}.txt"))
