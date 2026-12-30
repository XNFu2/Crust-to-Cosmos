// Package loader inspects and installs NeoForge without starting the server.
package loader

import (
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
)

const Pending = ".ctc/neoforge-installing.json"
const base = "libraries/net/neoforged/neoforge/"

var versionPattern = regexp.MustCompile(`^21\.1\.[0-9]+$`)
var backupPattern = regexp.MustCompile(`^backup-[0-9]+$`)
var installerPattern = regexp.MustCompile(`^CTC-Server-Installer-(Windows-x64\.exe(\.previous-[A-Z2-7]{26}\.exe)?|Linux-x64(\.previous-[A-Z2-7]{26})?)$`)

// InstallerFile only exempts regular program files and standard backups
// from the new-server directory check. Neither is ever executed by the loader.
func InstallerFile(entry os.DirEntry) bool {
	return entry.Type().IsRegular() && installerPattern.MatchString(entry.Name())
}

// PendingRecord is published with the first pack transaction. The marker
// alone never authorizes modifying an existing server.
func PendingRecord(root, v string) []byte { return []byte(record(root, v)) }

func record(root, v string) string {
	if runtime.GOOS == "windows" {
		root = strings.ToLower(root)
	}
	return fmt.Sprintf(`{"format": 1, "pack": "crust_to_cosmos", "neoforge": "%s", "target": "%x"}`, v, sha256.Sum256([]byte(root)))
}

// Check every component before reading any existing launch or state file.
func check(path string) error {
	for p := filepath.Clean(path); ; p = filepath.Dir(p) {
		info, err := os.Lstat(p)
		if err == nil && !info.IsDir() && !info.Mode().IsRegular() {
			return fmt.Errorf("unsafe path %s; check it manually", p)
		}
		if err != nil && !errors.Is(err, fs.ErrNotExist) {
			return err
		}
		if p == filepath.Dir(p) {
			return nil
		}
	}
}
func read(root, name string) (string, error) {
	path := filepath.Join(root, name)
	if err := check(path); err != nil {
		return "", err
	}
	info, err := os.Lstat(path)
	if err != nil {
		return "", err
	}
	if !info.Mode().IsRegular() || info.Size() > 1<<20 {
		return "", fmt.Errorf("unexpected file %s; inspect manually", path)
	}
	b, err := os.ReadFile(path)
	return string(b), err
}
func names() (string, string) {
	if runtime.GOOS == "windows" {
		return "run.bat", "win_args.txt"
	}
	return "run.sh", "unix_args.txt"
}

