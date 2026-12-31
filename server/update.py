"""CTC dedicated server file installer. Python 3.11+, no third-party packages."""
import argparse
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

MANIFEST = "server-manifest.json"
OVERRIDES = "server-overrides.zip"
COMPANION = "ctc-companion.jar"
RECEIVER = "mods/mc_dev_bridge_data-0.3.1.jar"
ADAPTER = "kubejs/server_scripts/mcdb_recipes.js"
LOADER_PENDING = ".ctc/neoforge-installing.json"
QUEST_REVIEW = "quest-writebacks.json"
QUEST_PREFIX = "config/ftbquests/quests/"
RELEASE_NUMBER = r"(?:0|[1-9][0-9]{0,8})"
PACK_RELEASE = re.compile(
    rf"{RELEASE_NUMBER}\.{RELEASE_NUMBER}\.{RELEASE_NUMBER}(?:-(?P<beta>beta)(?:\.{RELEASE_NUMBER})?)?"
)
KEEP_LIST = ".ctc/keep.txt"
USER_AGENT = "XNFu2/CTC-Server/1.0"
MAX_JSON = 8 * 1024 * 1024
MAX_FILE = 512 * 1024 * 1024
DEFAULT_THREADS = 8


class Error(Exception):
    pass


class TransportError(Error):
    def __init__(self, reason, delay=1):
        super().__init__(reason)
        self.delay = delay


def get(url, limit, key=None, *, head=False, transfer=None, stop=None):
    if transfer is not None:
        stop = transfer.stop
    if stop is not None and stop.is_set():
        raise InterruptedError("Download cancelled.")
    if transfer is not None:
        transfer.attempt = 1
    try:
        return request(url, limit, key, head, transfer)
    except TransportError as exc:
        if transfer is not None:
            transfer.attempt = 2
        if stop is None:
            time.sleep(exc.delay)
        elif stop.wait(exc.delay):
            raise InterruptedError("Download cancelled.")
        return request(url, limit, key, head, transfer)


def tunnel_status(exc):
    # urllib wraps a refused HTTPS tunnel in an OSError. Report only the
    # status number, never the proxy's status text or its address.
    rejected = re.match(r"Tunnel connection failed:\s+([1-5]\d\d)\b", str(getattr(exc, "reason", exc)))
    return int(rejected[1]) if rejected else 0


def connection_failure(exc):
    reason = getattr(exc, "reason", exc)
    if status := tunnel_status(exc):
        return f"Proxy rejected tunnel (HTTP {status}). Check HTTPS_PROXY and proxy access."
    if isinstance(reason, socket.gaierror):
        return "DNS lookup failed. Check DNS or the proxy host."
    if isinstance(reason, ssl.SSLError):
        return "TLS negotiation failed. Check system time and trusted certificates."
    if isinstance(reason, TimeoutError):
        return "Connection timed out. Check outbound HTTPS and the proxy."
    if isinstance(reason, ConnectionRefusedError):
        return "Connection refused. Check firewall rules and the proxy port."
    if isinstance(reason, ConnectionResetError):
        return "Connection reset. Check network or proxy stability."
    return "Connection failed. Check network and proxy settings."


def request(url, limit, key, head, transfer=None):
    if urllib.parse.urlsplit(url).scheme != "https":
        raise Error("Downloads require HTTPS.")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="HEAD" if head else "GET")
    if key:
        req.add_unredirected_header("x-api-key", key)
    try:
        response = urllib.request.urlopen(req, timeout=20)
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code in (429, 502, 503, 504):
            retry = (exc.headers or {}).get("Retry-After", "2").strip()
            if re.fullmatch(r"[0-9]{1,2}", retry) and int(retry) <= 15:
                raise TransportError(f"HTTP {exc.code}", max(1, int(retry))) from None
        raise Error(f"HTTP {exc.code}") from None
    except (OSError, ValueError, http.client.HTTPException) as exc:
        message = connection_failure(exc)
        status = tunnel_status(exc)
        if 400 <= status < 500 and status != 429:
            raise Error(message) from None
        raise TransportError(message) from None
    with response:
        if not response.url.startswith("https://"):
            raise Error("Refusing a redirect to a non-HTTPS URL.")
        if head:
            if response.headers.get("Content-Length", "").strip() != str(limit):
                raise Error("Could not verify the file size.")
            return None
        if transfer is not None:
            return transfer.save(response)
        body = read_response(response.read, limit + 1)
        if len(body) > limit:
            raise Error("Download exceeds the expected size.")
        return body


def read_response(read, size):
    # Only network reads are retryable. Local staging errors must reach the summary.
    try:
        return read(size)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise TransportError(connection_failure(exc)) from None


def asset(source, name, limit):
    if source.startswith("https://"):
        return get(source.rstrip("/") + "/" + name, limit)
    if "://" in source:
        raise Error("Use a local release directory or an HTTPS URL.")
    path = Path(source)
    if path.is_file() and path.suffix.lower() == ".zip":
        # Only read named assets. Never run or extract scripts from an update ZIP.
        with zipfile.ZipFile(path) as z:
            if z.namelist().count(name) != 1 or z.getinfo(name).file_size > limit:
                raise Error(f"Missing, duplicate or oversized {name}. Select the installer ZIP.")
            return z.read(name)
    with (path / name).open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise Error(f"{name} exceeds the size limit.")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified(data, spec):
    if len(data) != spec["size"] or digest(data) != spec["sha256"]:
        raise Error("File size or SHA-256 mismatch.")
    return data


def modrinth_url(spec, stop=None):
    sha1 = spec["sha1"]
    body = get(f"https://api.modrinth.com/v2/version_file/{sha1}?algorithm=sha1", MAX_JSON, stop=stop)
    try:
        for file in json.loads(body)["files"]:
            if file["hashes"]["sha1"] == sha1 and file["url"].startswith("https://cdn.modrinth.com/"):
                return file["url"]
    except (ValueError, TypeError, AttributeError, KeyError):
        raise Error("Modrinth returned invalid data.") from None
    raise Error("Modrinth has no file with the same hash.")


def cdn_url(name, spec):
    fid = spec["curseforge"]["file"]
    return f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/" + urllib.parse.quote(name, safe="")


