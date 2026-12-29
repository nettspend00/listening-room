// The listening room for Windows. The whole room is packed inside this program, which hands it to its own window
// over a private address that only this computer can reach.
package main

import (
	"embed"
	"encoding/json"
	"io"
	"io/fs"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"path"
	"regexp"
	"slices"
	"strings"
	"sync"
	"sync/atomic"

	"listeningroom/sound"
)

//go:embed all:web
var web embed.FS

// Spotify only lets people back in at an address it was told about, so this one must never change.
var addr = "127.0.0.1:3345"

// Set here, not looked up: Windows keeps its own list of file types and other programs can break it.
var types = map[string]string{".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".woff2": "font/woff2", ".glb": "model/gltf-binary", ".hdr": "application/octet-stream"}

// The only pages the room may open in the normal browser. Windows gets the text as it is, so nothing odd may be in it.
func mayOpen(raw string) bool {
	if !plain.MatchString(raw) {
		return false
	}
	u, err := url.Parse(raw)
	if err != nil || u.Scheme != "https" || u.User != nil {
		return false
	}
	return u.Host == "developer.spotify.com" || u.Host == "open.spotify.com" || (u.Host == "accounts.spotify.com" && u.Path == "/authorize")
}

var plain = regexp.MustCompile(`^https://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+$`) // what a real web address is made of
var ticket = regexp.MustCompile(`^[A-Za-z0-9_-]{12,64}$`)

var soundTest string // set when building the small program that only tries out the 3D sound

type room struct {
	files   fs.FS
	open    func(string) // open a page in the normal browser
	arrived func()       // someone just finished logging in
	mu      sync.Mutex
	engine  *sound.Engine
	back    map[string]string // what Spotify sent back, by login attempt
	waiting []string          // the login attempts the room itself has started
	keep    string            // the file with your room in it
	music   *tunes            // your own files
	asked   atomic.Bool       // the window has fetched the page
	up      atomic.Bool       // the page says the room is on screen
}

func newRoom(open func(string), arrived func(), listenTo func() uint32) *room {
	f, err := fs.Sub(web, "web")
	if err != nil {
		panic(err)
	}
	return &room{files: f, open: open, arrived: arrived, engine: sound.NewEngine(listenTo), back: map[string]string{}}
}

// foreign says whether another website is asking. Only Spotify's way back from a login may come from outside, as a whole page.
func foreign(r *http.Request) bool {
	from := r.Header.Get("Sec-Fetch-Site")
	if from == "" || from == "same-origin" || from == "none" {
		return false
	}
	return r.Method != http.MethodGet || r.URL.Path != "/" || r.Header.Get("Sec-Fetch-Mode") != "navigate" || r.Header.Get("Sec-Fetch-Dest") != "document"
}

func (s *room) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cross-Origin-Resource-Policy", "same-origin") // other websites can't load anything from here,
	w.Header().Set("X-Frame-Options", "DENY")                     // or show the room inside their own page
	w.Header().Set("Content-Security-Policy", "frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
	if r.Host != addr || foreign(r) {
		http.Error(w, "not here", http.StatusForbidden)
		return
	}
	h := w.Header()
	h.Set("Cache-Control", "no-store")
	h.Set("X-Content-Type-Options", "nosniff")
	p := strings.TrimPrefix(path.Clean(r.URL.Path), "/")
	if strings.HasPrefix(p, "m/") && s.music != nil {
		s.music.file(w, r, p[2:])
		return
	}
	if strings.HasPrefix(p, "app/") {
		s.app(w, r, p[4:])
		return
	}
	if p == "" {
		if q := r.URL.Query(); q.Get("state") != "" && (q.Get("code") != "" || q.Get("error") != "") {
			s.mu.Lock()
			i := slices.Index(s.waiting, q.Get("state"))
			if i >= 0 { // each one counts once
				s.waiting = slices.Delete(s.waiting, i, i+1)
				if len(s.back) > 20 {
					s.back = map[string]string{}
				}
				s.back[q.Get("state")] = r.URL.RawQuery
			}
			s.mu.Unlock()
			h.Set("Content-Type", types[".html"])
			if i < 0 { // not a login the room asked for, or one that is already used
				w.WriteHeader(http.StatusBadRequest)
				io.WriteString(w, late)
				return
			}
			io.WriteString(w, done)
			s.arrived()
			return
		}
		p = "index.html"
		s.asked.Store(true)
	}
	b, err := fs.ReadFile(s.files, p)
	if err != nil {
		http.NotFound(w, r)
		return
	}
	if p == "config.json" { // tells the page it is running as the PC app
		c := map[string]any{}
		json.Unmarshal(b, &c)
		c["app"] = true
		if soundTest != "" {
			c["soundTest"] = true
		}
		b, _ = json.Marshal(c)
	}
	if t := types[path.Ext(p)]; t != "" {
		h.Set("Content-Type", t)
	}
	w.Write(b)
}

func (s *room) app(w http.ResponseWriter, r *http.Request, what string) {
	if r.Header.Get("X-Room") != "1" { // other websites can't send this, so only the room itself gets through
		http.Error(w, "no", http.StatusForbidden)
		return
	}
	if (what == "music" || strings.HasPrefix(what, "music/")) && s.music != nil {
		s.music.api(w, r, strings.TrimPrefix(what[5:], "/"))
		return
	}
	body, _ := io.ReadAll(io.LimitReader(r.Body, 128<<10))
	switch {
	case strings.HasPrefix(what, "sound/"):
		s.sound(w, r, what[6:], body)
	case what == "back":
		s.mu.Lock()
		q, ok := s.back[r.URL.Query().Get("state")]
		delete(s.back, r.URL.Query().Get("state"))
		s.mu.Unlock()
		if !ok {
			w.WriteHeader(http.StatusNoContent)
			return
		}
		w.Header().Set("Content-Type", "text/plain")
		io.WriteString(w, q)
	case what == "expect" && r.Method == http.MethodPost: // a login is about to start
		if !ticket.Match(body) {
			http.Error(w, "no", http.StatusBadRequest)
			return
		}
		s.mu.Lock()
		if s.waiting = append(s.waiting, string(body)); len(s.waiting) > 5 {
			s.waiting = s.waiting[1:]
		}
		s.mu.Unlock()
		w.WriteHeader(http.StatusNoContent)
	case what == "open" && r.Method == http.MethodPost:
		if !mayOpen(string(body)) {
			http.Error(w, "not that page", http.StatusBadRequest)
			return
		}
		s.open(string(body))
		w.WriteHeader(http.StatusNoContent)
	case what == "save": // your room, coins and favourites, in a file of their own
		s.mu.Lock()
		defer s.mu.Unlock()
		if r.Method == http.MethodPost {
			if s.keep == "" || !json.Valid(body) {
				http.Error(w, "not kept", http.StatusBadRequest)
				return
			}
			if err := os.WriteFile(s.keep+".new", body, 0o644); err == nil { // never leaves half a file behind
				err = os.Rename(s.keep+".new", s.keep)
				if err != nil {
					log.Println("saving:", err)
				}
			}
			w.WriteHeader(http.StatusNoContent)
			return
		}
		b, err := os.ReadFile(s.keep)
		if err != nil || !json.Valid(b) {
			w.WriteHeader(http.StatusNoContent)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.Write(b)
	case what == "up" && r.Method == http.MethodPost:
		s.up.Store(true)
		log.Printf("the room is up: %.200q", body)
		w.WriteHeader(http.StatusNoContent)
	case what == "log" && r.Method == http.MethodPost:
		log.Printf("room: %.400q", body)
		w.WriteHeader(http.StatusNoContent)
	default:
		http.NotFound(w, r)
	}
}

func (s *room) serve() error {
	l, err := net.Listen("tcp4", addr)
	if err != nil {
		return err
	}
	go http.Serve(l, s)
	return nil
}

const head = `<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>The listening room</title><style>@font-face{font-family:F;font-weight:700;src:url(/fonts/fg-700.woff2)}@font-face{font-family:F;font-weight:500;src:url(/fonts/fg-500.woff2)}
html,body{height:100%;margin:0}body{display:grid;place-content:center;padding:0 32px;background:#0a0c0d;color:#f6e7cb;font:500 18px/1.45 F,"Segoe UI",sans-serif}h1{font-size:44px;line-height:1;margin:0 0 12px}p{margin:0;color:#d8c9ab}</style>
`
const late = head + `<h1>That login ran out</h1><p>Go back to the listening room and log in again.</p></html>`
const done = head + `<h1>All done</h1><p>Go back to the listening room. You can close this window.</p><script>history.replaceState(null,'','/');setTimeout(close,500)</script></html>`
