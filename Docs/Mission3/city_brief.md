# Mission 3, step 1: the city in gray

Alex approved the map on 2026-12-30 and asked the same evening for a bigger city with many more ordinary houses between
the important ones. Version 4 is 800 x 600 m, and the hospital is now part of the way. `city.json` holds all of it as
numbers in Unreal centimetres. The origin is the origin of the teaser street, +X = right and +Y = down on the map. `size_m` is in metres.

## What to build

One new level, `L_City`, by a script `Scripts/build_city.py` that reads `city.json`. The teaser level and Mission 2 stay as
they are. Everything is a plain gray box with collision; doors are openings. No story, no enemies, no art.

1. Ground, streets, square, rail yard, landing lot. The city is 800 x 600 m. The outer ring of
   houses and rubble closes it, so there is no invisible wall in the open.
2. `filler`: about 525 ordinary closed houses with `floors` (3.2 m each) and a `style` (flats, brick, office, ruin,
   warehouse). Nobody goes in: only a shell, instanced, simple collision, not drawn far away. `plots` are open places
   between them: courtyards, parking lots, playgrounds, rubble.
3. `buildings`: every one can be entered. Floors, height of a floor and rooms are in the list. Real stairs (step 17 cm or
   less), corridors at least 220 cm wide, doors 120 x 220 cm, windows where you look out. A floor marked closed or blocked
   gets rubble in the stairs.
4. Special places: the long corridor on floor 2 of the school with windows to the west (view of the square's fight), one
   weak piece of ceiling in the middle of it, a hiding room beside it; the laboratory on floor 4 of the institute with a big
   window to the square; the girl's old family home on floor 3 of the apartments; the church tower with stairs to a
   balcony. The church is a secret: only the alley `alley_church` leads to it, and there is no mark for it. `player_picture` is where the old picture hangs.
5. `route`: the way through the mission, about 1650 m. The chase (5a to 5e) is 759 m, which is 127 s of plain sprint.
   With the things in the way it should take about 180 s. Measure it with the robot.
   `side_ways` are the ways of the others and the secret way to the church.
   7a and 7b are new: when you leave the school, the avenue is closed and the way goes through the hospital, in at the east
   door and out at the west door. The corridor of floor 1 is blocked in the middle, so you go up, across floor 2 and
   down again on the other side.
   `marks.closed` closes the ways around it: `avenue`, `street_north` and `street_south` appear only after the school
   scene (build them so that they can be switched on), the fences are always there. Gaps between two houses that are
   narrower than 2 m get a wall everywhere. The generator checked that then no way leads round the hospital.
   `marks.lizard_first` is where the red lizard shows for the first time, only a little of it (tail tip, claw, eyes in the dark).
   `marks.from_grifinik` is where the orange particles hang in the air: in the school yard, in front of the west door.
6. The trucks, buses and burning cars as gray boxes at their places (`marks`).
7. `scares`: points where you think something is round the corner. `tail` and `tentacle` show for a second and are gone,
   `nothing` is only a sound or something that moves. For now only a marker with the note.

## How to check it

- A robot walks the whole route and into every building and up every stair, and measures the time of the chase.
- Alex walks through it alone (`-game`, start at the landing lot, free walking, sprint always on) and says what is too long,
  too small or boring.
- After that a test with 30 gray soldiers for the frame rate, before the fight is designed.

## Later, not now

Art, the monsters, enemies that shoot, health, helicopters, jets.