def download_mod(name, spec, source, transfer=None):
    size = spec["size"]

    def fetch(url, key=None):
        data = get(url, size, key, transfer=transfer)
        return verified(data, spec) if transfer is None else None

    if spec.get("companion"):
        if source.startswith("https://"):
            return fetch(source.rstrip("/") + "/" + COMPANION)
        return verified(asset(source, COMPANION, size), spec)
    reason = ""
    if "curseforge" in spec:
        try:
            return fetch(cdn_url(name, spec), os.getenv("CURSEFORGE_API_KEY"))
        except Error as exc:
            reason = f"CurseForge CDN failed ({exc}). "
            if transfer is not None and transfer.stop.is_set():
                raise InterruptedError("Download cancelled.")
    try:
        return fetch(modrinth_url(spec, transfer.stop if transfer else None))
    except Error as exc:
        raise Error(f"Could not download {name}. {reason}Modrinth failed ({exc}). "
                    "Place the matching file in .ctc/imports/ and retry.") from None


def check_path(name):
    if not isinstance(name, str) or not name.startswith(("mods/", "config/", "kubejs/")):
        raise Error(f"Path outside the managed directories: {name!r}")
    parts = name.split("/")
    for part in parts:
        if (not part or part.startswith(".") or part.endswith((" ", "."))
                or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                or re.fullmatch(r"(?i)(con|nul|aux|prn|com[0-9]|lpt[0-9])(\..*)?", part)):
            raise Error(f"Invalid path: {name!r}")
    if parts[0] == "mods" and (len(parts) != 2 or not name.endswith(".jar")):
        raise Error(f"Invalid mod path: {name!r}")


def check_spec(spec):
    if not (isinstance(spec, dict) and isinstance(spec.get("size"), int)
            and 0 <= spec["size"] <= MAX_FILE
            and isinstance(spec.get("sha256"), str) and re.fullmatch("[a-f0-9]{64}", spec["sha256"])):
        raise Error("Invalid file hash or size.")


def is_beta(version):
    """Only the unnumbered and legacy numbered Beta channels include the data kit."""
    match = PACK_RELEASE.fullmatch(version)
    return match is not None and match["beta"] is not None


