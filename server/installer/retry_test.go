package main

import (
	"bytes"
	"net/http"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"time"

	"ctc/installer/internal/loader"
)

func savedPack(t *testing.T) (string, string, manifest) {
	t.Helper()
	root, feed := t.TempDir(), t.TempDir()
	m := fixture(t, feed, "0.2.0-beta.1")
	t.Setenv("PATH", t.TempDir())
	out := call(t, options{target: root, source: feed, apply: true}, "", "cannot find java")
	requireText(t, out, "Pack files saved", "NeoForge setup is incomplete", "choose N", "--retry-neoforge")
	if strings.Contains(out, "Start with") || strings.Contains(out, "DONE") {
		t.Fatal("incomplete server reported as ready")
	}
	assertInstalled(t, root, m.Version)
	_, stateHash, e := previous(root, options{})
	must(t, e)
	must(t, verifyCommitted(root, m, stateHash))
	if !hasLoaderMarker(root) {
		t.Fatal("lost loader retry marker")
	}
	return root, feed, m
}

func TestNeoForgeOnlyAfterPackCommit(t *testing.T) {
	root, feed, m := savedPack(t)
	backups, e := filepath.Glob(filepath.Join(root, ".ctc", "backup-*"))
	must(t, e)
	if len(backups) != 1 {
		t.Fatal(backups)
	}
	opt, e := parse([]string{"--target", root, "--retry-neoforge", "--apply"})
	must(t, e)
	out := call(t, opt, "", "cannot find java")
	if strings.Contains(out, "Applying changes") || strings.Contains(out, "Already up to date") {
		t.Fatal(out)
	}
	// A pending Beta.1 must not silently change versions on retry.
	fixture(t, feed, "0.2.0-beta.2")
	call(t, options{target: root, source: feed, apply: true}, "", "finish the pending")
	set(t, root, ".ctc/source.txt", []byte("invalid source\nwith extra lines"))
	out = menuInput(t, root, "", "n\nn\n", options{})
	requireText(t, out, "Finish NeoForge only", "retry only / no mod downloads", m.Version, "No changes made")
	// An interruption after Java generated the right scripts can be completed offline.
	script, args := "run.sh", "unix_args.txt"
	if runtime.GOOS == "windows" {
		script, args = "run.bat", "win_args.txt"
	}
	name := "libraries/net/neoforged/neoforge/" + m.NeoForge + "/" + args
	set(t, root, script, []byte("java @"+name))
	set(t, root, name, []byte("--launchTarget forgeserver\n--fml.neoForgeVersion "+m.NeoForge+"\n--fml.mcVersion 1.21.1\n"))
	out = menuInput(t, root, "", "\ny\n", options{})
	requireText(t, out, "Finishing NeoForge", "Start with", script)
	assertInstalled(t, root, m.Version)
	after, e := filepath.Glob(filepath.Join(root, ".ctc", "backup-*"))
	must(t, e)
	if hasLoaderMarker(root) || len(after) != 1 || after[0] != backups[0] {
		t.Fatalf("unexpected record or extra file transaction: %v", after)
	}
	call(t, opt, "", "no pending")
}

func TestNeoForgeRetryGuards(t *testing.T) {
	for _, tc := range []struct{ path, want string }{
		{"world/level.dat", "unexpected files"}, {"run.sh", "unexpected files"},
		{"user_jvm_args.txt", "unexpected files"}, {"config/unknown.ini", "unexpected file"},
		{"mods/extra.jar", "unexpected file"}, {"config/local.toml", "pack files have changed"},
		{loader.Pending, "does not match"},
	} {
		t.Run(tc.path, func(t *testing.T) {
			root, _, _ := savedPack(t)
			set(t, root, tc.path, []byte("owner"))
			call(t, options{target: root, retryLoader: true, apply: true}, "", tc.want)
			b, e := os.ReadFile(filepath.Join(root, tc.path))
			must(t, e)
			if string(b) != "owner" || !hasLoaderMarker(root) {
				t.Fatal("retry modified unexpected files")
			}
		})
	}
	for _, bad := range []string{"--files-only", "--recover", "--adopt", "--pack-version=0.2.0-beta.2", "--source=."} {
		if _, e := parse([]string{"--target", ".", "--retry-neoforge", bad}); e == nil {
			t.Fatal("accepted " + bad)
		}
	}
}

type denyMaven struct{ requests []string }

func (d *denyMaven) RoundTrip(r *http.Request) (*http.Response, error) {
	d.requests = append(d.requests, r.URL.Hostname()+r.URL.Path)
	return &http.Response{StatusCode: 403, Header: make(http.Header), Body: http.NoBody, Request: r}, nil
}

func TestMavenFailureRetainsPack(t *testing.T) {
	root, feed, bin := t.TempDir(), t.TempDir(), t.TempDir()
	m := fixture(t, feed, "0.2.0-beta.2")
	for _, name := range []string{"java", "java.exe"} {
		must(t, os.WriteFile(filepath.Join(bin, name), nil, 0700))
	}
	t.Setenv("PATH", bin)
	before := http.DefaultTransport
	network := &denyMaven{}
	http.DefaultTransport = network
	defer func() { http.DefaultTransport = before }()
	call(t, options{target: root, source: feed, apply: true}, "", "maven.neoforged.net")
	call(t, options{target: root, retryLoader: true, apply: true}, "", "403")
	_, hash, err := previous(root, options{})
	must(t, err)
	must(t, verifyCommitted(root, m, hash))
	if len(network.requests) != 2 || network.requests[0] != network.requests[1] || !strings.HasSuffix(network.requests[0], "installer.jar.sha256") {
		t.Fatal(network.requests)
	}
}

func TestWaitingStatusInTranscript(t *testing.T) {
	var out bytes.Buffer
	ui := terminal{out: &out}
	ui.waiting("slow.jar\x1b[2J", 5*time.Second)
	requireText(t, out.String(), "slow.jar", "5s elapsed")
	if strings.Contains(out.String(), "\x1b") {
		t.Fatal("raw control code")
	}
}
