package main

// Your own music files. Folders you pick are played from where they are; songs you drop on the window are copied into
// Music\Listening Room. Nothing is ever changed or deleted, and nothing but this window can read them.

import (
	"bytes"
	"crypto/rand"
	"crypto/sha1"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"log"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/dhowden/tag"
)

var sounds = map[string]string{".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".flac": "audio/flac", ".wav": "audio/wav", ".ogg": "audio/ogg", ".oga": "audio/ogg", ".opus": "audio/ogg", ".webm": "audio/webm"}
var pictures = map[string]string{".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
var cannot = map[string]bool{".wma": true, ".aif": true, ".aiff": true, ".ape": true, ".alac": true, ".dsf": true, ".m4p": true, ".wv": true}

const mostSongs = 20000

type song struct {
	Path   string `json:"p"`
	Size   int64  `json:"s"`
	Mod    int64  `json:"m"`
	Title  string `json:"t"`
	Artist string `json:"a"`
	Album  string `json:"al"`
	By     string `json:"by"` // the album's artist, when it is not the song's
	Year   int    `json:"y"`
	Disc   int    `json:"d"`
	Track  int    `json:"n"`
	Ms     int    `json:"ms"`
	Pic    bool   `json:"pic"`
	Words  bool   `json:"w"`
	Bad    bool   `json:"bad"` // a kind of file the window can't play
}

type tunes struct {
	mu      sync.Mutex
	home    string // where dropped songs go
	keep    string // the list of folders, and what was found in them
	folders []string
	songs   map[string]*song // by id
	covers  map[string]string
	skipped int
	busy    bool
	again   bool
	token   string // part of the address of every song: only the room itself knows it
	pick    func() (string, error)
	show    func(string)
}

type kept struct {
	Folders []string         `json:"folders"`
	Songs   map[string]*song `json:"songs"`
}

func idOf(p string) string { h := sha1.Sum([]byte(p)); return hex.EncodeToString(h[:8]) }

func newMusic(home, keep string, pick func() (string, error), show func(string)) *tunes {
	b := make([]byte, 16)
	rand.Read(b)
	m := &tunes{home: home, keep: keep, pick: pick, show: show, songs: map[string]*song{}, covers: map[string]string{}, token: hex.EncodeToString(b)}
	if b, err := os.ReadFile(keep); err == nil {
		k := kept{}
		if json.Unmarshal(b, &k) == nil {
			m.folders = k.Folders
			for id, s := range k.Songs {
				if s != nil && id == idOf(s.Path) {
					m.songs[id] = s
				}
			}
		}
	}
	return m
}

func (m *tunes) save() {
	b, err := json.Marshal(kept{m.folders, m.songs})
	if err == nil && m.keep != "" {
		if err = os.WriteFile(m.keep+".new", b, 0o644); err == nil {
			err = os.Rename(m.keep+".new", m.keep)
		}
	}
	if err != nil {
		log.Println("saving the music list:", err)
	}
}

// scan looks through every folder again. Files that have not changed since last time are not opened.
func (m *tunes) scan() {
	m.mu.Lock()
	if m.busy {
		m.again = true
		m.mu.Unlock()
		return
	}
	m.busy = true
	m.mu.Unlock()
	go func() {
		for {
			m.once()
			m.mu.Lock()
			if !m.again {
				m.busy = false
				m.mu.Unlock()
				return
			}
			m.again = false
			m.mu.Unlock()
		}
	}()
}

func (m *tunes) once() {
	t0 := time.Now()
	m.mu.Lock()
	roots, old := append([]string{m.home}, m.folders...), m.songs
	m.mu.Unlock()
	now, covers, skipped := map[string]*song{}, map[string]string{}, 0
	var fresh []*song
	for _, root := range roots {
		if root == "" {
			continue
		}
		filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
			if err != nil { // a folder that is locked or gone: skip it, look at the rest
				if d != nil && d.IsDir() {
					return filepath.SkipDir
				}
				return nil
			}
			name := d.Name()
			if d.IsDir() {
				if p != root && (strings.HasPrefix(name, ".") || strings.HasPrefix(name, "$")) {
					return filepath.SkipDir
				}
				return nil
			}
			ext := strings.ToLower(filepath.Ext(name))
			if strings.HasPrefix(name, ".") || len(now) >= mostSongs {
				return nil
			}
			if pictures[ext] != "" { // the picture in the folder, if the songs carry none themselves
				b, dir := strings.ToLower(strings.TrimSuffix(name, filepath.Ext(name))), filepath.Dir(p)
				if b == "cover" || b == "folder" || b == "front" || (b == "albumart" && covers[dir] == "") {
					covers[dir] = p
				}
				return nil
			}
			if cannot[ext] {
				skipped++
			}
			if sounds[ext] == "" {
				return nil
			}
			i, err := d.Info()
			if err != nil || !i.Mode().IsRegular() || i.Size() < 200 {
				return nil
			}
			id := idOf(p)
			if o := old[id]; o != nil && o.Size == i.Size() && o.Mod == i.ModTime().Unix() {
				now[id] = o
				return nil
			}
			if now[id] == nil {
				s := &song{Path: p, Size: i.Size(), Mod: i.ModTime().Unix()}
				now[id] = s
				fresh = append(fresh, s)
			}
			return nil
		})
	}
	var wg sync.WaitGroup
	jobs := make(chan *song)
	for range min(4, runtime.NumCPU()) {
		wg.Go(func() {
			for s := range jobs {
				s.read()
			}
		})
	}
	for _, s := range fresh {
		jobs <- s
	}
	close(jobs)
	wg.Wait()
	for _, s := range now {
		if s.Bad {
			skipped++
		}
	}
	m.mu.Lock()
	m.songs, m.covers, m.skipped = now, covers, skipped
	m.save()
	m.mu.Unlock()
	log.Printf("own music: %d songs in %d folders, %d new, %d skipped, %.1f s", len(now), len(roots), len(fresh), skipped, time.Since(t0).Seconds())
}

