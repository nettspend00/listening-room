package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"time"

	"listeningroom/sound"
)

// What the page and the sound engine say to each other.
func (s *room) sound(w http.ResponseWriter, r *http.Request, what string, body []byte) {
	reply := func(v any) {
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(v)
	}
	switch what {
	case "start", "scene", "measure":
		var c sound.Scene
		if json.Unmarshal(body, &c) != nil {
			http.Error(w, "not a scene", http.StatusBadRequest)
			return
		}
		if what == "measure" {
			reply(sound.Measure(c))
			return
		}
		s.engine.Set(c)
		if what == "start" {
			s.engine.Start()
		}
		w.WriteHeader(http.StatusNoContent)
	case "go":
		var q float64
		json.Unmarshal(body, &q)
		s.engine.Go(q)
		w.WriteHeader(http.StatusNoContent)
	case "stop":
		s.engine.Stop()
		w.WriteHeader(http.StatusNoContent)
	case "levels": // one short line, sixty times a second, for the speakers, lights and meters
		f, ok := w.(http.Flusher)
		if !ok {
			http.Error(w, "no", http.StatusNotImplemented)
			return
		}
		w.Header().Set("Content-Type", "text/plain")
		t := time.NewTicker(16 * time.Millisecond)
		defer t.Stop()
		for {
			l := s.engine.Levels()
			p := 0
			if l.Phones {
				p = 1
			}
			why := ""
			if l.State == sound.Failed {
				why = s.engine.Why()
			}
			if _, err := fmt.Fprintf(w, "%d %d %.3f %.3f %.3f %s\n", l.State, p, l.Bass, l.Mid, l.High, why); err != nil {
				return
			}
			f.Flush()
			select {
			case <-r.Context().Done():
				return
			case <-t.C:
			}
		}
	default:
		http.NotFound(w, r)
	}
}
