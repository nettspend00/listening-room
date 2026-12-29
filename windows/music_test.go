package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func settle(m *tunes) {
	for range 400 {
		m.mu.Lock()
		b := m.busy
		m.mu.Unlock()
		if !b {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// MUSIC is a folder made by tools/mkmusic.sh
func TestMusic(t *testing.T) {
	src := os.Getenv("MUSIC")
	if src == "" {
		t.Skip("no test music")
	}
	d := t.TempDir()
	home := filepath.Join(d, "Listening Room")
	m := newMusic(home, filepath.Join(d, "music.json"), func() (string, error) { return filepath.Join(src, "pick"), nil }, func(string) {})
	call := func(method, what, body string) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		u, q, _ := strings.Cut(what, "?")
		m.api(w, httptest.NewRequest(method, "/app/music/"+u+"?"+q, strings.NewReader(body)), u)
		return w
	}
	if w := call("POST", "folder", ""); w.Code != 200 {
		t.Fatal("folder", w.Code, w.Body)
	}
	settle(m)
	want := map[string]int{"01 Exit Nine.mp3": 8000, "02 Toll Road.mp3": 10000, "03 Headlights.mp3": 12000, "b.flac": 5000, "a.ogg": 4000, "c.opus": 6000, "d.m4a": 7000, "01 - Side Street.wav": 5000, "vbr.mp3": 9000}
	got, exit := map[string]*song{}, ""
	for id, s := range m.songs {
		got[filepath.Base(s.Path)] = s
		if strings.HasPrefix(filepath.Base(s.Path), "01 Exit") {
			exit = id
		}
	}
	for n, ms := range want {
		if s := got[n]; s == nil || s.Ms < ms-120 || s.Ms > ms+120 {
			t.Errorf("%s: %+v, want about %d ms", n, s, ms)
		}
	}
	if s := got["01 Exit Nine.mp3"]; s.Title != "Exit Nine" || s.Artist != "Test Driver" || s.Album != "Night Drive" || s.Year != 1999 || s.Track != 1 || !s.Pic || !s.Words {
		t.Errorf("labels: %+v", s)
	}
	if s := got["02 - Back Door.wav"]; s.Title != "Back Door" || s.Track != 2 || s.Artist != "" {
		t.Errorf("name: %+v", s)
	}
	if s := got["alac.m4a"]; !s.Bad {
		t.Errorf("alac should be left out")
	}
	if got["notes.txt"] != nil || got["empty.mp3"] != nil {
		t.Error("took things that are not music")
	}
	if !strings.Contains(m.words(exit), "First line of the test") {
		t.Error("lyrics file", m.words(exit))
	}
	get := func(p string) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		r := httptest.NewRequest("GET", "/m/"+p, nil)
		r.Header.Set("Range", "bytes=0-99")
		m.file(w, r, p)
		return w
	}
	if w := get(m.token + "/song/" + exit); w.Code != http.StatusPartialContent || w.Body.Len() != 100 || w.Header().Get("Content-Type") != "audio/mpeg" {
		t.Error("song", w.Code, w.Body.Len(), w.Header())
	}
	if w := get(m.token + "/cover/" + exit); w.Header().Get("Content-Type") != "image/jpeg" || w.Body.Len() < 500 {
		t.Error("cover", w.Code, w.Header())
	}
	if w := get("0000/song/" + exit); w.Code != 403 {
		t.Error("anyone can listen", w.Code)
	}
	// dropping files: they stay in the folder, whatever they are called, and never replace another
	for n, ok := range map[string]bool{"Song.mp3": true, "Al: bum?/01 Song.mp3": true, "../../../out.mp3": true, `C:\x\..\..\y.mp3`: true, "CON.mp3": true, "evil.exe": false, "a.mp3/..": false, "": false, ".mp3": false} {
		if w := call("POST", "add?name="+strings.NewReplacer(" ", "%20", "?", "%3F", ":", "%3A", `\`, "%5C").Replace(n), "0123456789"+n+strings.Repeat("x", 300)); (w.Code == 204) != ok {
			t.Errorf("add %q: %d %s", n, w.Code, w.Body)
		}
	}
	filepath.WalkDir(d, func(p string, e os.DirEntry, _ error) error {
		if !e.IsDir() && !inside(home, p) && filepath.Base(p) != "music.json" {
			t.Error("escaped:", p)
		}
		if strings.HasPrefix(e.Name(), ".adding") {
			t.Error("left behind:", p)
		}
		return nil
	})
	call("POST", "add?name=Song.mp3", "something else entirely, but the same name"+strings.Repeat("y", 500))
	if a, _ := os.ReadFile(filepath.Join(home, "Song.mp3")); !strings.HasPrefix(string(a), "0123456789Song") {
		t.Error("the first song was replaced")
	}
	if _, err := os.Stat(filepath.Join(home, "Song (2).mp3")); err != nil {
		t.Error("the second song was lost")
	}
	m.scan()
	settle(m)
	n := len(m.songs)
	again := newMusic(home, filepath.Join(d, "music.json"), nil, nil) // the next time the app opens
	if len(again.songs) != n || len(again.folders) != 1 {
		t.Error("forgot", len(again.songs), n, again.folders)
	}
	call("POST", "forget", filepath.Join(src, "pick"))
	settle(m)
	if m.songs[exit] != nil || len(m.folders) != 0 {
		t.Error("still there after taking the folder out")
	}
	if _, err := os.Stat(filepath.Join(src, "pick", "Night Drive", "01 Exit Nine.mp3")); err != nil {
		t.Error("the files themselves must stay")
	}
}
