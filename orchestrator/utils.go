package main

import (
	"crypto/rand"
	"encoding/hex"
)

// generateFileID creates a random 16-byte hex string
func generateFileID() string {
	b := make([]byte, 16)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}
