# Crust to Cosmos Server Installer

Use the same program to install a server and to check it again later. The installer and the modpack have independent versions. No Python or Go is needed on the server. Provide a 64-bit Java installation on PATH for NeoForge. Java 21 is recommended. Newer releases such as Java 25 may work depending on your mods. The installer never installs Java, starts Minecraft or accepts its EULA.

## Updating the installer

For the first upgrade from 1.2.2 or earlier, download the [Windows x64 program](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Windows-x64.exe) or the [Linux x64 program](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Linux-x64) once. Keep your server and its hidden `.ctc` directory in place.

From 1.3.0, opening the interactive setup menu starts a background check with a two-second limit. The menu remains usable even if GitHub is unreachable. Choose `U` at the main menu to check again (eight seconds). The installer shows the version, download size and changes. Press Enter or `B` to go back. Only `Y` downloads the program for your platform. The download has its own three-minute limit.

Updates use fixed signed channels independent of the pack source: Standard uses [installer-stable](https://github.com/XNFu2/Crust-to-Cosmos/tree/installer-stable), and Bridge uses [installer-bridge](https://github.com/XNFu2/Crust-to-Cosmos/tree/installer-bridge). From `1.3.4`, both editions check their own channel on startup and via `U`, and inside `U` you can press `S` to switch between Standard and Bridge editions (even at the same version). The installer checks the Ed25519 signature, version, file size and SHA-256, probes the new executable, then keeps a `.previous-` backup and restarts. Review the selected folder again after restart. This operation leaves server files unchanged. `R` and `V` still manage the pack.

Run with `--check-installer` alone for a read-only check. A timeout leaves the installer usable. If GitHub Raw requires your proxy, set `HTTPS_PROXY` for the process. A local pack source cannot change the installer update channel.

Use a writable local directory. If the new process cannot launch, the installer tries to restore the previous file. For power loss, an unexpected file at the target path or a crash after launch, close the installer and inspect the `.previous-` backup beside it. Preserve any unexpected files. Restore the known good program under its original name. This backup covers the installer only.

## Cleaning up a legacy ZIP

From 1.3.1, stop the server, disable automatic restarts and back up the folder. Open the interactive installer in the existing managed server folder and press `C`. Check the full path and file list. The installer requires the configured world's `session.lock` and checks for other active world locks below the server folder. It cannot detect an external world selected by a custom launcher. Keep other writers out until the operation finishes.

1. Choose `M` to move the listed files into `.ctc/legacy-zip-cache/`. Choose `R` inside this menu to restore an existing batch.
2. Type the last component of the server folder exactly, including case and spaces.
3. Enter the six digits shown for this operation. An empty or incorrect answer cancels.

Only the original Beta.1 and Beta.2 ZIPs are recognized. The root manifest and at least one of `update.py` and `server-overrides.zip` must match the same release. Each file is checked separately against its original SHA-256. Edited files stay in place. The active installation record lives under `.ctc` and is kept. No startup task or command-line flag performs cleanup.

Keep the receipt in the cache. A conflicting destination, unverifiable file or unexpected cache entry blocks the operation. Preserve both copies and inspect them before retrying. For at least 30 days only restore is available. After that, `P` inside `C` permanently deletes the verified cached files only after the same three confirmations. Nothing is deleted on a timer. An interrupted purge may leave only part of the batch available.

## Interactive use

For an existing managed server (containing `.ctc/server-manifest.json`), stop the server, back up the full directory and keep `.ctc` in place. Use the same installer and select the existing folder. Unchanged files that you edited locally are kept automatically. If a file changed or was generated on boot (for example FTB Quests, PneumaticCraft or ServerCore configs) and the target release also updates, adds or removes it, the preview lists it as `backup & replace` or `backup & remove`. Confirming with `Y` backs up the original local file to `.ctc/backup-*` before updating, and prints the backup path when done. Press `K` at confirmation (or pass `--keep-local` on the CLI) to keep those local differing `config/` and `kubejs/` files while syncing all other updates. Extra untracked `crust_to_cosmos-*.jar` or `mc_dev_bridge*.jar` files in `mods/` are still backed up and removed on managed upgrades. To permanently skip specific `config/` or `kubejs/` paths during upgrades, list one relative path per line in `.ctc/keep.txt` (`#` comments supported). Fresh installs and manual `--adopt` runs still stop on conflicts to avoid overwriting an unfamiliar folder.

On Windows x64 run `CTC-Server-Installer-Windows-x64.exe`. On Linux x64 open a terminal and run

```sh
chmod +x CTC-Server-Installer-Linux-x64
./CTC-Server-Installer-Linux-x64
```

Type a letter or number and press Enter. Letters are case-insensitive. Enter on its own selects the option in brackets. Use `Q` to quit from the main menu.

1. Check **Folder**. The installer looks for an existing server in the working directory and in `CTC-Server`. An empty folder or one containing only the installer works for a new server. In a folder with unrelated files, the installer suggests a subfolder. Use `F` to choose a different location. Use a local filesystem with hard links, such as NTFS or ext4.
2. Use `R` to check the selected source and review the installation or update. With the standalone program, Enter checks the public GitHub source by default on a new server. If the author provided a `feed` folder next to the executable, `L` reviews that local version for this run. It is the initial default for new servers with an adjacent feed. Existing servers keep their update source.
3. To choose a different source, type `S`. Use `P` for a trusted local feed folder or lightweight `Server-Installer.zip`, `U` for an HTTPS directory or `G` for the default source. The full server archive cannot be used as a feed.
4. Review the destination, version, loader and file changes. Use `B` to go back or `N` to cancel. **Enter cancels at this step.** For updates, stop the server and back up the entire directory, including the world and hidden `.ctc` directory. Type `Y` to proceed.
5. Check the result. Start with `run.bat` or `sh run.sh` yourself. If NeoForge was not recognized, check your custom launch setup before starting. Run the same installer again to check for updates and repair missing files.

**Choose a version with V.** Select the number next to the full pack version. The list shows the newest version first. A new server can use any listed version. An installed server can update to a specific newer version or repair its current version. Use `B` to go back. You can still use `R` if the source does not offer a version list. A single installer ZIP already identifies a version.

After an interrupted first download, reopen the installer in the same dedicated folder. Check the suggested folder, select the same version again and review the plan. Matching cached mods will be reused. If an interrupted file update needs recovery, complete that step first.

**If NeoForge fails after the pack is saved**, keep the folder and its hidden `.ctc` directory. Correct the Java or network issue and reopen the installer. From the **setup menu**, choose `N` for **Finish NeoForge only**, check the folder and version, then type `Y` to confirm. The confirmation screen still uses `N` to cancel. This option reads the installed manifest and checks all files locally. It keeps the installed version even if the online default has changed. It will stop for unexpected files or incomplete launch scripts. Wait for launch instructions before starting the server.

For an unattended retry, use `--target <server-folder> --retry-neoforge --apply`. Omit `--apply` to preview. This only works for an existing pending installation with a matching record. Files-only installs remain under manual loader management.

On Windows a standalone classic console can temporarily use a larger font and a dark frame. An existing terminal keeps its own window and font settings. Use `--no-color` or set `NO_COLOR` for plain text. Redirected output has no terminal color codes.

A new installation can download NeoForge and missing third-party mods. The pack's own files come from the selected source. A custom launch script is left untouched. The launcher check verifies the script and expected NeoForge arguments, not the entire library tree or a successful server start.

## Command line

Installer 1.3.4 reads both numbered and unnumbered Betas. Stop the server and make a full backup before updating a managed server to a newer release. Keep the original `.ctc` record. During managed upgrades, modified or generated local files affected by the update are listed in the preview and backed up to `.ctc/backup-*` before replacement; list `config/` or `kubejs/` paths in `.ctc/keep.txt` to skip them. Fresh installs without `.ctc/server-manifest.json` still block on conflicts.

Run `--help` for the full list. Commands with `--target` preview changes by default. Use `--interactive` to confirm or `--apply` after reviewing the plan. The examples below use the Linux filename.

```sh
./CTC-Server-Installer-Linux-x64 --target /srv/ctc
./CTC-Server-Installer-Linux-x64 --target /srv/ctc --pack-version 0.2.0-beta.1
./CTC-Server-Installer-Linux-x64 --target /srv/ctc --source ./feed --interactive
./CTC-Server-Installer-Linux-x64 --target /srv/ctc --client-zip ./Client-Full.zip --interactive
```

- The default source is the public [server-beta branch](https://github.com/XNFu2/Crust-to-Cosmos/tree/server-beta). No GitHub Release or token is required. From installer `1.3.3`, default online feeds contain `server-manifest.json` and `server-overrides.zip` only (all mods including `crust_to_cosmos` download online). Legacy 3-file archives that include `ctc-companion.jar` remain supported.
- `--source` overrides the default for one run. Add `--save-source` with an HTTPS or local directory to remember it after confirmation. The installer reads `.ctc/source.txt` in the target server on later runs. To change the saved directory, edit that single line. Use a trusted absolute path or public HTTPS directory. Legacy scripts use their own settings.
- `--pack-version` selects an entry in `server-versions.json` for one run. The installer verifies the manifest checksum and version in `versions/<version>/`. Saving the source keeps the original update directory. An invalid or missing selection stops the operation. `--expect-version` separately checks the resolved version. Downgrades, NeoForge changes and switches between beta and stable require a separate migration. Use a new folder for the stable channel.
- `--client-zip` optionally reuses only third-party JARs with matching names, sizes and SHA-256 digests. All other client files are ignored. Missing or mismatched mods use the normal download path. `--threads` controls parallel transfers (1–32, default 8).
- `--files-only` explicitly skips NeoForge setup. Use this for an externally managed loader. If you install only pack files in an empty directory, you must prepare NeoForge separately.

## Troubleshooting

- If the [online manifest](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/server-beta/server-manifest.json) is unreachable, use `S` then `P` to choose a local source. Windows version 1.1.1 can use your static system proxy and bypass list unless `HTTPS_PROXY` or `NO_PROXY` is set. The installer does not run PAC scripts or change Java or system proxy settings. NeoForge and third-party mods use separate download hosts.

- A failed transfer can be retried. Verified downloads remain in `.ctc/downloads`. A matching JAR can also be placed in `.ctc/imports` under its expected filename.
- For an existing installation, keep `.ctc/server-manifest.json`. For a manual installation use `--previous PATH` with a matching old manifest. Use `--adopt` only after reviewing existing mods. Unknown mods are left in place. Resolve any extra companion or Bridge JAR manually.
- Re-running the installer repairs missing managed files. Back up and check any reported conflicts before moving the affected files aside. Local changes to unchanged configuration files are kept. Run `--verbose` to see the paths.
- Replaced and removed managed files and the previous manifest are backed up under `.ctc/backup-*`. These backups exclude the world. An interrupted managed-file transaction can be inspected with `--target DIR --recover` and rolled back with `--target DIR --recover --apply`. Stop the server and any other installers first. Run the normal update again after recovery. Do not delete an unknown lock or bypass a failed recovery.
- Standard `1.3.4` installs zero Bridge files and follows `installer-stable`. The Bridge edition (`1.3.4-bridge`) embeds MC Dev Bridge Data 0.3.1 and its adapter inside the executable, injects them on Beta releases only, and follows `installer-bridge`. Both editions can switch to the other inside `U -> S`. When using the Bridge edition, keep online authentication enabled and reserve OP privileges for trusted administrators.
