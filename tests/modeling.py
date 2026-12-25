# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise MaxFlow's parametric meshes and modifier stack in background mode."""
import bpy
from bl_ext.user_default.blender_max import operators, params, runtime

assert bpy.app.background
runtime.set_active(True, layout=False)
try:
    for kind in params.DEFAULTS:
        assert bpy.ops.bsm.create(kind=kind) == {"FINISHED"}, kind
        mesh = bpy.context.active_object.data
        assert mesh.vertices and mesh.polygons, kind
        assert not mesh.validate(), kind

    assert bpy.ops.bsm.create(kind="BOX") == {"FINISHED"}
    obj = bpy.context.active_object
    for kind, label, _ in operators.MODIFIERS:
        assert bpy.ops.bsm.modifier(kind=kind) == {"FINISHED"}, label
        mod = obj.modifiers[-1]
        assert mod.type == kind, label
        assert bpy.ops.bsm.modifier_action(modifier=mod.name, action="REMOVE") == {"FINISHED"}, label
        assert not obj.modifiers, label
finally:
    runtime.set_active(False, layout=False)

print(f"Passed {len(params.DEFAULTS)} primitives and {len(operators.MODIFIERS)} modifiers")
