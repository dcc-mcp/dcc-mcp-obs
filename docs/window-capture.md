# Exact Windows window capture

The native plugin exposes a deliberately bounded Windows-only window-capture
surface. It does not forward arbitrary OBS input settings.

`create_window_capture_source` requires an exact scene name, source name,
process ID, window handle, and current window title. It also accepts one typed
capture method: `automatic`, `bitblt`, or `windows_graphics_capture`. The
caller can also set the typed `capture_audio` boolean to capture audio from
that exact application in normal OBS Program recordings. The
native plugin then:

1. verifies that the HWND is live, visible, and owned by the requested PID;
2. derives the current title, window class, executable basename, and process
   creation time through Win32 APIs;
3. creates one libobs `window_capture` source and scene item; and
4. revalidates the same process object and window identity before returning a
   typed readback.

`get_window_capture_source` repeats the exact binding check without mutating
OBS. Call it immediately before recording. A missing window, PID/HWND reuse,
title drift, changed source settings, duplicate scene item, or changed process
object fails closed with a stable public error code.

`list_window_capture_candidates` provides a bounded, read-only recovery path
for restart-heavy RL workloads. It requires an exact executable basename and
optionally an exact title, returns at most 64 visible top-level windows, and
never returns executable paths. Each candidate includes visibility,
minimized state, client dimensions, and a derived `captureReady` value. A
missing or ambiguous candidate is not silently selected.

`restore_window_capture_candidate` accepts only one exact executable basename,
PID, HWND, and title returned by discovery. On Windows it revalidates the live
process object and window identity, submits `SW_RESTORE` only when the window
is minimized, and polls candidate discovery until the same physical window is
non-minimized with a positive client area. It never accepts a path, wildcard,
or arbitrary window command.

`rebind_window_capture_source` updates one existing source in place. The caller
must provide both the expected old PID/HWND/title snapshot and a fresh identity
returned by candidate discovery. The native plugin validates ownership from
private source metadata even when the old process has exited, validates the
new live window immediately before mutation, reconciles the persisted binding
metadata with the new live window, and restores the prior settings if exact
readback fails.

When the stored binding identity differs from the caller's expected identity,
the plugin uses the source's persisted selector and process identity as the
authoritative record of the old window. The expected snapshot must still relate
to that persisted predecessor by PID, HWND, or title; a completely unrelated
expected identity cannot replace the persisted binding. It accepts a restart
when the window class and executable are unchanged and the persisted old
process is confirmed exited or replaced (checked with a zero-timeout process
object wait and process creation time so a recycled Windows PID or an exit code
of `259` cannot pass). A legitimate restart updates the existing source; any
ambiguous or mismatched ownership fails closed with
`OBS_WINDOW_REBIND_MISMATCH` and an `errorDetail` of
`target_identity_mismatch` without falling back to source creation. The
native `OBS_WINDOW_STALE_IDENTITY` / `stale_persisted_identity` pair remains in
the public error contract only for compatibility with older plugin versions and
bridge-layer callers; it is no longer emitted by the current rebind path.

Metadata readback cannot prove that OBS is rendering useful pixels. Call
`capture_program_frame` after binding validation and before every long
recording. It returns the current program scene as a fixed 320x180 in-memory
PNG with byte length and SHA-256; it accepts no source name or filesystem path.
Inspect that frame and fail closed on black or incorrect content.

`set_window_capture_method` changes typed capture settings on an existing
exactly bound source. The plugin verifies the scene item, private binding
metadata, live process object, HWND, title, class, executable, cursor setting,
client-area setting, visibility, and current source kind before mutation. It
then reads the source back; a failed postcondition rolls both capture method
and application-audio state back. `set_window_capture_audio` provides a clear
entry point for toggling the same typed audio setting while requiring the
caller's current capture method so the update cannot silently change modes.

Window audio is part of the normal OBS source and mixer path. Private
`start_scene_recordings` sessions remain video-only and continue to use their
own silent AAC timing track; enabling `capture_audio` does not add audio to
those independent outputs.

OBS automatic mode chooses BitBlt for window classes outside its WGC allowlist.
Use explicit `windows_graphics_capture` when a live game window produces a
black or incorrect BitBlt frame. The public API maps the enum internally and
does not accept raw integer settings.

The source stores only the exact binding metadata needed for later readback.
It returns the executable basename, never the full executable path. The API
does not accept raw source kinds, raw settings, or raw vendor requests.

On macOS and Linux the native request returns `OBS_UNSUPPORTED_PLATFORM`.
Use other reviewed, platform-specific typed capture contracts when they are
added; UI automation remains a last-resort fallback.
