package syncer

import (
	"bytes"
	"testing"
)

func TestRewriteMotdPreservesBytesAndRespectsCustom(t *testing.T) {
	// ExtractMotd reads the target value from configureddefaults/server.properties.
	defaults := []byte("motd=Crust-to-Cosmos-0.3.2-beta-Server\nonline-mode=true\nallow-flight=true\n")
	extracted, ok := ExtractMotd(defaults)
	if !ok || extracted != "Crust-to-Cosmos-0.3.2-beta-Server" {
		t.Fatalf("ExtractMotd failed: ok=%v got=%q", ok, extracted)
	}

	// CRLF preserved, only motd value replaced.
	in := []byte("# comment\r\nserver-port=25565\r\nmotd=Crust-to-Cosmos-0.3.1-beta-Server\r\nonline-mode=true\r\n")
	want := []byte("# comment\r\nserver-port=25565\r\nmotd=Crust-to-Cosmos-0.3.2-beta-Server\r\nonline-mode=true\r\n")
	got, changed := RewriteMotd(in, "Crust-to-Cosmos-0.3.2-beta-Server")
	if !changed || !bytes.Equal(got, want) {
		t.Fatalf("CRLF mismatch: changed=%v got=%q", changed, got)
	}

	// Pack name with spaces also matches.
	inSpace := []byte("motd=Crust to Cosmos 0.3.1\nmax-players=8\n")
	wantSpace := []byte("motd=Crust-to-Cosmos-0.3.2-beta-Server\nmax-players=8\n")
	gotSpace, changed := RewriteMotd(inSpace, "Crust-to-Cosmos-0.3.2-beta-Server")
	if !changed || !bytes.Equal(gotSpace, wantSpace) {
		t.Fatalf("space prefix mismatch: changed=%v got=%q", changed, gotSpace)
	}

	// Vanilla default "A Minecraft Server" is replaced.
	inVanilla := []byte("motd=A Minecraft Server\r\nserver-port=25565\r\n")
	wantVanilla := []byte("motd=Crust-to-Cosmos-0.3.2-beta-Server\r\nserver-port=25565\r\n")
	gotVanilla, changed := RewriteMotd(inVanilla, "Crust-to-Cosmos-0.3.2-beta-Server")
	if !changed || !bytes.Equal(gotVanilla, wantVanilla) {
		t.Fatalf("vanilla default mismatch: changed=%v got=%q", changed, gotVanilla)
	}

	// Custom MOTD untouched.
	custom := []byte("motd=My Friends Server\n")
	if got, changed := RewriteMotd(custom, "Crust-to-Cosmos-0.3.2-beta-Server"); changed || !bytes.Equal(got, custom) {
		t.Fatalf("custom MOTD should not change: changed=%v got=%q", changed, got)
	}

	// Empty MOTD untouched.
	empty := []byte("motd=\n")
	if got, changed := RewriteMotd(empty, "Crust-to-Cosmos-0.3.2-beta-Server"); changed || !bytes.Equal(got, empty) {
		t.Fatalf("empty MOTD should not change: changed=%v got=%q", changed, got)
	}

	// Already up to date.
	if _, changed := RewriteMotd(wantSpace, "Crust-to-Cosmos-0.3.2-beta-Server"); changed {
		t.Fatal("expected changed=false when already matching")
	}

	// Missing motd line.
	if _, changed := RewriteMotd([]byte("server-port=25565\n"), "Crust-to-Cosmos-0.3.2-beta-Server"); changed {
		t.Fatal("expected changed=false when motd line missing")
	}

	// Empty target MOTD does nothing.
	if _, changed := RewriteMotd(inVanilla, ""); changed {
		t.Fatal("expected changed=false when target is empty")
	}
}
