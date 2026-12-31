# Curtains and Blinds

A free Blender add-on: click two corners of a window and the curtain hangs. Curtains with real folds, sheers, eyelet curtains, roller, Roman, Venetian and vertical blinds.

![A living room with tied-back curtains and sheers, blue eyelet curtains at a glass door and a striped Roman blind](docs/hero.jpg)

## Install

Blender 4.2 or newer.

1. Download [`curtains_blinds-1.0.0.zip`](release/curtains_blinds-1.0.0.zip) (don't unpack it).
2. Drag it into Blender, or use *Edit > Preferences > Get Extensions > ⌄ > Install from Disk*.

## Use

1. Press **N** in the 3D Viewport and open the **Curtains** tab.
2. Press **Hang by Two Clicks** and click two opposite corners of a window. The mouse snaps to the corners.
3. Click the next window, or press Enter.

Curtains reach down to the floor by themselves if there is one. *Open*, colour, pattern, folds, size and everything else can be changed at any time.

| Button | What it does |
|---|---|
| Hang by Two Clicks | One curtain for every two clicks on a wall. Backspace goes one step back, Esc cancels. |
| Hang on Selected Windows | One for each selected window object, on the side you look from. It moves with the window. |
| Other Folds | New folds for the selected curtains, so that no two look the same. |
| Same for All Selected | Gives the settings of the active one to the others. Each keeps the size of its window. |
| Make Plain Mesh | Ends the settings, to model on by hand. |

![Curtains on rings, eyelet curtains, sheers, and tied-back curtains with sheers behind](docs/styles.jpg)

*Turn* sets the slats, *Open* lifts or slides them:

![Roller blind, Roman blind, Venetian blind, vertical blinds closed and open](docs/more.jpg)

## Good to know

- *From the wall* below 0 hangs a blind inside the recess of the window. Set *Wider by* and *Higher by* to 0 as well.
- The settings cannot be animated with keyframes. The cloth is not simulated: it does not react to wind or to objects that touch it.
- A curtain of 2.4 x 2.4 m has about 8,000 faces at Detail 2. Use Detail 1 in the background.
- The cloth is one layer without thickness. Light shines through it a little; the node *Light through the cloth* in the material *Curtain Cloth* sets how much.
- *See-through* looks grainy in Eevee with few samples.
- *Hang on Selected Windows* takes the thinnest direction of the object as the way through the window. If it hangs on the wrong side, tick *Other side of the wall* in the box at the bottom left.
- The UV map is in metres. Put your own material in the slots (cloth, slats, rod) and it stays when you change settings.
- Sizes assume real units: 1 Blender unit is 1 m at the default unit scale.

The windows, the door and the person in the picture come from free add-ons too: [Doors and Windows](https://github.com/magfg2020-sudo/doors-windows) and [Scale People](https://github.com/magfg2020-sudo/scale-people). More of them: [Books on Shelves](https://github.com/magfg2020-sudo/books-on-shelves), [Roofs](https://github.com/magfg2020-sudo/roofs), [Railings and Fences](https://github.com/magfg2020-sudo/railings-fences), [String Lights and Garlands](https://github.com/magfg2020-sudo/string-lights) and [Paths and Paving](https://github.com/magfg2020-sudo/paths-paving).

## Tests

`bash test/run.sh` builds the zip and runs all tests in two Blender versions, with real mouse clicks. The paths to Blender are at the top of `run.sh`.

The code was written with the help of AI. License: GPL-3.0-or-later. Found a fault? [Open an issue](https://github.com/magfg2020-sudo/curtains-blinds/issues).
