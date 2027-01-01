![Roblox Model Checker: catch model problems in Blender, before they reach Roblox Studio](images/banner.png)

# Roblox Model Checker

[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
[![Blender 4.2+](https://img.shields.io/badge/Blender-4.2%2B-orange)](https://docs.blender.org/manual/en/latest/editors/preferences/extensions.html)

A preflight check for [Blender](https://www.blender.org/) models bound for [Roblox Studio](https://create.roblox.com/docs). One click scans your meshes and lists common problems while they are still quick to fix.

[Checks](#what-it-checks) · [Install](#install) · [Use](#use) · [Roadmap](#roadmap) · [Contribute](#contribute)

## Why it exists

A model can look finished in Blender and still go wrong in Roblox: too heavy to import, the wrong size, rotating around a point far outside itself, or missing its textures. Finding out after import means going back, fixing, exporting and importing again. This add-on moves that discovery to the start.

![The add-on in Blender reporting problems on four sample models](images/screenshot.png)

## What it checks

| Check | Level | Why it matters |
|---|---|---|
| More than 20,000 triangles in one mesh | Error | Over Roblox's [mesh limit](https://create.roblox.com/docs/art/modeling/specifications). Modifiers are counted. |
| Missing texture files or empty image nodes | Error | The texture cannot be exported with the model. |
| No geometry | Error | There is nothing to import. |
| Scale or rotation not applied | Warning | Can change the imported size and normals. Parents count too. [How to apply](https://docs.blender.org/manual/en/latest/scene_layout/object/editing/apply.html) |
| Pivot outside the model | Warning | The part may move and rotate around the wrong point. [How to set the origin](https://docs.blender.org/manual/en/latest/scene_layout/object/origin.html) |
| More than one material or UV map on one mesh | Warning | Roblox allows [one of each per mesh](https://create.roblox.com/docs/art/modeling/texture-specifications). |

The add-on only reports. **It never changes your model.**

## Install

Requires Blender 4.2 or newer. Tested on Blender 5.2.

1. Download the zip from the [latest release](../../releases/latest).
2. In Blender, open **Edit > Preferences > Get Extensions**.
3. Open the menu in the top-right corner, choose **Install from Disk** and pick the zip.

## Use

1. In Object Mode, press `N` in the 3D view and open the **Roblox** tab.
2. Select the meshes to check, or select none to check every visible mesh.
3. Click **Check Models**, fix what it lists, and run it again.

## Roadmap

Not covered yet, and good places to start contributing:

- Texture size and UDIM textures
- Holes and flipped normals
- The lower triangle limit for avatar accessories

## Contribute

Bug reports, ideas and code are welcome. Open an [issue](../../issues) or a [pull request](../../pulls).

The add-on is one file, [`roblox_model_checker/__init__.py`](roblox_model_checker/__init__.py). Run the [tests](tests/test_checks.py) and build the zip with:

```
blender --background --factory-startup --python-exit-code 1 --python tests/test_checks.py
blender --command extension build --source-dir roblox_model_checker
```

## License

[GPL-3.0-or-later](LICENSE). This is an independent community project, not affiliated with or endorsed by Roblox Corporation or the Blender Foundation.
