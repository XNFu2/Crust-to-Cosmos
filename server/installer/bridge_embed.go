//go:build bridge

package main

import _ "embed"

const (
	bridgeBundled  = true
	editionVersion = version + "-bridge"
)

//go:embed bridge_assets/mc_dev_bridge_data-0.3.1.jar
var bridgeReceiverBytes []byte

//go:embed bridge_assets/mcdb_recipes.js
var bridgeAdapterBytes []byte

func embeddedBridge() ([]byte, []byte) {
	return bridgeReceiverBytes, bridgeAdapterBytes
}
