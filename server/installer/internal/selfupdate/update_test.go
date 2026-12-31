package selfupdate

import (
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func fixture(t *testing.T) (Manifest, []byte, string, ed25519.PrivateKey) {
	t.Helper()
	pub, priv, err := ed25519.GenerateKey(nil)
	if err != nil {
		t.Fatal(err)
	}
	asset := Asset{3, fmt.Sprintf("%x", sha256.Sum256([]byte("abc")))}
	m := Manifest{1, "1.10.0", []string{"修复下载"}, map[string]Asset{windowsName: asset, linuxName: asset}}
	raw, err := json.Marshal(m)
	if err != nil {
		t.Fatal(err)
	}
	return m, raw, hex.EncodeToString(pub), priv
}

func TestVerify(t *testing.T) {
	_, raw, key, priv := fixture(t)
	sig := ed25519.Sign(priv, raw)
	if _, err := Verify(raw, sig, key); err != nil {
		t.Fatal(err)
	}
	if _, err := Verify(append(raw, ' '), sig, key); err == nil {
		t.Fatal("accepted modified bytes")
	}
	if _, err := Verify(raw, sig[:63], key); err == nil {
		t.Fatal("accepted truncated signature")
	}
	if _, err := Verify(raw, sig, strings.Repeat("A", 64)); err == nil {
		t.Fatal("accepted uppercase key")
	}
	for _, pair := range [][2]string{
		{"1.10.0", "01.10.0"}, {"1.10.0", "1.0"}, {"1.10.0", "1.1.2-beta"}, {"1.10.0", "1.2.18446744073709551616"},
		{"修复下载", "bad\\u001b"}, {"修复下载", "bad\\u202e"}, {"修复下载", strings.Repeat("x", 1025)},
		{windowsName, "other"}, {"\"size\":3", "\"size\":0"}, {"\"size\":3", "\"size\":134217729"},
		{"\"format\":1", "\"format\":2"}, {"\"format\":1", "\"format\":1,\"format\":1"}, {"format", "Format"},
		{"sha256\":\"", "sha256\":\"Z"}, {"修复下载", strings.Repeat("x", maxManifest)},
	} {
		bad := []byte(strings.Replace(string(raw), pair[0], pair[1], 1))
		if _, err := Verify(bad, ed25519.Sign(priv, bad), key); err == nil {
			t.Errorf("accepted invalid %s", pair[0])
		}
	}
}

func localTLS(t *testing.T, h http.HandlerFunc) string {
	t.Helper()
	s := httptest.NewTLSServer(h)
	prev := client.Transport
	client.Transport = s.Client().Transport
	t.Cleanup(func() { client.Transport = prev; s.Close() })
	return s.URL
}

func TestCheck(t *testing.T) {
	_, raw, key, priv := fixture(t)
	sig := ed25519.Sign(priv, raw)
	var count atomic.Int32
	both := make(chan struct{})
	base := localTLS(t, func(w http.ResponseWriter, r *http.Request) {
		if count.Add(1) == 2 {
			close(both)
		}
		select {
		case <-both:
		case <-r.Context().Done():
			return
		}
		switch r.URL.Path {
		case "/branch/latest.json":
			w.Write(raw)
		case "/branch/latest.json.sig":
			w.Write(sig)
		default:
			http.NotFound(w, r)
		}
	}) + "/branch"
	ctx, cancel := context.WithTimeout(t.Context(), 5*time.Second)
	defer cancel()
	for _, v := range []string{"1.9.99", "1.10.0"} {
		m, err := Check(ctx, base, key, v)
		if err != nil || m.Version != "1.10.0" {
			t.Fatalf("%s: %v", v, err)
		}
	}
	if _, err := Check(ctx, base, key, "1.11.0"); err == nil {
		t.Fatal("accepted downgrade")
	}
	if count.Load() != 6 {
		t.Fatal(count.Load())
	}
}

func TestLimits(t *testing.T) {
	_, _, key, _ := fixture(t)
	var redirects atomic.Int32
	base := localTLS(t, func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/wait/latest.json", "/wait/latest.json.sig":
			<-r.Context().Done()
		case "/redirect/latest.json", "/redirect/latest.json.sig":
			http.Redirect(w, r, "/other", 302)
		case "/other":
			redirects.Add(1)
		default:
			w.(http.Flusher).Flush()
			w.Write(make([]byte, maxManifest+1))
		}
	})
	for _, u := range []string{"http://localhost", base + "/redirect", base + "/big", base + "?query"} {
		if _, err := Check(t.Context(), u, key, "1.0.0"); err == nil {
			t.Fatal(u)
		}
	}
	if redirects.Load() != 0 {
		t.Fatal("redirect followed")
	}
	ctx, cancel := context.WithTimeout(t.Context(), 150*time.Millisecond)
	defer cancel()
	if _, err := Check(ctx, base+"/wait", key, "1.0.0"); !errors.Is(err, context.DeadlineExceeded) {
		t.Fatal(err)
	}
}

