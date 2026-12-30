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
	u.startInstallerCheck(ctx, func(ctx context.Context, d time.Duration) (selfupdate.Manifest, error) {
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
	requireText(t, out.String(), "Check for installer updates", "Closed.")
}

func TestAutoCheckNotice(t *testing.T) {
	for _, color := range []bool{false, true} {
		var out bytes.Buffer
		u := terminal{out: &out, live: true, color: color, width: func() int { return 80 }, setupDefault: "R"}
		u.startInstallerCheck(t.Context(), func(context.Context, time.Duration) (selfupdate.Manifest, error) {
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
		{"current", "", version, "up to date", nil, false, false},
		{"timeout", "", "", "timed out", context.DeadlineExceeded, false, false},
		{"bad signature", "", "", "invalid signature", errors.New("invalid signature"), false, false},
		{"default", "\n", "9.9.9", "Back to setup", nil, false, false},
		{"declined", "B\n", "9.9.9", "Back to setup", nil, false, false},
		{"failed", "Y\n", "9.9.9", "Installer update failed", nil, true, false},
		{"accepted", "unrelated\ny\n", "9.9.9", "Restarting", nil, true, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var out bytes.Buffer
			u := terminal{ctx: t.Context(), out: &out, keyboard: true, input: bufio.NewReader(strings.NewReader(tc.keys))}
			checked, applied := 0, 0
			err := u.updateInstaller(t.Context(), func(_ context.Context, d time.Duration) (selfupdate.Manifest, error) {
				checked++
				if d != 8*time.Second {
					t.Fatal(d)
				}
				return selfupdate.Manifest{Version: tc.remote}, tc.problem
			}, func(_ context.Context, m selfupdate.Manifest) error {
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

func TestInstallerCheckIsStandalone(t *testing.T) {
	for _, flags := range [][]string{{"--apply", "--check-installer"}, {"--target", "x", "--check-installer"}, {"--apply", "--target", "x", "--interactive"}} {
		if _, err := parse(flags); err == nil {
			t.Fatalf("accepted mixed actions %v", flags)
		}
	}
}
