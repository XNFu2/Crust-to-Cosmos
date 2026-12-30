package main

import (
	"crypto/ed25519"
	"ctc/installer/internal/selfupdate"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"
)

func TestKeyCreationAndSignature(t *testing.T) {
	path := filepath.Join(t.TempDir(), "test-seed")
	if err := createKey(path); err != nil {
		t.Fatal(err)
	}
	if err := createKey(path); err == nil {
		t.Fatal("overwrote key")
	}
	seed, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	pub := ed25519.NewKeyFromSeed(seed).Public().(ed25519.PublicKey)
	raw := []byte("signed bytes")
	sig, err := sign(path, raw, hex.EncodeToString(pub))
	if err != nil || !ed25519.Verify(pub, raw, sig) {
		t.Fatal(err)
	}
	if _, err := sign(path, raw, selfupdate.PublicKey); err == nil {
		t.Fatal("accepted another key")
	}
	if err := verify(filepath.Dir(path), selfupdate.PublicKey); err == nil {
		t.Fatal("wrong inventory")
	}
}
