---
name: unreal-code-structure
description: Decide where Unreal code belongs before the first class of a feature - modules, folders, plugins, engine base classes, data assets and dependencies - and check it with a script. Use when a project starts, a feature or system is added, files or build times grow, two features depend on each other, or someone asks for a refactor.
---

# Unreal code structure

Agents write code quickly, so a mess grows quickly as well. Decide the place before the first class. Follow the structure a project already has. Read docs/decisions.md first.

## Start simple, split for a reason

A new game starts with one runtime module named like the project, and one folder per feature inside it:

```
Source/Orchard/
  Orchard.Build.cs
  Racing/     vehicle, checkpoints, lap rules
  Opponents/  drivers and their decisions
  UI/
  Shared/     only what two features really use
```

The same feature names appear in `Content/Orchard/<Feature>/`, so code and assets are found together.

[Epic's module guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-modules) names clear borders and faster builds as benefits. Its [gameplay page](https://dev.epicgames.com/documentation/unreal-engine/gameplay-modules-in-unreal-engine) also warns that many modules can be more trouble than they are worth for gameplay code. So split when one of these is true:

| Reason | Make it |
|---|---|
| Code only the editor needs | `OrchardEditor`, type Editor. Always separate, or the packaged game won't build |
| Rules that work without the engine: damage, laps, economy | `OrchardRules`, depends on Core only. Tests run in seconds |
| A system another game will use as well | A plugin in `Plugins/<Name>/` that knows nothing about this game |
| Builds got measurably slow, or two features keep growing into each other | A module for the part with the clearest border |

A folder is enough to sort files. Don't split for fewer than about ten files or because another project did.

## Dependencies go one way

- Game code may use rules and shared plugins. Those never use game code. Editor modules use runtime modules, never the reverse.
- Two features that need each other: move the shared part to `Shared`, or let one announce what happened (delegate, gameplay tag message) and the other listen.
- Put a dependency in `PrivateDependencyModuleNames` unless a public header needs its types. Prefer forward declarations.
- In a module others use, headers for them go to `Public`, everything else to `Private`. The game's own main module doesn't need that split.

## Use the engine's own places

| What | Where it belongs |
|---|---|
| Rules of a match | Game Mode, what everyone may know in Game State |
| A player's own data during a match | Player State. Control and input in the Player Controller or Pawn |
| Abilities of a thing | Actor Components, so different actors can share them |
| A service that exists once | A subsystem with the right lifetime: game instance, world or local player. No hand-made singletons |
| What must survive a restart: upgrades, colours, settings | One subsystem of the game instance owns it and writes a versioned Save Game. Test a missing and a damaged file |
| Numbers a designer changes | Data Assets, Data Tables or curves, never fixed in code |
| Kinds and states | Gameplay Tags instead of loose text |
| Optional or heavy assets | Soft references, loaded when needed |

Write systems and rules in C++. Use Blueprints on top for assets, layout, timing and variants. One owner per state: health changes in one place only.

Keep vendor and engine code untouched. Extend it with a subclass, a component or an adapter in your own folder. If a change inside is unavoidable, record file, reason and version, or the next update deletes it.

Name classes like Epic does: `A` actors, `U` objects and components, `F` structs, `E` enums, `I` interfaces. Say what it is in the game: `ULapTimerComponent`, not `UManager2`.

## Before and after

1. State in the assignment: feature folder, module, base class, who owns the data, which existing system it builds on (docs/foundation.md).
2. After the work, run the check from the project root and fix every line it prints:

```powershell
py -3 -B .agents/skills/unreal-code-structure/scripts/check_structure.py
```

It checks that module folders and names match, that one primary module exists, that no module depends on another in a circle, that runtime code doesn't need editor modules, and that Content holds only your folder and `ThirdParty`. Older projects list agreed exceptions in `Data/StructureExceptions.json`, for example `{"content": ["Mannequins"]}`. It can't judge whether a class has a sensible job. A person or reviewer does that.

3. A file above roughly 1,000 lines, or a class with several jobs, is a reason to talk about splitting it. Do that as its own card with no change in behaviour, and never while others edit the same files.

## Existing projects

Don't tidy for its own sake. List what hurts: slow builds, circles, the same rule in two places. Move one part at a time with tests before and after. Moving classes with `UCLASS` or `USTRUCT` to another module changes their path, so add CoreRedirects and load old maps, assets and saves before you call it done.

Example request: Add a garage where players tune their cars. Where should the code and the data go?

Field check: Can someone new find the code, the assets and the tuning numbers of one feature within a minute, and remove the feature without breaking another?
