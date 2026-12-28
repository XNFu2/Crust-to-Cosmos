"""Read-only static check for server IDs, nested providers and KubeJS class imports."""
import argparse
import io
import json
from pathlib import Path
import re
import sys
import tomllib
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
import build
import update


def declarations(source, depth=0):
    """Use only JARs listed in JarJar metadata, not every archive found on disk."""
    if depth > 8:
        raise update.Error("Jar-in-Jar nesting limit exceeded")
    with zipfile.ZipFile(source) as jar:
        names = set(jar.namelist())
        path = "META-INF/neoforge.mods.toml"
        meta = tomllib.loads(jar.read(path).decode("utf-8-sig")) if path in names else {}
        yield depth, meta, names
        index = "META-INF/jarjar/metadata.json"
        if index in names:
            for item in json.loads(jar.read(index))["jars"]:
                yield from declarations(io.BytesIO(jar.read(item["path"])), depth + 1)


def class_references(paths):
    refs = set()
    for path in paths:
        if path.suffix != ".js":
            continue
        refs.update(re.findall(r"""Java\.loadClass\(\s*["']([\w.$]+)["']\s*\)""",
                               path.read_text(encoding="utf-8")))
    return {name.replace(".", "/") + ".class" for name in refs
            if not name.startswith(("java.", "net.neoforged.", "net.minecraft."))}


def check(jars, refs):
    providers, required, pins = {}, set(), {}
    missing = set(refs)
    nested = 0
    for jar in jars:
        for depth, meta, names in declarations(jar):
            nested += int(depth != 0)
            missing.difference_update(names)
            for mod in meta.get("mods", []):
                owner = mod["modId"]
                providers.setdefault(owner, set()).add(mod.get("version"))
                deps = meta.get("dependencies", {})
                for dep in deps.get(owner, []) if isinstance(deps, dict) else ():
                    if dep.get("side", "BOTH").upper() == "CLIENT":
                        continue
                    target = dep["modId"]
                    if dep.get("type", "required").lower() == "required":
                        required.add((owner, target))
                    if owner == "crust_to_cosmos" and dep.get("type") == "optional":
                        pin = re.fullmatch(r"\[([^,\]]+)\]", dep.get("versionRange", ""))
                        if pin:
                            pins[target] = pin[1]
    problems = [f"{owner} is missing dependency {target}" for owner, target in sorted(required)
                if target not in providers and target not in {"minecraft", "neoforge"}]
    problems.extend(f"Missing KubeJS class reference: {name}" for name in sorted(missing))
    for target, pin in pins.items():
        if target in providers and pin not in providers[target]:
            problems.append(f"Companion requires {target} [{pin}]. Found {providers[target]}")
    if problems:
        raise update.Error("\n".join(problems))
    print(f"Server JARs: {len(jars)}, nested JARs: {nested}, mod IDs: {len(providers)}, "
          f"required dependencies: {len(required)}, direct mod class references in scripts: {len(refs)}")
    print("Pinned optional dependencies for the companion:", {key: value for key, value in pins.items() if key in providers})
    print("Checks declarations and class files only. Version ranges, runtime side and JarJar selection may still differ.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, default=build.DEFAULT_INSTANCE)
    parser.add_argument("--list", type=Path, default=build.HERE / "mods.json")
    args = parser.parse_args()
    try:
        mc = args.instance / "minecraft"
        sync = build.load_json(args.instance / "pack/sync-manifest.json")
        mods = build.inventory(mc / "mods", build.load_json(args.list), sync["excludeMods"])
        check([jar for jar, _ in mods.values()], class_references(build.override_paths(mc, sync)))
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, update.Error) as exc:
        sys.exit(f"Server dependency check aborted: {exc}")


if __name__ == "__main__":
    main()