func launchedBy(root, v string) (bool, error) {
	script, args := names()
	rel := base + v + "/" + args
	body, err := read(root, script)
	if errors.Is(err, fs.ErrNotExist) {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	found := false
	for _, line := range strings.Split(body, "\n") {
		fields := strings.Fields(line)
		if len(fields) < 2 || !strings.EqualFold(strings.TrimPrefix(fields[0], "@"), "java") {
			continue
		}
		for _, s := range fields[1:] {
			if strings.HasPrefix(s, "#") {
				break
			}
			if strings.ReplaceAll(strings.Trim(s, "\""), "\\", "/") == "@"+rel {
				found = true
			}
		}
	}
	if !found {
		return false, nil
	}
	data, err := read(root, rel)
	if errors.Is(err, fs.ErrNotExist) {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	flags := map[string]string{}
	for _, line := range strings.Split(data, "\n") {
		f := strings.Fields(line)
		if len(f) == 2 && strings.HasPrefix(f[0], "--") {
			flags[f[0]] = f[1]
		}
	}
	return flags["--launchTarget"] == "forgeserver" && flags["--fml.neoForgeVersion"] == v && flags["--fml.mcVersion"] == "1.21.1", nil
}

func Inspect(root, version string) (string, error) {
	if !versionPattern.MatchString(version) || root == "" {
		return "", errors.New("check the target folder and NeoForge 21.1.x version")
	}
	root, err := filepath.Abs(root)
	if err != nil {
		return "", err
	}
	marker, err := read(root, Pending)
	retry := err == nil
	if !retry && !errors.Is(err, fs.ErrNotExist) {
		return "", err
	}
	if retry && marker != record(root, version) {
		return "", errors.New("NeoForge marker does not match this directory or version; inspect manually")
	}
	ok, err := launchedBy(root, version)
	if err != nil {
		return "", err
	}
	if ok {
		if retry {
			return "finalize", nil
		}
		return "installed", nil
	}
	// A committed pack is only a retry candidate. Install verifies the
	// manifest and the entire tree again before handing control to Java.
	managed := false
	if retry {
		info, e := os.Lstat(filepath.Join(root, ".ctc", "server-manifest.json"))
		if e != nil && !errors.Is(e, fs.ErrNotExist) {
			return "", e
		}
		managed = e == nil && info.Mode().IsRegular()
	}
	entries, err := os.ReadDir(root)
	if err != nil {
		return "", err
	}
	for _, entry := range entries {
		if InstallerFile(entry) {
			continue
		}
		switch entry.Name() {
		case ".ctc":
			state, err := os.ReadDir(filepath.Join(root, ".ctc"))
			if err != nil {
				return "", err
			}
			for _, item := range state {
				name := item.Name()
				switch name {
				case "updating", "downloads", "imports", "source.txt", "installer.lock", "lock", "neoforge-installing.json":
				default:
					if managed && (name == "server-manifest.json" || (item.IsDir() && backupPattern.MatchString(name))) {
						continue
					}
					if !strings.HasPrefix(name, "stage-") {
						return "manual", nil
					}
				}
			}
		case "config", "kubejs", "mods":
			if !managed || !entry.IsDir() {
				return "manual", nil
			}
		case "source.txt":
			if !entry.Type().IsRegular() {
				return "manual", nil
			}
		case "libraries":
			if !retry || !entry.IsDir() {
				return "manual", nil
			}
			err := filepath.WalkDir(filepath.Join(root, "libraries"), func(path string, d fs.DirEntry, e error) error {
				if e != nil {
					return e
				}
				if !d.IsDir() && !d.Type().IsRegular() {
					return fmt.Errorf("unsafe library path %s; inspect manually", path)
				}
				return nil
			})
			if err != nil {
				return "", err
			}
			versions, err := os.ReadDir(filepath.Join(root, base))
			if err != nil && !errors.Is(err, fs.ErrNotExist) {
				return "", err
			}
			for _, d := range versions {
				if d.Name() != version || !d.IsDir() {
					return "manual", nil
				}
			}
		default:
			return "manual", nil
		}
	}
	if retry {
		return "retry", nil
	}
	return "new", nil
}

func create(path string, data []byte) error {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(data)
	return errors.Join(err, f.Close())
}

// Install requires an exclusive update lock and a private staging directory.
// Verify the committed pack before any network work and again before Java.
func Install(ctx context.Context, root, stage, version string, get func(context.Context, string, int64) ([]byte, error), verify func() error) error {
	root, err := filepath.Abs(root)
	if err != nil {
		return err
	}
	status, err := Inspect(root, version)
	if err != nil {
		return err
	}
	if err = verify(); err != nil {
		return err
	}
	if status == "finalize" {
		// Java finished but the previous process exited before clearing its marker.
		// Inspect verified both the location-bound marker and the launch arguments.
		return os.Remove(filepath.Join(root, Pending))
	}
	if status != "new" && status != "retry" {
		return errors.New("automatic installation requires a new folder or a matching incomplete installation; inspect manually")
	}
	jar, err := filepath.Abs(filepath.Join(stage, "neoforge-installer.jar"))
	if err != nil {
		return err
	}
	if err = check(jar); err != nil {
		return err
	}
	cmd := exec.CommandContext(ctx, "java", "-jar", jar, "--installServer")
	if cmd.Err != nil || !filepath.IsAbs(cmd.Path) {
		return errors.New("cannot find java on PATH. Set PATH to a 64-bit Java 21 or newer installation")
	}
	if rel, e := filepath.Rel(root, cmd.Path); e == nil && filepath.IsLocal(rel) {
		return errors.New("java resolves inside the server folder; check PATH and retry")
	}
	url := "https://maven.neoforged.net/releases/net/neoforged/neoforge/" + version + "/neoforge-" + version + "-installer.jar"
	digest, err := get(ctx, url+".sha256", 256)
	if err != nil {
		return fmt.Errorf("cannot download NeoForge checksum; check connection and retry: %w", err)
	}
	data, err := get(ctx, url, 512<<20)
	if err != nil {
		return fmt.Errorf("cannot download NeoForge installer; check connection and retry: %w", err)
	}
	if !strings.EqualFold(strings.TrimSpace(string(digest)), fmt.Sprintf("%x", sha256.Sum256(data))) {
		return errors.New("NeoForge installer SHA-256 mismatch; check the download and retry")
	}
	if err = create(jar, data); err != nil {
		return err
	}
	current, err := Inspect(root, version)
	if err != nil {
		return err
	}
	if current != status {
		return errors.New("target changed during download; check the folder and retry")
	}
	if err = ctx.Err(); err != nil {
		return err
	}
	if err = verify(); err != nil {
		return err
	}
	cmd.Dir = root
	cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
	marker := filepath.Join(root, Pending)
	if status == "new" {
		if err = os.MkdirAll(filepath.Dir(marker), 0700); err != nil {
			return err
		}
		if err = create(marker, []byte(record(root, version))); err != nil {
			return err
		}
	}
	if err = cmd.Run(); err != nil {
		return fmt.Errorf("NeoForge installation failed; check installer output and retry in this folder if safe: %w", err)
	}
	ok, err := launchedBy(root, version)
	if err != nil {
		return err
	}
	if !ok {
		return errors.New("NeoForge launch script or arguments missing or incorrect; inspect the installation manually")
	}
	value, err := read(root, Pending)
	if err != nil {
		return err
	}
	if value != record(root, version) {
		return errors.New("NeoForge marker changed; inspect manually")
	}
	return os.Remove(marker)
}
