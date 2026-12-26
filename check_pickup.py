"""Evaluate the animated meshes in Blender without rendering the city."""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from flight import FOOD
from timing import FPS, PICKUP, physical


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
    body = objects["Customer"]
    # The render-time subdivision is off here, so vertices match the stored mesh.
    grip_group = body.vertex_groups["hand"].index
    held = {v.index for v in body.data.vertices for g in v.groups if g.group == grip_group and g.weight > 0.5}
    fingers = [p.vertices[:] for p in body.data.polygons if all(i in held for i in p.vertices)]
    assert len(fingers) > 300
    toes = [o for o in objects if o.name.startswith("Curved talon")]
    assert len(toes) == 4
    assert len(body.data.uv_layers) == 1
    assert not body.data.validate()
    for name in (
        "Beard and brows",
        "Cap and glasses",
        "Scaled ankle",
        "Lunch • mustard and bun",
    ):
        assert not objects[name].data.validate(), name
    dg = bpy.context.evaluated_depsgraph_get()
    from customer import source

    J = source()["joint"]
    arm = (J["elbow"] - J["shoulder"]).length, (J["wrist"] - J["elbow"]).length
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
        assert abs((elbow - shoulder).length - arm[0]) < 0.00015
        heel = objects["Palm heel"].matrix_world.translation
        assert abs((heel - elbow).length - arm[1]) < 0.00015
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

            skin = body.evaluated_get(dg)
            hand = BVHTree.FromPolygons([body.matrix_world @ v.co for v in skin.data.vertices], fingers)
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
    import street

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
            wx, wy, wz = axle.matrix_world.translation
            assert (
                abs(wz - vehicles.RADIUS - street.ground_z(wx, wy))
                < 0.00005
            )
            max_slip = max(
                max_slip, abs(travelled + axle.rotation_euler.x * vehicles.RADIUS)
            )
    assert max_slip < 0.00015
    print(
        f"Taxi • max wheel travel error over both playback ramps {max_slip * 1000:.3f} mm"
    )

    check_wings(sc)


def check_wings(sc):
    """Test animated feathers against nearby obstacles on the approach and exit."""
    import street
    import world

    sc.frame_end = 600
    world.eagle(sc)
    street.paving()
    street.cart()
    objects = bpy.data.objects
    wings = [objects[n + " primaries"] for n in ("Left", "Right")]
    deps = bpy.context.evaluated_depsgraph_get()

    def tree(o):
        mesh = o.evaluated_get(deps).data
        transform = o.matrix_world.copy()
        return BVHTree.FromPolygons(
            [transform @ v.co for v in mesh.vertices],
            [p.vertices[:] for p in mesh.polygons],
        )

    static = [
        tree(objects[n])
        for n in (
            "Wet street • crosswalks and signal heads",
            "Lunch cart • stainless and vinyl",
        )
    ]
    cars = [
        o
        for o in sc.objects
        if o.type == "MESH"
        and o.animation_data
        and o.data.name in {"Taxi", "Sedan", "Crossover"}
    ]
    # Conservative boxes include mirrors, the cab light and a small allowance
    # for the avenue's heading. Test proximity to all moving lanes.
    closest = float("inf")
    for frame in range(361, 571):
        sc.frame_set(frame)
        p = sc.camera.location
        for o in cars:
            d = o.location - p
            gap = Vector(
                (max(0, abs(d.x) - 1.15), max(0, abs(d.y) - 2.46), max(0, -d.z - 1.96))
            ).length
            closest = min(closest, gap)
        # Mesh tests are only needed locally near the pole and the cart.
        if abs(p.y - 226.1) < 1.9 or abs(p.y - 241.27) < 3.0:
            for wing in wings:
                feathers = tree(wing)
                for solid in static:
                    assert not solid.overlap(feathers), (frame, wing.name)
    # The longest primary reaches less than 1.6 m from the camera.
    assert closest > 1.6
    print(
        f"Street • minimum eye distance to moving car boxes {closest:.2f} m, no sampled wing contacts with pole or cart"
    )

    check_flock(sc, static, cars)


def check_flock(sc, static, cars):
    """Keep the pigeons off the lens, out of the scenery and away from his face."""
    import street
    from flight import pose
    from flock import birds, GONE

    street.carnegie()
    hall = [
        o
        for o in sc.objects
        if o.type == "MESH" and o.name.startswith("Carnegie")
    ]
    assert hall
    sc.view_layers[0].update()
    solids = static + [
        BVHTree.FromPolygons(
            [o.matrix_world @ v.co for v in o.data.vertices],
            [p.vertices[:] for p in o.data.polygons],
        )
        for o in hall + [bpy.data.objects["Customer"]]
    ]
    tops = {o.name: max(c[2] for c in o.bound_box) for o in cars}
    flock = birds()
    eye_gap = wall_gap = car_gap = float("inf")
    for frame in range(400, 601):
        t = float(physical((frame - 1) / FPS))
        eye, rotation, *_ = pose(t)
        sc.frame_set(frame)
        for i, bird in enumerate(flock):
            aloft = t - bird.flush
            if aloft > GONE:
                continue
            # Middle of the body, above the feet.
            p = bird.position(t) + [0, 0, 0.17]
            eye_gap = min(eye_gap, float(np.linalg.norm(p - eye)))
            if 445 <= frame <= 505:
                # Nothing may cross the lunch while the talons reach for it.
                a, b = rotation.T @ (p - eye), rotation.T @ (FOOD - eye)
                if a[2] < 0 and np.linalg.norm(a) < np.linalg.norm(b) + 0.5:
                    cosine = a @ b / np.linalg.norm(a) / np.linalg.norm(b)
                    assert cosine < np.cos(np.radians(12)), (frame, i)
            if aloft < 0.25:
                continue
            for tree_ in solids:
                hit = tree_.find_nearest(Vector(p), 1.0)
                if hit[0] is not None:
                    wall_gap = min(wall_gap, hit[3])
            for car in cars:
                d = Vector(p) - car.location
                gap = Vector(
                    (
                        max(0, abs(d.x) - 1.15),
                        max(0, abs(d.y) - 2.46),
                        max(0, d.z - tops[car.name]),
                    )
                ).length
                car_gap = min(car_gap, gap)
    print(
        f"Pigeons • nearest to the eye {eye_gap:.2f} m, scenery {wall_gap:.2f} m, moving cars {car_gap:.2f} m"
    )
    # The longest primary reaches less than 1.6 m. A pigeon's wing is 0.33 m.
    assert eye_gap > 1.95 and wall_gap > 0.33 and car_gap > 0.33