var counted = regexp.MustCompile(`^\s*(?:(\d)-)?(\d{1,3})(?:\s*[._)-]+\s*|\s+)(\S.*)$`)

// read fills in what the file says about itself. A damaged file must never stop the rest.
func (s *song) read() {
	defer func() {
		if e := recover(); e != nil {
			log.Println("own music: could not read", filepath.Base(s.Path), e)
		}
		s.guess()
	}()
	f, err := os.Open(s.Path)
	if err != nil {
		return
	}
	defer f.Close()
	s.length(f)
	if _, err := os.Stat(strings.TrimSuffix(s.Path, filepath.Ext(s.Path)) + ".lrc"); err == nil {
		s.Words = true
	}
	f.Seek(0, io.SeekStart)
	t, err := tag.ReadFrom(f)
	if err != nil {
		return
	}
	tidy := func(s string) string { return strings.TrimSpace(strings.ReplaceAll(s, "\x00", "")) }
	s.Title, s.Artist, s.Album, s.By, s.Year = tidy(t.Title()), tidy(t.Artist()), tidy(t.Album()), tidy(t.AlbumArtist()), t.Year()
	s.Disc, _ = t.Disc()
	s.Track, _ = t.Track()
	s.Pic = t.Picture() != nil && len(t.Picture().Data) > 100
	s.Words = s.Words || len(tidy(t.Lyrics())) > 20
}

func (s *song) guess() { // files without labels: the name often says enough
	if s.Title != "" {
		return
	}
	b := strings.TrimSpace(strings.ReplaceAll(strings.TrimSuffix(filepath.Base(s.Path), filepath.Ext(s.Path)), "_", " "))
	if q := counted.FindStringSubmatch(b); q != nil {
		b = q[3]
		if s.Track == 0 {
			s.Track, _ = strconv.Atoi(q[2])
		}
		if s.Disc == 0 {
			s.Disc, _ = strconv.Atoi(q[1])
		}
	}
	if a, t, ok := strings.Cut(b, " - "); ok && s.Artist == "" {
		s.Artist, b = strings.TrimSpace(a), t
	}
	s.Title = strings.TrimSpace(b)
}

// ---- how long a song is, from the few bytes that say so

var rates = [4]int{44100, 48000, 32000, 0}
var speeds = [2][16]int{{0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0}, {0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0}}

