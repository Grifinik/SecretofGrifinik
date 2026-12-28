# Graphs that changed since the saved Blueprints (5.8, 22 Dec 2026)

Everything else in the 234 graphs of both missions is the same as in the saved Blueprints. The text is the old graph
language of 5.8 (`@Name` = a member of the Blueprint itself, `@BP_Class.Name` = a member of another one); it says what
has to happen, `patch_blueprints.py` writes it in 5.9's language. All of them are in `/Game/Breakout/Blueprints`.
Made by running the scripts of both versions against a stand-in editor and comparing every graph they write.

In the director's event graph there are only six new calls (SCP-682's animations), two delays split in two, a changed
number (it stands closer when it lunges) and a pause while its tail swings.

### BP_BreakoutPlayer.FindCamRig

```diff
--- 5.8
+++ now
@@ -3,12 +3,12 @@
     (:then
       (@SetCamRig (Transformation|GetAttachParent camc))
       (@SetCamComp camc)
       (Transformation|AttachComponentToComponent :self (@GetPistolMesh) :Parent camc)
-      (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector 38.0 14.0 -14.0))
+      (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector 34.0 8.0 -9.0))
       (Transformation|SetRelativeRotation (@GetPistolMesh) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
       (Transformation|AttachComponentToComponent :self (@GetRifleMesh) :Parent camc)
-      (Transformation|SetRelativeLocation (@GetRifleMesh) (Math|Vector|MakeVector 46.0 15.0 -19.0))
+      (Transformation|SetRelativeLocation (@GetRifleMesh) (Math|Vector|MakeVector 34.0 8.0 -10.0))
       (Transformation|SetRelativeRotation (@GetRifleMesh) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
       (Transformation|AttachComponentToComponent :self (@GetFlashlight) :Parent camc)
       (Transformation|SetRelativeLocation (@GetFlashlight) (Math|Vector|MakeVector 10.0 -16.0 -12.0))
       (Transformation|SetRelativeRotation (@GetFlashlight) (Math|Rotator|MakeRotator 0.0 0.0 0.0))
```

### BP_BreakoutPlayer.AimTick

```diff
--- 5.8
+++ now
@@ -11,6 +11,6 @@
         (bind acf (Math|Vector|GetForwardVector (Camera|GetCameraRotation acam)))
         (bind ad (Utilities|Casting|CastToBP_StoryDirector (Actor|GetActorOfClass "/Game/Breakout/Blueprints/BP_StoryDirector.BP_StoryDirector_C"))
           (:then
             (@SetbNoShoot (or (@AimedAt ace acf (Transformation|GetActorLocation (@BP_StoryDirector.GetGirl :self ad))) (@AimedAt ace acf (Transformation|GetActorLocation (@BP_StoryDirector.GetGrifinik :self ad)))))
-            (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector 38.0 14.0 (select (@GetbNoShoot) -45.0 -14.0))))
+            (Transformation|SetRelativeLocation (@GetPistolMesh) (Math|Vector|MakeVector 34.0 8.0 (select (@GetbNoShoot) -45.0 -9.0))))
           (:CastFailed))))))
```

### BP_SCP682.StartChase

```diff
--- 5.8
+++ now
@@ -2,7 +2,8 @@
   (@SetbMoving false)
   (@SetbExiting (and Exit (> (Utilities|Array|Length (@GetRouteB)) 0)))
   (@SetbChasing true)
   (@SetbCameThrough false)
+  (@SetBeastUntil 0.0)
   (@SetChaseIndex 0)
   (@SetChaseEnd (+ (Utilities|Time|GetGameTimeinSeconds) Duration))
   (@Appear))
```

### BP_SCP682.CatchPlayer

```diff
--- 5.8
+++ now
@@ -1,5 +1,6 @@
 (fn CatchPlayer ()
   (@SetbChasing false)
+  (@PlayOnce 2)
   (bind dir5 (Utilities|Casting|CastToBP_StoryDirector (Actor|GetActorOfClass "/Game/Breakout/Blueprints/BP_StoryDirector.BP_StoryDirector_C"))
     (:then (@BP_StoryDirector.OnPlayerCaught :self dir5))
     (:CastFailed)))
```

### BP_SCP682.BeastTick (new)

