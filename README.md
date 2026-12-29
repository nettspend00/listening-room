# The listening room

Your Spotify albums as vinyl, in a 3D room. Flick through the crate, put a record on, and the words come up on the wall.

- **Log in with Spotify** and the crate fills with your real albums: the ones you play most first, then everything you have saved.
- Tap a record, then **Put it on**. Drag the needle to move through the album. Hold the record to stop the song.
- Tug the chain (or press L) for the lamp. Space stops and starts. Arrow keys change song, or flick through the crate.
- Every record is pressed in colours taken from its cover. Long albums (20 songs or more) come as two records or more and change over by themselves.
- Or do it by hand: pull the record out of the sleeve, let go above the player, then drag the needle across.
- **Your own music:** press **Add music**, or drop songs or folders on the window. MP3, M4A, FLAC, WAV, OGG and OPUS play without Spotify.
- **Walk around** the room, earn coins, and buy speakers, record players and furniture in **My room**. There is a shelf for three favourites, and a mod menu.
- **3D sound** plays the music as if it came from the speakers in the room: move them, tune them, and walk past them.
- Works on wide screens and on tall ones (portrait).
- Spotify needs Premium. The app needs Windows 10 or 11. If Spotify's player can't start, it steers a Spotify app that is already open.

## First-time setup (once)
Spotify needs every app to have its own ID. The login screen walks through it: make an app at developer.spotify.com/dashboard, paste in the
address the room shows you, and copy back the Client ID. The Client ID is not a secret. Put it in `public/config.json` to make login one click for
everyone you share the room with (Spotify allows up to five people, each added by you in the dashboard).

## The Windows app
`node tools/exe.mjs` builds `dist/Listening Room.exe`, one file with everything inside. It needs Go and Node, and can be built on any system. The window uses
WebView2, which comes with Windows and can play Spotify. Logins and window size are kept in `%LOCALAPPDATA%\Listening Room`, with a small `log.txt` for when something goes wrong.
The address `http://127.0.0.1:3345/` is the Redirect URI Spotify knows, so it must not change.

## Good to know
- Lyrics come from LRCLIB, a free community service. It is sent only the song, artist, album and length. Songs without timed lyrics show their title instead.
- Spotify's developer rules appear to restrict showing lyrics in time with its music, so keep this personal.
- Spotify does not share the raw sound, so with Spotify the left meter shows the volume and the right one shows how far through the song you are.
- The fourteen sample records (names, art, music, words) are invented for this app and vanish when you log in.

## How it is made
| | |
|---|---|
| `blender/` | The room, modelled and lit in Blender 5.3 by script. `textures.py` paints materials, `pack.py` builds the room, `bake.py` renders the light, `clean.py` removes the noise |
| `src/` | The app: `stage` (rendering), `crate`, `deck`, `lamp` (physics), `vinyl` (coloured records), `lyrics`, `spotify`, `sound`, `main` (screens and controls) |
| `windows/` | The Windows program: its window, and the private server that feeds it the room |
| `public/` | The finished room. `npm run build` refreshes `app.js` |
| `tools/` | Builder, tests, cover art |

To rebuild the room: `pip install bpy scipy pillow`, then `pack.py <folder>`, `bake.py <folder> <wall|main|soft|env> <lamp|amb|env_lamp|env_amb> <size> <samples>`, `clean.py <folder> <name>`.
`npm test` runs everything against a pretend Spotify.
