package syncer

import (
	"bytes"
	"os"
	"path/filepath"
	"regexp"
	"strings"

	"ctc/installer/internal/manifest"
)

const (
	DefaultServerPropsPath = "configureddefaults/server.properties"
	vanillaDefaultMotd     = "A Minecraft Server"
)

var motdLine = regexp.MustCompile(`(?m)^([ \t]*motd[ \t]*=[ \t]*)([^\r\n]*)(\r?)$`)

type MotdEdit struct {
	Target     string
	BeforeHash string
	AfterHash  string
	Data       []byte
}

func MotdValue(version string) string {
	return "Crust-to-Cosmos-" + version + "-Server"
}

// ExtractMotd returns the value of the last motd= line in a properties file.
func ExtractMotd(data []byte) (string, bool) {
	matches := motdLine.FindAllSubmatchIndex(data, -1)
	if len(matches) == 0 {
		return "", false
	}
	last := matches[len(matches)-1]
	return strings.TrimSpace(string(data[last[4]:last[5]])), true
}

func isManagedMotd(current string) bool {
	return current == vanillaDefaultMotd ||
		strings.HasPrefix(current, "Crust-to-Cosmos") ||
		strings.HasPrefix(current, "Crust to Cosmos")
}

// RewriteMotd replaces only the last motd property value when it matches the pack name prefix
// ("Crust-to-Cosmos" / "Crust to Cosmos") or Minecraft's vanilla default ("A Minecraft Server").
// Every other byte, comment, and line ending is preserved.
func RewriteMotd(data []byte, targetMotd string) ([]byte, bool) {
	if targetMotd == "" {
		return data, false
	}
	target := []byte(targetMotd)
	matches := motdLine.FindAllSubmatchIndex(data, -1)
	if len(matches) == 0 {
		return data, false
	}
	match := matches[len(matches)-1]
	current := data[match[4]:match[5]]
	if !isManagedMotd(string(current)) || bytes.Equal(current, target) {
		return data, false
	}
	out := make([]byte, 0, len(data)-len(current)+len(target))
	out = append(out, data[:match[4]]...)
	out = append(out, target...)
	out = append(out, data[match[5]:]...)
	return out, true
}

func PlanMotd(root, targetMotd string) (*MotdEdit, error) {
	if targetMotd == "" {
		return nil, nil
	}
	path := filepath.Join(root, "server.properties")
	raw, err := os.ReadFile(path)
	if os.IsNotExist(err) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	next, changed := RewriteMotd(raw, targetMotd)
	if !changed {
		return nil, nil
	}
	return &MotdEdit{
		Target:     targetMotd,
		BeforeHash: manifest.SHA256Hex(raw),
		AfterHash:  manifest.SHA256Hex(next),
		Data:       next,
	}, nil
}
