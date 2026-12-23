# Better looking levels: how the art plugs into the game

The levels are built by `Scripts/build_breakout.py` (Mission 1) and `Scripts/build_offshore.py` (Mission 2) out of
scaled 100 cm cubes. The gameplay (hiding spots, walking routes, line of sight, tests) depends on those boxes, so they
all stay: **we only change what they look like.** The art is made in Blender, the build scripts use it when it has
been imported, and fall back to the gray box when it is missing.

## 1. Props: the box swap
A prop `SM_Env_<Name>.fbx` replaces the *static mesh of the same box actor*. The actor keeps its label, place, scale
(= size / 100), collision box, hidden state and movement.
- So the mesh in the file is **normalised**: model it at its real size L x W x H (cm, table in `props.json`), centred on
  its box, then multiply the vertices by 100/L, 100/W, 100/H (apply it, no object scale). In Unreal the actor's scale
  brings it back to its real shape. Parts may stick out of the box (a monitor's foot, bunk posts down to the floor).
- **Axes:** length L along X. The front (doors, drawers, screens, where you stand) looks to Blender **-Y**, which is
  Unreal **+Y**. Up = +Z. Pivot = centre of the box.
- The build script turns the actor by 180 degrees when its +Y would look into the wall (the box is symmetric, so nothing
  else changes).
- Import: one simple collision box of 100 x 100 x 100 (round things: NDOP10_Z). Never complex collision.
- `"real": true` in `props.json` = NOT normalised: real size in cm, pivot as described there (door frames, lamps,
  railings, pipes: extra pieces without collision that the scripts add).

## 2. Prop materials: atlases
Each prop has one slot, `M_Env_<Atlas>` (several props share one 2048 atlas), plus a slot `M_Env_Glass` if it has glass.
Textures: `T_Env_<Atlas>_BC.png` (sRGB), `_N.png` (OpenGL normal: flip green on import), `_ORM.png` (R occlusion,
G roughness, B metallic; linear), `_E.png` (emissive, only if something glows). In Unreal: one master material
`M_EnvProp` (parameters BC, N, ORM, E, Tint, EmissiveStrength) and one instance per atlas.

## 3. Walls, floors, ceilings, ground: tiling textures
`T_Tile_<Name>_BC / _N / _ORM.png`, 2048, seamless, no light or shadow painted in. `tiles.json` gives the real size (cm) one
repeat covers in X and Y. In Unreal: one master material `M_EnvTile` that projects them by **world position** (one plane
per pixel, picked by the face's direction, so scaled cubes need no UVs), with Tint, TileX, TileY, OffsetZ, RoughnessScale,
NormalStrength and Wetness parameters. The facility's walls are 400 high and its grid is 400 cm: `FacilityWall` covers exactly
Z 0..400, so its skirting, stripe and panel seams always sit at the right height.

## 4. Characters and creatures
Same rules as `ArtSource/<Name>/v2` (Manny skeleton, 4K textures). SCP-682 has its own skeleton and animations.

## 5. Budget (graphics card with 4 GB)
Props 300 to 6,000 triangles (big hero pieces up to 15,000). Atlases 2048, not more than about 10 in all. No translucent
materials except glass. Everything original or CC0; no real brands, no SCP Foundation logo.

## Files
`ArtSource/Env/Tiles/`, `ArtSource/Env/Props/<Atlas>/` (FBX files, textures, the .blend), `props.json`, `tiles.json`
