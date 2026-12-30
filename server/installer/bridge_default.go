//go:build !bridge

package main

const (
	bridgeBundled  = false
	editionVersion = version
)

func embeddedBridge() ([]byte, []byte) { return nil, nil }
