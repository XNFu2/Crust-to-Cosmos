package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const jar = "mods/crust_to_cosmos-0.5.1.jar"

func must(t *testing.T, e error) {
	t.Helper()
	if e != nil {
		t.Fatal(e)
	}
}
func set(t *testing.T, root, name string, b []byte) {
	t.Helper()
	path := filepath.Join(root, name)
	must(t, os.MkdirAll(filepath.Dir(path), 0700))
	must(t, os.WriteFile(path, b, 0600))
}
func fixture(t *testing.T, dir, version string) manifest {
	t.Helper()
	companion := []byte("test companion")
	descriptor := func(b []byte) spec { return spec{Size: int64(len(b)), SHA256: digest(b)} }
	c := descriptor(companion)
	c.SHA1 = strings.Repeat("a", 40)
	c.Companion = true
	m := manifest{Pack: "crust_to_cosmos", Format: 1, Minecraft: "1.21.1", NeoForge: "21.1.268", Version: version, Files: map[string]spec{jar: c}}
	overrides := map[string]string{"config/local.toml": "owner can edit", "config/managed.toml": version}
	if strings.HasSuffix(version, "-beta") || strings.Contains(version, "-beta.") {
		overrides[receiver] = "receiver"
		overrides[adapter] = "script"
	}
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	for name, v := range overrides {
		f, e := z.Create(name)
		must(t, e)
		_, e = f.Write([]byte(v))
		must(t, e)
		s := descriptor([]byte(v))
		if name == receiver {
			s.Archive = true
			s.SHA1 = strings.Repeat("a", 40)
		}
		m.Files[name] = s
	}
	must(t, z.Close())
	m.Overrides = descriptor(buf.Bytes())
	raw, e := json.Marshal(m)
	must(t, e)
	set(t, dir, companionName, companion)
	set(t, dir, manifestName, raw)
	set(t, dir, overridesName, buf.Bytes())
	return m
}
func call(t *testing.T, o options, line string, want string) string {
	t.Helper()
	var buf bytes.Buffer
	ui := &terminal{input: bufio.NewReader(strings.NewReader(line)), out: &buf}
	if o.threads == 0 {
		o.threads = 3
	}
	err := run(t.Context(), ui, o)
	if want == "" && err != nil || want != "" && (err == nil || !strings.Contains(err.Error(), want)) {
		t.Fatalf("want error %q got %v\n%s", want, err, buf.String())
	}
	return buf.String()
}
func TestStableHTTPSChannel(t *testing.T) {
	// The same folder URL must observe later releases without a new executable.
	root := filepath.Join(t.TempDir(), "server with spaces")
	feed := t.TempDir()
	fixture(t, feed, "0.2.0-beta.2")
	https := httptest.NewTLSServer(http.FileServer(http.Dir(feed)))
	defer https.Close()
	before := http.DefaultTransport
	http.DefaultTransport = https.Client().Transport
	defer func() { http.DefaultTransport = before }()
	o := options{target: root, source: https.URL, save: true, filesOnly: true, apply: true}
	call(t, o, "", "")
	set(t, root, "config/local.toml", []byte("owner data"))
	fixture(t, feed, "0.2.0-beta.10")
	o.source = ""
	o.save = false
	o.apply = false
	output := call(t, o, "", "")
	if !strings.Contains(output, "beta.2  ->  0.2.0-beta.10") || !strings.Contains(output, "Preview only") {
		t.Fatal(output)
	}
	o.apply = true
	call(t, o, "", "")
	b, e := os.ReadFile(filepath.Join(root, "config/local.toml"))
	must(t, e)
	if string(b) != "owner data" {
		t.Fatal("owner data lost")
	}
	must(t, os.Remove(filepath.Join(root, adapter)))
	if !strings.Contains(call(t, o, "", ""), "REPAIR") {
		t.Fatal("no repair")
	}
	if !strings.Contains(call(t, o, "", ""), "Already up to date") {
		t.Fatal("not idempotent")
	}
	fixture(t, feed, "0.2.0-beta.3")
	call(t, o, "", "downgrade")
	fixture(t, feed, "0.2.0")
	call(t, o, "", "channels")
}
func TestInteractiveCancelAndApply(t *testing.T) {
	dir := t.TempDir()
	root := filepath.Join(dir, "未创建 server")
	src := t.TempDir()
	fixture(t, src, "0.2.0-beta.2")
	o := options{interactive: true, filesOnly: true}
	line := "\"" + root + "\"\n" + src + "\n"
	if out := call(t, o, line+"\n", ""); !strings.Contains(out, "Cancelled") {
		t.Fatal(out)
	}
	if _, err := os.Stat(root); !os.IsNotExist(err) {
		t.Fatal("cancellation wrote folder")
	}
	call(t, o, line+"yes\n", "")
	if _, err := os.Stat(filepath.Join(root, stateName)); err != nil {
		t.Fatal(err)
	}
}
func TestAdoptionAndRecoveryRequireIntent(t *testing.T) {
	root := t.TempDir()
	src := t.TempDir()
	fixture(t, src, "0.2.0-beta.2")
	set(t, root, "mods/custom.jar", []byte("keep"))
	set(t, root, "mods/crust_to_cosmos-0.5.0.jar", []byte("old"))
	o := options{target: root, source: src, filesOnly: true, apply: true}
	call(t, o, "", "without an installation record")
	o.adopt = true
	call(t, o, "", "local changes conflict")
	if _, err := os.Stat(filepath.Join(root, jar)); !os.IsNotExist(err) {
		t.Fatal("added conflicting JAR")
	}
	o.adopt = false
	set(t, root, ".ctc/updating/pending.json", []byte("untrusted"))
	call(t, o, "", "--recover")
	o.recover = true
	o.apply = false
	o.source = ""
	call(t, o, "", "")
	if _, err := os.Stat(filepath.Join(root, ".ctc/updating/pending.json")); err != nil {
		t.Fatal(err)
	}
}
func TestInvalidSourceAndManifest(t *testing.T) {
	for _, s := range []string{"http://example.org", "https://user@example.org", "https://example.org/t?x=y", "https://example.org/#fragment"} {
		if _, err := parseSource(s); err == nil {
			t.Errorf("accepted %s", s)
		}
	}
	for _, p := range []string{"saves/test", "mods/A/m.jar", "mods/CON.jar", "config/../world", "kubejs/b:bad", "mods/hidden.JAR"} {
		if validPath(p) {
			t.Errorf("accepted %s", p)
		}
	}
	src := t.TempDir()
	m := fixture(t, src, "0.2.0-beta.2")
	delete(m.Files, adapter)
	b, e := json.Marshal(m)
	must(t, e)
	if _, e := parseManifest(b, true); e == nil {
		t.Fatal("accepted incomplete beta")
	}
	if err := uniqueJSON([]byte(`{"files":{"config/x":1,"CONFIG/X":2}}`)); err == nil {
		t.Fatal("accepted collision")
	}
}
func TestBrokenFeedNoCommit(t *testing.T) {
	root := t.TempDir()
	src := t.TempDir()
	fixture(t, src, "0.2.0-beta.2")
	o := options{target: root, source: src, filesOnly: true, apply: true}
	call(t, o, "", "")
	fixture(t, src, "0.2.0-beta.3")
	set(t, src, overridesName, []byte("incomplete"))
	call(t, o, "", "mismatch")
	m, _, e := previous(root, o)
	must(t, e)
	if m.Version != "0.2.0-beta.2" {
		t.Fatal("advanced after corrupt download")
	}
	o.expect = "0.2.0-beta.4"
	call(t, o, "", "expected")
	set(t, root, "saves/marker", nil)
	call(t, o, "", "client or development")
}
func TestArguments(t *testing.T) {
	for _, a := range [][]string{{"--apply"}, {"--target", ".", "--adopt", "--previous", "old"}, {"--interactive", "--apply"}, {"--interactive", "--threads", "0"}} {
		if _, e := parse(a); e == nil {
			t.Error("accepted invalid option", a)
		}
	}
}

