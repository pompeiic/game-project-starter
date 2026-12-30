# Unreal starting points

Checked on 30 December 2026 for Unreal Engine 5.8 and 5.9. A status changes with every release, so confirm it in the plugin list and the release notes of the version you have installed.

## Official templates

[Template variants](https://dev.epicgames.com/documentation/unreal-engine/variants-in-game-templates) are small and easy to read. Good for a trial, and for learning how Epic wires the basics.

| Game | Template | Already there |
|---|---|---|
| Racing, driving | [Vehicle](https://dev.epicgames.com/documentation/unreal-engine/vehicle-template-in-unreal-engine), variants Timetrial and Offroad | Drivable cars, checkpoints, lap and best time, speed and gear display |
| Melee action | Third Person, variant Combat | Combo attack, enemies, health bars |
| Platformer | Third Person, variants Platforming and Side Scroller | Dash, wall jump, pickups, side camera |
| Strategy | Top Down, variant Strategy | Dragging a selection, simple move orders, overhead camera |
| Arena shooter from above | Top Down, variant Twin Stick | Aiming, simple enemies, score |
| Shooter, horror | First Person, variants Arena Shooter and Survival Horror | See the variants page |

## Official samples

| Sample | Learn or take | Mind |
|---|---|---|
| [Lyra](https://www.fab.com/listings/93faede1-4434-47c0-85f1-bf27c0820ad0) | Shooter base with abilities, teams, multiplayer and features as plugins | Large. Take it whole for a similar game, otherwise read it and take ideas |
| [Game Animation Sample](https://www.fab.com/listings/880e319a-a59e-4ed2-b268-b32dac7fa016) | Third-person movement with motion matching, traversal, over 500 animations | First choice for third-person movement. Newer versions use Mover, see below |
| [Stack O Bot](https://www.fab.com/listings/b4dfff49-0e7d-4c4b-a6c5-8a0315831c9c) | A small complete game with objectives, puzzles and comments inside | Third-person platformer |
| [City Sample](https://www.fab.com/listings/4898e707-7855-404b-af0e-a505ee690e68) | Big city, traffic, crowds, generated buildings | Very large. Use its separate packs where possible |

Samples may be used in commercial games, not passed on by themselves. Keep their files out of public repositories. Some are for Unreal only. A listing that says "Allows usage with AI: No" carries Fab's NoAI tag: under the [Fab licence](https://www.fab.com/eula) its content must not go into data sets for, development of or training of generative AI. Building the game with AI agents is a different thing from training on the files, but a seller can add own terms. Read the current ones, and never upload such files to an image, 3D or motion generator.

## Engine systems before your own

| Need | Look at first | Status and warning |
|---|---|---|
| Cars with wheels and suspension | [Chaos Vehicles](https://dev.epicgames.com/documentation/unreal-engine/chaos-vehicles) | The built-in choice, also used by the Vehicle template. For arcade handling tune grip, torque and steering first, then add drift and boost on top |
| Vehicles from parts | Chaos Modular Vehicles | Experimental in 5.8 and 5.9 |
| Walking, jumping, network movement | Character Movement Component | The established way |
| The same, new generation | Mover | Experimental in 5.8. Epic recommends it for projects that start now, but its interface still changes |
| Skills, cooldowns, effects, damage | [Gameplay Ability System](https://dev.epicgames.com/documentation/unreal-engine/understanding-the-unreal-engine-gameplay-ability-system) | Pays off with many abilities or multiplayer. Too much for a single attack |
| Enemy and object behaviour | [StateTree](https://dev.epicgames.com/documentation/unreal-engine/overview-of-state-tree-in-unreal-engine) or Behavior Trees | Choose one per kind of character |
| Hundreds or thousands of units | [Mass](https://dev.epicgames.com/documentation/unreal-engine/overview-of-mass-entity-in-unreal-engine) | Other way of thinking than actors. Measure with actors first, then decide |
| Features that switch on and off | [Game Features](https://dev.epicgames.com/documentation/unreal-engine/game-features-and-modular-gameplay-in-unreal-engine) | For large or live games |
| Camera rules | Spring arm and camera manager | The Gameplay Camera System is experimental in 5.8, keep a way back |
| Input | Enhanced Input | Studio Desk already sets it up |

Experimental is allowed when the benefit is big, the director knows the risk and a way back exists. Write that way back into docs/foundation.md.
