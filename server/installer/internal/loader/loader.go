// Package loader detects NeoForge, verifies Java 21+, and runs the NeoForge server installer.
package loader

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strconv"
	"strings"

	"ctc/installer/internal/state"
)

type Status int

const (
	StatusMissing Status = iota
	StatusInstalled
	StatusOutdated
)

const neoforgeBase = "libraries/net/neoforged/neoforge/"

var (
	argsRefRE    = regexp.MustCompile(`(?i)@["']?(libraries[\\/]+net[\\/]+neoforged[\\/]+neoforge[\\/]+([0-9]+\.[0-9]+\.[0-9]+)[\\/]+(win|unix)_args\.txt)["']?`)
	javaVerRE    = regexp.MustCompile(`version "([0-9]+)(?:\.([0-9]+))?`)
	neoforgeLogRE = regexp.MustCompile(`^neoforge-.*installer\.jar\.log$`)
)

func launchScriptName() (string, string) {
	if runtime.GOOS == "windows" {
		return "run.bat", "win_args.txt"
	}
	return "run.sh", "unix_args.txt"
}

// Inspect checks the launch script and args file for the requested NeoForge version.
// It does not scan or reject unrelated files in the server root directory.
func Inspect(root, targetVersion string) (Status, string, error) {
	script, argsFile := launchScriptName()
	body, err := os.ReadFile(filepath.Join(root, script))
	if os.IsNotExist(err) {
		return StatusMissing, "", nil
	}
	if err != nil {
		return StatusMissing, "", err
	}
	matches := argsRefRE.FindAllStringSubmatch(string(body), -1)
	if len(matches) == 0 {
		return StatusMissing, "", nil
	}
	var foundVersion string
	for _, m := range matches {
		ver := m[2]
		rel := neoforgeBase + ver + "/" + argsFile
		data, err := os.ReadFile(filepath.Join(root, filepath.FromSlash(rel)))
		if err != nil {
			continue
		}
		if verifyArgsFile(string(data), ver) {
			foundVersion = ver
			if ver == targetVersion {
				return StatusInstalled, ver, nil
			}
		}
	}
	if foundVersion != "" {
		return StatusOutdated, foundVersion, nil
	}
	return StatusMissing, "", nil
}

func verifyArgsFile(content, ver string) bool {
	flags := map[string]string{}
	for _, line := range strings.Split(content, "\n") {
		f := strings.Fields(line)
		if len(f) == 2 && strings.HasPrefix(f[0], "--") {
			flags[f[0]] = f[1]
		}
	}
	return flags["--launchTarget"] == "forgeserver" &&
		flags["--fml.mcVersion"] == "1.21.1" &&
		flags["--fml.neoForgeVersion"] == ver
}

// FindJava locates a Java 21+ executable from override, PATH, or JAVA_HOME.
func FindJava(override string) (string, int, error) {
	var candidate string
	switch {
	case strings.TrimSpace(override) != "":
		candidate = override
	default:
		if p, err := exec.LookPath("java"); err == nil {
			candidate = p
		} else if home := os.Getenv("JAVA_HOME"); home != "" {
			name := "java"
			if runtime.GOOS == "windows" {
				name = "java.exe"
			}
			p := filepath.Join(home, "bin", name)
			if _, err := os.Stat(p); err == nil {
				candidate = p
			}
		}
	}
	if candidate == "" {
		return "", 0, errors.New("Java 21+ not found. Install 64-bit Java 21+, add it to PATH, set JAVA_HOME, or pass --java <path>")
	}
	abs, err := filepath.Abs(candidate)
	if err == nil {
		candidate = abs
	}
	major, output, err := probeJava(candidate)
	if err != nil {
		return "", 0, fmt.Errorf("failed to run %s -version: %w", candidate, err)
	}
	if major < 21 {
		return "", major, fmt.Errorf("Java %d detected at %s; NeoForge 1.21.1 requires Java 21 or newer", major, candidate)
	}
	if strings.Contains(strings.ToLower(output), "32-bit") {
		return "", major, fmt.Errorf("32-bit Java detected at %s; 64-bit Java 21+ is required", candidate)
	}
	return candidate, major, nil
}