func (s *song) length(f *os.File) {
	at := func(o int64, n int) []byte { b := make([]byte, n); k, _ := f.ReadAt(b, o); return b[:k] }
	be, le := binary.BigEndian, binary.LittleEndian
	start := int64(0)
	if h := at(0, 10); len(h) == 10 && string(h[:3]) == "ID3" {
		start = 10 + (int64(h[6]&127)<<21 | int64(h[7]&127)<<14 | int64(h[8]&127)<<7 | int64(h[9]&127))
	}
	switch strings.ToLower(filepath.Ext(s.Path)) {
	case ".mp3":
		b := at(start, 64<<10)
		for i := 0; i+4 < len(b); i++ {
			h := be.Uint32(b[i:])
			if h>>21 != 0x7ff || h>>17&3 != 1 || h>>19&3 == 1 { // layer 3 only
				continue
			}
			low := h>>19&3 != 3
			rate, kbps, pad := rates[h>>10&3], speeds[map[bool]int{true: 1}[low]][h>>12&15], int(h>>9&1)
			if rate == 0 || kbps == 0 {
				continue
			}
			per, side := 1152, 32
			if low {
				per, rate = 576, rate/2
				if h>>19&3 == 0 {
					rate /= 2
				}
			}
			mono := h>>6&3 == 3
			switch {
			case low && mono:
				side = 9
			case low || mono:
				side = 17
			}
			size := per/8*kbps*1000/rate + pad
			if n := i + size; n+4 < len(b) && be.Uint32(b[n:])>>21 != 0x7ff { // not really the start of a frame
				continue
			}
			if x := i + 4 + side; x+12 <= len(b) && (string(b[x:x+4]) == "Xing" || string(b[x:x+4]) == "Info") && b[x+7]&1 == 1 {
				s.Ms = int(int64(be.Uint32(b[x+8:])) * int64(per) * 1000 / int64(rate))
			} else if x := i + 36; x+18 <= len(b) && string(b[x:x+4]) == "VBRI" {
				s.Ms = int(int64(be.Uint32(b[x+14:])) * int64(per) * 1000 / int64(rate))
			} else {
				s.Ms = int((s.Size - start - int64(i)) * 8 / int64(kbps))
			}
			return
		}
	case ".flac":
		if b := at(start, 42); len(b) == 42 && string(b[:4]) == "fLaC" {
			v := be.Uint64(b[18:])
			if rate := int64(v >> 44); rate > 0 {
				s.Ms = int(int64(v&(1<<36-1)) * 1000 / rate)
			}
		}
	case ".wav":
		o, per := int64(12), int64(0)
		for range 64 {
			h := at(o, 8)
			if len(h) < 8 {
				return
			}
			n := int64(le.Uint32(h[4:]))
			if string(h[:4]) == "fmt " {
				if q := at(o+8, 16); len(q) == 16 {
					per = int64(le.Uint32(q[8:]))
				}
			}
			if string(h[:4]) == "data" && per > 0 {
				s.Ms = int(min(n, s.Size-o-8) * 1000 / per)
				return
			}
			o += 8 + n + n&1
		}
	case ".m4a":
		o := int64(0)
		for range 256 {
			h := at(o, 16)
			if len(h) < 16 {
				return
			}
			n, skip := int64(be.Uint32(h)), int64(8)
			if n == 1 {
				n, skip = int64(be.Uint64(h[8:])), 16
			}
			if n < skip {
				return
			}
			if string(h[4:8]) == "moov" {
				b := at(o+skip, int(min(n-skip, 48<<20)))
				if i := bytes.Index(b, []byte("mvhd")); i > 0 && i+36 < len(b) {
					scale, d := int64(be.Uint32(b[i+16:])), int64(be.Uint32(b[i+20:]))
					if b[i+4] == 1 {
						scale, d = int64(be.Uint32(b[i+24:])), int64(be.Uint64(b[i+28:]))
					}
					if scale > 0 {
						s.Ms = int(d * 1000 / scale)
					}
				}
				if i := bytes.Index(b, []byte("stsd")); i > 0 && i+20 < len(b) {
					k := string(b[i+16 : i+20])
					s.Bad = k == "alac" || k == "drms"
				}
				return
			}
			o += n
		}
	case ".ogg", ".oga", ".opus":
		b, rate, pre := at(0, 256), int64(0), int64(0)
		if i := bytes.Index(b, []byte("OpusHead")); i > 0 && i+12 < len(b) {
			rate, pre = 48000, int64(le.Uint16(b[i+10:]))
		} else if i := bytes.Index(b, []byte("\x01vorbis")); i > 0 && i+16 < len(b) {
			rate = int64(le.Uint32(b[i+12:]))
		}
		e := at(max(0, s.Size-(128<<10)), 128<<10)
		if i := bytes.LastIndex(e, []byte("OggS")); i >= 0 && i+14 < len(e) && rate > 0 {
			s.Ms = int((int64(le.Uint64(e[i+6:])) - pre) * 1000 / rate)
		}
	}
	if s.Ms < 0 {
		s.Ms = 0
	}
}

// ---- talking to the room

