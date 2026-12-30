package main

import (
	"crypto/sha1"
	"encoding/json"
	"errors"
	"fmt"
)

const (
	bridgeReceiverSHA256 = "5771e3f56a24265ccc5b6030dfd32cfa6279ee467eb2211012c5dead8c10156b"
	bridgeAdapterSHA256  = "b21fd31ba0ffd207f2f4941fe486cbe27a0b2cfbd1bfbd680133716a8b4c7bcd"
)

func embeddedBridgeFile(name string) ([]byte, bool) {
	if !bridgeBundled {
		return nil, false
	}
	rx, ad := embeddedBridge()
	switch name {
	case receiver:
		if digest(rx) != bridgeReceiverSHA256 {
			return nil, false
		}
		return rx, true
	case adapter:
		if digest(ad) != bridgeAdapterSHA256 {
			return nil, false
		}
		return ad, true
	default:
		return nil, false
	}
}

func applyEmbeddedBridge(m manifest, raw []byte) (manifest, []byte, error) {
	if !bridgeBundled || !isBeta(m.Version) {
		return m, raw, nil
	}
	if _, hasR := m.Files[receiver]; hasR {
		return m, raw, nil
	}
	rx, ad := embeddedBridge()
	if len(rx) == 0 || digest(rx) != bridgeReceiverSHA256 {
		return m, nil, errors.New("embedded MC Dev Bridge Data checksum mismatch")
	}
	if len(ad) == 0 || digest(ad) != bridgeAdapterSHA256 {
		return m, nil, errors.New("embedded MC Dev Bridge adapter checksum mismatch")
	}
	var doc map[string]any
	if err := json.Unmarshal(raw, &doc); err != nil {
		return m, nil, err
	}
	files, ok := doc["files"].(map[string]any)
	if !ok {
		return m, nil, errors.New("manifest missing files map")
	}
	if _, exists := files[adapter]; exists {
		return m, nil, errors.New("manifest contains Bridge adapter without Data receiver")
	}
	sha1Hex := fmt.Sprintf("%x", sha1.Sum(rx))
	files[receiver] = map[string]any{
		"size":    int64(len(rx)),
		"sha256":  bridgeReceiverSHA256,
		"sha1":    sha1Hex,
		"slug":    "mc_dev_bridge_data",
		"version": "0.3.1",
		"archive": true,
	}
	files[adapter] = map[string]any{
		"size":   int64(len(ad)),
		"sha256": bridgeAdapterSHA256,
	}
	augmentedRaw, err := json.MarshalIndent(doc, "", "  ")
	if err != nil {
		return m, nil, err
	}
	augmentedRaw = append(augmentedRaw, '\n')
	augmentedM, err := parseManifest(augmentedRaw, true)
	if err != nil {
		return m, nil, err
	}
	return augmentedM, augmentedRaw, nil
}
