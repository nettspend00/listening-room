//go:build hurry

package main

import "time"

// only for testing: asks much sooner
func init() { slow, stuck = 6*time.Second, 2*time.Second }
