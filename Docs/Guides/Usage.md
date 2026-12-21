# Usage

## Install

In Blender, open **Edit > Preferences > Get Extensions**, and from the menu at the top right choose **Install from Disk** with `stair_builder-<version>.zip`.

## Create and edit

1. In Object Mode, use **Add > Mesh > Stair** or the **Add Stair** button in the **Stairs** tab of the sidebar (N). The stair appears at the 3D cursor.
2. Change its values in the sidebar or drag the viewport handles. Small pads on the faces pull that face; circles thicken a part; a double chevron at the end of a row adds or removes its items. Dragged steps keep their size, so the stair grows; the sidebar field keeps the size of the stair instead. While thickening a post or a rail, the mouse wheel changes its section vertices. Esc cancels a drag.
3. **Reset Stair** brings back the initial shape, measurements and placement.
4. **Make Regular Mesh** removes the parameters and keeps the geometry.

Margins apply to the Sloped Slab base. Circular stairs have no Solid Base.

## The sidebar

The **Stairs** tab keeps the shape (four buttons), the **Presets** menu and a summary on top: tread, riser and total height. Below, folding sections: **Dimensions**, **Base and Margins**, **Center Column** (circular only), **Railing** and **Mesh**. Only Dimensions is open at first.

## Presets

**Presets** applies a ready-made stair to the active one: Interior, Exterior, Spiral, Curved, Corner and Round Platform. It first brings every setting back to the values of a new stair, so the result does not depend on what the stair was, but it keeps the position. One undo step undoes it.

## Margins and depths

- **Symmetric Margins** makes the end wall as long as the start margin, never less than the offset (Sloped Slab only).
- **Start Depth** lowers the start face below the ground (Sloped Slab only).

## Concentric stairs

Choose the shape **Concentric** for steps in rings around a center: a corner, or all the way round. **Length** is the run of the steps and **Center Size** the top landing.

- **Angle**: space it covers, from 10° to 360°, 90° by default (ball at the end of the second side).
- **Full Turn**: turns on by itself at 360° and goes there when pressed. All the way round there are no railings: they turn off and the railing button is unavailable. Turning it off, or reducing the angle, goes back to the previous angle and brings the railings back if they were there.
- **Subdivisions**: faces of the stair. A face turns at most 90°, so there are at least 2 up to 180°, exactly 3 at 180° and 4 beyond it.
- **Invert Corner**: climb from the inner corner towards the walls instead.
- **Extend Side A / B**: straight stretches beyond each limit of the angle. From 180° there are none.

## Railings

Press **Add Railing** (the button then reads **Remove Railing**). Its handles only show while there is one.

- **Handles**: show those of the stair, the railing or all. While you drag one, the others hide.
- **Sides**: left and right, seen going up. On a corner stair they stand on the two straight sides.
- **Posts** stand sunk into the base, and never get thicker than it: **Post Thickness** is limited by **Base Thickness**.
- **Base**: a **Ramp** or **Steps** on top; a sloped slab, inverted steps or solid underside. **Base Offset** raises or lowers the whole base, **Top Offset** only its top and what stands on it, **Base Thickness** is its width beside the stair, growing outwards, and **Base Depth** how far it reaches below.
- **Posts** and **Rails**: their number and thickness. **Section Vertices** 4 gives square bars, more gives round ones. **Segments** divides base and rails along curved and circular stairs.
- **Start / End Extension**: how far the rails reach past the first and last post.
- Handles stand on the sides: circles (post and rail thickness) and chevrons (counts) on the first side, going up from the left, and the pads on the last one, among them the one for the base thickness, which grows outwards from the stair. With one railing, all of them stand on it.
- The circle handles set the thickness of posts and rails: drag away from their center.
- **Railing Height** spaces the rails evenly. With **Custom Heights** every rail has its own value and handle.

## Animation

Settings can be keyed or driven. Turns, Turn Distance and End Margin are worked out from others and can not be keyed. Before rendering an animated stair, enable **Render > Lock Interface**.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| No handles | The stair must be active and selected, in Object Mode, with gizmos visible |
| An arrow disappears | It is seen from its tip: orbit the view |
| Mesh edits are lost | Changing a value moves or replaces the vertices. Convert to a regular mesh first |
| "Shape keys no longer match the steps" | Go back to the number of steps the keys were made with, or remove them |
| "The curve crosses itself" | The Bezier handles fold the inner edge: shorten them or reduce the width |
