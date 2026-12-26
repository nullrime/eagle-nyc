"""Differences between Blender 4.3 and 5.x that this project depends on."""

import bpy


def channels(owner):
    """F-curves of an animated data-block. Blender 5 moved them into action slots."""
    anim = owner.animation_data
    if not anim or not anim.action:
        return []
    action = anim.action
    if hasattr(action, "fcurves"):
        return action.fcurves
    return action.layers[0].strips[0].channelbag(anim.action_slot).fcurves


def finishing(sc, amount, color):
    """Compositor: distance haze from the mist pass, then a faint glow on bright lights."""
    modern = not hasattr(sc, "node_tree")
    if modern:
        tree = bpy.data.node_groups.new("Haze and glow", "CompositorNodeTree")
        sc.compositing_node_group = tree
        tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    else:
        sc.use_nodes = True
        tree = sc.node_tree
        tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    layers = new("CompositorNodeRLayers")
    scale = new("ShaderNodeMath" if modern else "CompositorNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = amount
    link(layers.outputs["Mist"], scale.inputs[0])
    if modern:
        haze = new("ShaderNodeMix")
        haze.data_type = "RGBA"
        factor, below, above, hazed = haze.inputs[0], haze.inputs[6], haze.inputs[7], haze.outputs[2]
    else:
        haze = new("CompositorNodeMixRGB")
        factor, below, above, hazed = *haze.inputs[:3], haze.outputs["Image"]
    above.default_value = color
    link(scale.outputs["Value"], factor)
    link(layers.outputs["Image"], below)
    glare = new("CompositorNodeGlare")
    if "Threshold" in glare.inputs:
        if hasattr(glare, "glare_type"):
            glare.glare_type, glare.quality = "FOG_GLOW", "MEDIUM"
        else:
            glare.inputs["Type"].default_value = "Fog Glow"
            glare.inputs["Quality"].default_value = "Medium"
        glare.inputs["Threshold"].default_value = 2.0
        glare.inputs["Size"].default_value = 0.25
        glare.inputs["Strength"].default_value = 0.22
    else:
        glare.glare_type, glare.quality = "FOG_GLOW", "MEDIUM"
        glare.threshold, glare.size, glare.mix = 2.0, 7, -0.78
    output = new("NodeGroupOutput" if modern else "CompositorNodeComposite")
    link(hazed, glare.inputs["Image"])
    link(glare.outputs["Image"], output.inputs["Image"])