```
(fn BeastTick (DeltaSeconds)
  (bind bdt (select (> DeltaSeconds 0.001) DeltaSeconds 0.001))
  (bind raw (/ (Math|Vector|Distance(Vector) (Transformation|GetActorLocation) (@GetBeastLast)) bdt))
  (@SetBeastSpeed (Math|Interpolation|FInterpTo (@GetBeastSpeed) (select (> raw 900.0) 900.0 raw) DeltaSeconds 8.0))
  (@SetBeastLast (Transformation|GetActorLocation))
  (@SetBeastYaw (.yaw (Math|Interpolation|RInterpTo (Math|Rotator|MakeRotator 0.0 0.0 (@GetBeastYaw)) (Math|Rotator|MakeRotator 0.0 0.0 (.yaw (Transformation|GetActorRotation))) DeltaSeconds 5.0)))
  (Transformation|SetRelativeRotation (@GetBeast) (Math|Rotator|MakeRotator 0.0 0.0 (- (- (@GetBeastYaw) (.yaw (Transformation|GetActorRotation))) 90.0)))
  (if (>= (Utilities|Time|GetGameTimeinSeconds) (@GetBeastUntil))
    (bind bs (@GetBeastSpeed))
    (bind want (select (< bs 25.0) 1 (select (< bs 230.0) 2 3)))
    (if (not (== want (@GetBeastAnim)))
      (@SetBeastAnim want)
      (if (== want 1)
        (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Idle.A_SCP682_Idle" :bLooping true)
        (elif (== want 2)
          (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Walk.A_SCP682_Walk" :bLooping true)
          (else (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Run.A_SCP682_Run" :bLooping true)))))
    (bind pace (/ bs (select (== want 2) 120.0 430.0)))
    (Components|Animation|SetPlayRate :self (@GetBeast) :Rate (select (== want 1) 1.0 (select (< pace 0.5) 0.5 (select (> pace 1.9) 1.9 pace))))))
```

### BP_SCP682.PlayOnce (new)

```
(fn PlayOnce (Which)
  (@SetBeastYaw (.yaw (Transformation|GetActorRotation)))
  (@SetBeastAnim (+ 10 Which))
  (if (== Which 1)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Sniff.A_SCP682_Sniff" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 3.0))
    (elif (== Which 2)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Lunge.A_SCP682_Lunge" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 1.2))
    (elif (== Which 3)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Roar.A_SCP682_Roar" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 2.5))
    (elif (== Which 4)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Smash.A_SCP682_Smash" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 1.0))
    (elif (== Which 5)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_TailSwing.A_SCP682_TailSwing" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 1.5))
    (elif (== Which 6)
      (Components|Animation|PlayAnimation :self (@GetBeast) :NewAnimToPlay "/Game/Characters/SCP682/A_SCP682_Hurt.A_SCP682_Hurt" :bLooping false)
      (@SetBeastUntil (+ (Utilities|Time|GetGameTimeinSeconds) 0.6))))))))
  (Components|Animation|SetPlayRate :self (@GetBeast) :Rate 1.0))
```

### BP_SCP682.CustomTick

```diff
--- 5.8
+++ now
@@ -1,5 +1,6 @@
 (fn CustomTick (DeltaSeconds)
+  (@BeastTick DeltaSeconds)
   (if (@GetbChasing)
     (if (@GetbExiting)
       (bind out (@StepTo (Utilities|Array|Get(acopy) (@GetRouteB) 0) DeltaSeconds (@GetChaseSpeed) false))
       (if out
```

### BP_SCP682.Hurt

```diff
--- 5.8
+++ now
@@ -1,4 +1,5 @@
 (fn Hurt ()
   (@SetHits (+ (@GetHits) 1))
+  (@PlayOnce 6)
   (@SetStumbleUntil (+ (Utilities|Time|GetGameTimeinSeconds) 1.0))
   (Audio|PlaySoundatLocation :Sound "/Game/Breakout/Audio/S_Roar.S_Roar" :Location (Transformation|GetActorLocation) :VolumeMultiplier 0.45))
```

### BP_Grifinik.ExtraSetup

The gray box armour is only put on (attached and shown) when he does not wear his real body:

```diff
 (fn ExtraSetup ()
+  (if (not (@GetbRealBody))
   (attach every armour part to its bone, as before)
   (show every armour part, as before)
+  )
   (@SetVisor false)
   (return true))
```

### BP_Grifinik.SetVisor

In front of the gray box parts' colours, his real body gets the colour of his mood (visor and chest line):

```diff
 (fn SetVisor (Hostile)
   (@SetbHostile Hostile)
   (if Hostile
+      (Rendering|Material|SetVectorParameterValueonMaterials :self (@GetBody) :ParameterName "MoodColor" :ParameterValue (Math|Vector|MakeVector 1.0 0.03 0.02))
       (the parts of the gray box, as before)
     (else
+      (Rendering|Material|SetVectorParameterValueonMaterials :self (@GetBody) :ParameterName "MoodColor" :ParameterValue (Math|Vector|MakeVector 0.05 1.0 0.25))
       (the parts of the gray box, as before)))
   (return true))
```

### BP_StoryDirector.EventGraph (part 2)

