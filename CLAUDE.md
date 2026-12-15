# Daybook

The page source is `src/index.src.html`. `src/build.sh` builds `skill/app/index.html` from it, and the build
runs `src/check.sh` first. If a check fails, nothing is built: fix the page, don't loosen the check.

## Rules that have broken before

These have each broken more than once. `src/check.sh` guards them; keep them when you change the window or demo code.

### The window can always grow to fill the screen it is on

- The window options give an explicit `maxWidth: 8192, maxHeight: 8192`, in one `SIZE` object that both the
  solid (`NORMAL`) and see-through (`GLASS`) options spread in. Without it the window cannot grow past the room
  it had when it was built.
- The see-through window has no title bar, so it asks for `resizable: true, maximizable: true,
  fullscreenable: true` by name.
- The app keeps the top size inside the screen the window is on when the options are set (a laptop's
  1496 x 933, say). So the page checks the screen every 2 seconds, and when the window is on a bigger screen
  than its cap it calls `setOptions` again with the same options (`winMax`, `winTried`). Don't remove that loop.
- Always pass the same options object to `setOptions`. Different options rebuild the window and reload the page,
  and a page that changes them on every load reloads forever.

### Sample mode never shows or saves real data

- `keepJson` returns straight away while `DEMO` is on, so sample data never reaches the files in `~/.config/daybook`.
- `demoize` disguises both `money` and `money.stale`. When the income tracker can't be read, the money card shows
  `money.stale`, the last copy that was read.
