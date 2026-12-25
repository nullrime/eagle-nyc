"""Evaluate the animated meshes in Blender without rendering the city."""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from flight import FOOD
from timing import FPS, PICKUP


def check():
    import action
    import street
    import world

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    world.palette()
    street.palette()
    action.stage()
    objects = bpy.data.objects
    body = objects["Customer scan"]
    fingers = objects["Fingers and thumb"]
    toes = [o for o in objects if o.name.startswith("Curved talon")]
    assert len(toes) == 4
    assert len(body.data.uv_layers) == 1
    assert not body.data.validate()
    for name in (
        "Forearm",
        "Fingers and thumb",
        "Scaled ankle",
        "Lunch • mustard and bun",
    ):
        assert not objects[name].data.validate(), name
    dg = bpy.context.evaluated_depsgraph_get()
    contact = PICKUP * FPS + 1
    sc.frame_set(contact)
    target = Vector(FOOD)
    assert (objects["Grip"].matrix_world.translation - target).length < 0.0001
    wrist = objects["Bend wrist"].matrix_world
    assert (wrist @ Vector((0.058, -0.101, 0.104)) - target).length < 0.0001
    points = np.empty((len(body.data.vertices), 3), dtype=np.float32)
    body.data.vertices.foreach_get("co", points.ravel())
    soles = points[:, 2] < 0.04
    head = points[:, 2] > 1.65
    assert soles.any() and head.any()
    before = points.copy()
    max_slide = max_turn = 0.0
    hits = []
    lift = []
    tray = objects["Paper boat"]
    for frame in range(contact - 75, contact + 39):
        sc.frame_set(frame)
        body.evaluated_get(dg).data.vertices.foreach_get("co", points.ravel())
        delta = np.linalg.norm(points - before, axis=1)
        max_slide = max(max_slide, float(delta[soles].max()))
        max_turn = max(max_turn, float(delta[head].max()))
        meal = objects["Lunch pivot"].matrix_world.translation
        paper = tray.matrix_world.translation
        grip = objects["Bend wrist"].matrix_world @ Vector((0.058, -0.101, 0.104))
        assert (paper - grip).length < 0.00015, frame
        elbow = objects["Elbow"].matrix_world.translation
        shoulder = objects["Upper arm"].matrix_world.translation
        assert abs((elbow - shoulder).length - 0.316) < 0.00015
        assert (
            abs((objects["Bend wrist"].matrix_world.translation - elbow).length - 0.298)
            < 0.00015
        )
        if frame <= contact:
            assert (meal - paper).length < 0.00015, frame
            lift.append(meal.z)
        if frame == contact + 12:
            assert (meal - paper).length > 0.45
        elif frame == contact + 31:
            assert paper.z < target.z - 0.18
        if contact <= frame <= contact + 20:
            assert (objects["Grip"].matrix_world.translation - meal).length < 0.0001, (
                frame
            )
        if abs(frame - contact) <= 10:

            def tree(ob):
                return BVHTree.FromPolygons(
                    [ob.matrix_world @ v.co for v in ob.data.vertices],
                    [p.vertices[:] for p in ob.data.polygons],
                )

            hand = tree(fingers)
            for toe in toes:
                if tree(toe).overlap(hand):
                    hits.append((frame, toe.name))
    print(
        "Sole drift",
        max_slide,
        "m, head movement",
        max_turn,
        "m, talon/hand intersections",
        hits,
        flush=True,
    )
    assert max_slide < 0.0001 and 0.03 < max_turn < 0.4
    assert lift[-1] - lift[0] > 0.30 and min(np.diff(lift)) > -0.0002
    assert not hits

    check_traffic(sc)


def check_traffic(sc):
    """Measure road travel and unwrapped axle angles on Blender's timeline."""
    import vehicles
    from timing import physical

    vehicles.traffic()
    # Follow the moving taxi closest to the pickup.
    sc.frame_set(1)
    taxi = min(
        (
            o
            for o in sc.objects
            if o.type == "MESH" and o.data.name == "Taxi" and o.animation_data
        ),
        key=lambda o: abs(o.location.y - 137.6),
    )
    axles = list(taxi.children)
    assert len(axles) == 2
    origin = taxi.location.copy()
    max_slip = 0.0
    for frame in range(421, 542):
        sc.frame_set(frame)
        t = float(physical((frame - 1) / FPS))
        travelled = (taxi.location - origin).length
        assert abs(travelled - 6.6 * t) < 0.00015, frame
        for axle in axles:
            assert (
                abs(axle.matrix_world.translation.z - vehicles.RADIUS - vehicles.ROAD)
                < 0.00001
            )
            max_slip = max(
                max_slip, abs(travelled + axle.rotation_euler.x * vehicles.RADIUS)
            )
    assert max_slip < 0.00015
    print(
        f"Taxi • max wheel travel error over both playback ramps {max_slip * 1000:.3f} mm"
    )
