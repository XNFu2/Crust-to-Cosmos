# Crust to Cosmos Server Installer (v2.0.1)

Standalone Go installer and updater for Crust to Cosmos Minecraft servers (`1.21.1` / NeoForge).

## Layout & Behavior

- Managed paths: `mods/*.jar`, `config/**`, `kubejs/**`, and `configureddefaults/server.properties` (applied on first server boot by the bundled Configured Defaults mod only when `server.properties` does not already exist).
- `.ctc/` v2 directory layout:
  - `.ctc/state.json` (schema v2: installed manifest, saved source, pending recovery backup)
  - `.ctc/keep.txt` (user-defined `config/` and `kubejs/` paths or trailing-slash directory prefixes to preserve)
  - `.ctc/cache/` (mod download cache for resume)
  - `.ctc/imports/` (optional manually supplied mod JARs)
  - `.ctc/backups/` (backups created before overwrites/removals, including `server.properties` on MOTD updates)
  - `.ctc/logs/` (archived NeoForge installer logs)
  - `.ctc/installer.lock` (single OS file lock)
- One-shot isolated migration (`internal/migrate`) converts legacy v1 `.ctc/` directories to v2 without mutating disk during read-only previews.
- Preserves exact `server.properties` MOTD sync (`Crust-to-Cosmos-<ver>-Server` -> target version, keeping all other bytes and CRLF/LF, backed up with the update), Ed25519-signed self-update (`installer-stable` / `installer-bridge`), lightweight `session.lock` check, JVM proxy passthrough, NeoForge log archiving, and `--client-zip` reuse for both CurseForge (`overrides/mods/`) and Prism-Full (`minecraft/mods/`) ZIPs.

## Usage

Run without arguments for the interactive setup menu. With CLI flags, preview is the default; add `--apply` to write changes.

```text
--target DIR            Server directory
--apply                 Apply changes (without this flag, preview only)
--source URL_OR_DIR     HTTPS feed URL or local feed directory
--pack-version VER      Select a listed pack version (e.g. 0.3.2-beta)
--files-only            Sync pack files without installing/upgrading NeoForge
--java PATH             Path to a 64-bit Java 21+ executable
--client-zip ZIP        Reuse matching mods from a Client-Full or Prism-Full ZIP
--keep-local            Keep local differing config/kubejs files on update
--recover               Roll back an interrupted update (add --apply to execute)
--version               Print installer version and platform
```

Set `NO_COLOR=1` to disable ANSI color output.
