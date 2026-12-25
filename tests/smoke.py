# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in an isolated Blender instance after installing the extension."""
import os
from pathlib import Path
import tomllib
import traceback

import bpy
from bl_ext.user_default import blender_max
from bl_ext.user_default.blender_max import chrome, keymap, operators, runtime, surfaces


def check_workflow():
    ctx = bpy.context
    assert runtime.preferences() is not None
    manifest = Path(blender_max.__file__).with_name("blender_manifest.toml")
    assert blender_max.__version__ == tomllib.loads(manifest.read_text("utf-8"))["version"]
    print("Testing MaxFlow", blender_max.__version__, "in Blender", bpy.app.version_string, flush=True)
    original = ctx.workspace.name
    assert bpy.ops.bsm.environment(mode="STUDIO") == {"FINISHED"}
    for _ in range(100):
        yield 0.15
        if runtime.in_workspace(ctx) and surfaces._targets:
            break
    print("Workspace", ctx.workspace.name, "roles", list(chrome._roles.values()),
          "drawn surfaces", len(surfaces._targets), flush=True)
    assert runtime.in_workspace(ctx) and ctx.workspace.get("bsm_primary_workspace")
    assert chrome._handles and surfaces._targets
    bindings = {(item.type, item.idname) for _, item in keymap._owned_items if item.active}
    assert {("W", "bsm.tool"), ("E", "bsm.tool"), ("R", "bsm.tool"),
            ("W", "bsm.quad_view"), ("RIGHTMOUSE", "bsm.quad_menu")} <= bindings
    with ctx.temp_override(**operators.viewport_override(ctx)):
        assert bpy.ops.bsm.create(kind="BOX") == {"FINISHED"}
        obj = ctx.active_object
        assert obj.type == "MESH" and len(obj.data.vertices) == 8
        assert bpy.ops.bsm.modifier(kind="BEVEL") == {"FINISHED"}
        assert obj.modifiers[-1].type == "BEVEL"
        ctx.window_manager.bsm.tab = "MODIFY"
        assert bpy.ops.bsm.tool(tool="MOVE") == {"FINISHED"}
        area = ctx.area
        initial = len(operators._window_regions(area))
        assert bpy.ops.bsm.quad_view() == {"FINISHED"}
    yield 1.0
    assert {initial, len(operators._window_regions(area))} == {1, 4}
    assert bpy.ops.bsm.quad_view() == {"FINISHED"}
    yield 0.5
    assert len(operators._window_regions(area)) == initial
    assert bpy.ops.bsm.environment(mode="BLENDER") == {"FINISHED"}
    for _ in range(50):
        yield 0.1
        if ctx.workspace.name == original and not runtime.is_active():
            break
    assert ctx.workspace.name == original and not runtime.is_active()
    assert not keymap._owned_items and not chrome._handles
    assert obj.name in ctx.scene.objects and obj.modifiers[-1].type == "BEVEL"


def tick():
    try:
        return next(steps)
    except StopIteration:
        print("MaxFlow smoke test passed", flush=True)
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()


if not os.environ.get("BLENDER_USER_RESOURCES") or bpy.data.filepath or bpy.app.background:
    raise RuntimeError("Run with a temporary user profile and a new interactive Blender session")
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.use_save_prompt = False
bpy.context.preferences.use_preferences_save = False
steps = check_workflow()
bpy.app.timers.register(tick, first_interval=1.0)
