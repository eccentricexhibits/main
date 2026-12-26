# Bio-fused character: CGI model

A 3D model of the helmeted character from the concept sheets, built at real-world scale (metres).

| File | What it is |
|---|---|
| `character_master.blend` | Master scene for Blender 5.3 or newer: full-detail meshes, procedural materials, hair, studio lights, nine saved views |
| `character.glb` | Export for other 3D software, game engines and web viewers: 797,438 triangles, 4K colour and normal maps |
| `renders/hero.png` | Three-quarter hero render, 3072 × 4096 |
| `renders/turnaround.jpg` | Six views on one sheet |
| `renders/face.jpg`, `camera.jpg`, `rear.jpg` | Close-ups |

## Using the master scene

- **Views:** the timeline has nine marked frames (hero, front, left, back, right, three-quarter right, rear, face, camera). Pick a frame and render; the lights turn to match.
- **Camera swivel:** rotate `Swivel_Camera` around Z. The hoses and cables follow. It stops at 35° either way.
- **Eyes:** move `Gaze_Target`.
- **Detail:** 1,763,204 triangles plus 34,821 hair strands. The helmet was reduced from 1.37 million to 640,000 triangles to keep the file under 50 MB.

## Using the GLB

- The camera swivels on the `camera_pan` bone. Turn it around its long axis; about 30° either way keeps the hoses looking natural.
- Skin, helmet and hardware each have a colour map and a normal map (4096 × 4096) and a combined occlusion, roughness and metal map (2048 × 2048). Hardware adds a small glow map for the lens and indicator lights.
- The head has no scalp or ears under the helmet, to save triangles. The master scene has the full head.

## Where the concept sheets disagree or stop

- The hero drawing shows the camera pointing forward with a long body behind it. The six-view sheet draws it as a wide bar. The model follows the hero drawing.
- Added where nothing was drawn: the small screen and sensor on the back of the camera, screws, panel wear, and the veins in the helmet's tendrils.
- The back of the head is deeper than the drawn side view, so that a real skull fits inside the helmet.

## Credits

The head was sculpted from "Body Male - Realistic" by Dan Ulrich, part of Blender Studio's Human Base Meshes 1.4.1 (CC0, no attribution required). Everything else was modelled for this character.
