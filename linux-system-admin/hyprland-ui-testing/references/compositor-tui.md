# Compositor and terminal UI examples

Replace `<ws>` with a workspace you discovered to be unused, never a fixed number. Record the baseline first (see the main skill).

Create a uniquely named output and inspect it:

```bash
hyprctl output create headless HERMES_UI_TEST
hyprctl -j monitors
```

Legacy configurations accept `hyprctl keyword`; newer or Lua configurations may need `hyprctl eval` and their configuration API. Check which parser is loaded before installing a runtime rule.

Terminal UI on the headless output, with a unique title and no initial focus:

```bash
hyprctl dispatch exec '[workspace <ws> silent; monitor HERMES_UI_TEST] <terminal> --title HERMES_TUI_E2E ...'
```

Redirect the command's output to a file. Do not read the user's focused terminal.

If the first mapped frame took focus, restore the recorded address (`hyprctl dispatch workspace <id>`, then `hyprctl dispatch focuswindow address:<addr>`) and treat the run as a failed isolation attempt.

Headed E2E through your controller (external prerequisite):

```bash
"$GUI_E2E_DISPLAY_SCRIPT" --workspace <ws> --output HERMES_UI_TEST run -- CMD
```

Its flags are defined by your own script; adapt this line to it. A non-GPU GUI can use a virtual framebuffer tier if your controller offers one.

Teardown:

```bash
hyprctl output remove HERMES_UI_TEST
hyprctl -j clients
```
