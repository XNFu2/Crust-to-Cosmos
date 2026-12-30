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
