//go:build standin

package sound

// Only for testing away from a real PC (-tags standin): listens to the default input, because the stand-in Windows can't pick out one program's sound.
func init() {
	source, ways = "{2EEF81BE-33FA-4800-9670-1CD474972C3F}", []uintptr{useEvent | convert}
	go func() { // the stand-in only finds its sound card once somebody has asked for the list
		defer thread()()
		if d, _, _, err := device(); err == nil {
			d.release()
		}
		select {}
	}()
}