func onlineFixture(t *testing.T, dir, version string, withBridge bool) (manifest, []byte) {
	t.Helper()
	companion := []byte("online companion 0.6.6")
	descriptor := func(b []byte) spec { return spec{Size: int64(len(b)), SHA256: digest(b)} }
	c := descriptor(companion)
	c.SHA1 = strings.Repeat("b", 40)
	c.Curse = &struct {
		Project int64 `json:"project"`
		File    int64 `json:"file"`
	}{Project: 1918850, File: 10741410}
	ctcJar := "mods/crust_to_cosmos-0.6.6.jar"
	m := manifest{Pack: "crust_to_cosmos", Format: 1, Minecraft: "1.21.1", NeoForge: "21.1.268", Version: version, Files: map[string]spec{ctcJar: c}}
	overrides := map[string]string{"config/local.toml": "owner can edit", "config/managed.toml": version}
	if withBridge {
		overrides[receiver] = "receiver"
		overrides[adapter] = "script"
	}
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	for name, v := range overrides {
		f, e := z.Create(name)
		must(t, e)
		_, e = f.Write([]byte(v))
		must(t, e)
		s := descriptor([]byte(v))
		if name == receiver {
			s.Archive = true
			s.SHA1 = strings.Repeat("a", 40)
		}
		m.Files[name] = s
	}
	must(t, z.Close())
	m.Overrides = descriptor(buf.Bytes())
	raw, e := json.Marshal(m)
	must(t, e)
	set(t, dir, manifestName, raw)
	set(t, dir, overridesName, buf.Bytes())
	return m, companion
}

