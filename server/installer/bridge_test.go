//go:build bridge

package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"ctc/installer/internal/selfupdate"
)

func TestEmbeddedBridgeInstallRepairAndGuard(t *testing.T) {
	if !bridgeBundled {
		t.Fatal("expected bridgeBundled=true with -tags bridge")
	}
	feed := t.TempDir()
	cleanManifest, companionBytes := onlineFixture(t, feed, "0.3.0-beta", false)
	if _, hasR := cleanManifest.Files[receiver]; hasR {
		t.Fatal("fixture unexpectedly had receiver")
	}
	raw, err := os.ReadFile(filepath.Join(feed, manifestName))
	must(t, err)
	aug, augRaw, err := applyEmbeddedBridge(cleanManifest, raw)
	must(t, err)
	if _, ok := aug.Files[receiver]; !ok {
		t.Fatal("missing augmented receiver")
	}
	if _, ok := aug.Files[adapter]; !ok {
		t.Fatal("missing augmented adapter")
	}
	if ctc := aug.Files["mods/crust_to_cosmos-0.6.6.jar"]; ctc.Curse == nil || ctc.Curse.Project != 1918850 || ctc.Curse.File != 10741410 {
		t.Fatalf("lost companion curseforge metadata: %+v", ctc)
	}
	if _, err := parseManifest(augRaw, true); err != nil {
		t.Fatalf("augmented manifest invalid: %v", err)
	}

	// Build minimal Client-Full ZIP with online companion.
	clientZIP := filepath.Join(t.TempDir(), "Client-Full.zip")
	var cb bytes.Buffer
	cz := zip.NewWriter(&cb)
	cf, err := cz.Create("overrides/mods/crust_to_cosmos-0.6.6.jar")
	must(t, err)
	_, err = cf.Write(companionBytes)
	must(t, err)
	must(t, cz.Close())
	must(t, os.WriteFile(clientZIP, cb.Bytes(), 0600))

	// Install from clean 2-file feed: Bridge files must come from embedded binary.
	root := t.TempDir()
	call(t, options{target: root, source: feed, clientZIP: clientZIP, filesOnly: true, apply: true}, "", "")
	rx, ad := embeddedBridge()
	gotRX, err := os.ReadFile(filepath.Join(root, receiver))
	must(t, err)
	gotAD, err := os.ReadFile(filepath.Join(root, adapter))
	must(t, err)
	if !bytes.Equal(gotRX, rx) || !bytes.Equal(gotAD, ad) {
		t.Fatal("installed Bridge files differ from embedded bytes")
	}
	if out := call(t, options{target: root, source: feed, filesOnly: true, apply: true}, "", ""); !strings.Contains(out, "Already up to date") {
		t.Fatalf("expected idempotent repeat, got:\n%s", out)
	}

	// Repair missing receiver purely from embedded bytes.
	must(t, os.Remove(filepath.Join(root, receiver)))
	if out := call(t, options{target: root, source: feed, filesOnly: true, apply: true}, "", ""); !strings.Contains(out, "REPAIR") {
		t.Fatalf("expected REPAIR, got:\n%s", out)
	}
	gotRX, err = os.ReadFile(filepath.Join(root, receiver))
	must(t, err)
	if !bytes.Equal(gotRX, rx) {
		t.Fatal("repaired receiver differs from embedded bytes")
	}

	// Bridge edition refuses selfupdate from installer-stable.
	var out bytes.Buffer
	u := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader("y\n"))}
	err = u.updateInstaller(t.Context(), func(context.Context, time.Duration) (selfupdate.Manifest, error) {
		t.Fatal("bridge edition must not check installer-stable")
		return selfupdate.Manifest{}, nil
	}, func(context.Context, selfupdate.Manifest) error {
		t.Fatal("bridge edition must not apply installer-stable update")
		return nil
	})
	must(t, err)
	requireText(t, out.String(), "Bridge edition", "distributed separately")
	// Stable target is untouched by applyEmbeddedBridge.
	stable, _ := onlineFixture(t, t.TempDir(), "0.3.0", false)
	stableRaw, err := json.Marshal(stable)
	must(t, err)
	outM, outRaw, err := applyEmbeddedBridge(stable, stableRaw)
	must(t, err)
	if _, ok := outM.Files[receiver]; ok || !bytes.Equal(outRaw, stableRaw) {
		t.Fatal("stable release unexpectedly received embedded Bridge files")
	}
}
