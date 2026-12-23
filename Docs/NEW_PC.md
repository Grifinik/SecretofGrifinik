# Setting the game up on a new PC

Everything the game needs is on GitHub. A new PC needs four programs, then two commands.

## 1. Install

1. **Unreal Engine 5.8** from the Epic Games Launcher (Unreal Engine > Library > the + sign > 5.8). The default options are enough.
2. **Visual Studio 2022**, version 17.14 or newer (the free Community edition is fine). In its installer tick
   **Desktop development with C++** and **Game development with C++**. Part of the game (the map menu, saving, settings)
   is C++, so Unreal has to compile it once. Epic also lists Visual Studio 2026 for Unreal 5.8, but some people get
   build errors with it, so 2022 is the safer choice.
3. **Git** from git-scm.com, with **Git LFS** ticked (it is by default). The models and textures come through it.
4. A free drive with about **150 GB** (a rough guess: Unreal, Visual Studio, the project and Unreal's own cache).

## 2. Download the game

In PowerShell:

```powershell
git lfs install
mkdir "$HOME\Documents\Unreal Projects" -Force
cd "$HOME\Documents\Unreal Projects"
git clone https://github.com/Grifinik/SecretofGrifinik.git SecretOfGrifinik
cd SecretOfGrifinik
```

If a file later turns out to be only a placeholder (about 130 bytes), run `git lfs pull` here.

## 3. Build it

Close the Unreal Editor, then:

```powershell
powershell -ExecutionPolicy Bypass -File .\Scripts\rebuild_all.ps1
```

It compiles the C++ part, imports the art and builds both missions, the teaser and the main menu, one step after the
other, without opening a window. The first run on a new PC is the slowest, because Unreal prepares all textures and
models once. If a step fails, it stops and shows how to go on from there. `-Tests` also runs the three play tests at the
end, `-List` only shows the steps. Details are in [Scripts/README.md](../Scripts/README.md).

Then open **SecretOfGrifinik.uproject** and press **Play**.

## Not on GitHub

- Your save files and game settings: `Saved\SaveGames` and `Saved\Config` in the old project folder. Copy them if you
  want to keep them.
- `Binaries`, `Intermediate`, `DerivedDataCache` and the rest of `Saved`: Unreal makes them again by itself.