func probeJava(exe string) (int, string, error) {
	cmd := exec.Command(exe, "-version")
	var buf bytes.Buffer
	cmd.Stdout = &buf
	cmd.Stderr = &buf
	if err := cmd.Run(); err != nil {
		return 0, "", err
	}
	out := buf.String()
	m := javaVerRE.FindStringSubmatch(out)
	if m == nil {
		return 0, out, errors.New("could not parse Java version output")
	}
	major, _ := strconv.Atoi(m[1])
	if major == 1 && m[2] != "" {
		major, _ = strconv.Atoi(m[2])
	}
	return major, out, nil
}

// Install downloads, verifies, and runs the NeoForge server installer for targetVersion.
func Install(ctx context.Context, root, targetVersion, javaOverride string, jvmArgs []string, get func(context.Context, string, int64) ([]byte, error), out io.Writer) error {
	javaExe, _, err := FindJava(javaOverride)
	if err != nil {
		return err
	}
	ctcDir := filepath.Join(root, state.Dir)
	if err := os.MkdirAll(ctcDir, 0755); err != nil {
		return err
	}
	tmpDir, err := os.MkdirTemp(ctcDir, "neoforge-*")
	if err != nil {
		return err
	}
	defer os.RemoveAll(tmpDir)

	url := fmt.Sprintf("https://maven.neoforged.net/releases/net/neoforged/neoforge/%s/neoforge-%s-installer.jar", targetVersion, targetVersion)
	sumBytes, err := get(ctx, url+".sha256", 256)
	if err != nil {
		return fmt.Errorf("cannot download NeoForge checksum: %w", err)
	}
	wantSum := strings.ToLower(strings.TrimSpace(string(sumBytes)))
	jarBytes, err := get(ctx, url, 512<<20)
	if err != nil {
		return fmt.Errorf("cannot download NeoForge installer: %w", err)
	}
	sum := sha256.Sum256(jarBytes)
	gotSum := hex.EncodeToString(sum[:])
	if gotSum != wantSum {
		return fmt.Errorf("NeoForge installer SHA-256 mismatch (got %s, want %s)", gotSum, wantSum)
	}
	jarPath := filepath.Join(tmpDir, "neoforge-installer.jar")
	if err := os.WriteFile(jarPath, jarBytes, 0644); err != nil {
		return err
	}

	hadInstallerLog := fileExists(filepath.Join(root, "installer.log"))
	args := make([]string, 0, len(jvmArgs)+3)
	args = append(args, jvmArgs...)
	args = append(args, "-jar", jarPath, "--installServer")
	cmd := exec.CommandContext(ctx, javaExe, args...)
	cmd.Dir = root
	cmd.Stdout = out
	cmd.Stderr = out
	runErr := cmd.Run()
	archiveInstallerLogs(root, targetVersion, !hadInstallerLog)
	if runErr != nil {
		return fmt.Errorf("NeoForge %s installer failed: %w", targetVersion, runErr)
	}
	status, found, err := Inspect(root, targetVersion)
	if err != nil {
		return err
	}
	if status != StatusInstalled {
		return fmt.Errorf("NeoForge %s launch files were not created properly (found: %q)", targetVersion, found)
	}
	return nil
}

func fileExists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func archiveInstallerLogs(root, targetVersion string, movePlainInstallerLog bool) {
	logsDir := filepath.Join(root, filepath.FromSlash(state.LogsDir))
	if movePlainInstallerLog {
		plain := filepath.Join(root, "installer.log")
		if fileExists(plain) {
			if err := os.MkdirAll(logsDir, 0755); err == nil {
				dst := filepath.Join(logsDir, fmt.Sprintf("neoforge-%s-installer.log", targetVersion))
				_ = os.Remove(dst)
				_ = os.Rename(plain, dst)
			}
		}
	}
	entries, err := os.ReadDir(root)
	if err != nil {
		return
	}
	for _, e := range entries {
		if e.IsDir() || !neoforgeLogRE.MatchString(e.Name()) {
			continue
		}
		if err := os.MkdirAll(logsDir, 0755); err != nil {
			return
		}
		src := filepath.Join(root, e.Name())
		dst := filepath.Join(logsDir, e.Name())
		_ = os.Remove(dst)
		_ = os.Rename(src, dst)
	}
}