func TestDownload(t *testing.T) {
	if Filename() == "" {
		t.Skip("unsupported platform")
	}
	m, _, _, _ := fixture(t)
	base := localTLS(t, func(w http.ResponseWriter, r *http.Request) {
		if !strings.HasSuffix(r.URL.Path, "/"+Filename()) {
			http.NotFound(w, r)
			return
		}
		w.(http.Flusher).Flush()
		fmt.Fprint(w, strings.Split(r.URL.Path, "/")[1])
	})
	dir := t.TempDir()
	for _, body := range []string{"ab", "abcd", "bad"} {
		if _, err := Download(t.Context(), base+"/"+body, m, dir); err == nil {
			t.Fatal(body)
		}
		if entries, err := os.ReadDir(dir); err != nil || len(entries) != 0 {
			t.Fatal(entries, err)
		}
	}
	path, err := Download(t.Context(), base+"/abc", m, dir)
	if err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(path)
	if err != nil || string(b) != "abc" || filepath.Dir(path) != dir || !strings.HasPrefix(filepath.Base(path), ".ctc-update-") {
		t.Fatal(path, err)
	}
}

func TestBridgeChannelIsolationAndSameVersionSwitch(t *testing.T) {
	if Bridge.Filename() == "" {
		t.Skip("unsupported platform")
	}
	pub, priv, err := ed25519.GenerateKey(nil)
	if err != nil {
		t.Fatal(err)
	}
	key := hex.EncodeToString(pub)
	asset := Asset{3, fmt.Sprintf("%x", sha256.Sum256([]byte("brg")))}
	bm := Manifest{1, "1.3.4", []string{"Bridge update"}, map[string]Asset{bridgeWindowsName: asset, bridgeLinuxName: asset}}
	bRaw, err := json.Marshal(bm)
	if err != nil {
		t.Fatal(err)
	}
	bSig := ed25519.Sign(priv, bRaw)
	sm := Manifest{1, "1.3.4", []string{"Standard update"}, map[string]Asset{windowsName: asset, linuxName: asset}}
	sRaw, err := json.Marshal(sm)
	if err != nil {
		t.Fatal(err)
	}
	sSig := ed25519.Sign(priv, sRaw)

	if _, err := VerifyChannel(bRaw, bSig, key, Bridge); err != nil {
		t.Fatalf("bridge manifest rejected on bridge channel: %v", err)
	}
	if _, err := VerifyChannel(bRaw, bSig, key, Stable); err == nil {
		t.Fatal("bridge manifest accepted on stable channel")
	}
	if _, err := VerifyChannel(sRaw, sSig, key, Bridge); err == nil {
		t.Fatal("stable manifest accepted on bridge channel")
	}

	base := localTLS(t, func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/bridge/latest.json":
			w.Write(bRaw)
		case "/bridge/latest.json.sig":
			w.Write(bSig)
		case "/bridge/" + Bridge.Filename():
			fmt.Fprint(w, "brg")
		default:
			http.NotFound(w, r)
		}
	})
	m, err := CheckChannel(t.Context(), base+"/bridge", key, "1.3.4", Bridge)
	if err != nil || m.Version != "1.3.4" {
		t.Fatalf("same-version switch check failed: %v %+v", err, m)
	}
	if _, err := CheckChannel(t.Context(), base+"/bridge", key, "1.3.5", Bridge); err == nil {
		t.Fatal("accepted downgrade on bridge channel")
	}
	path, err := DownloadChannel(t.Context(), base+"/bridge", m, t.TempDir(), Bridge)
	if err != nil {
		t.Fatalf("bridge download failed: %v", err)
	}
	got, err := os.ReadFile(path)
	if err != nil || string(got) != "brg" {
		t.Fatalf("bridge download content mismatch: %q %v", got, err)
	}
}
