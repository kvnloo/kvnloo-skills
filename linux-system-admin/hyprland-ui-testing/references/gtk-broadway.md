# GTK rendering with Broadway

Rendering evidence only. Broadway proves GTK rendering, not Hyprland behavior.

Choose an unused display number N (Broadway display `:N` normally listens on TCP port `8080 + N`; read the server output instead of assuming the port is free). Start the matching server in the background, then launch only the test app against it:

```bash
broadwayd :5
GDK_BACKEND=broadway BROADWAY_DISPLAY=:5 ./path-to-app
```

Use `gtk4-broadwayd` for a GTK 4 app when the distribution packages the servers separately.

Open `http://127.0.0.1:8085` with `browser_navigate`, wait for the app to render, and capture it with `browser_vision`. Then run `hyprctl -j clients` and confirm no matching client exists in Hyprland.

Stop the app and the server with `process(action="kill", session_id=...)` and confirm nothing from the test remains.
