// Command installerfeed is the offline author tool. It is never linked into the installer.
package main

import (
	"bytes"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"debug/buildinfo"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"runtime"

	"ctc/installer/internal/selfupdate"
)

func exclusive(path string, data []byte, mode os.FileMode) error {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_WRONLY|os.O_EXCL, mode)
	if err != nil {
		return err
	}
	_, err = f.Write(data)
	if err == nil {
		err = f.Sync()
	}
	return errors.Join(err, f.Close())
}

func createKey(path string) error {
	pub, private, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		return err
	}
	defer clear(private)
	seed := private.Seed()
	defer clear(seed)
	if err := exclusive(path, seed, 0600); err != nil {
		return err
	}
	fmt.Printf("Pin this public key in selfupdate.PublicKey: %x\n", pub)
	return nil
}

func read(path string, max int64, secret bool) ([]byte, error) {
	st, err := os.Lstat(path)
	if err != nil {
		return nil, err
	}
	if !st.Mode().IsRegular() || st.Size() <= 0 || st.Size() > max {
		return nil, fmt.Errorf("not a regular file of the expected size: %s", filepath.Base(path))
	}
	if secret && runtime.GOOS != "windows" && st.Mode().Perm()&0077 != 0 {
		return nil, errors.New("signing seed must be private (chmod 600)")
	}
	return os.ReadFile(path)
}

func sign(path string, raw []byte, public string) ([]byte, error) {
	seed, err := read(path, ed25519.SeedSize, true)
	if err != nil {
		return nil, err
	}
	defer clear(seed)
	if len(seed) != ed25519.SeedSize {
		return nil, errors.New("invalid signing seed size")
	}
	key := ed25519.NewKeyFromSeed(seed)
	defer clear(key)
	if hex.EncodeToString(key.Public().(ed25519.PublicKey)) != public {
		return nil, errors.New("key does not match the pinned installer public key")
	}
	return ed25519.Sign(key, raw), nil
}

func binary(path, target, version, public string) ([]byte, selfupdate.Asset, error) {
	b, err := read(path, 128<<20, false)
	if err != nil {
		return nil, selfupdate.Asset{}, err
	}
	info, err := buildinfo.Read(bytes.NewReader(b))
	if err != nil {
		return nil, selfupdate.Asset{}, err
	}
	settings := map[string]string{}
	for _, s := range info.Settings {
		settings[s.Key] = s.Value
	}
	if info.Path != "ctc/installer" || settings["GOOS"] != target || settings["GOARCH"] != "amd64" ||
		!bytes.Contains(b, []byte("CTC Server Installer "+version+" "+target+" amd64")) ||
		!bytes.Contains(b, []byte(public)) || !bytes.Contains(b, []byte(selfupdate.Source)) {
		return nil, selfupdate.Asset{}, fmt.Errorf("wrong installer, platform, version, source or public key in %s", filepath.Base(path))
	}
	return b, selfupdate.Asset{Size: int64(len(b)), SHA256: fmt.Sprintf("%x", sha256.Sum256(b))}, nil
}

func verify(dir, public string) error {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return err
	}
	if len(entries) != 4 {
		return errors.New("expected exactly four public files")
	}
	raw, err := read(filepath.Join(dir, "latest.json"), 64<<10, false)
	if err != nil {
		return err
	}
	sig, err := read(filepath.Join(dir, "latest.json.sig"), ed25519.SignatureSize, false)
	if err != nil {
		return err
	}
	m, err := selfupdate.Verify(raw, sig, public)
	if err != nil {
		return err
	}
	for i, name := range selfupdate.Filenames() {
		_, asset, err := binary(filepath.Join(dir, name), []string{"windows", "linux"}[i], m.Version, public)
		if err != nil {
			return err
		}
		if asset != m.Files[name] {
			return fmt.Errorf("size or SHA-256 mismatch for %s", name)
		}
		fmt.Printf("OK %s %d %s\n", name, asset.Size, asset.SHA256)
	}
	fmt.Printf("Verified installer %s, Ed25519 signature and both assets.\n", m.Version)
	return nil
}

func build(input, output, key string, changes []string) error {
	m := selfupdate.Manifest{Format: 1, Version: selfupdate.Current, Changes: changes, Files: make(map[string]selfupdate.Asset)}
	files := make(map[string][]byte)
	for i, name := range selfupdate.Filenames() {
		b, a, err := binary(filepath.Join(input, name), []string{"windows", "linux"}[i], m.Version, selfupdate.PublicKey)
		if err != nil {
			return err
		}
		files[name], m.Files[name] = b, a
	}
	raw, err := json.MarshalIndent(m, "", "  ")
	if err != nil {
		return err
	}
	raw = append(raw, '\n')
	sig, err := sign(key, raw, selfupdate.PublicKey)
	if err != nil {
		return err
	}
	if _, err = selfupdate.Verify(raw, sig, selfupdate.PublicKey); err != nil {
		return err
	}
	if err = os.Mkdir(output, 0755); err != nil {
		return err
	}
	for _, name := range selfupdate.Filenames() {
		if err = exclusive(filepath.Join(output, name), files[name], 0755); err != nil {
			return err
		}
	}
	if err = exclusive(filepath.Join(output, "latest.json"), raw, 0644); err != nil {
		return err
	}
	if err = exclusive(filepath.Join(output, "latest.json.sig"), sig, 0644); err != nil {
		return err
	}
	return verify(output, selfupdate.PublicKey)
}

func run() error {
	initPath := flag.String("init-key", "", "create a new signing seed once in an existing private directory")
	check := flag.String("verify", "", "offline verification of a four-file feed directory")
	key := flag.String("key", "", "path to the offline Ed25519 signing seed")
	source := flag.String("input", "", "build_installer.py output directory")
	dest := flag.String("write", "", "create a new four-file installer feed directory")
	var notes []string
	flag.Func("note", "release note in English (repeatable)", func(s string) error { notes = append(notes, s); return nil })
	flag.Parse()
	if flag.NArg() == 0 {
		switch {
		case *initPath != "" && flag.NFlag() == 1:
			return createKey(*initPath)
		case *check != "" && flag.NFlag() == 1:
			return verify(*check, selfupdate.PublicKey)
		case *key != "" && *source != "" && *dest != "" && len(notes) > 0 && flag.NFlag() == 4:
			return build(*source, *dest, *key, notes)
		}
	}
	flag.Usage()
	return errors.New("choose exactly one of -init-key, -verify or -key with -input, -write and -note")
}
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "Error:", err)
		os.Exit(1)
	}
}
