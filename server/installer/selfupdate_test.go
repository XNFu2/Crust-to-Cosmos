//go:build !bridge

package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"strings"
	"testing"
	"time"

	"ctc/installer/internal/selfupdate"
)

func TestAutoCheckDoesNotWaitOrConsumeInput(t *testing.T) {
	var out bytes.Buffer
	u := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader("q\n"))}
	waiting := make(chan time.Duration, 1)
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	u.startInstallerCheck(ctx, func(ctx context.Context, ch selfupdate.Channel, d time.Duration) (selfupdate.Manifest, error) {
		if ch != selfupdate.Stable {
			t.Fatalf("expected stable channel, got %+v", ch)
		}
		waiting <- d
		<-ctx.Done()
		return selfupdate.Manifest{}, ctx.Err()
	})
	if d := <-waiting; d != 2*time.Second {
		t.Fatal(d)
	}
	if err := setup(ctx, &u, options{interactive: true}, t.TempDir(), ""); err != nil || !u.quit {
		t.Fatal(err)
	}
	requireText(t, out.String(), "Check for installer updates / switch edition", "Closed.")
}

func TestAutoCheckNotice(t *testing.T) {
	for _, color := range []bool{false, true} {
		var out bytes.Buffer
		u := terminal{out: &out, live: true, color: color, width: func() int { return 80 }, setupDefault: "R"}
		u.startInstallerCheck(t.Context(), func(context.Context, selfupdate.Channel, time.Duration) (selfupdate.Manifest, error) {
			return selfupdate.Manifest{Version: "9.9.9"}, nil
		})
		select {
		case next := <-u.updateNotice:
			u.announceInstaller(next)
		case <-time.After(2 * time.Second):
			t.Fatal("no notice")
		}
		u.installerOption()
		requireText(t, out.String(), "Installer 9.9.9 available", "Update installer")
		if strings.Contains(out.String(), "\x1b") != color {
			t.Fatal("control codes")
		}
	}
}

func TestManualUpdateDecision(t *testing.T) {
	for _, tc := range []struct {
		name, keys, remote, want string
		problem                  error
		install, quit            bool
	}{
		{"current", "B\n", version, "up to date", nil, false, false},
		{"timeout", "B\n", "", "timed out", context.DeadlineExceeded, false, false},
		{"bad signature", "B\n", "", "invalid signature", errors.New("invalid signature"), false, false},
		{"default", "\n", "9.9.9", "Back to setup", nil, false, false},
		{"declined", "B\n", "9.9.9", "Back to setup", nil, false, false},
		{"failed", "Y\n", "9.9.9", "Installer update failed", nil, true, false},
		{"accepted", "unrelated\ny\n", "9.9.9", "Restarting", nil, true, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var out bytes.Buffer
			u := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader(tc.keys))}
			checked, applied := 0, 0
			err := u.updateInstaller(t.Context(), func(_ context.Context, ch selfupdate.Channel, d time.Duration) (selfupdate.Manifest, error) {
				if ch != selfupdate.Stable {
					t.Fatalf("expected stable channel, got %+v", ch)
				}
				checked++
				if d != 8*time.Second {
					t.Fatal(d)
				}
				return selfupdate.Manifest{Version: tc.remote}, tc.problem
			}, func(_ context.Context, ch selfupdate.Channel, m selfupdate.Manifest) error {
				if ch != selfupdate.Stable {
					t.Fatalf("expected stable channel apply, got %+v", ch)
				}
				applied++
				if m.Version != tc.remote {
					t.Fatal(m.Version)
				}
				if !tc.quit {
					return errors.New("disk unavailable")
				}
				return nil
			})
			if err != nil || checked != 1 || (applied == 1) != tc.install || u.quit != tc.quit {
				t.Fatalf("err=%v checked=%d applied=%d quit=%v", err, checked, applied, u.quit)
			}
			requireText(t, out.String(), tc.want)
		})
	}
}

func TestStandardSwitchToBridgeChannel(t *testing.T) {
	// Same-version switch S -> Y succeeds and applies Bridge channel.
	var out bytes.Buffer
	u := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader("s\ny\n"))}
	var appliedCh selfupdate.Channel
	err := u.updateInstaller(t.Context(), func(_ context.Context, ch selfupdate.Channel, _ time.Duration) (selfupdate.Manifest, error) {
		return selfupdate.Manifest{Version: version, Changes: []string{"Bridge build"}}, nil
	}, func(_ context.Context, ch selfupdate.Channel, m selfupdate.Manifest) error {
		appliedCh = ch
		if m.Version != version {
			t.Fatalf("unexpected version %s", m.Version)
		}
		return nil
	})
	must(t, err)
	if appliedCh != selfupdate.Bridge || !u.quit {
		t.Fatalf("expected switch to Bridge and quit, got ch=%+v quit=%v", appliedCh, u.quit)
	}
	requireText(t, out.String(), "Switch to Bridge edition", version+"-bridge (Bridge)", "Restarting")

	// Switch cancel S -> B does not apply.
	out.Reset()
	u2 := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader("s\nb\n"))}
	err = u2.updateInstaller(t.Context(), func(_ context.Context, ch selfupdate.Channel, _ time.Duration) (selfupdate.Manifest, error) {
		return selfupdate.Manifest{Version: version}, nil
	}, func(context.Context, selfupdate.Channel, selfupdate.Manifest) error {
		t.Fatal("cancelled switch should not apply")
		return nil
	})
	must(t, err)
	if u2.quit {
		t.Fatal("cancelled switch should not quit")
	}

	// Default channel failure still permits switching to Bridge via S -> Y.
	out.Reset()
	u3 := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader("s\ny\n"))}
	appliedCh = selfupdate.Channel{}
	err = u3.updateInstaller(t.Context(), func(_ context.Context, ch selfupdate.Channel, _ time.Duration) (selfupdate.Manifest, error) {
		if ch == selfupdate.Stable {
			return selfupdate.Manifest{}, errors.New("stable offline")
		}
		return selfupdate.Manifest{Version: version}, nil
	}, func(_ context.Context, ch selfupdate.Channel, _ selfupdate.Manifest) error {
		appliedCh = ch
		return nil
	})
	must(t, err)
	if appliedCh != selfupdate.Bridge || !u3.quit {
		t.Fatalf("expected fallback switch to Bridge, got ch=%+v quit=%v", appliedCh, u3.quit)
	}
	requireText(t, out.String(), "stable offline", version+"-bridge (Bridge)")
}

func TestInstallerCheckIsStandalone(t *testing.T) {
	for _, flags := range [][]string{{"--apply", "--check-installer"}, {"--target", "x", "--check-installer"}, {"--apply", "--target", "x", "--interactive"}} {
		if _, err := parse(flags); err == nil {
			t.Fatalf("accepted mixed actions %v", flags)
		}
	}
}
