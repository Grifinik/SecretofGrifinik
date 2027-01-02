# Eyes that live

`eyes.py Girl General` puts six shapes (morph targets) into the finished models; points, normals, textures and bones stay exactly as they were:
`BlinkHalf`, `Blink`, `LookLeft`, `LookRight`, `LookUp`, `LookDown`. Run it again after a face has been changed, then `import_characters -Phase Girl,General`.

In the game (`Source/SecretOfGrifinik/GrifinikEyes.cpp`) everybody whose model has the shapes blinks every 2 to 6 seconds, looks from one point to the next
(at your eyes and mouth, sometimes aside), and the eyes reach whatever they turn to before the head does.

The new faces of Mira, Ash and the Watchers' commander are built the same way, so `eyes.py` should work on them too; nobody has tried it yet.