def validate(data):
    if (not isinstance(data, dict) or data.get("format") != 1 or data.get("pack") != "crust_to_cosmos"
            or not isinstance(data.get("files"), dict) or not data["files"]
            or not isinstance(data.get("version"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", data["version"])
            or not isinstance(data.get("neoforge"), str) or not re.fullmatch(r"21\.1\.\d+", data["neoforge"])
            or data.get("minecraft") != "1.21.1"):
        raise Error("Unsupported modpack manifest.")
    check_spec(data.get("overrides"))
    seen = set()
    for name, spec in data["files"].items():
        check_path(name)
        check_spec(spec)
        if name.casefold() in seen:
            raise Error(f"Duplicate path: {name}")
        seen.add(name.casefold())
        if "archive" in spec and (name != RECEIVER or spec["archive"] is not True
                                  or "companion" in spec or "curseforge" in spec):
            raise Error(f"Invalid bundled mod source for {name}")
        if "companion" in spec and (not name.startswith("mods/crust_to_cosmos-")
                                    or spec["companion"] is not True or "curseforge" in spec):
            raise Error(f"Invalid companion mod source for {name}")
        if name.startswith("mods/"):
            if not isinstance(spec.get("sha1"), str) or not re.fullmatch("[a-f0-9]{40}", spec["sha1"]):
                raise Error(f"Missing SHA-1 for mod: {name}")
            if "curseforge" in spec and (not isinstance(spec["curseforge"], dict) or not all(
                    type(spec["curseforge"].get(k)) is int and spec["curseforge"][k] > 0
                    for k in ("project", "file"))):
                raise Error(f"Invalid CurseForge ID for {name}")
    files = data["files"]
    if RECEIVER in files or ADAPTER in files:
        if (not files.get(RECEIVER, {}).get("archive") or ADAPTER not in files
                or not is_beta(data["version"])):
            raise Error("The beta data receiver and adapter must be installed together.")
    return data


def safe_path(root, name):
    current = root
    for part in name.split("/"):
        current = current / part
        if current.is_symlink() or (current.exists() and current.resolve() != current):
            raise Error(f"Refusing a link or redirected directory: {current}")
    return current


def local_hash(path):
    if not path.exists():
        return None
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def quest_reviews(path):
    """Trust only the local bootstrap's explicitly reviewed (path, original, saved) triples."""
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or data.get("format") != 1 or not isinstance(data.get("entries"), list):
        raise Error("Invalid quest writeback review file.")
    result = set()
    for entry in data["entries"]:
        if not isinstance(entry, list) or len(entry) != 3 or not all(isinstance(s, str) for s in entry):
            raise Error("Malformed quest writeback review entry.")
        name, original, saved = entry
        check_path(name)
        if (not name.startswith(QUEST_PREFIX) or not name.endswith(".snbt") or original == saved
                or not all(re.fullmatch("[a-f0-9]{64}", h) for h in (original, saved))):
            raise Error(f"Invalid quest writeback review entry for {name}")
        result.add((name, original, saved))
    return result


def read_keep_list(root):
    """Read optional user-maintained config/ or kubejs/ paths to keep on managed upgrades."""
    path = safe_path(root, KEEP_LIST)
    if not path.exists():
        return frozenset(), []
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_JSON:
        raise Error(f"Invalid keep list: {KEEP_LIST}")
    keep = set()
    warnings = []
    for raw in path.read_text("utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = line.replace("\\", "/")
        if line.startswith("./"):
            line = line[2:]
        try:
            check_path(line)
        except Error:
            warnings.append(f"Ignoring {KEEP_LIST} entry {line!r} (only config/ and kubejs/ paths are supported)")
            continue
        if line.startswith("mods/"):
            warnings.append(f"Ignoring {KEEP_LIST} entry {line!r} (only config/ and kubejs/ paths are supported)")
            continue
        keep.add(line)
    return frozenset(keep), warnings


def plan(root, old, new, snapshot=None, reviewed=frozenset(), verbose=False, *,
         managed=False, keep_paths=frozenset(), keep_local=False, overwrites=None):
    """Only delete files owned by the previous release; managed upgrades back up local differences."""
    if len({p.casefold() for p in old.keys() | new.keys()}) != len(old.keys() | new.keys()):
        raise Error("Paths differ only in case between releases. Use the same spelling in both.")
    fetch, remove, conflicts = [], [], []
    for name in sorted(old.keys() | new.keys()):
        actual = local_hash(safe_path(root, name))
        if snapshot is not None:
            snapshot[name] = actual
        before = old.get(name, {}).get("sha256")
        after = new.get(name, {}).get("sha256")
        if actual == after:
            continue
        if managed and name in keep_paths and actual is not None and not name.startswith("mods/"):
            if verbose:
                print(f"Keeping local file listed in {KEEP_LIST}: {name}")
            continue
        if (name, before, actual) in reviewed:
            if before == after:
                continue
            if verbose:
                print(f"Will back up the reviewed quest writeback before replacing or removing {name}")
        elif actual is not None and actual != before:
            if before == after and not name.startswith("mods/"):
                if verbose:
                    print(f"Keeping local edits to {name}")
                continue
            if managed:
                if keep_local and not name.startswith("mods/"):
                    if verbose:
                        print(f"Keeping local differing file: {name}")
                    continue
                if overwrites is not None:
                    overwrites.append((name, "remove" if after is None else "replace"))
            else:
                conflicts.append(name)
                continue
        if after is None:
            remove.append(name)
        else:
            fetch.append(name)
    if conflicts:
        raise Error("Local changes or file conflicts detected. Back up and move these files before retrying.\n"
                    + "\n".join(conflicts))
    return fetch, remove


def prepare(root, stage, source, manifest, fetch, previous, verbose=False, threads=DEFAULT_THREADS):
    known = {spec["sha256"]: name for name, spec in previous.items() if name.startswith("mods/")}
    overrides = [name for name in fetch if not name.startswith("mods/") or manifest["files"][name].get("archive")]
    if overrides:
        print(f"Verifying the overrides archive and extracting {len(overrides)} files...", flush=True)
        spec = manifest["overrides"]
        body = verified(asset(source, OVERRIDES, spec["size"]), spec)
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            for name in overrides:
                item = manifest["files"][name]
                if name not in archive.namelist() or archive.getinfo(name).file_size != item["size"]:
                    raise Error(f"Missing or incorrectly sized entry in the overrides archive: {name}")
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(verified(archive.read(name), item))
    mods = [name for name in fetch if name.startswith("mods/")]
    if mods:
        prepare_mods(root, stage, source, manifest["files"], mods, known, verbose, threads)


class Transfer:
    """One worker owns a temporary file. A retry starts with an empty file."""
    def __init__(self, path, spec, stop):
        self.path = path
        self.spec = spec
        self.stop = stop
        self.active = False
        self.received = 0
        self.last_byte = time.monotonic()
        self.attempt = 1

    def save(self, response):
        expected = self.spec["size"]
        digest = hashlib.sha256()
        size = 0
        with self.path.open("wb") as out:
            while not self.stop.is_set():
                chunk = read_response(response.read1, min(128 * 1024, expected + 1 - size))
                if not chunk:
                    break
                size += len(chunk)
                self.received += len(chunk)
                self.last_byte = time.monotonic()
                if size > expected:
                    raise Error("Download exceeds the expected size.")
                out.write(chunk)
                digest.update(chunk)
            else:
                raise InterruptedError("Download cancelled.")
        if size < expected:
            raise TransportError(f"Incomplete download ({size} of {expected} bytes).")
        if digest.hexdigest() != self.spec["sha256"]:
            raise Error("File size or SHA-256 mismatch.")


def stage_mod(root, stage, source, name, prior, transfer):
    spec = transfer.spec
    if spec.get("archive"):
        # prepare() already extracted and checked this entry from server-overrides.zip.
        if local_hash(stage / name) != spec["sha256"]:
            raise Error(f"Missing or corrupt bundled mod: {name}")
        return False
    filename = Path(name).name
    manual = safe_path(root, ".ctc/imports/" + filename)
    cache = safe_path(root, ".ctc/downloads/" + spec["sha256"])
    downloaded = False
    if prior and local_hash(safe_path(root, prior)) == spec["sha256"]:
        candidate = root / prior
    elif local_hash(cache) == spec["sha256"]:
        candidate = cache
    elif manual.is_file():
        if local_hash(manual) != spec["sha256"]:
            raise Error(f"Hash mismatch for the manually supplied file: {manual}")
        candidate = manual
    else:
        downloaded = not spec.get("companion") or source.startswith("https://")
        transfer.active = downloaded
        try:
            data = download_mod(filename, spec, source, transfer)
            if data is not None:
                transfer.path.write_bytes(verified(data, spec))
        finally:
            transfer.active = False
        # The stage and cache share a volume. Only publish complete, verified files.
        cache.parent.mkdir(exist_ok=True)
        transfer.path.replace(cache)
        candidate = cache
    dest = stage / name
    shutil.copyfile(candidate, dest)
    if dest.stat().st_size != spec["size"] or local_hash(dest) != spec["sha256"]:
        raise Error("File size or SHA-256 mismatch after staging.")
    return downloaded


def counted(number, noun):
    return f"{number} {noun}" + ("" if number == 1 else "s")


@contextmanager
def progress_cursor(inline):
    # Keep the original visibility on terminals without a reliable console API.
    if not inline or os.name != "nt":
        yield
        return

    import ctypes
    from ctypes import wintypes
    import msvcrt

    class CursorInfo(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("visible", wintypes.BOOL)]

    console = ctypes.windll.kernel32
    saved = CursorInfo()
    try:
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
    except (OSError, ValueError):
        yield
        return
    if not console.GetConsoleCursorInfo(handle, ctypes.byref(saved)) or not saved.visible:
        yield
        return
    try:
        console.SetConsoleCursorInfo(handle, ctypes.byref(CursorInfo(saved.size, False)))
        yield
    finally:
        console.SetConsoleCursorInfo(handle, ctypes.byref(saved))


def prepare_mods(root, stage, source, files, mods, known, verbose, threads):
    (stage / "mods").mkdir(exist_ok=True)
    stop = threading.Event()
    # Serialize aliases of the same content so only one worker writes a cache key.
    groups = {}
    for name in mods:
        groups.setdefault(files[name]["sha256"], deque()).append(name)
    queue = deque(groups)
    pending = {}
    failed = {}
    ready = downloaded = received = width = 0
    samples = deque([(time.monotonic(), 0)])
    terminal = sys.stdout.isatty()
    inline = terminal and not verbose

    next_notice = 0

    def progress(filename=""):
        nonlocal width, next_notice
        now = time.monotonic()
        waiting = [(now - t.last_byte, Path(name).name, t.attempt)
                   for name, t in pending.values() if t.active and now - t.last_byte >= 5]
        notice = ""
        if waiting and (inline or now >= next_notice):
            seconds, name, attempt = max(waiting)
            notice = f"Waiting {int(seconds)}s without data (attempt {attempt}/2) {name}"
            next_notice = now + 10
        if not inline and not filename and pending and not notice:
            return
        total = received + sum(t.received for _, t in pending.values())
        samples.append((now, total))
        while len(samples) > 2 and samples[1][0] <= now - 2:
            samples.popleft()
        speed = (total - samples[0][1]) / max(0.1, now - samples[0][0]) / (1024 * 1024)
        active = sum(t.active for _, t in pending.values())
        done = ready + len(failed) == len(mods)
        line = f"Mods ready [{ready}/{len(mods)}]  Downloaded {downloaded}  Local {ready - downloaded}"
        status = f"Active {active}  Failed {len(failed)}  {speed:.2f} MiB/s"
        if inline:
            cols = max(1, shutil.get_terminal_size().columns - 1)
            if len(line) + len(status) + 2 > cols:
                line = f"[{ready}/{len(mods)}] Down {downloaded} Local {ready-downloaded}"
            if len(line) + len(status) + 10 <= cols:
                line += f"  {ready / len(mods):5.1%}"
            if len(line) + len(status) + 19 <= cols:
                filled = 12 * ready // len(mods)
                line += "  [" + "#" * filled + "-" * (12 - filled) + "]"
            line = (line + "  " + status)[:cols]
            if notice:
                line = f"[{ready}/{len(mods)}] {notice}"[:cols]
            width = max(width, len(line))
            print("\r" + line.ljust(width)[:cols], end="\n" if done else "", flush=True)
        else:
            label = "  " + filename if filename and (verbose or filename in failed) else ""
            print(line + "  " + status + label + ("  " + notice if notice else ""), flush=True)

    threads = min(threads, len(groups))
    limit = "one download at a time" if threads == 1 else f"up to {threads} concurrent downloads"
    print(f"Preparing {counted(len(mods), 'mod')} with {limit}.", flush=True)
    with ThreadPoolExecutor(max_workers=threads) as pool, progress_cursor(inline):
        progress()
        try:
            while queue or pending:
                while queue and len(pending) < threads:
                    key = queue.popleft()
                    name = groups[key].popleft()
                    transfer = Transfer(stage / (key + ".part"), files[name], stop)
                    job = pool.submit(stage_mod, root, stage, source, name, known.get(key), transfer)
                    pending[job] = (name, transfer)
                finished, _ = wait(pending, timeout=0.25, return_when=FIRST_COMPLETED)
                if not finished:
                    progress()
                for job in finished:
                    name, transfer = pending.pop(job)
                    received += transfer.received
                    key = transfer.spec["sha256"]
                    if groups[key]:
                        queue.append(key)
                    filename = Path(name).name
                    try:
                        downloaded += int(job.result())
                        ready += 1
                    except (Error, OSError) as exc:
                        failed[filename] = str(exc)
                    progress(filename)
        except KeyboardInterrupt:
            stop.set()
            for job in pending:
                job.cancel()
            print("\nStopping downloads. Waiting for active requests to close...", flush=True)
            raise Error("Downloads interrupted. Verified files are cached for the next run.") from None
    if failed:
        details = "\n".join(f"  {name}  {failed[name]}" for name in sorted(failed))
        raise Error(f"{len(failed)} mod(s) failed. {ready}/{len(mods)} ready.\n{details}\n"
                    "Verified downloads are cached. Retry to prepare the remaining files.")


def apply_files(root, stage, fetch, remove, snapshot, staged_hashes):
    # All staged paths are on the same volume. Publish the manifest last.
    backup = Path(tempfile.mkdtemp(dir=root / ".ctc", prefix=time.strftime("backup-%Y%m%d-%H%M%S-")))
    changed = []
    try:
        for name in remove + fetch + [".ctc/" + MANIFEST]:
            dest = safe_path(root, name)
            if local_hash(dest) != snapshot[name]:
                raise Error(f"Local file changed before the update: {name}")
            if name in staged_hashes and local_hash(safe_path(stage, name)) != staged_hashes[name]:
                raise Error(f"Missing or invalid staged file: {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            saved = backup / name
            if dest.is_file():
                saved.parent.mkdir(parents=True, exist_ok=True)
                dest.replace(saved)
            changed.append(name)
            if name in staged_hashes:
                (stage / name).replace(dest)
    except BaseException:
        for name in reversed(changed):
            dest = root / name
            saved = backup / name
            if saved.exists():
                saved.replace(dest)
            else:
                dest.unlink(missing_ok=True)
        raise
    print(f"Backup directory for replaced or removed files: {backup}")
    return backup


def java21():
    java = shutil.which("java")
    if not java:
        raise Error("Java was not found. Install 64-bit Java 21 or newer and add it to PATH.")
    result = subprocess.run([java, "-XshowSettings:properties", "-version"], capture_output=True,
                            timeout=30, text=True, errors="replace")
    settings = result.stdout + result.stderr
    major = re.search(r"(?m)^\s*java\.specification\.version\s*=\s*([0-9]+)\s*$", settings)
    if (result.returncode or not major or int(major[1]) < 21
            or not re.search(r"(?m)^\s*sun\.arch\.data\.model\s*=\s*64\s*$", settings)):
        raise Error("Set java on PATH to 64-bit Java 21 or newer before installing NeoForge.")
    return java


def loader_record(root, version):
    # Binding to the original location avoids treating a copied marker as permission.
    return json.dumps({"format": 1, "pack": "crust_to_cosmos", "neoforge": version,
                       "target": digest(os.fsencode(os.path.normcase(root.resolve())))}).encode()


def loader_installed(root, version):
    if not safe_path(root, f"libraries/net/neoforged/neoforge/{version}").is_dir():
        return False
    scripts = [safe_path(root, name) for name in ("run.bat", "run.sh")]
    present = [path for path in scripts if path.exists()]
    return bool(present) and all(path.is_file() and path.stat().st_size > 0 for path in present)


def completed_launch(root, version):
    """Only clear an interrupted install when the platform's real launch target matches."""
    script, args = ("run.bat", "win_args.txt") if os.name == "nt" else ("run.sh", "unix_args.txt")
    rel = f"libraries/net/neoforged/neoforge/{version}/{args}"
    launcher, arguments = safe_path(root, script), safe_path(root, rel)
    if any(not p.is_file() or p.stat().st_size > 1024 * 1024 for p in (launcher, arguments)):
        return False
    for line in launcher.read_text("utf-8", errors="replace").splitlines():
        words = line.partition("#")[0].split()
        if words and words[0].lower().removeprefix("@") == "java" and any(
                word.strip('"').replace("\\", "/") == "@" + rel for word in words[1:]):
            break
    else:
        return False
    flags = {}
    for line in arguments.read_text("utf-8", errors="replace").splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0].startswith("--"):
            flags[fields[0]] = fields[1]
    return (flags.get("--launchTarget") == "forgeserver" and flags.get("--fml.mcVersion") == "1.21.1"
            and flags.get("--fml.neoForgeVersion") == version)


def marker_matches(marker, root, version):
    try:
        if not marker.is_file() or marker.stat().st_size > 4096:
            return False
        data = json.loads(marker.read_bytes())
        return data == json.loads(loader_record(root, version)) and type(data["format"]) is int
    except ValueError:
        return False


def verify_pending_files(root, state, version):
    manifest = validate(json.loads(state.read_bytes()))
    if manifest["neoforge"] != version:
        raise Error("The pending NeoForge version differs from the installation record.")
    allowed = set()
    for name, spec in manifest["files"].items():
        path = safe_path(root, name)
        if not path.is_file() or path.stat().st_size != spec["size"] or local_hash(path) != spec["sha256"]:
            raise Error(f"Pending installation has missing or modified files: {name}")
        allowed.add(path)
        allowed.update(path.parents)
    for folder in ("mods", "config", "kubejs"):
        stack = [safe_path(root, folder)]
        while stack:
            path = stack.pop()
            if path.is_symlink() or (path.exists() and path not in allowed):
                raise Error(f"Unexpected file or directory in pending installation: {path}")
            if path.is_dir():
                stack.extend(path.iterdir())


def loader_status(root, version):
    marker = safe_path(root, LOADER_PENDING)
    pending = marker.exists()
    if pending and not marker_matches(marker, root, version):
        raise Error("The NeoForge installation marker does not match this directory or version. "
                    "Check the installation manually.")
    if not pending and loader_installed(root, version):
        return "installed"
    protected = ("run.bat", "run.sh", "server.properties", "user_jvm_args.txt", "eula.txt",
                 "world", "ops.json", "whitelist.json", "banned-ips.json", "banned-players.json")
    state = safe_path(root, ".ctc/" + MANIFEST)
    if pending and state.is_file() and completed_launch(root, version):
        verify_pending_files(root, state, version)
        return "finalize"
    if not pending or not state.is_file():
        protected += ("mods", "config", "kubejs", ".ctc/" + MANIFEST)
    if root.is_dir() and any((p / "level.dat").exists() for p in root.iterdir()
                             if not p.is_symlink() and p.is_dir()):
        raise Error("Existing server files include a world. Check the directory manually.")
    if any(safe_path(root, name).exists() for name in protected):
        raise Error("Existing server files prevent automatic NeoForge installation. Check the directory manually.")
    versions = safe_path(root, "libraries/net/neoforged/neoforge")
    if pending:
        safe_path(root, f"libraries/net/neoforged/neoforge/{version}")
        if versions.is_dir() and any(p.name != version for p in versions.iterdir()):
            raise Error("Another NeoForge version is present. Cannot retry the installation here.")
        if state.is_file():
            verify_pending_files(root, state, version)
        return "retry"
    if (root / "libraries").exists():
        raise Error("Found libraries but no matching installation marker or launch script. Check NeoForge manually.")
    return "new"


def loader_recovery(root, version):
    try:
        if loader_status(root, version) in ("retry", "finalize"):
            return ("Fix the cause, then retry the same installer in the original directory with "
                    "--install-neoforge --apply (keep any source and target options).")
    except (Error, OSError, ValueError):
        pass
    return ("Keep this directory and review the installation log and existing files. "
            "If needed, install in a new empty directory.")


def java_proxy_options():
    """Bridge shell HTTP proxies to the installer JVM only. Never echo raw URLs."""
    proxies = urllib.request.getproxies_environment()
    options = ["-Djava.net.useSystemProxies=true"]
    configured = []
    for scheme in ("http", "https"):
        value = proxies.get(scheme) or proxies.get("all")
        if not value:
            continue
        try:
            endpoint = urllib.parse.urlsplit(value if "://" in value else "http://" + value)
            host = endpoint.hostname
            port = endpoint.port
            if (endpoint.scheme != "http" or not host or endpoint.username is not None
                    or endpoint.path not in ("", "/") or endpoint.query or endpoint.fragment
                    or not re.fullmatch(r"[a-zA-Z0-9._:-]+", host) or port == 0 or endpoint.netloc.endswith(":")):
                raise ValueError
        except ValueError:
            print(f"Warning: cannot forward the {scheme.upper()} proxy to Java. "
                  "Use http://host:port without credentials. Falling back to system proxy discovery.")
            continue
        options.extend([f"-D{scheme}.proxyHost={host}", f"-D{scheme}.proxyPort={port or 80}"])
        configured.append(scheme.upper())
    if configured:
        # Java uses the HTTP exclusion list for HTTPS too, with | instead of commas.
        bypass = []
        for entry in proxies.get("no", "").lower().split(","):
            name = entry.strip()
            if not name:
                continue
            if name == "*":
                bypass = ["*"]
                break
            if re.fullmatch(r"(?:\*\.)?\.?[a-z0-9_-][a-z0-9_.-]*", name):
                domain = name.removeprefix("*.").lstrip(".")
                bypass.extend([domain, "*." + domain])
            elif re.fullmatch(r"\[?[a-f0-9:]+\]?", name) and name.count(":") >= 2:
                bypass.append("[" + name.strip("[]") + "]")
            else:
                raise Error("Cannot forward NO_PROXY to Java. Use host names or IP addresses without ports or CIDR.")
        if bypass:
            options.append("-Dhttp.nonProxyHosts=" + "|".join(dict.fromkeys(bypass)))
        print("NeoForge      Forwarding environment proxy settings to Java for " + ", ".join(configured)
              + (" with NO_PROXY exclusions." if bypass else "."), flush=True)
    return options


def install_loader(root, stage, version, java, expected_status):
    state = safe_path(root, ".ctc/" + MANIFEST)
    state_hash = local_hash(state)
    options = java_proxy_options()
    installer = stage / "neoforge-installer.jar"
    url = f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{version}/neoforge-{version}-installer.jar"
    for suffix, label in ((".sha256", "checksum"), ("", "installer JAR")):
        try:
            if suffix:
                checksum = get(url + suffix, 256).decode("ascii").strip()
            else:
                data = get(url, MAX_FILE)
        except (Error, ValueError, OSError) as exc:
            reason = str(exc) if isinstance(exc, Error) else connection_failure(exc)
            raise Error(f"Downloading {label} from maven.neoforged.net failed. {reason.rstrip('.')}.") from None
    if digest(data) != checksum:
        raise Error("NeoForge installer SHA-256 mismatch.")
    installer.write_bytes(data)
    if (expected_status != "retry" or state_hash is None or local_hash(state) != state_hash
            or loader_status(root, version) != expected_status):
        raise Error("NeoForge installation status changed during preparation. Check the installation and try again.")
    marker = safe_path(root, LOADER_PENDING)
    print("Running NeoForge installer. Downloading Minecraft and library dependencies...", flush=True)
    try:
        subprocess.run([java, *options, "-jar", str(installer), "--installServer"],
                       cwd=root, check=True)
    except KeyboardInterrupt:
        raise Error("NeoForge installation interrupted.") from None
    except subprocess.CalledProcessError as exc:
        raise Error(f"NeoForge installer exit code {exc.returncode}. Check the installer log for the failing "
                    "host, DNS, HTTPS access to libraries.minecraft.net and maven.neoforged.net, "
                    "and Java proxy settings.") from None
    if local_hash(state) != state_hash:
        raise Error("The installation record changed during NeoForge setup.")
    if not loader_installed(root, version):
        raise Error("Missing NeoForge libraries or launch script for the target version. "
                    "The installation marker was kept.")
    if not marker_matches(marker, root, version):
        raise Error("The NeoForge installation marker changed. Check the installation manually.")
    marker.unlink()


def show_changes(previous, files, snapshot, reviewed, fetch, remove, verbose):
    added = [name for name in fetch if name not in previous]
    updated = [name for name in fetch if name in previous and snapshot[name] is not None]
    repaired = [name for name in fetch if name in previous and snapshot[name] is None]
    kept = [name for name, spec in files.items()
            if snapshot[name] not in (None, spec["sha256"])
            and name not in fetch and name not in remove
            and (name, spec["sha256"], snapshot[name]) not in reviewed]
    groups = [("Add", added), ("Update", updated), ("Restore", repaired),
              ("Remove", remove), ("Keep local edits", kept)]
    print("File changes  " + "  |  ".join(f"{label} {len(names)}" for label, names in groups))
    if fetch:
        mods = sum(name.startswith("mods/") for name in fetch)
        size = sum(files[name]["size"] for name in fetch) / (1024 * 1024)
        other = counted(len(fetch) - mods, "config and script file")
        print(f"To write      {counted(mods, 'mod')} and {other} ({size:,.2f} MiB total)")
    if verbose or len(fetch) + len(remove) <= 6:
        for label, names in groups[:-1]:
            for name in names:
                print(f"  {label}  {name}")


def show_next_steps(root, version, installed):
    if not installed:
        print(f"Could not verify NeoForge {version} and its launch scripts. Check before starting the server.")
        print("If needed, install that version manually or use --install-neoforge --apply in a new empty directory.")
        return
    scripts = [label for name, label in (("run.bat", "Windows: run.bat"), ("run.sh", "Linux: sh run.sh"))
               if (root / name).is_file()]
    print("Before starting the server, you can adjust memory and JVM options in user_jvm_args.txt.")
    print("  |  ".join(scripts))
    eula = root / "eula.txt"
    if not eula.exists():
        print("The first launch creates eula.txt. Read the Minecraft EULA. "
              "If you agree, set eula=true and start the server again.")
    elif eula.is_file() and not eula.is_symlink():
        try:
            with eula.open("rb") as stream:
                if re.search(rb"(?im)^\s*eula\s*=\s*false\s*$", stream.read(8192)):
                    print("Read the Minecraft EULA. Set eula=true in eula.txt only if you agree.")
        except OSError:
            print("Could not read eula.txt. Check the Minecraft EULA setting manually.")


def run(args):
    root = args.target.resolve()
    state = safe_path(root, ".ctc/" + MANIFEST)
    initial_hash = local_hash(state)
    if state.exists() and args.previous:
        raise Error("An installation record already exists. Omit --previous.")
    previous = state if state.exists() else args.previous
    old = validate(json.loads(previous.read_bytes())) if previous else {}
    manifest = validate(json.loads(asset(args.source, MANIFEST, MAX_JSON)))
    check_target(args, manifest, old)
    if old and old["neoforge"] != manifest["neoforge"]:
        raise Error("The NeoForge version has changed. Migrate the server separately before adopting it.")
    if not old and any((root / "mods").glob("*.jar")) and not args.adopt:
        raise Error("Found mods without an installation record. Supply the old manifest with --previous "
                    "or review the JARs and use --adopt to keep unknown files.")
    managed = initial_hash is not None and not args.previous and not args.adopt
    keep_local = getattr(args, "keep_local", False)
    keep_paths, keep_warnings = read_keep_list(root) if managed else (frozenset(), [])
    for warning in keep_warnings:
        print(f"Warning       {warning}")
    overwrites = []
    previous_files = old.get("files", {})
    snapshot = {".ctc/" + MANIFEST: initial_hash}
    review = safe_path(Path(__file__).resolve().parent, QUEST_REVIEW)
    reviewed = quest_reviews(review) if review.exists() else frozenset()
    verbose = getattr(args, "verbose", False)
    interactive = getattr(args, "interactive", False) and not args.apply
    version = manifest["neoforge"]
    pending = safe_path(root, LOADER_PENDING).exists()
    try:
        status = loader_status(root, version)
    except Error:
        if args.install_neoforge or pending:
            raise
        status = "manual"
    resume = pending and state.is_file()
    if resume and manifest != old:
        raise Error("Finish the pending NeoForge installation with the original release before updating.")
    if old and not resume and status in ("new", "retry"):
        if args.install_neoforge:
            raise Error("Cannot automatically reinstall NeoForge on a managed server.")
        status = "manual"
    fresh = status in ("new", "retry", "finalize")
    if status == "finalize":
        action = "Finish installation (launch files verified)"
    elif resume:
        action = "Resume installation (NeoForge only)"
    elif state.exists():
        action = "Check for updates" if old == manifest else "Update modpack"
    elif not fresh:
        action = "Adopt existing server directory"
    elif pending or safe_path(root, ".ctc/downloads").is_dir():
        action = "Resume installation"
    else:
        action = "First installation"
    install = args.install_neoforge or (interactive and fresh)
    print(f"\n{action}  |  Crust to Cosmos {old.get('version', 'untracked')} -> {manifest['version']}")
    print(f"Target        {root}")
    if RECEIVER in manifest["files"]:
        print("Beta          MC Dev Bridge Data 0.3.1 requires online-mode=true.")
        print("              Authenticated operators at level 2 or above can submit persistent data changes.")
    print(f"Runtime       Minecraft {manifest['minecraft']}  |  NeoForge {version}")
    if status == "installed":
        print("NeoForge      Found the requested libraries and a launch script. Keeping the existing installation.")
    elif status == "finalize":
        print("NeoForge      Launch script and arguments verified. Only the pending marker will be cleared.")
    elif status == "retry":
        print("NeoForge      A previous installation was interrupted. You can resume in this directory.")
    elif status == "new" and install:
        print("NeoForge      Will check your local Java installation before installing NeoForge.")
    elif status == "new":
        print("NeoForge      Not installed. Add --install-neoforge for a new server.")
        print("              After a files-only install, you must install NeoForge manually in this directory.")
    else:
        print("NeoForge      Cannot verify this version and its launch scripts. Skipping automatic installation.")
    fetch, remove = plan(root, previous_files, manifest["files"], snapshot, reviewed, verbose,
                         managed=managed, keep_paths=keep_paths, keep_local=keep_local, overwrites=overwrites)
    show_changes(previous_files, manifest["files"], snapshot, reviewed, fetch, remove, verbose)
    if overwrites:
        print("Local changes to back up & update:")
        for name, kind in overwrites:
            print(f"  !  {name} (backup & {kind})")
        print(f"These files will be backed up to .ctc/backup-* before updating. List config/kubejs paths in {KEEP_LIST} to skip them.")
    if not fetch and not remove and state.exists() and manifest == old and not pending:
        print("Already at the target version. No changes needed.")
        show_next_steps(root, version, status == "installed")
        return
    if not fresh:
        print("Stop the server and back up the entire world first.")
        print("Automatic backups cover only files replaced or removed by this update and the previous manifest.")
    if not args.apply:
        if not interactive:
            options = "--install-neoforge --apply" if fresh and not args.install_neoforge else "--apply"
            print(f"Preview complete. No files written. Add {options} to proceed.")
            return
        if status == "finalize":
            prompt = "Finish setup by clearing the verified NeoForge marker?"
        elif resume:
            prompt = "Files verified. Resume NeoForge installation only?"
        elif fresh:
            prompt = "Install NeoForge and the modpack? Declining leaves this directory unchanged."
        else:
            prompt = "Server stopped and world fully backed up? Proceed with the update?"
        keepable = [name for name, _ in overwrites if not name.startswith("mods/")]
        if managed and not keep_local and keepable:
            print(f"  Y = update & backup local  |  K = keep {len(keepable)} local differing config/kubejs file(s)  |  N = cancel")
            answer = input(prompt + " [y/k/N] ").strip().lower()
            if answer == "k":
                keep_local = True
                overwrites = []
                fetch, remove = plan(root, previous_files, manifest["files"], snapshot, reviewed, verbose,
                                     managed=managed, keep_paths=keep_paths, keep_local=True, overwrites=overwrites)
                print(f"Keeping {len(keepable)} local differing config/kubejs file(s); syncing remaining updates.")
            elif answer != "y":
                print("Cancelled. No files written.")
                return
        elif input(prompt + " [y/N] ").strip().lower() != "y":
            print("Cancelled. No files written.")
            return
    if (root / "build.py").is_file() or (root / ".probe").is_dir() or (root / "saves").is_dir():
        raise Error("This looks like a development or client directory. Choose a separate server directory.")
    state.parent.mkdir(parents=True, exist_ok=True)
    lock = state.parent / "updating"
    try:
        lock.mkdir()
    except FileExistsError:
        raise Error(f"Update lock found at {lock}. Check for a running or interrupted update.") from None
    try:
        if local_hash(state) != initial_hash:
            raise Error("The installation record changed. Try again.")
        if safe_path(root, LOADER_PENDING).exists() and not install:
            raise Error("NeoForge installation is incomplete. Retry with --install-neoforge --apply.")
        if install and loader_status(root, version) != status:
            raise Error("NeoForge installation status changed after the preview. Run the installer again.")
        need_loader = install and fresh
        backup_dir = None
        with tempfile.TemporaryDirectory(dir=state.parent, prefix="stage-") as temp:
            stage = Path(temp)
            if not resume:
                prepare(root, stage, args.source, manifest, fetch, previous_files, verbose,
                        getattr(args, "threads", DEFAULT_THREADS))
                if local_hash(state) != initial_hash:
                    raise Error("The installation record changed during preparation. Try again.")
                if plan(root, previous_files, manifest["files"], reviewed=reviewed,
                        managed=managed, keep_paths=keep_paths, keep_local=keep_local) != (fetch, remove):
                    raise Error("Local files changed during preparation. Run the installer again.")
                (stage / ".ctc").mkdir()
                record = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
                (stage / ".ctc" / MANIFEST).write_bytes(record)
                staged_hashes = {name: manifest["files"][name]["sha256"] for name in fetch}
                staged_hashes[".ctc/" + MANIFEST] = digest(record)
                if need_loader and loader_status(root, version) != status:
                    raise Error("NeoForge installation status changed during preparation.")
                if need_loader and not pending:
                    marker = loader_record(root, version)
                    (stage / LOADER_PENDING).write_bytes(marker)
                    staged_hashes[LOADER_PENDING] = digest(marker)
                    snapshot[LOADER_PENDING] = None
                    fetch = [LOADER_PENDING, *fetch]
                backup_dir = apply_files(root, stage, fetch, remove, snapshot, staged_hashes)
                for name in fetch:
                    if name.startswith("mods/"):
                        cached = safe_path(root, ".ctc/downloads/" + manifest["files"][name]["sha256"])
                        try:
                            cached.unlink(missing_ok=True)
                        except OSError:
                            print(f"Update complete, but the cached file could not be removed: {cached}")
            if need_loader and status == "finalize":
                if local_hash(state) != initial_hash or loader_status(root, version) != "finalize":
                    raise Error("Launch files or installation record changed. Check the directory and try again.")
                safe_path(root, LOADER_PENDING).unlink()
                print("Finished the previous NeoForge setup. No files downloaded.")
            elif need_loader:
                print("Modpack files verified and saved. Checking Java for NeoForge...", flush=True)
                phase = "Java check (64-bit Java 21 or newer on PATH)"
                try:
                    java = java21()
                    phase = "setup"
                    if local_hash(state) != (initial_hash if resume else digest(record)):
                        raise Error("The installation record changed before NeoForge setup.")
                    print(f"Installing NeoForge {version} from maven.neoforged.net...", flush=True)
                    install_loader(root, stage, version, java, "retry")
                except (Error, OSError, ValueError, KeyboardInterrupt, subprocess.SubprocessError) as exc:
                    reason = str(exc) if isinstance(exc, Error) else type(exc).__name__
                    raise Error(f"Modpack files and installation record retained. NeoForge {phase} failed: "
                                f"{reason} {loader_recovery(root, version)}") from None
    finally:
        lock.rmdir()
    print(f"\nFinished syncing files for Crust to Cosmos {manifest['version']}.")
    if overwrites and backup_dir is not None:
        print(f"Backed up {len(overwrites)} modified local file(s) to {backup_dir}. Review the backup if you made custom edits.")
    show_next_steps(root, version, status != "manual" and loader_installed(root, version))


RELEASE_PIN = "release.json"
LABEL_RE = r"[A-Za-z0-9][A-Za-z0-9._+-]*"


def release_order(version):
    # CTC versions use MAJOR.MINOR.PATCH[-prerelease][+build]. Ignore build metadata.
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([\w.-]+))?(?:\+[\w.-]+)?", version)
    if not match:
        return None
    pre = match[4]
    parts = tuple((0, int(v)) if v.isdigit() else (1, v) for v in pre.split(".")) if pre else ()
    return tuple(map(int, match.groups()[:3])), pre is None, parts


def check_target(args, manifest, old):
    expected = getattr(args, "expect_version", None)
    if expected is not None and expected != manifest["version"]:
        raise Error(f"Expected version {expected}, but the manifest specifies {manifest['version']}. "
                    "No files written.")
    if not old or not (getattr(args, "follow_latest", False) or getattr(args, "automatic_source", False)):
        return
    before, after = release_order(old["version"]), release_order(manifest["version"])
    if before is not None and after is not None and after < before:
        raise Error(f"The selected release ({manifest['version']}) is older than your installed version "
                    f"({old['version']}). Automatic downgrade blocked. "
                    "To roll back, back up the world and choose the target release explicitly with --tag or --source.")


def select_source(args, here):
    """Use an author's selected release for a new install, never pin later updates to it."""
    if args.expect_version is not None and not re.fullmatch(LABEL_RE, args.expect_version):
        raise Error("Provide a valid modpack version with --expect-version.")
    args.automatic_source = args.source is None and args.tag is None
    latest = r"https://github\.com/([\w-]+/[\w.-]+)/releases/latest/download/?"
    if args.source is not None:
        if not args.source.strip():
            raise Error("--source cannot be empty.")
        args.follow_latest = bool(re.fullmatch(latest, args.source, re.ASCII))
        return
    target = args.target.resolve()
    state = safe_path(target, ".ctc/" + MANIFEST)
    if (args.tag is None and not args.latest and not args.previous and not args.adopt
            and state.is_file() and safe_path(target, LOADER_PENDING).is_file()):
        # A loader-only retry must not depend on an online channel or silently
        # advance to a different pack version if the default changed.
        args.source = str(state.parent)
        args.follow_latest = False
        print("Source        Saved pack record (NeoForge setup only).")
        return
    source_file = here / "source.txt"
    source = source_file.read_text(encoding="utf-8-sig").strip() if source_file.is_file() else ""
    pin = here / RELEASE_PIN
    tag = args.tag
    if (tag is None and not args.latest and not args.previous and not args.adopt
            and not state.exists() and pin.is_file()):
        info = json.loads(pin.read_text(encoding="utf-8-sig"))
        if (not isinstance(info, dict) or set(info) != {"tag", "version"}
                or any(not isinstance(s, str) or not re.fullmatch(LABEL_RE, s) for s in info.values())):
            raise Error("Invalid release.json. Extract the complete bootstrap archive again.")
        if args.expect_version is not None and args.expect_version != info["version"]:
            raise Error("The requested version differs from the version pinned for new installations. "
                        "Use --tag or --source to select the matching release.")
        tag = info["tag"]
        args.expect_version = info["version"]
    if tag is not None or args.latest:
        repo = re.fullmatch(latest, source, re.ASCII)
        if not repo:
            raise Error("--tag and --latest require a bootstrap archive with a GitHub source. "
                        "Otherwise, specify the release directory with --source.")
        if tag is not None:
            if not re.fullmatch(LABEL_RE, tag):
                raise Error("Release tags must start with an ASCII letter or digit and contain only ASCII letters, "
                            "digits, dots, underscores, plus signs and hyphens.")
            source = f"https://github.com/{repo[1]}/releases/download/{urllib.parse.quote(tag, safe='')}"
            print(f"Using GitHub release {tag}")
    if not source and (here / MANIFEST).is_file():
        source = str(here)
        print("Source        Bundled manifest (local). To update, use the new installer or --source.")
    if not source and args.interactive:
        source = input("Release directory (local path or HTTPS URL) > ").strip().strip('"')
    if not source:
        raise Error("Use --source to select a release directory.")
    args.follow_latest = bool(re.fullmatch(latest, source, re.ASCII))
    if args.follow_latest:
        print("Source        Latest GitHub release")
    args.source = source


def main():
    # Use a stable encoding for redirected console logs, including on Western Windows.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    print("Crust to Cosmos  |  Server installer and updater  |  Minecraft 1.21.1")
    print("Use 64-bit Java 21 or newer to install NeoForge. Adjust JVM options in user_jvm_args.txt.")
    print("The installer leaves your JVM settings unchanged.\n", flush=True)
    if sys.version_info < (3, 11):
        sys.exit("Install Python 3.11 or newer.")
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Install or update a CTC dedicated server. "
                                     "Commands with arguments default to preview mode.")
    parser.add_argument("--target", type=Path, default=here, help="server directory (default: script directory)")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--source", help="local release directory, installer ZIP or HTTPS URL overriding the bundled source")
    sources.add_argument("--tag", help="select a GitHub release tag from the bundled repository")
    sources.add_argument("--latest", action="store_true", help="use the latest GitHub release and skip the version pin")
    parser.add_argument("--expect-version", help="require this exact modpack version in the target manifest")
    parser.add_argument("--previous", type=Path, help="supply the previous server-manifest.json for an existing server")
    parser.add_argument("--adopt", action="store_true",
                        help="adopt matching files and keep unknown JARs without a previous manifest")
    parser.add_argument("--install-neoforge", action="store_true",
                        help="install or resume NeoForge with Java 21 or newer in the original directory "
                             "(HTTP_PROXY and HTTPS_PROXY support http://host:port)")
    parser.add_argument("--verbose", action="store_true", help="show all file changes and details for each mod")
    parser.add_argument("--keep-local", action="store_true",
                        help="on managed upgrades, keep local differing config/kubejs files instead of replacing them")
    parser.add_argument("--threads", type=int, default=DEFAULT_THREADS, metavar="N",
                        help="maximum concurrent mod downloads (1-32, default: 8)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--interactive", action="store_true", help="preview changes and ask before writing")
    mode.add_argument("--apply", action="store_true",
                      help="write changes without prompting after you stop and back up the server")
    args = parser.parse_args()
    if not 1 <= args.threads <= 32:
        parser.error("--threads must be between 1 and 32.")
    args.interactive = args.interactive or (len(sys.argv) == 1 and sys.stdin.isatty())
    try:
        select_source(args, here)
        run(args)
    except (Error, OSError, ValueError, EOFError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        sys.exit(f"Update aborted: {exc}")


if __name__ == "__main__":
    main()
