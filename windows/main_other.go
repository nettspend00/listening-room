//go:build !windows

package main

import (
	"fmt"
	"os"
	"path/filepath"
)

// Only for testing on other systems: the same server, without the Windows window.
func main() {
	soundTest = os.Getenv("SOUND_TEST")
	s := newRoom(func(u string) { fmt.Println("open", u) }, func() { fmt.Println("arrived") }, func() uint32 { return 0 })
	s.keep = os.Getenv("ROOM_FILE")
	h := os.Getenv("MUSIC_HOME")
	if h == "" {
		h = filepath.Join(os.TempDir(), "listening-room-no-music")
	}
	{
		s.music = newMusic(h, h+".json", func() (string, error) { return os.Getenv("MUSIC_PICK"), nil }, func(p string) { fmt.Println("show", p) })
		s.music.scan()
	}
	if p := os.Getenv("ROOM_PORT"); p != "" { // tests can run side by side
		addr = "127.0.0.1:" + p
	}
	if err := s.serve(); err != nil {
		fmt.Println(err)
		os.Exit(1)
	}
	fmt.Println("ready http://" + addr + "/")
	select {}
}
