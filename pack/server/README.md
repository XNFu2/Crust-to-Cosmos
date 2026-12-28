# Crust to Cosmos dedicated server

## Install or update a server

You need **Python 3.11 or later**. Automatic NeoForge installation also requires **64-bit Java 21** on `PATH`. The installer leaves Java, JVM settings, server startup and EULA acceptance to you.

**Before updating, stop the server and back up the entire server directory**, including the world, player data and hidden `.ctc/` directory. Back up any external data separately. Keep the backup outside the server directory.

1. Extract the complete `ctc-server.zip` from a trusted CTC release into a dedicated server directory. Start with an empty directory for a new server. For an update, keep the existing `.ctc/` directory.
2. On Windows, double-click `install.bat`. On Linux, run `sh install.sh`. With no arguments in an interactive terminal, the installer opens a wizard inspired by the [FTB server setup guide](https://docs.feed-the-beast.com/docs/support/Guides/Server/).
3. Check the target directory, current and proposed pack versions, NeoForge status, file changes and total bytes to write. Local files and cached downloads may reduce network traffic.
4. Enter `y` to continue. On a fresh install, this approves both NeoForge and the pack. Press Enter to cancel both. On an existing server, the installer updates managed files and leaves the installed loader and launch scripts in place.
5. Run the same installer again to check for updates. If the files and installation record already match, it makes no changes.

### Start the server

Check which Java version the launch script uses. You can adjust memory in `user_jvm_args.txt`. Follow the [NeoForge server guide](https://docs.neoforged.net/user/docs/server/) to start with `run.bat` or `sh run.sh`. When the first launch creates `eula.txt`, read the Minecraft EULA. Set `eula=true` yourself only if you agree, then start the server again.

The dedicated server has been tested only with **Java 21 and a 6 GiB heap**. A multiplayer client using **Java 25 + ZGC and an 8 GiB heap** showed no related issues during testing. Actual memory needs may vary. Java 25 + ZGC remains unverified on the dedicated server. If you try ZGC at runtime, add `-XX:+UseZGC` to `user_jvm_args.txt` and remove any other collector selection flags. Keep Java 21 available for automatic installation.

### Choose a version

A GitHub installer with `release.json` selects the bundled release tag on first install and checks the manifest version. Once `.ctc/server-manifest.json` exists, the default source in `source.txt` follows the latest stable GitHub release. An installer with a GitHub source but no pin follows the latest stable release from the start. Taking over an existing server with `--previous` or `--adopt` also skips the first-install pin.

When following the latest stable release by default or with `--latest`, the installer refuses automatic downgrades if both versions match `MAJOR.MINOR.PATCH[-prerelease][+build]`. It ignores build metadata. For example, it will not replace `1.3.0-beta.2` with `1.2.0`. Compare other version formats manually. An explicit `--tag` or `--source` can select an older version. Check world and mod compatibility before rolling back.

### Command line

Run these examples from the extracted installer directory. On Linux, replace `.\install.bat` with `sh install.sh` and use forward slashes in paths. Replace the sample paths, tag and version with your release details. Redirected output uses UTF-8.

With arguments, the default is **preview only**. Use `--interactive` to review changes and confirm, or `--apply` to write without prompting. These modes are mutually exclusive.

```powershell
# Preview all differences or open the wizard.
.\install.bat --verbose
.\install.bat --interactive

# Preview a local release in a separate target directory.
.\install.bat --source ..\server-preview.6 --expect-version 0.1.0-preview.6 --target .\new-server

# Preview a specific GitHub release or bypass the first-install pin.
.\install.bat --tag v1.2.3 --expect-version 1.2.3
.\install.bat --latest
```

The following commands **write files**. Choose one and repeat any source, version and target options from your preview.

```powershell
# New server in an empty directory, including NeoForge.
.\install.bat --install-neoforge --apply

# Existing managed server or new server with the correct loader already installed.
.\install.bat --apply

# First update of a manually maintained server with its original manifest.
.\install.bat --previous ..\old\server-manifest.json --apply
```

- Choose at most one of `--source`, `--tag` and `--latest`. The last two require a bundled GitHub source. Tags start with a letter or digit and may also contain dots, underscores, plus signs and hyphens.
- `--source` accepts a local release directory or an HTTPS asset directory and overrides the bundled source and pin. Without a default source, supply this option or place the manifest and assets next to the scripts. If a release changes mid-update, verify the source and retry with a fixed tag.
- `--expect-version` checks the exact pack version in the target manifest. This can differ from the GitHub tag. A mismatch stops the update before any writes.
- `--target` defaults to the directory containing the installer. `--verbose` lists individual changes and file preparation progress. Use `--help` for all options.
- On a fresh server, `--apply` alone installs only pack files. To add NeoForge afterward, install it manually or start over in a new empty directory with `--install-neoforge --apply`.

### Existing servers and local changes

For a first takeover, use `--previous` with the old release manifest. If no manifest is available, review and move duplicate old JARs aside before using `--adopt`. This preserves unknown JARs. Once the installer has recorded a release, omit `--previous`. A change in the recorded NeoForge version requires a separate migration to a new directory.

The updater manages only listed JARs in `mods/` and listed files under `config/` and `kubejs/`. Worlds, allowlists, permissions and `server.properties` stay outside the update. It can remove unchanged files dropped by the new release. Local configuration edits survive when the upstream file is unchanged. On a conflict, the updater lists the paths and stops. Save the edits separately, move the conflicting files aside, retry and merge your changes manually.

FTB Quests may rewrite quest definitions at shutdown. Keep the trusted `quest-writebacks.json` from the current installer. A reviewed rewrite must match the path, original SHA-256 and rewritten SHA-256. The updater keeps it if upstream is unchanged, or backs it up before replacement or removal. Unrecognized edits that conflict with upstream stop the update. Older installers without the review table require manual conflict resolution. Never add local customizations to the table.

### Downloads and interrupted installs

The updater checks file sizes and SHA-256 hashes. It can reuse renamed JARs and verified downloads in `.ctc/downloads/`. For a manual import, place an author-supplied JAR with the exact name and hash in `.ctc/imports/`. Configuration changes fetch the full overrides archive, then install only changed files. The updater rechecks staged files and destinations before writing. Avoid editing the directory or running another update at the same time.

The installer downloads up to **8 mods at once** by default. Use `--threads` with an integer from 1 to 32 to change this limit. It applies only to mod downloads. NeoForge manages its own downloads. For example, run `.\install.bat --threads 4 --interactive` to review the changes and confirm before downloading up to four mods at once. With `--threads 4` alone, the installer only previews changes.

The terminal shows live progress. `Mods ready [120/333]  Downloaded 45  Local 75` means 120 JARs passed verification and were staged for this operation. Of these, 45 came from the network in this run and 75 came from the cache, imports, reused files or a local release. Unchanged mods are outside the total. The display also shows active downloads, failures and transfer speed in MiB/s. Redirected logs keep a separate entry for each file. Use `--verbose` for filenames.

If any mod download fails, the updater lists the failures and stops before launching the NeoForge installer or changing managed server files. Keep `.ctc/downloads/` when retrying so the updater can reuse verified downloads.

Automatic installation checks Java before downloading mods, then downloads and verifies the installer from the official NeoForge Maven repository. To use a local HTTP proxy, set both variables in the terminal that runs the installer. Replace the example port with your own.

```powershell
$env:HTTP_PROXY = $env:HTTPS_PROXY = "http://127.0.0.1:7879"
.\install.bat
```

Python uses `HTTPS_PROXY` for HTTPS downloads. The NeoForge installer JVM uses `HTTP_PROXY` and `HTTPS_PROXY` by destination protocol, with `ALL_PROXY` as a fallback for each missing value. Use an HTTP proxy without credentials. An unsupported proxy triggers a warning and leaves Java on system proxy discovery for that protocol. The updater does not print proxy URLs or change server JVM settings. Java receives the proxy host and port as process arguments. For `NO_PROXY`, use comma-separated domains, IP addresses or `*`. Entries containing ports or CIDR ranges stop forwarding with an error.

Before starting the loader installer, the updater records the directory and NeoForge version in `.ctc/neoforge-installing.json`. After a timeout or Ctrl+C, wait for the installer and Java to exit. If only partial libraries remain, keep `libraries/` and `.ctc/` and retry in the original directory with `.\install.bat` or `sh install.sh`. Use the same source and version. Confirm the resume prompt. The marker clears only after a successful exit and detection of the expected libraries and launch script.

Automatic retry requires a matching marker and a safe installation directory. If the marker is missing, the path or version changed, or launch scripts, server settings or a world already exist in an incomplete install, preserve the directory for inspection or start over in an empty one. Never copy or fabricate a marker.

### Recovery and rollback

`.ctc/server-manifest.json` records the installed release. **Automatic backups in `.ctc/backup-*/` exclude the world.** They contain only replaced or removed managed files and the previous manifest. The updater attempts to restore them on a normal write failure. After a crash, power loss or interrupted installation, inspect the directory, backups and installation record. Confirm no updater is running before clearing a stale `.ctc/updating` lock.

For a full rollback, stop the server, preserve the failed directory and restore the complete pre-update backup to the original path. Restore external data from the same point in time and use matching clients. Loading a world saved by a newer pack in an older version can cause data loss.

## Build a release

Run these commands from the repository root. Replace `.` after `--instance` with the development instance path if you use a separate worktree. Supply the full mod inventory, including the Prism `minecraft/mods/.index/*.pw.toml` metadata. Each unindexed JAR must match a single local rule in `pack/server/mods.json`. Prepare the loot table with `python -B tools/prepare_sources.py --write` in the instance root first. Keep `minecraft/kubejs/config/common.json` in place.

```powershell
python -B pack/server/build.py --instance .
python -B tools/server_dist/check_dependencies.py --instance .
python -B pack/server/build.py --instance . --version 0.1.0-preview.6 --write pack/dist/server-preview.6
python -B tools/server_dist/check_sources.py pack/dist/server-preview.6/server-manifest.json
```

1. The read-only build checks mod classification, Prism hashes, companion JAR name and internal version, and required configuration files.
2. The read-only dependency check covers required non-client NeoForge IDs, nested mods in JarJar metadata, exact version pins for the companion mod's optional non-client dependencies and direct KubeJS `Java.loadClass` references. It cannot resolve every version range, final JarJar selection, dynamic script or runtime compatibility issue.
3. `--write` creates a new output directory outside `minecraft/`. It leaves the Packwiz version unchanged and skips client export.
4. The optional network check uses HTTP HEAD to compare available download sizes. Some hosts reject HEAD. Success returns zero, and failures return a nonzero exit code. Installation still verifies the actual contents.

| Release asset | Contents |
| --- | --- |
| `ctc-server.zip` | Installer scripts, quest review table, instructions and optional source settings |
| `server-manifest.json` | Versions, managed paths, sizes and hashes |
| `server-overrides.zip` | Selected configuration, quest definitions and KubeJS files |
| `ctc-companion.jar` | CTC companion mod, installed under its versioned filename |

For a public build, omit `--version` to use the client instance's `pack/pack.toml`. Add `--repository XNFu2/Crust-to-Cosmos --release-tag TAG` with the actual GitHub release tag. This writes the [latest stable release asset URL](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) to `source.txt` and the first-install tag and manifest version to `release.json`. Using only `--repository` leaves first installs unpinned. Omit both for local tests with `--source`.

Upload all four assets from one build to the same draft release. Check their hashes against the build records and manifest before publishing with approval. A code push does not update servers. The tools do not upload files, access private repositories or update themselves. To upgrade the installer, extract the new bundle and retain `.ctc/`.

### Maintain server content and download sources

- In `pack/server/mods.json`, list server mods under `server` and client-only features under `client`. Keep shared libraries, optional network synchronization, server commands including ProbeJS, and data pack logic on the server. The lists must be disjoint. Use Prism `.index` filenames without `.pw.toml` as stable IDs. Each unindexed JAR needs one matching `local` glob. The build honors `excludeMods` from the instance's `pack/sync-manifest.json`. Missing, stale or duplicate classifications and Prism hash mismatches stop the build.
- Check the author's distribution settings. Put known CurseForge distribution restrictions in `modrinthOnly`. Local Prism metadata may omit this setting. Download availability alone does not establish permission. The builder does not redistribute third-party JARs.
- Eligible files use the [CurseForge CDN](https://blog.curseforge.com/introducing-api-key-authentication-for-curseforge-file-downloads/) first. If needed, provide a valid integration key through `CURSEFORGE_API_KEY`. The downloader sends it only to the CDN and excludes it from release files. Keep it out of public scripts. If a source is missing, fails or returns a mismatched file, the updater queries [Modrinth by SHA-1](https://docs.modrinth.com/api/operations/versionfromhash/) without a token and verifies SHA-256. Only the exact file is accepted.
- The build uses the configuration allowlist and excludes FancyMenu, Drippy Loading Screen and client presets. In the packaged `fml.toml` only, it changes `earlyWindowProvider` from `drippy_early_window` to `fmlearlywindow`. KubeJS includes startup and server scripts, `data/` and `config/common.json`. Account for untracked inputs when reproducing a build. Check dedicated server compatibility separately before release.

### Import reviewed FTB Quests rewrites

Use the manifest that preceded the rewrite and an independently reviewed snapshot. Preserve paths relative to `config/ftbquests/quests/`. Include only SNBT definitions confirmed to be equivalent. Never point the importer at a live server, world or player progress directory. It cannot assess semantic equivalence.

```powershell
$previous = "../previous-release/server-manifest.json"
$reviewed = "../reviewed-snapshot/config/ftbquests/quests"
python -B tools/server_dist/import_quest_writebacks.py --previous $previous --reviewed $reviewed
# Review each original and rewritten file. Replace the placeholder with the full approved batch hash.
python -B tools/server_dist/import_quest_writebacks.py --previous $previous --reviewed $reviewed --approve "APPROVED_BATCH_SHA256" --write
```

Preview prints differences and the batch SHA-256. A changed batch, unknown file or invalid path blocks import. Approval adds exact matches only to `pack/server/quest-writebacks.json`. Review the diff before committing. The next build includes the table without changing older assets. During preview and installation, only the table beside the script is read. Neither the release source nor local edits can add entries automatically.

### Test the distribution tools

```powershell
python -B -m unittest discover -s tools/server_dist -v
# Optional integration tests require about 1.5 GB of temporary space.
$env:CTC_TEST_INSTANCE = (Resolve-Path ".").Path
python -B -m unittest discover -s tools/server_dist -v
```

The extended tests copy third-party mods into an isolated directory as local inputs and check first installation and repeat runs. They do not start a Minecraft server.
