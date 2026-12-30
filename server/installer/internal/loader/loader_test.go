package loader

import (
	"context"
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const version = "21.1.268"

func put(t *testing.T, root, path, body string) {
	t.Helper()
	p := filepath.Join(root, path)
	if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(body), 0600); err != nil {
		t.Fatal(err)
	}
}
func expect(t *testing.T, r, want string) {
	t.Helper()
	got, err := Inspect(r, version)
	if got != want || err != nil {
		t.Fatalf("want %s got %s %v", want, got, err)
	}
}
func TestInstallerBackups(t *testing.T) {
	r := t.TempDir()
	suffix := ".previous-ABCDEFGHIJKLMNOPQRSTUVWXYZ"
	put(t, r, "CTC-Server-Installer-Linux-x64"+suffix, "")
	put(t, r, "CTC-Server-Installer-Windows-x64.exe"+suffix+".exe", "")
	expect(t, r, "new")
	put(t, r, "CTC-Server-Installer-Windows-x64.exe"+suffix+".next.exe", "")
	expect(t, r, "manual")
}

func TestInspect(t *testing.T) {
	r := t.TempDir()
	expect(t, r, "new")
	put(t, r, ".ctc/installer.lock", "")
	put(t, r, ".ctc/downloads/cache", "")
	put(t, r, ".ctc/updating/go-installer-v1", "")
	expect(t, r, "new")
	put(t, r, ".ctc/server-manifest.json", "{}")
	expect(t, r, "manual")
	script, args := names()
	path := base + version + "/" + args
	if err := os.MkdirAll(filepath.Join(r, base, version), 0700); err != nil {
		t.Fatal(err)
	}
	put(t, r, script, "echo java @"+path)
	expect(t, r, "manual")
	data := "--launchTarget forgeserver\r\n--fml.neoForgeVersion " + version + "\r\n--fml.mcVersion 1.21.1\r\n"
	put(t, r, path, data)
	expect(t, r, "manual")
	put(t, r, script, "java @user_jvm_args.txt @"+path+" nogui")
	expect(t, r, "installed")
	put(t, r, path, strings.ReplaceAll(data, version, "21.1.267"))
	expect(t, r, "manual")
}
func TestFinalizeInterruptedInstall(t *testing.T) {
	r := t.TempDir()
	put(t, r, Pending, record(r, version))
	script, args := names()
	path := base + version + "/" + args
	put(t, r, script, "java @"+path)
	put(t, r, path, "--launchTarget forgeserver\n--fml.neoForgeVersion 21.1.260\n--fml.mcVersion 1.21.1\n")
	expect(t, r, "manual")
	put(t, r, path, "--launchTarget forgeserver\n--fml.neoForgeVersion "+version+"\n--fml.mcVersion 1.21.1\n")
	expect(t, r, "finalize")
	if err := Install(t.Context(), r, t.TempDir(), version, nil, func() error { return nil }); err != nil {
		t.Fatal(err)
	}
	expect(t, r, "installed")
}
func TestRetry(t *testing.T) {
	r := t.TempDir()
	put(t, r, Pending, record(r, version))
	put(t, r, base+version+"/partial", "")
	expect(t, r, "retry")
	put(t, r, base+"21.1.260/partial", "")
	expect(t, r, "manual")
	r2 := t.TempDir()
	put(t, r2, Pending, record(r, version))
	if _, err := Inspect(r2, version); err == nil {
		t.Fatal("copied marker")
	}
	for _, p := range []string{"world/level.dat", "config/a", "eula.txt", "user_jvm_args.txt", "run.sh", "run.bat", "custom.jar"} {
		r := t.TempDir()
		put(t, r, Pending, record(r, version))
		put(t, r, p, "keep")
		expect(t, r, "manual")
	}
}
func TestInstallRefusesUnsafeDownload(t *testing.T) {
	bin := t.TempDir()
	for _, name := range []string{"java", "java.exe"} {
		if err := os.WriteFile(filepath.Join(bin, name), nil, 0700); err != nil {
			t.Fatal(err)
		}
	}
	t.Setenv("PATH", bin)
	for _, changed := range []bool{true, false} {
		r := t.TempDir()
		stage := t.TempDir()
		get := func(ctx context.Context, url string, limit int64) ([]byte, error) {
			if !strings.HasPrefix(url, "https://maven.neoforged.net/releases/") {
				t.Fatal(url)
			}
			if strings.HasSuffix(url, ".sha256") {
				if limit != 256 {
					t.Fatal(limit)
				}
				return []byte(fmt.Sprintf("%x", sha256.Sum256([]byte("test")))), nil
			}
			if changed {
				put(t, r, "world/level.dat", "keep")
				return []byte("test"), nil
			}
			return []byte("unexpected"), nil
		}
		err := Install(context.Background(), r, stage, version, get, func() error { return nil })
		want := "SHA-256 mismatch"
		if changed {
			want = "target changed"
		}
		if err == nil || !strings.Contains(err.Error(), want) {
			t.Fatalf("want %s got %v", want, err)
		}
		if _, err := os.Lstat(filepath.Join(r, Pending)); !os.IsNotExist(err) {
			t.Fatal(err)
		}
	}
}
