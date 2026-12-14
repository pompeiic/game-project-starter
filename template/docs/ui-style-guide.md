# First playable interface

This is a starting point for the director review. Replace the sample identity and controls with the approved game direction.

## First session

- Show a clear title, the primary playable action, Settings and a safe exit. Confirm quitting with focus on Stay. Back returns to the previous selection. Hide unavailable actions.
- Provide a playable input check before the core loop is ready. Replace target practice with the approved loop when available. Show progress, immediate feedback and a way back.
- Keep audio, input and accessibility settings reachable before play. Change volume, sensitivity, vertical inversion and reduced motion in the running build. Offer defaults, validate saved values and check them after a restart. Explain any session-only setting.
- Make the busiest HUD state readable. Show the selected action, resource cost or availability, input hint and a recovery action for failure. Pair color with text or shape.

## Visual and interaction baseline

Use a 1280 by 720 reference frame, 6% horizontal margins and consistent 56-unit rows. Start with a dark navy field, warm amber selection, high contrast type and restrained decorative motion. Use one dominant heading, clear groups and aligned values. Keep the viewport usable at 4:3 and widescreen. Check the longest localized title and values.

Show focus throughout. Test mouse, keyboard and controller separately. Arrows or D-pad move and adjust, Enter or A confirms, Esc or B backs out. Give every drag interaction a selectable alternative. Test switching devices mid-flow.

## Evidence before first playable review

Record the build and actual devices in docs/verification.md. Capture the title, changed settings, active HUD and recovery at both sizes. Verify settings after restart and restore defaults. Record reduced motion and keyboard-only completion. Distinguish simulated input from hardware. Keep captures local.

For generated UE 5.8 projects build the Editor target and run UnrealEditor-Cmd.exe with the project path and -game -RenderOffScreen -unattended -StarterUITest. Run again with -VerifyRestart as well. Check the log for Menu checks complete and Restart settings with 75 6 1 1. Captures and the isolated test profile are under Saved. Use the normal game launch to check real audio output and controller hardware.
