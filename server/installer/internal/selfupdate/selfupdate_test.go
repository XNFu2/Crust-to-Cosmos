package selfupdate

import (
	"crypto/ed25519"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"strings"
	"testing"
)

func TestVerifyChannelAndRejectTampering(t *testing.T) {
	pub, priv, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	pubHex := hex.EncodeToString(pub)
	h := strings.Repeat("a", 64)
	m := Manifest{
		Format:  1,
		Version: "2.0.0",
		Changes: []string{"Clean v2 refactor"},
		Files: map[string]Asset{
			Stable.WindowsName: {Size: 100, SHA256: h},
			Stable.LinuxName:   {Size: 100, SHA256: h},
		},
	}
	raw, _ := json.Marshal(m)
	sig := ed25519.Sign(priv, raw)

	got, err := VerifyChannel(raw, sig, pubHex, Stable)
	if err != nil {
		t.Fatalf("VerifyChannel failed: %v", err)
	}
	if got.Version != "2.0.0" {
		t.Fatalf("unexpected version: %q", got.Version)
	}

	// Wrong channel rejected.
	if _, err := VerifyChannel(raw, sig, pubHex, Bridge); err == nil {
		t.Fatal("expected channel mismatch error")
	}

	// Tampered signature rejected.
	badSig := append([]byte(nil), sig...)
	badSig[0] ^= 0xff
	if _, err := VerifyChannel(raw, badSig, pubHex, Stable); err == nil {
		t.Fatal("expected signature verification failure")
	}
}
