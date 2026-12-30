package main

import "testing"

func TestDefaultsFor030(t *testing.T) {
	const first, second, next = "0.2.0-beta.1", "0.2.0-beta.2", "0.3.0-beta"
	for _, row := range []struct{ name, local, after string }{
		{"config/servercore/optimizations.yml",
			"63ba7034fdf1f45f1b40798d3212f8d838f7c299fbe5795075fbafe1e2265192",
			"9c180e9183325985ecc65030b0dbc4681a14b45298e30282ab0b79d6412bff7c"},
		{"config/pneumaticcraft-common.toml",
			"a95f8156d513a8f47720e87e081d7af5719d1c818f0424b818960c8c030ee73e",
			"03f3a8ecbb624ec9991e50ae466c1f83a01d575e42c32de7fe2f357a2772727c"},
		{"config/pneumaticcraft-common.toml",
			"59362ec7337aed6ed3188dcdfc3f1157a31ded799316350ac6e91eda87ceab76",
			"03f3a8ecbb624ec9991e50ae466c1f83a01d575e42c32de7fe2f357a2772727c"},
	} {
		for _, src := range []string{first, second, "0.2.0-beta.3"} {
			p := plan{before: manifest{Version: src}, stateHash: "record"}
			want := src == first || (src == second && row.name == "config/pneumaticcraft-common.toml")
			if got := p.betaWriteback(next, row.name, "", row.local, row.after) != ""; got != want {
				t.Fatalf("unexpected decision for %s from %s", row.name, src)
			}
			other := digest([]byte("changed"))
			if p.betaWriteback(next, row.name, "", other, row.after) != "" ||
				p.betaWriteback(next, row.name, other, row.local, row.after) != "" ||
				p.betaWriteback(next, row.name, "", row.local, other) != "" ||
				p.betaWriteback("0.3.1-beta", row.name, "", row.local, row.after) != "" {
				t.Fatal("accepted an unreviewed change")
			}
			p.stateHash = ""
			if p.betaWriteback(next, row.name, "", row.local, row.after) != "" {
				t.Fatal("accepted an unmanaged directory")
			}
		}
	}
}

func TestBetaWritebackIsBoundToManagedUpgrade(t *testing.T) {
	const source, target = "0.2.0-beta.1", "0.2.0-beta.2"
	for _, row := range []struct{ path, before, actual, after string }{
		{"config/servercore/optimizations.yml", "",
			"63ba7034fdf1f45f1b40798d3212f8d838f7c299fbe5795075fbafe1e2265192",
			"9c180e9183325985ecc65030b0dbc4681a14b45298e30282ab0b79d6412bff7c"},
		{"config/ftbquests/quests/chapters/ctc_welcome.snbt",
			"469364fb982dabdeadc2f140b272fbc26703adc2dc426ad91b4edbb3e089e01b",
			"f76bc59c8edf184d79b840bc36bde3eac41e1213557b34ec854ee5fa6184040e",
			"777e8cebdbb2a36accbe8fb469e982e18ed8d1447fef92e5a1f14734592c56f9"},
	} {
		t.Run(row.path, func(t *testing.T) {
			p := plan{before: manifest{Version: source}, stateHash: "installed"}
			if p.betaWriteback(target, row.path, row.before, row.actual, row.after) == "" {
				t.Fatal("known first-boot writeback blocked")
			}
			other := digest([]byte("owner edit"))
			for _, tc := range []struct{ state, old, next, name, before, actual, after string }{
				{"", source, target, row.path, row.before, row.actual, row.after},
				{"installed", "0.2.0-beta.0", target, row.path, row.before, row.actual, row.after},
				{"installed", source, "0.2.0-beta.3", row.path, row.before, row.actual, row.after},
				{"installed", source, target, row.path + ".bak", row.before, row.actual, row.after},
				{"installed", source, target, row.path, other, row.actual, row.after},
				{"installed", source, target, row.path, row.before, other, row.after},
				{"installed", source, target, row.path, row.before, row.actual, other},
				{"installed", source, target, row.path, row.before, row.actual, ""},
			} {
				p.stateHash, p.before.Version = tc.state, tc.old
				if p.betaWriteback(tc.next, tc.name, tc.before, tc.actual, tc.after) != "" {
					t.Errorf("unreviewed change accepted: %+v", tc)
				}
			}
		})
	}
}