```diff
--- 5.8
+++ now
@@ -539,8 +539,9 @@
   (Utilities|FlowControl|Delay 4.8)
   (@SayLine "Grifinik watches them. For a moment he looks almost... fond." "(R=0.800,G=0.500,B=1.000,A=1.000)" 4.0)
   (Utilities|FlowControl|Delay 4.3)
   (Audio|PlaySound2D :Sound "/Game/Breakout/Audio/S_Sniff.S_Sniff" :VolumeMultiplier 0.9)
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 1)
   (@SayLine "Then SCP-682 lifts its head. Its nostrils flare. It sniffs the air..." "(R=0.950,G=0.950,B=0.950,A=1.000)" 4.5)
   (Utilities|FlowControl|Delay 4.8)
   (@BP_StoryActor.FaceActor :self (@GetMonster) :Target (Game|GetPlayerCharacter 0))
   (@Scare 1.0)
@@ -555,13 +556,16 @@
   (Utilities|FlowControl|Delay 3.2)
   (@SayLine "Grifinik lifts a hand toward it - a warning. SCP-682 doesn't even look back." "(R=0.800,G=0.500,B=1.000,A=1.000)" 4.5)
   (Utilities|FlowControl|Delay 4.7)
   (Audio|PlaySound2D :Sound "/Game/Breakout/Audio/S_Sniff.S_Sniff" :VolumeMultiplier 1.0)
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 1)
   (@Scare 1.0)
   (@SayLine "It comes closer. Your legs won't move. It sniffs you. Hot breath. It smells of rust and old blood." "(R=0.950,G=0.950,B=0.950,A=1.000)" 5.0)
   (Utilities|FlowControl|Delay 5.3)
   (@SayLine "Its lips slide back from rows of teeth." "(R=0.950,G=0.950,B=0.950,A=1.000)" 3.0)
-  (Utilities|FlowControl|Delay 3.0)
+  (Utilities|FlowControl|Delay 2.4)
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 3)
+  (Utilities|FlowControl|Delay 0.6)
   (@Startle)
   (Audio|PlaySound2D :Sound "/Game/Breakout/Audio/S_Roar.S_Roar" :VolumeMultiplier 1.0)
   (@Cinematic false)
   (@PlayerCower false)
@@ -590,28 +594,34 @@
   (bind mz (.z (Transformation|GetActorLocation (@GetMonster))))
   (bind ny0 (@BP_SCP682.GetNearMissY :self (@GetMonster)))
   (bind pl (Math|Vector|MakeVector (.x pl0) (+ ny0 260.0) (.z pl0)))
   (Transformation|SetActorLocation :self (Game|GetPlayerCharacter 0) :NewLocation pl :bTeleport true)
-  (bind mloc (Math|Vector|MakeVector (.x pl) (- ny0 230.0) mz))
+  (bind mloc (Math|Vector|MakeVector (.x pl) (- ny0 160.0) mz))
   (Transformation|SetActorLocation :self (@GetMonster) :NewLocation mloc :bTeleport true)
   (@BP_StoryActor.FaceActor :self (@GetMonster) :Target (Game|GetPlayerCharacter 0))
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 2)
   (Pawn|SetControlRotation (Game|GetPlayerController 0) (Math|Rotator|FindLookatRotation (Math|Vector|MakeVector (.x pl) (.y pl) (+ (.z pl) 60.0)) (Math|Vector|MakeVector (.x mloc) (.y mloc) (+ mz 30.0))))
   (@Startle)
   (Audio|PlaySound2D :Sound "/Game/Breakout/Audio/S_Roar.S_Roar" :VolumeMultiplier 1.0)
   (@Scare 1.0)
   (@SayLine "It lunges. Its jaws snap shut right in front of your face." "(R=1.000,G=0.250,B=0.200,A=1.000)" 3.5)
   (Utilities|FlowControl|Delay 3.7)
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 1)
   (@SayLine "Teeth. Hot breath. You can't even scream." "(R=0.950,G=0.950,B=0.950,A=1.000)" 3.0)
   (Utilities|FlowControl|Delay 3.2)
   (@SayLine "...Then it stops. It lifts its head, as if someone far behind it had called." "(R=0.950,G=0.950,B=0.950,A=1.000)" 4.0)
   (Utilities|FlowControl|Delay 4.2)
   (@BP_StoryActor.StartRoute :self (@GetMonster) :Route 1 :Speed 260.0 :HideAtEnd true)
   (@SayLine "SCP-682 turns away from you and lumbers back toward Grifinik and the girl." "(R=0.950,G=0.950,B=0.950,A=1.000)" 3.5)
-  (Utilities|FlowControl|Delay 2.2)
+  (Utilities|FlowControl|Delay 1.5)
+  (@BP_StoryActor.SetbPaused :self (@GetMonster) :bPaused true)
+  (@BP_SCP682.PlayOnce :self (@GetMonster) :Which 5)
+  (Utilities|FlowControl|Delay 0.7)
   (@Startle)
   (Audio|PlaySound2D :Sound "/Game/Breakout/Audio/S_Thud.S_Thud" :VolumeMultiplier 1.0)
   (@SayLine "Its tail swings around and smashes into the wall. *CRACK*" "(R=1.000,G=0.250,B=0.200,A=1.000)" 2.5)
   (Utilities|FlowControl|Delay 0.8)
+  (@BP_StoryActor.SetbPaused :self (@GetMonster) :bPaused false)
   (for rb (@GetRubble)
     (Rendering|SetActorHiddenInGame rb false)
     (Collision|SetActorEnableCollision rb true))
   (@SetbCollapsed true)
```
