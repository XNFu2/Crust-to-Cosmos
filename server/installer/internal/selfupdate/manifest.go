// Package selfupdate checks and stages signed installer releases.
package selfupdate

import (
	"bytes"
	"crypto/ed25519"
	"encoding/hex"
	"encoding/json"
	"errors"
	"runtime"
	"slices"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

const (
	Current           = "1.3.4"
	PublicKey         = "0856356e7c529f986fc9efd0e031564fb9191fcbc2ad9735422a9dc539bbfd6c"
	Source            = "https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable"
	BridgeSource      = "https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-bridge"
	windowsName       = "CTC-Server-Installer-Windows-x64.exe"
	linuxName         = "CTC-Server-Installer-Linux-x64"
	bridgeWindowsName = "CTC-Server-Installer-Bridge-Windows-x64.exe"
	bridgeLinuxName   = "CTC-Server-Installer-Bridge-Linux-x64"
	maxManifest       = 64 << 10
	maxAsset          = 128 << 20
)

type Channel struct {
	ID, Name, Source, WindowsName, LinuxName, VersionSuffix string
}

var (
	Stable = Channel{
		ID:          "stable",
		Name:        "Standard",
		Source:      Source,
		WindowsName: windowsName,
		LinuxName:   linuxName,
	}
	Bridge = Channel{
		ID:            "bridge",
		Name:          "Bridge",
		Source:        BridgeSource,
		WindowsName:   bridgeWindowsName,
		LinuxName:     bridgeLinuxName,
		VersionSuffix: "-bridge",
	}
)

// Filenames returns the complete release set for this channel, independent of host.
func (c Channel) Filenames() [2]string { return [2]string{c.WindowsName, c.LinuxName} }

func (c Channel) Filename() string {
	if runtime.GOARCH == "amd64" {
		switch runtime.GOOS {
		case "windows":
			return c.WindowsName
		case "linux":
			return c.LinuxName
		}
	}
	return ""
}

func (c Channel) ExpectedVersion(v string) string { return v + c.VersionSuffix }

// Filenames returns the complete release set, independent of the build host.
func Filenames() [2]string { return Stable.Filenames() }

func Filename() string { return Stable.Filename() }

type Asset struct {
	Size   int64  `json:"size"`
	SHA256 string `json:"sha256"`
}
type Manifest struct {
	Format  int              `json:"format"`
	Version string           `json:"version"`
	Changes []string         `json:"changes"`
	Files   map[string]Asset `json:"files"`
}

func version(s string) ([3]uint64, error) {
	var v [3]uint64
	parts := strings.Split(s, ".")
	if len(parts) != 3 {
		return v, errors.New("invalid installer version")
	}
	for i, p := range parts {
		n, err := strconv.ParseUint(p, 10, 64)
		if err != nil || strconv.FormatUint(n, 10) != p {
			return v, errors.New("invalid installer version")
		}
		v[i] = n
	}
	return v, nil
}

func hex32(s string) bool {
	if len(s) != 64 || strings.ToLower(s) != s {
		return false
	}
	_, err := hex.DecodeString(s)
	return err == nil
}

func (m Manifest) validateFor(ch Channel) error {
	if m.Format != 1 || len(m.Files) != 2 {
		return errors.New("invalid release format or file list")
	}
	if _, err := version(m.Version); err != nil {
		return err
	}
	if len(m.Changes) < 1 || len(m.Changes) > 64 {
		return errors.New("invalid release note count")
	}
	for _, line := range m.Changes {
		if len(line) > 1024 || strings.TrimSpace(line) == "" || strings.IndexFunc(line, func(r rune) bool {
			return r == utf8.RuneError || unicode.IsControl(r) || unicode.In(r, unicode.Cf, unicode.Zl, unicode.Zp)
		}) >= 0 {
			return errors.New("invalid release note")
		}
	}
	for _, name := range ch.Filenames() {
		a := m.Files[name]
		if a.Size <= 0 || a.Size > maxAsset || !hex32(a.SHA256) {
			return errors.New("invalid installer asset")
		}
	}
	return nil
}

// Reject duplicate and case-aliased keys that encoding/json normally merges.
// The only nested objects are files and the two asset descriptions.
func uniqueKeysFor(d *json.Decoder, depth int, ch Channel) bool {
	fields := [][]string{{"format", "version", "changes", "files"}, {ch.WindowsName, ch.LinuxName}, {"size", "sha256"}}
	t, err := d.Token()
	if err != nil || t != json.Delim('{') || depth >= len(fields) {
		return false
	}
	seen := map[string]bool{}
	for d.More() {
		t, err = d.Token()
		key, ok := t.(string)
		if err != nil || !ok || seen[key] || !slices.Contains(fields[depth], key) {
			return false
		}
		seen[key] = true
		if key == "files" || depth == 1 {
			if !uniqueKeysFor(d, depth+1, ch) {
				return false
			}
		} else {
			var value json.RawMessage
			if d.Decode(&value) != nil {
				return false
			}
		}
	}
	t, err = d.Token()
	return err == nil && t == json.Delim('}') && len(seen) == len(fields[depth])
}

func VerifyChannel(raw, sig []byte, keyHex string, ch Channel) (Manifest, error) {
	if len(raw) > maxManifest || len(sig) != ed25519.SignatureSize || !hex32(keyHex) {
		return Manifest{}, errors.New("invalid release metadata size or public key")
	}
	key, _ := hex.DecodeString(keyHex)
	if !ed25519.Verify(key, raw, sig) {
		return Manifest{}, errors.New("release signature verification failed")
	}
	var m Manifest
	d := json.NewDecoder(bytes.NewReader(raw))
	if !utf8.Valid(raw) || !uniqueKeysFor(d, 0, ch) || json.Unmarshal(raw, &m) != nil {
		return Manifest{}, errors.New("invalid release JSON")
	}
	if err := m.validateFor(ch); err != nil {
		return Manifest{}, err
	}
	return m, nil
}

func Verify(raw, sig []byte, keyHex string) (Manifest, error) {
	return VerifyChannel(raw, sig, keyHex, Stable)
}
