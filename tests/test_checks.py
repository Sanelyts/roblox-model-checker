# SPDX-License-Identifier: GPL-3.0-or-later
"""Run: blender --background --factory-startup --python-exit-code 1 --python tests/test_checks.py"""
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import roblox_model_checker as checker


def cube():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    bpy.ops.mesh.primitive_cube_add()
    return bpy.context.object


def expect(obj, *fragments):
    bpy.context.view_layer.update()
    messages = [m for _, m in checker.check_object(obj, bpy.context.evaluated_depsgraph_get())]
    assert len(messages) == len(fragments), messages
    for fragment in fragments:
        assert any(fragment in m for m in messages), (fragment, messages)


def add_image_node(tree, image):
    tree.nodes.new("ShaderNodeTexImage").image = image


expect(cube())

obj = cube()
obj.location = (5, 5, 5)
expect(obj)

obj = cube()
obj.data.transform(Matrix.Translation((0, 0, 1)))  # origin at bottom centre is fine
expect(obj)

obj = cube()
obj.scale = (2, 2, 2)
expect(obj, "not applied")

obj = cube()
parent = bpy.data.objects.new("parent", None)
bpy.context.collection.objects.link(parent)
parent.scale = (0.01, 0.01, 0.01)
obj.parent = parent
expect(obj, "not applied")

obj = cube()
obj.data.transform(Matrix.Translation((10, 0, 0)))
expect(obj, "origin")

obj = cube()
subdivide = obj.modifiers.new("Subdivision", "SUBSURF")
subdivide.levels = 6
expect(obj, "49,152 triangles")

obj = cube()
obj.data.clear_geometry()
expect(obj, "no geometry")

obj = cube()
obj.data.uv_layers.new(name="second")
expect(obj, "2 UV maps")

first, second = bpy.data.materials.new("first"), bpy.data.materials.new("second")
obj = cube()
obj.data.materials.append(first)
obj.data.materials.append(second)
expect(obj, "2 materials")

obj = cube()
for slot in (first, first, None):  # a repeated material and an empty slot are fine
    obj.data.materials.append(slot)
expect(obj)

ok_tex_mat = bpy.data.materials.new("ok_texture")
ok_tex_mat.use_nodes = True
add_image_node(ok_tex_mat.node_tree, bpy.data.images.new("ok_size", 4096, 4))
obj = cube()
obj.data.materials.append(ok_tex_mat)
expect(obj)

big_mat = bpy.data.materials.new("big_texture")
big_mat.use_nodes = True
add_image_node(big_mat.node_tree, bpy.data.images.new("big", 4097, 4))
obj = cube()
obj.data.materials.append(big_mat)
expect(obj, "texture too big: big (4097x4)")
assert checker.check_object(obj, bpy.context.evaluated_depsgraph_get())[0][0] == "WARNING"

lost = bpy.data.images.new("lost", 4, 4)
lost.source = "FILE"
lost.filepath = "//does_not_exist.png"
group = bpy.data.node_groups.new("group", "ShaderNodeTree")
add_image_node(group, lost)
material = bpy.data.materials.new("material")
material.use_nodes = True
material.node_tree.nodes.new("ShaderNodeGroup").node_tree = group
add_image_node(material.node_tree, None)
add_image_node(material.node_tree, bpy.data.images.new("generated", 4, 4))
obj = cube()
obj.data.materials.append(material)
expect(obj, "texture file not found: lost", "has no image")

checker.register()
assert bpy.ops.object.roblox_model_check() == {"FINISHED"}
assert len(checker._results) == 2
checker.unregister()
print("All checks passed")
