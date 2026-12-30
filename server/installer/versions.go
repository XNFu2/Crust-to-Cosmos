package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strconv"
	"strings"

	"ctc/installer/internal/txn"
)

const versionsName = "server-versions.json"

type packRelease struct {
	Version string `json:"version"`
	SHA256  string `json:"sha256"`
}

type versionIndex struct {
	Format   int           `json:"format"`
	Versions []packRelease `json:"versions"`
}

func canonicalVersion(version string) bool {
	parts := versionRE.FindStringSubmatch(version)
	if parts == nil {
		return false
	}
	for _, part := range parts[1:] {
		if len(part) > 1 && part[0] == '0' {
			return false
		}
	}
	return true
}

func (s source) versions(ctx context.Context) ([]packRelease, error) {
	if s.archive {
		return nil, errors.New("a ZIP provides one version. Choose a release directory to list versions")
	}
	raw, err := s.read(ctx, versionsName, 128<<10)
	if err != nil {
		return nil, fmt.Errorf("cannot read %s: %w", versionsName, err)
	}
	var index versionIndex
	if err := uniqueJSON(raw); err != nil {
		return nil, err
	}
	if err := json.Unmarshal(raw, &index); err != nil {
		return nil, err
	}
	list := index.Versions
	if index.Format != 1 || len(list) == 0 || len(list) > 512 {
		return nil, errors.New("unsupported or empty version list")
	}
	beta := isBeta(list[0].Version)
	seen := map[string]bool{}
	for _, item := range list {
		if !canonicalVersion(item.Version) || !shaRE.MatchString(item.SHA256) ||
			seen[item.Version] || isBeta(item.Version) != beta {
			return nil, errors.New("invalid, mixed-channel or duplicate version in list")
		}
		seen[item.Version] = true
	}
	sort.Slice(list, func(i, j int) bool { return older(list[j].Version, list[i].Version) })
	return list, nil
}

// The menu pins the exact manifest shown. A CLI request resolves the same
// index once. Neither an arbitrary path nor another host can enter via the list.
func (s source) forVersion(ctx context.Context, pick *packRelease) (source, error) {
	if !canonicalVersion(pick.Version) {
		return source{}, errors.New("invalid pack version, e.g. 0.3.0-beta")
	}
	if s.archive {
		return source{}, errors.New("a ZIP already specifies one version. Omit --pack-version")
	}
	if pick.SHA256 == "" {
		list, err := s.versions(ctx)
		if err != nil {
			return source{}, err
		}
		for _, item := range list {
			if item.Version == pick.Version {
				*pick = item
				break
			}
		}
		if pick.SHA256 == "" {
			return source{}, fmt.Errorf("pack version %s is not listed by this source", pick.Version)
		}
	}
	dir := "versions/" + pick.Version
	s.channel = s.location
	if s.remote {
		s.location += "/" + dir
	} else {
		path, err := txn.Safe(s.location, dir)
		if err != nil {
			return source{}, err
		}
		s.location = path
	}
	return s, nil
}

func blockedRelease(version, installed string) bool {
	return installed != "" && (older(version, installed) || isBeta(version) != isBeta(installed))
}

func (u *terminal) chooseVersion(ctx context.Context, location, installed string) (packRelease, error) {
	base, err := parseSource(location)
	if err != nil {
		u.warning("%v", err)
		return packRelease{}, nil
	}
	u.note("Loading available pack versions...")
	list, err := base.versions(ctx)
	if err != nil {
		if ctx.Err() != nil {
			return packRelease{}, ctx.Err()
		}
		u.warning("Version list unavailable. Use R to review the default version.")
		u.note("%v", err)
		return packRelease{}, nil
	}
	const pageSize = 6
pages:
	for start := 0; ; {
		u.page()
		u.section("VERSIONS", "Choose a pack version", aqua)
		if installed != "" {
			u.field("Installed", installed)
		}
		end := min(start+pageSize, len(list))
		u.gap()
		for i := start; i < end; i++ {
			v := list[i].Version
			label, color := v, blue
			if i == 0 {
				label += "  /  Latest"
				color = aqua
			}
			switch {
			case blockedRelease(v, installed):
				label += "  /  Unavailable"
				color = secondary
			case v == installed:
				label += "  /  Repair"
			case installed != "":
				label += "  /  Update"
			}
			u.option(strconv.Itoa(i+1), label, color)
		}
		if end < len(list) {
			u.option("N", "Next page", blue)
		}
		if start > 0 {
			u.option("P", "Previous page", blue)
		}
		u.option("B", "Back", secondary)
		if installed != "" && blockedRelease(list[len(list)-1].Version, installed) {
			u.note("Downgrades and channel changes are blocked.")
		}
		for {
			answer, err := u.prompt("Version number", "B")
			if err != nil {
				return packRelease{}, err
			}
			switch strings.ToUpper(answer) {
			case "B":
				u.page()
				return packRelease{}, nil
			case "N":
				if end < len(list) {
					start = end
					continue pages
				}
			case "P":
				if start > 0 {
					start -= pageSize
					continue pages
				}
			}
			n, err := strconv.Atoi(answer)
			if err != nil || n <= start || n > end {
				u.warning("Choose a number on this page or B to go back.")
				continue
			}
			if blockedRelease(list[n-1].Version, installed) {
				u.warning("Choose the installed version or a newer release on the same channel.")
				continue
			}
			return list[n-1], nil
		}
	}
}