func TestOnlineCompanionAndBridgeVariants(t *testing.T) {
	// Clean 2-file feed (zero embedded mods): nearbyFeed succeeds without ctc-companion.jar.
	cleanDir := t.TempDir()
	cleanFeed := filepath.Join(cleanDir, "feed")
	_, companionBytes := onlineFixture(t, cleanFeed, "0.3.0-beta", false)
	if nearbyFeed(filepath.Join(cleanDir, "ctc.exe")) != cleanFeed {
		t.Fatal("nearbyFeed rejected clean 2-file online feed")
	}

	// Bridge 2-file feed (online companion + archived receiver + adapter): nearbyFeed succeeds.
	bridgeDir := t.TempDir()
	bridgeFeed := filepath.Join(bridgeDir, "feed")
	onlineFixture(t, bridgeFeed, "0.3.0-beta", true)
	if nearbyFeed(filepath.Join(bridgeDir, "ctc.exe")) != bridgeFeed {
		t.Fatal("nearbyFeed rejected bridge 2-file online feed")
	}

	// Install clean online release via --client-zip.
	clientZIP := filepath.Join(t.TempDir(), "Client-Full.zip")
	var cb bytes.Buffer
	cz := zip.NewWriter(&cb)
	cf, err := cz.Create("overrides/mods/crust_to_cosmos-0.6.6.jar")
	must(t, err)
	_, err = cf.Write(companionBytes)
	must(t, err)
	must(t, cz.Close())
	must(t, os.WriteFile(clientZIP, cb.Bytes(), 0600))

	root := t.TempDir()
	call(t, options{target: root, source: cleanFeed, clientZIP: clientZIP, filesOnly: true, apply: true}, "", "")
	got, err := os.ReadFile(filepath.Join(root, "mods/crust_to_cosmos-0.6.6.jar"))
	must(t, err)
	if !bytes.Equal(got, companionBytes) {
		t.Fatal("online companion bytes mismatch")
	}
	if !bridgeBundled {
		for _, excluded := range []string{receiver, adapter} {
			if _, err := os.Stat(filepath.Join(root, excluded)); !os.IsNotExist(err) {
				t.Fatalf("clean beta unexpectedly installed %s", excluded)
			}
		}
	}
	// Repeat is idempotent.
	if out := call(t, options{target: root, source: cleanFeed, filesOnly: true, apply: true}, "", ""); !strings.Contains(out, "Already up to date") {
		t.Fatalf("expected idempotent repeat, got:\n%s", out)
	}

	// Upgrade from legacy bundled-companion + Bridge beta.2 to clean online 0.3.0-beta.
	legacyFeed := t.TempDir()
	fixture(t, legacyFeed, "0.2.0-beta.2")
	upgradeRoot := t.TempDir()
	call(t, options{target: upgradeRoot, source: legacyFeed, filesOnly: true, apply: true}, "", "")
	beforeBackups, err := filepath.Glob(filepath.Join(upgradeRoot, ".ctc/backup-*"))
	must(t, err)
	seen := map[string]bool{}
	for _, b := range beforeBackups {
		seen[b] = true
	}
	call(t, options{target: upgradeRoot, source: cleanFeed, clientZIP: clientZIP, filesOnly: true, apply: true}, "", "")
	if _, err := os.Stat(filepath.Join(upgradeRoot, jar)); !os.IsNotExist(err) {
		t.Fatalf("upgrade left removed file %s", jar)
	}
	if !bridgeBundled {
		for _, removed := range []string{receiver, adapter} {
			if _, err := os.Stat(filepath.Join(upgradeRoot, removed)); !os.IsNotExist(err) {
				t.Fatalf("upgrade left removed file %s", removed)
			}
		}
	}
	if _, err := os.Stat(filepath.Join(upgradeRoot, "mods/crust_to_cosmos-0.6.6.jar")); err != nil {
		t.Fatal("upgrade missing new online companion")
	}
	afterBackups, err := filepath.Glob(filepath.Join(upgradeRoot, ".ctc/backup-*"))
	must(t, err)
	var upgradeBackup string
	for _, b := range afterBackups {
		if !seen[b] {
			upgradeBackup = b
		}
	}
	if upgradeBackup == "" {
		t.Fatalf("expected new backup dir after upgrade, got %v", afterBackups)
	}
	backedList := []string{jar}
	if !bridgeBundled {
		backedList = append(backedList, receiver, adapter)
	}
	for _, backed := range backedList {
		if _, err := os.Stat(filepath.Join(upgradeBackup, backed)); err != nil {
			t.Fatalf("backup missing %s: %v", backed, err)
		}
	}

	// Bridge online feed installs receiver + adapter + online companion.
	bridgeRoot := t.TempDir()
	call(t, options{target: bridgeRoot, source: bridgeFeed, clientZIP: clientZIP, filesOnly: true, apply: true}, "", "")
	for _, need := range []string{"mods/crust_to_cosmos-0.6.6.jar", receiver, adapter} {
		if _, err := os.Stat(filepath.Join(bridgeRoot, need)); err != nil {
			t.Fatalf("bridge install missing %s: %v", need, err)
		}
	}

	// Negative manifest cases.
	badCurse, _ := onlineFixture(t, t.TempDir(), "0.3.0-beta", false)
	s := badCurse.Files["mods/crust_to_cosmos-0.6.6.jar"]
	s.Companion = true
	badCurse.Files["mods/crust_to_cosmos-0.6.6.jar"] = s
	raw, err := json.Marshal(badCurse)
	must(t, err)
	if _, err := parseManifest(raw, true); err == nil {
		t.Fatal("accepted companion=true combined with curseforge")
	}

	zeroCTC, _ := onlineFixture(t, t.TempDir(), "0.3.0-beta", false)
	delete(zeroCTC.Files, "mods/crust_to_cosmos-0.6.6.jar")
	raw, err = json.Marshal(zeroCTC)
	must(t, err)
	if _, err := parseManifest(raw, true); err == nil {
		t.Fatal("accepted target manifest with 0 crust_to_cosmos mods")
	}

	twoCTC, _ := onlineFixture(t, t.TempDir(), "0.3.0-beta", false)
	twoCTC.Files["mods/crust_to_cosmos-0.6.5.jar"] = twoCTC.Files["mods/crust_to_cosmos-0.6.6.jar"]
	raw, err = json.Marshal(twoCTC)
	must(t, err)
	if _, err := parseManifest(raw, true); err == nil {
		t.Fatal("accepted target manifest with 2 crust_to_cosmos mods")
	}
}