type shownSong struct {
	ID     string `json:"id"`
	Title  string `json:"t"`
	Artist string `json:"a"`
	Album  string `json:"al"`
	By     string `json:"by"`
	Year   int    `json:"y"`
	Disc   int    `json:"d"`
	Track  int    `json:"n"`
	Ms     int    `json:"ms"`
	Cover  string `json:"c"`
	Words  bool   `json:"w"`
	Dir    string `json:"dir"`  // which folder, as a code
	Name   string `json:"name"` // that folder's name, if it is not one you picked yourself
}

func (m *tunes) list() any {
	m.mu.Lock()
	defer m.mu.Unlock()
	roots := map[string]bool{m.home: true}
	type folder struct {
		Path  string `json:"path"`
		Songs int    `json:"songs"`
		Gone  bool   `json:"gone"`
	}
	fs := []folder{}
	for _, f := range m.folders {
		roots[f] = true
		_, err := os.Stat(f)
		fs = append(fs, folder{Path: f, Gone: err != nil})
	}
	out, mine := []shownSong{}, 0
	for id, s := range m.songs {
		if s.Bad {
			continue
		}
		dir := filepath.Dir(s.Path)
		q := shownSong{ID: id, Title: s.Title, Artist: s.Artist, Album: s.Album, By: s.By, Year: s.Year, Disc: s.Disc, Track: s.Track, Ms: s.Ms, Words: s.Words, Dir: idOf(dir)}
		if !roots[dir] {
			q.Name = filepath.Base(dir)
		}
		if s.Pic {
			q.Cover = id
		} else if m.covers[dir] != "" {
			q.Cover = "f" + idOf(dir)
		}
		for i := range fs {
			if inside(fs[i].Path, s.Path) {
				fs[i].Songs++
			}
		}
		if inside(m.home, s.Path) {
			mine++
		}
		out = append(out, q)
	}
	sort.Slice(out, func(i, j int) bool { return m.songs[out[i].ID].Path < m.songs[out[j].ID].Path })
	return map[string]any{"token": m.token, "busy": m.busy, "folders": fs, "home": m.home, "dropped": mine, "skipped": m.skipped, "songs": out}
}

func inside(dir, p string) bool {
	r, err := filepath.Rel(dir, p)
	return err == nil && r != ".." && !strings.HasPrefix(r, ".."+string(filepath.Separator))
}

