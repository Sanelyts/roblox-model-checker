# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks Blender meshes for common problems before a Roblox import."""
import os

import bpy
from mathutils import Matrix

MAX_TRIANGLES = 20_000  # Roblox limit per mesh
MAX_TEXTURE_SIZE = 4096  # Roblox max supported texture resolution (4K)
_results = None  # None until the first check, then [(level, object name, message)]


def _images(tree, seen):
    """Yield (node, image) for every image texture node, including inside groups."""
    if tree is None or tree in seen:
        return
    seen.add(tree)
    for node in tree.nodes:
        if node.type == "TEX_IMAGE":
            yield node, node.image
        elif node.type == "GROUP":
            yield from _images(node.node_tree, seen)


def _texture_issues(obj):
    seen = set()
    issues = set()
    for slot in obj.material_slots:
        if slot.material is None:
            continue
        for node, image in _images(slot.material.node_tree, seen):
            if image is None:
                issues.add(("ERROR", f"image node '{node.name}' has no image"))
            # shortcut: UDIM and movie textures are not checked, add them if someone needs it
            elif (
                image.source == "FILE"
                and not image.packed_file
                and not os.path.isfile(bpy.path.abspath(image.filepath, library=image.library))
            ):
                issues.add(("ERROR", f"texture file not found: {image.name}"))
            elif image.source in {"FILE", "GENERATED"}:
                width, height = image.size
                if width > MAX_TEXTURE_SIZE or height > MAX_TEXTURE_SIZE:
                    issues.add(("WARNING", f"texture too big: {image.name} ({width}x{height})"))
    return sorted(issues)


def check_object(obj, depsgraph):
    """Return [(level, message)] for one mesh object, with its modifiers applied."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        if not mesh.vertices:
            return [("ERROR", "has no geometry")]
        mesh.calc_loop_triangles()
        triangles = len(mesh.loop_triangles)
        uv_maps = len(mesh.uv_layers)
    finally:
        evaluated.to_mesh_clear()

    lows, highs = evaluated.bound_box[0], evaluated.bound_box[6]  # opposite corners
    issues = []
    if triangles > MAX_TRIANGLES:
        issues.append(("ERROR", f"{triangles:,} triangles (limit is {MAX_TRIANGLES:,})"))

    transform = evaluated.matrix_world.to_3x3()
    identity = Matrix.Identity(3)
    if any(abs(transform[r][c] - identity[r][c]) > 1e-4 for r in range(3) for c in range(3)):
        issues.append(("WARNING", "scale or rotation not applied (Ctrl+A)"))

    # Local space, so the origin is (0, 0, 0). The margin allows an origin sitting on the surface.
    margin = 0.01 * max(h - l for l, h in zip(lows, highs))
    if any(l - margin > 0 or h + margin < 0 for l, h in zip(lows, highs)):
        issues.append(("WARNING", "origin (pivot) is outside the model"))

    materials = len({slot.material for slot in obj.material_slots if slot.material})
    if materials > 1:
        issues.append(("WARNING", f"{materials} materials (Roblox allows one per mesh)"))
    if uv_maps > 1:
        issues.append(("WARNING", f"{uv_maps} UV maps (Roblox allows one per mesh)"))

    issues += _texture_issues(obj)
    return issues


class OBJECT_OT_roblox_model_check(bpy.types.Operator):
    """Check the selected meshes, or every visible mesh if none are selected"""
    bl_idname = "object.roblox_model_check"
    bl_label = "Check Models"

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT"

    def execute(self, context):
        global _results
        meshes = [o for o in context.selected_objects if o.type == "MESH"]
        meshes = meshes or [o for o in context.visible_objects if o.type == "MESH"]
        if not meshes:
            _results = None
            self.report({"WARNING"}, "No meshes to check")
            return {"CANCELLED"}
        depsgraph = context.evaluated_depsgraph_get()
        _results = [(level, o.name, text) for o in meshes for level, text in check_object(o, depsgraph)]
        self.report({"INFO"}, f"Checked {len(meshes)} mesh(es), found {len(_results)} problem(s)")
        return {"FINISHED"}


class VIEW3D_PT_roblox_model_check(bpy.types.Panel):
    bl_label = "Roblox Model Checker"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Roblox"

    def draw(self, context):
        layout = self.layout
        layout.operator(OBJECT_OT_roblox_model_check.bl_idname, icon="VIEWZOOM")
        if _results is None:
            return
        if not _results:
            layout.label(text="No problems found", icon="CHECKMARK")
        for level, name, text in _results:
            box = layout.box()
            box.label(text=name, icon="CANCEL" if level == "ERROR" else "ERROR")
            box.label(text=text)


_classes = (OBJECT_OT_roblox_model_check, VIEW3D_PT_roblox_model_check)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
