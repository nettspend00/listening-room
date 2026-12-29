// Packs the room and everything in it into one Windows program: dist/Listening Room.exe
import { execFileSync } from 'node:child_process'; import { cpSync, rmSync, mkdirSync, readFileSync, writeFileSync, statSync } from 'node:fs';
const v = JSON.parse(readFileSync('package.json')).version, go = (args, env = {}) => execFileSync('go', args, { cwd: 'windows', stdio: 'inherit', env: { ...process.env, ...env } });
rmSync('windows/web', { recursive: true, force: true }); cpSync('public', 'windows/web', { recursive: true }); mkdirSync('dist', { recursive: true });
const f = 'windows/winres/winres.json', w = readFileSync(f, 'utf8').replace(/"(file_version|product_version|version)": "[\d.]+"/g, (_, k) => `"${k}": "${v}.0"`).replace(/"(FileVersion|ProductVersion)": "[\d.]+"/g, (_, k) => `"${k}": "${v}"`); writeFileSync(f, w);
const m = 'windows/main_windows.go'; writeFileSync(m, readFileSync(m, 'utf8').replace(/version   = "[\d.]+"/, `version   = "${v}"`));
if (process.argv[2] === 'test') { go(['build', '-o', '../dist/room-server', '.']); console.log('built dist/room-server'); } else {
  go(['run', 'github.com/tc-hib/go-winres@v0.3.3', 'make', '--arch', 'amd64']);
  const only = process.argv[2] === 'soundtest', out = `dist/Listening Room${only ? ' sound test' : ''}.exe`; go(['build', '-trimpath', '-ldflags', '-H windowsgui -s -w' + (only ? ' -X main.soundTest=2' : ''), '-o', '../' + out, '.'], { GOOS: 'windows', GOARCH: 'amd64', CGO_ENABLED: '0' }); console.log(`built ${out} ${v}, ${(statSync(out).size / 1e6).toFixed(1)} MB`); }
