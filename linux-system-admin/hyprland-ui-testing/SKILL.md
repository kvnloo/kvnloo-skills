---
name: hyprland-ui-testing
description: "Use when testing Hyprland UIs. Preserve focus."
version: 1.2.0
author: Kevin Rajan (kvnloo), Hermes Agent
license: MIT
platforms: [linux]
prerequisites:
  commands: [hyprctl]
metadata:
  hermes:
    tags: [hyprland, wayland, gtk, tui, desktop, ui-testing]
    category: linux-system-admin
    related_skills: [computer-use]
    requires_toolsets: [terminal]
---

# Hyprland UI Testing Skill

Test graphical applications without mapping trial windows onto the user's active Hyprland workspace. This skill separates application-rendering evidence from compositor-integration evidence; neither lane substitutes for the other.

## When to Use

- A GTK or Wayland app must be launched or captured without interrupting the user.
- A HUD, overlay, layer-shell surface, window rule, or monitor placement needs verification.
- A previous test window stole focus, appeared on the wrong workspace, or followed the user.
- An Ink/TUI or other terminal UI must run without mapping onto the user's focused workspace.

Do not use this skill to automate ordinary desktop tasks. Use `computer-use` for background-first interaction with an existing application. Do not use Broadway or a headless output for unit tests that never open a window.

**Headed E2E (Playwright, Chromium, GTK, Electron):** open every test window through `GUI_E2E_DISPLAY_SCRIPT`, a controller you supply (for example a `gui-e2e-display.sh` of your own). It is an external prerequisite and is not shipped here. It must refuse workspaces that are occupied or reserved, never use `focusmonitor`, and never use `movecursor`. Do not use `computer-use` or click-at-coordinate tools for E2E; they move the user's cursor.

## Prerequisites

- Linux with an active Hyprland session, the `terminal` tool and `hyprctl`.
- For GTK rendering checks, the Broadway server matching the app's GTK major version and the browser toolset.
- For the headed lane, `GUI_E2E_DISPLAY_SCRIPT` pointing at your controller.

Broadway is optional when only compositor behavior is under test. A headless output is optional when only application rendering is under test. Terminal TUIs never use Broadway.

## How to Run

```text
Use the hyprland-ui-testing skill to render this GTK app offscreen and show me the result.
Use the hyprland-ui-testing skill to verify placement and focus on a temporary Hyprland headless output.
```

Run every command through `terminal`. Start long-lived servers and apps with `terminal(background=True)` and keep the session IDs so `process(action="kill", session_id=...)` can stop them. Examples for each lane: [GTK and Broadway](references/gtk-broadway.md), [compositor and TUI](references/compositor-tui.md).

## Quick Reference

| Goal | Command or tool |
|---|---|
| Record workspace | `hyprctl -j activeworkspace` |
| Record focused window | `hyprctl -j activewindow` |
| List clients, monitors, workspaces | `hyprctl -j clients`, `hyprctl -j monitors`, `hyprctl -j workspaces` |
| Create headless output | `hyprctl output create headless HERMES_UI_TEST` |
| Remove headless output | `hyprctl output remove HERMES_UI_TEST` |
| Broadway server | `broadwayd :N` (GTK 3) or `gtk4-broadwayd :N` (GTK 4) |
| Capture Broadway render | `browser_navigate`, then `browser_vision()` |
| Headed E2E | `$GUI_E2E_DISPLAY_SCRIPT ... run -- CMD` |

## Procedure

### 1. Freeze the user's active state

Capture `activeworkspace`, `activewindow`, `monitors` and `clients`. Record the active workspace ID, monitor, focused client address, class and title. Stop stale test processes and remove stale test outputs. Discover which workspaces are occupied or reserved from `hyprctl -j workspaces` and `clients`, and pick an unused one for the test; never assume a fixed number.

Never launch the app on the normal display and move it afterward. Launch-then-move exposes the first mapped frame and can steal focus. Isolate before the first frame, and abort if isolation cannot be proven.

### 2. Choose the evidence lane

Use Broadway for layout, controls, text, colors, dimensions and screenshots. Use a Hyprland headless output for window rules, monitor and workspace placement, focus behavior and floating state. If both claims matter, run both lanes separately and state what each proves.

Broadway proves GTK rendering only. It does not exercise layer-shell, Wayland focus, Hyprland rules, monitor scaling or bottom anchoring.

### 3. Verify compositor behavior on a headless output

Create a uniquely named output (`HERMES_UI_TEST`), inspect the loaded configuration and parser before installing a runtime rule, install the exact class or title placement rule first, prove it is accepted, then launch once. If a silent-workspace exec still steals focus, restore the recorded address immediately and retry with both the workspace and monitor in the exec matcher. A stolen-focus first frame is a failed isolation run even if you restore afterward.

Ink and other TUIs are not GTK. Do not start Broadway for them. Give the terminal a unique title (`HERMES_TUI_E2E`), pin it by rule to the test workspace on the headless output with no initial focus, and redirect output to a file.

Keep the test window unpinned. Hyprland pinning intentionally makes a window visible across workspaces, so a pinned window cannot prove isolation. Test pin behavior only when the user explicitly authorizes a visible compositor test.

After map, record the client address, monitor, workspace, floating and pinned state, and geometry. Confirm the active workspace and focused client match the recorded baseline. Layer-shell surfaces may not appear in `hyprctl clients`; use the layer-surface diagnostics your Hyprland version supports.

### 4. Collect claim-matched evidence

- Rendering claim: fresh Broadway screenshot plus healthy app and server processes.
- Compositor claim: client or layer-surface state plus before and after workspace and focus.
- Isolation claim: no test client on the user's active monitor or workspace.
- Teardown claim: no matching process, client, output or temporary rule remains.

Never call a Broadway screenshot proof of Hyprland placement. Never call a Hyprland client listing proof of visual correctness.

### 5. Clean up

Remove only resources this test created. Stop the app and Broadway server with `process(action="kill", session_id=...)`. Remove the headless output with `hyprctl output remove HERMES_UI_TEST`. Remove temporary runtime rules if the configuration API made them persistent. Re-read clients, monitors, active workspace and focused window and compare them with the baseline before reporting success.

## Pitfalls

- `pin` means global workspace visibility, not stronger floating, and a silent workspace rule does not hide a pinned window.
- Launch-then-move races the first mapped frame.
- Window titles can change after map; GTK class values may differ from the requested application ID.
- `hyprctl keyword` is not valid for every Hyprland configuration parser; do not retry a rejected command with guessed syntax.
- An exec with only a silent workspace can still steal focus; always re-read the active workspace after map.
- Auto-restart turns one crash into repeated focus-stealing map attempts; disable it during trials.
- Never use `hyprctl dispatch movecursor` or `focusmonitor`. Isolation must not move the user's pointer.
- Do not map E2E Chrome under a class that a host rule routes elsewhere; use an explicit test class.
- A TUI in a terminal on a headless output is compositor isolation, not visual proof of Ink widgets.

## Verification

A run is complete only when `hyprctl -j clients`, `monitors`, `activeworkspace` and `activewindow` show that no test client remains, `HERMES_UI_TEST` is absent, and the active workspace and focused client match the recorded baseline. For Broadway runs, also verify that the captured image came from the actual application and that the app never appeared in `hyprctl -j clients`.
