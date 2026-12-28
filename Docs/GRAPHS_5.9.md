# Blueprint graphs as text in Unreal 5.9

Unreal 5.9 has a new text language for graphs. The old texts in `build_gameplay.py` and `build_offshore.py`
(`Transformation|SetRelativeLocation`, `@GetHits`) do not work in it, so those scripts can no longer make the
Blueprints from nothing. **The Blueprints saved in Git are the original now.** Changes go in like this:

```python
import ue59_tools as T
text = T.read_dsl(bp, "Hurt")                    # one function; "EventGraph/NearMiss" is one event; "" is everything
T.write_dsl(bp, text.replace(old, new), "Hurt")  # returns warnings, raises on an error (then nothing is changed)
L.compile_bp(bp)
```

`patch_blueprints.py` does it with `edit(bp, scope, (old, new), ...)`, which wants every piece exactly once and can
run again. A new function needs `L.add_fn` first, a new variable `L.add_var`.

All graphs as text files: `.\Scripts\run_build.ps1 blueprints_59 -Phase graphs`, then look in `Saved\graphs`.
Epic's own full description is in the engine: `BlueprintDslDocs.cpp` (plugin BlueprintToolsets) and `GraphDslDocs.cpp`.

## Old and new

| | 5.8 | 5.9 |
|---|---|---|
| call | `(Transformation\|GetActorLocation x)` | `` (`self.K2_GetActorLocation` x) `` or `` (`Actor.K2_GetActorLocation` x) `` |
| own function | `(@Scare 1.0)` | `` (`self.Scare` self 1.0) `` |
| function of another Blueprint | `(@BP_SCP682.PlayOnce :self m :Which 1)` | `` (`/Game/Breakout/Blueprints/BP_SCP682.PlayOnce` m 1) `` |
| read a variable | `(@GetHits)` | `` (`self.Hits`) `` |
| write a variable | `(@SetHits 3)` | `` (set `self.Hits` 3) `` |
| variable of another Blueprint | `(@BP_X.SetY :self o :Y 3)` | `` (set `/Game/.../BP_X.Y` o 3) `` |
| choose | `(select cond a b)` | `` (select `bool` cond :`false` b :`true` a) `` |
| cast | `(Utilities\|Casting\|CastToBP_X o (:then ...))` | `` (bind x (cast `/Game/.../BP_X` o)) `` and go on, or `` (:`then` ...) (:`CastFailed` ...) `` |
| function | `(fn Hurt (A) ...)` | `` (fn `Hurt` (params (A)) (returns ...) ...) `` |
| event | | `` (event `NearMiss` ...) ``, `` (event `self.ReceiveTick` (params (DeltaSeconds)) ...) `` |
| wait | `(Utilities\|FlowControl\|Delay 2.0)` | `` (`KismetSystemLibrary.Delay` 2.0) `` |
| color | `"(R=0.9,G=0.9,B=0.9,A=1.0)"` | `` (struct :`R` 0.9 :`G` 0.9 :`B` 0.9 :`A` 1.0) `` |

- Names of the graph stand in `` ` ` ``. Functions have their C++ name: `K2_SetActorLocation`, not `SetActorLocation`.
- What the function works on is always the first argument. The others follow in the order of the pins, or by name:
  `` :`bLooping` true ``. Pins that keep their default can be left out at the end.
- `MakeRotator` takes roll, pitch, yaw. Parts of a value: `(.x v)`, `(.yaw r)`.
- `if`, `elif` and `else` are nested: `(if a ... (elif b ... (else ...)))`, always at the end of the branch.
- A `bind` name exists once in a whole event or function.
- `(params ...)` and `(returns ...)` list all pins; a pin that is missing in the list is deleted. Leave the whole
  section out to keep it as it is.
- Writing a function or event replaces all of it; other events of the event graph stay.

## Also new in 5.9

- `Scripts/ue59_tools.py` stands in for Epic's Python tools of 5.8 (`editor_toolset...`), which are gone.
- Materials are only compiled with the graphics card (`-WithRHI -Offscreen` in `run_build.ps1`). With `-nullrhi`,
  `recompile_material` raises an error.
