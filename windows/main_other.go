//go:build !windows

package main

import (
	"fmt"
	"os"
)

// Only for testing on other systems: the same server, without the Windows window.
func main() {
	s := newRoom(func(u string) { fmt.Println("open", u) }, func() { fmt.Println("arrived") })
	if err := s.serve(); err != nil {
		fmt.Println(err)
		os.Exit(1)
	}
	fmt.Println("ready http://" + addr + "/")
	select {}
}
