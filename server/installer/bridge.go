package main

import (
	"crypto/sha1"
	"encoding/json"
	"errors"
	"fmt"

	"ctc/installer/internal/manifest"
)

const (
	bridgeReceiverPath   = "mods/mc_dev_bridge_data-0.3.1.jar"
	bridgeAdapterPath    = "kubejs/server_scripts/mcdb_recipes.js"
	bridgeReceiverSHA256 = "5771e3f56a24265ccc5b6030dfd32cfa6279ee467eb2211012c5dead8c10156b"
	bridgeAdapterSHA256  = "b21fd31ba0ffd207f2f4941fe486cbe27a0b2cfbd1bfbd680133716a8b4c7bcd"
)

func embeddedBridgeFile(rel string) ([]byte, bool) {
	if !bridgeBundled {
		return nil, false
	}
	rx, ad := embeddedBridge()
	switch rel {
	case bridgeReceiverPath:
		if manifest.SHA256Hex(rx) == bridgeReceiverSHA256 {
			return rx, true
		}
	case bridgeAdapterPath:
		if manifest.SHA256Hex(ad) == bridgeAdapterSHA256 {
			return ad, true
		}
	}
	return nil, false
}

func applyEmbeddedBridge(m manifest.Manifest, raw []byte) (manifest.Manifest, error) {
	if !bridgeBundled || !manifest.IsBeta(m.Version) {
		return m, nil
	}
	if _, hasR := m.Files[bridgeReceiverPath]; hasR {
		return m, nil
	}
	rx, ad := embeddedBridge()
	if len(rx) == 0 || manifest.SHA256Hex(rx) != bridgeReceiverSHA256 {
		return m, errors.New("embedded MC Dev Bridge Data checksum mismatch")
	}
	if len(ad) == 0 || manifest.SHA256Hex(ad) != bridgeAdapterSHA256 {
		return m, errors.New("embedded MC Dev Bridge adapter checksum mismatch")
	}
	var doc map[string]any
	if err := json.Unmarshal(raw, &doc); err != nil {
		return m, err
	}
	files, ok := doc["files"].(map[string]any)
	if !ok {
		return m, errors.New("manifest missing files map")
	}
	sha1Hex := fmt.Sprintf("%x", sha1.Sum(rx))
	files[bridgeReceiverPath] = map[string]any{
		"size":    int64(len(rx)),
		"sha256":  bridgeReceiverSHA256,
		"sha1":    sha1Hex,
		"slug":    "mc_dev_bridge_data",
		"version": "0.3.1",
		"archive": true,
	}
	files[bridgeAdapterPath] = map[string]any{
		"size":   int64(len(ad)),
		"sha256": bridgeAdapterSHA256,
	}
	updated, err := json.Marshal(doc)
	if err != nil {
		return m, err
	}
	return manifest.ParseManifest(updated)
}
