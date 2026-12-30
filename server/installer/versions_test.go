package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const (
	first  = "0.2.0-beta.1"
	second = "0.2.0-beta.2"
	tenth  = "0.2.0-beta.10"
)

func writeList(t *testing.T, feed string, list []packRelease) {
	t.Helper()
	raw, err := json.Marshal(versionIndex{Format: 1, Versions: list})
	must(t, err)
	set(t, feed, versionsName, raw)
}

func versionFeed(t *testing.T, ids ...string) (string, []packRelease) {
	t.Helper()
	feed := t.TempDir()
	var list []packRelease
	for _, v := range ids {
		dir := filepath.Join(feed, "versions", v)
		fixture(t, dir, v)
		raw, err := os.ReadFile(filepath.Join(dir, manifestName))
		must(t, err)
		list = append(list, packRelease{Version: v, SHA256: digest(raw)})
	}
	writeList(t, feed, list)
	return feed, list
}

func assertInstalled(t *testing.T, root, want string) {
	t.Helper()
	old, _, err := previous(root, options{})
	must(t, err)
	if old.Version != want {
		t.Fatalf("installed %q, want %q", old.Version, want)
	}
}

func TestVersionMenuInstallUpdateAndRepair(t *testing.T) {
	feed, _ := versionFeed(t, first, tenth, second)
	root := t.TempDir()
	o := options{source: feed, filesOnly: true}
	out := menuInput(t, root, "", "v\n0\n3\nb\nv\n\nq\n", o)
	requireText(t, out, "Choose pack version", tenth+"  /  Latest", "Choose a number", "Review changes", "Closed.")
	if entries, err := os.ReadDir(root); err != nil || len(entries) > 0 {
		t.Fatalf("cancel changed folder: %v %v", entries, err)
	}
	menuInput(t, root, "", "V\n3\nY\n", o)
	assertInstalled(t, root, first)
	out = menuInput(t, root, "", "v\n2\ny\n", o)
	requireText(t, out, second+"  /  Update", first+"  /  Repair")
	assertInstalled(t, root, second)
	out = menuInput(t, root, "", "V\n3\nB\nQ\n", o)
	requireText(t, out, "Downgrades", first+"  /  Unavailable", "Choose the installed version")
	assertInstalled(t, root, second)
	must(t, os.Remove(filepath.Join(root, jar)))
	menuInput(t, root, "", "V\n2\nY\n", o)
	if _, err := os.Stat(filepath.Join(root, jar)); err != nil {
		t.Fatal(err)
	}
	assertInstalled(t, root, second)
}

func TestUnnumberedBetaUpgrade(t *testing.T) {
	const next = "0.3.0-beta"
	feed, _ := versionFeed(t, second, next, first)
	src, err := parseSource(feed)
	must(t, err)
	list, err := src.versions(t.Context())
	must(t, err)
	if len(list) != 3 || list[0].Version != next || blockedRelease(next, second) ||
		!blockedRelease(second, next) || !blockedRelease("0.3.0", next) ||
		!older(next, next+".0") || !older(next+".9", "0.3.0") || canonicalVersion(next+".") {
		t.Fatal("incorrect Beta version ordering, format or channel")
	}
	root := t.TempDir()
	req := options{target: root, source: feed, filesOnly: true, apply: true}
	req.pick.Version = second
	call(t, req, "", "")
	assertInstalled(t, root, second)
	req.pick.Version = next
	call(t, req, "", "")
	assertInstalled(t, root, next)

	m := fixture(t, t.TempDir(), next)
	delete(m.Files, adapter)
	delete(m.Files, receiver)
	raw, err := json.Marshal(m)
	must(t, err)
	if _, err := parseManifest(raw, true); err != nil {
		t.Fatalf("rejected clean unnumbered beta without Data and adapter: %v", err)
	}
	for _, partial := range []string{adapter, receiver} {
		bad := fixture(t, t.TempDir(), next)
		delete(bad.Files, partial)
		raw, err := json.Marshal(bad)
		must(t, err)
		if _, err := parseManifest(raw, true); err == nil {
			t.Fatalf("accepted beta missing only %s", partial)
		}
	}
	stable := fixture(t, t.TempDir(), next)
	stable.Version = "0.3.0"
	raw, err = json.Marshal(stable)
	must(t, err)
	if _, err := parseManifest(raw, true); err == nil {
		t.Fatal("accepted stable release with Data and adapter")
	}
}

func TestVersionMenuPaging(t *testing.T) {
	var ids []string
	for i := 1; i <= 8; i++ {
		ids = append(ids, fmt.Sprintf("0.2.0-beta.%d", i))
	}
	feed, _ := versionFeed(t, ids...)
	root := t.TempDir()
	out := menuInput(t, root, "", "V\n7\nN\nP\nN\n8\nY\n", options{source: feed, filesOnly: true})
	requireText(t, out, "Next page", "Previous page", "Choose a number")
	assertInstalled(t, root, first)
}

