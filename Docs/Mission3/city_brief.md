# Mission 3, step 1: the city in gray

Alex approved the map on 2026-12-30 (whiteboard "Mission 3 map", version 2). `city.json` holds all of it as numbers in
Unreal centimetres. The origin is the origin of the teaser street, +X = right and +Y = down on the map. `size_m` is in metres.

## What to build

One new level, `L_City`, by a script `Scripts/build_city.py` that reads `city.json`. The teaser level and Mission 2 stay as
they are. Everything is a plain gray box with collision; doors are openings. No story, no enemies, no art.

1. Ground, streets, square, rail yard, landing lot. The city is about 500 x 330 m. The edge is closed by rubble and ruins,
   so there is no invisible wall in the open.
2. `ruins`: closed blocks, 9 to 20 m high, with uneven tops. You walk past them.
3. `buildings`: every one can be entered. Floors, height of a floor and rooms are in the list. Real stairs (step 17 cm or
   less), corridors at least 220 cm wide, doors 120 x 220 cm, windows where you look out. A floor marked closed or blocked
   gets rubble in the stairs.
4. Special places: the long corridor on floor 2 of the school with windows to the west (view of the square's fight), one
   weak piece of ceiling in the middle of it, a hiding room beside it; the laboratory on floor 4 of the institute with a big
   window to the square; the girl's old family home on floor 3 of the apartments; the church tower with stairs to a balcony.
5. `route`: the way through the mission. The chase (5a to 5e) is about 525 m, which is 88 s of plain sprint. Alex wants about
   3 minutes: so put things in the way (wagons to go round, stalls, a fence to go along, two short stops behind a closed
   door), don't make the city bigger. Measure it with the robot.
6. The trucks, buses and burning cars as gray boxes at their places (`marks`).

## How to check it

- A robot walks the whole route and into every building and up every stair, and measures the time of the chase.
- Alex walks through it alone (`-game`, start at the landing lot, free walking, sprint always on) and says what is too long,
  too small or boring.
- After that a test with 30 gray soldiers for the frame rate, before the fight is designed.

## Later, not now

Art, the monsters, enemies that shoot, health, helicopters, jets.
