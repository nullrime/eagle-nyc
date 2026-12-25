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
    for frame in range(contact - 75, contact + 39):
        sc.frame_set(frame)
        body.evaluated_get(dg).data.vertices.foreach_get("co", points.ravel())
        delta = np.linalg.norm(points - before, axis=1)
        max_slide = max(max_slide, float(delta[soles].max()))
        max_turn = max(max_turn, float(delta[head].max()))
        meal = objects["Lunch pivot"].matrix_world.translation
        if frame <= contact:
            assert (meal - target).length < 0.0001, frame
        elif frame <= contact + 20:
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
    assert not hits