func TestSelectedHTTPSKeepsChannel(t *testing.T) {
	feed, _ := versionFeed(t, first, second)
	fixture(t, feed, second)
	server := httptest.NewTLSServer(http.FileServer(http.Dir(feed)))
	defer server.Close()
	transport := http.DefaultTransport
	http.DefaultTransport = server.Client().Transport
	defer func() { http.DefaultTransport = transport }()
	root := t.TempDir()
	o, err := parse([]string{"--target", root, "--source", server.URL, "--save-source", "--apply", "--pack-version", first, "--files-only"})
	must(t, err)
	call(t, o, "", "")
	assertInstalled(t, root, first)
	saved, err := existingSource(root)
	must(t, err)
	if saved != server.URL {
		t.Fatalf("saved %q", saved)
	}
	call(t, options{target: root, filesOnly: true, apply: true}, "", "")
	assertInstalled(t, root, second)
	call(t, o, "", "downgrade blocked")
	assertInstalled(t, root, second)
	if _, err := parse([]string{"--recover", "--pack-version", second, "--target", root}); err == nil {
		t.Fatal("recovery with version")
	}
}

func TestPinnedManifestAndExplicitFailures(t *testing.T) {
	feed, list := versionFeed(t, first, second)
	root := filepath.Join(t.TempDir(), "absent")
	req := options{target: root, source: feed, apply: true, filesOnly: true}
	req.pick.Version = "0.2.0-beta.3"
	call(t, req, "", "not listed")
	req.pick.Version = "../invalid"
	call(t, req, "", "invalid pack version")
	req.pick.Version = first
	req.expect = second
	call(t, req, "", "expected "+second)
	req.expect = ""
	raw, err := os.ReadFile(filepath.Join(feed, "versions", second, manifestName))
	must(t, err)
	set(t, feed, "versions/"+first+"/"+manifestName, raw)
	req.pick = list[0]
	list[0].SHA256 = digest(raw)
	writeList(t, feed, list)
	call(t, req, "", "checksum mismatch")
	req.pick.SHA256 = ""
	call(t, req, "", "selected "+first+", found "+second)
	set(t, feed, "fixed.zip", nil)
	req.source = filepath.Join(feed, "fixed.zip")
	call(t, req, "", "ZIP already specifies")
	if _, err := os.Stat(root); !os.IsNotExist(err) {
		t.Fatal("failed selection wrote files")
	}
}

func TestInvalidLists(t *testing.T) {
	feed, list := versionFeed(t, first, second)
	s, err := parseSource(feed)
	must(t, err)
	hash := list[0].SHA256
	for _, v := range [][]packRelease{
		{}, {list[0], list[0]}, {list[0], {Version: "0.2.0", SHA256: hash}},
		{{Version: first, SHA256: "BAD"}}, {{Version: "0.2.0-beta.01", SHA256: hash}},
		{{Version: "../x", SHA256: hash}}, make([]packRelease, 513),
	} {
		writeList(t, feed, v)
		if _, err := s.versions(t.Context()); err == nil {
			t.Error("unsafe list accepted")
		}
	}
	for _, bad := range []string{`{"format":1,"FORMAT":2}`, `{"format":2,"versions":[]}`, `{}{}`, strings.Repeat("x", 129<<10)} {
		set(t, feed, versionsName, []byte(bad))
		if _, err := s.versions(t.Context()); err == nil {
			t.Error("invalid list accepted")
		}
	}
}

func TestMenuLegacySourceAndResume(t *testing.T) {
	feed, root := t.TempDir(), t.TempDir()
	fixture(t, feed, second)
	set(t, root, ".ctc/installer.lock", nil)
	must(t, os.MkdirAll(filepath.Join(root, ".ctc/downloads"), 0700))
	out := menuInput(t, root, "", "V\nR\nN\n", options{source: feed, filesOnly: true})
	requireText(t, out, "Resume installation", "Version list unavailable", "Review changes", "Cancelled")
	t.Chdir(root)
	out = call(t, options{interactive: true, filesOnly: true}, "\n"+feed+"\nN\n", "")
	requireText(t, out, "Server folder ["+root+"]", "Cancelled")
	if _, err := os.Stat(filepath.Join(root, "CTC-Server")); !os.IsNotExist(err) {
		t.Fatal("nested server created")
	}
}

func TestVersionArchiveSymlinkRejected(t *testing.T) {
	feed, list := versionFeed(t, first)
	catalog := t.TempDir()
	writeList(t, catalog, list)
	if err := os.Symlink(filepath.Join(feed, "versions"), filepath.Join(catalog, "versions")); err != nil {
		t.Skip(err)
	}
	call(t, options{target: t.TempDir(), source: catalog, pick: packRelease{Version: first}}, "", "unsafe")
}

func TestExplicitSelectionAndSourceConflict(t *testing.T) {
	root := t.TempDir()
	if _, err := parse([]string{"--target", root, "--pack-version=", "--apply"}); err == nil {
		t.Fatal("empty explicit version silently chose latest")
	}
	feed, _ := versionFeed(t, first, second)
	set(t, root, sourceFile, []byte(t.TempDir()+"\n"))
	call(t, options{target: root, source: feed, save: true, apply: true, filesOnly: true, pick: packRelease{Version: first}}, "", "source.txt differs")
	assertInstalled(t, root, "")
	if _, err := os.Lstat(filepath.Join(root, jar)); !os.IsNotExist(err) {
		t.Error("source conflict applied pack files")
	}
}