func (m *tunes) api(w http.ResponseWriter, r *http.Request, what string) {
	post := r.Method == http.MethodPost
	text := func() string { b, _ := io.ReadAll(io.LimitReader(r.Body, 8<<10)); return string(b) }
	switch {
	case what == "":
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(m.list())
	case what == "scan" && post:
		m.scan()
		w.WriteHeader(http.StatusNoContent)
	case what == "folder" && post:
		p, err := m.pick()
		if err != nil {
			log.Println("choosing a folder:", err)
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		if p == "" { // changed their mind
			w.WriteHeader(http.StatusNoContent)
			return
		}
		p = filepath.Clean(p)
		m.mu.Lock()
		for i := 0; i < len(m.folders); i++ { // a folder inside one you already have, or the other way round, counts once
			if inside(m.folders[i], p) {
				p = ""
				break
			}
			if inside(p, m.folders[i]) {
				m.folders = append(m.folders[:i], m.folders[i+1:]...)
				i--
			}
		}
		if p != "" && !inside(m.home, p) {
			m.folders = append(m.folders, p)
		}
		m.mu.Unlock()
		m.scan()
		w.Write([]byte("ok"))
	case what == "forget" && post:
		p := text()
		m.mu.Lock()
		for i, f := range m.folders {
			if f == p {
				m.folders = append(m.folders[:i:i], m.folders[i+1:]...)
				break
			}
		}
		m.mu.Unlock()
		m.scan()
		w.WriteHeader(http.StatusNoContent)
	case what == "show" && post:
		os.MkdirAll(m.home, 0o755)
		m.show(m.home)
		w.WriteHeader(http.StatusNoContent)
	case what == "add" && post:
		if err := m.add(r.URL.Query().Get("name"), r.Body); err != nil {
			log.Println("adding a song:", err)
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		w.WriteHeader(http.StatusNoContent)
	case what == "words":
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		io.WriteString(w, m.words(r.URL.Query().Get("id")))
	default:
		http.NotFound(w, r)
	}
}

var odd = regexp.MustCompile(`[<>:"/\\|?*\x00-\x1f]`)
var taken = regexp.MustCompile(`(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)`)

// add copies one dropped file into the music folder. The name may hold folders ("Album/01 Song.mp3"), and nothing else.
func (m *tunes) add(name string, from io.Reader) error {
	ext := strings.ToLower(filepath.Ext(name))
	if sounds[ext] == "" && pictures[ext] == "" && ext != ".lrc" {
		return errors.New("not a music file")
	}
	parts := []string{}
	for _, q := range strings.Split(strings.ReplaceAll(name, `\`, "/"), "/") {
		q = strings.Trim(strings.TrimSpace(odd.ReplaceAllString(q, "")), ".")
		if q == "" {
			continue
		}
		if taken.MatchString(q) {
			q = "_" + q
		}
		if r := []rune(q); len(r) > 120 {
			q = string(r[:100]) + filepath.Ext(q)
		}
		parts = append(parts, q)
	}
	if len(parts) == 0 || strings.ToLower(filepath.Ext(parts[len(parts)-1])) != ext {
		return errors.New("that name can't be used")
	}
	if len(parts) > 4 {
		parts = parts[len(parts)-4:]
	}
	p := filepath.Join(append([]string{m.home}, parts...)...)
	if !inside(m.home, p) {
		return errors.New("that name can't be used")
	}
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		return err
	}
	t, err := os.CreateTemp(filepath.Dir(p), ".adding-*")
	if err != nil {
		return err
	}
	defer os.Remove(t.Name())
	n, err := io.Copy(t, io.LimitReader(from, 4<<30))
	if e := t.Close(); err == nil {
		err = e
	}
	if err != nil {
		return err
	}
	base := strings.TrimSuffix(p, filepath.Ext(p))
	for k := 2; ; k++ { // never writes over a song that is already there
		i, err := os.Lstat(p)
		if errors.Is(err, fs.ErrNotExist) {
			break
		}
		if err == nil && i.Size() == n {
			return nil // the same one again
		}
		if k > 50 {
			return errors.New("there are too many files with that name")
		}
		p = base + " (" + strconv.Itoa(k) + ")" + filepath.Ext(p)
	}
	return os.Rename(t.Name(), p)
}

func (m *tunes) find(id string) string {
	m.mu.Lock()
	defer m.mu.Unlock()
	if s := m.songs[id]; s != nil {
		return s.Path
	}
	return ""
}

func (m *tunes) words(id string) string {
	p := m.find(id)
	if p == "" {
		return ""
	}
	if b, err := os.ReadFile(strings.TrimSuffix(p, filepath.Ext(p)) + ".lrc"); err == nil && len(b) < 1<<20 {
		return strings.ToValidUTF8(strings.TrimPrefix(string(b), "\ufeff"), "")
	}
	t := m.tags(p)
	if t == nil {
		return ""
	}
	return strings.ToValidUTF8(strings.ReplaceAll(t.Lyrics(), "\x00", ""), "")
}

func (m *tunes) tags(p string) (t tag.Metadata) {
	defer func() {
		if recover() != nil {
			t = nil
		}
	}()
	f, err := os.Open(p)
	if err != nil {
		return nil
	}
	defer f.Close()
	t, err = tag.ReadFrom(f)
	if err != nil {
		return nil
	}
	return t
}

// file answers /m/<token>/song/<id> and /m/<token>/cover/<id>
func (m *tunes) file(w http.ResponseWriter, r *http.Request, p string) {
	q := strings.Split(p, "/")
	if len(q) != 3 || q[0] != m.token {
		http.Error(w, "no", http.StatusForbidden)
		return
	}
	id, _ := url.PathUnescape(q[2])
	if q[1] == "song" {
		p := m.find(id)
		f, err := os.Open(p)
		if p == "" || err != nil {
			http.Error(w, "That file is gone.", http.StatusNotFound)
			return
		}
		defer f.Close()
		w.Header().Set("Content-Type", sounds[strings.ToLower(filepath.Ext(p))])
		http.ServeContent(w, r, "", time.Time{}, f)
		return
	}
	if q[1] != "cover" {
		http.NotFound(w, r)
		return
	}
	if strings.HasPrefix(id, "f") {
		m.mu.Lock()
		p := ""
		for dir, c := range m.covers {
			if "f"+idOf(dir) == id {
				p = c
			}
		}
		m.mu.Unlock()
		if b, err := os.ReadFile(p); p != "" && err == nil {
			w.Header().Set("Content-Type", pictures[strings.ToLower(filepath.Ext(p))])
			w.Write(b)
			return
		}
	} else if p := m.find(id); p != "" {
		if t := m.tags(p); t != nil && t.Picture() != nil {
			d := t.Picture().Data
			if k := http.DetectContentType(d); strings.HasPrefix(k, "image/") {
				w.Header().Set("Content-Type", k)
				w.Write(d)
				return
			}
		}
	}
	http.NotFound(w, r)
}
