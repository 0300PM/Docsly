import { spawn, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm'
const tauri = process.platform === 'win32' ? 'npx.cmd' : 'npx'

const build = spawnSync(npm, ['run', 'build'], { cwd: root, stdio: 'inherit', shell: true })
if (build.status !== 0) process.exit(build.status ?? 1)

const dist = resolve(root, 'dist')
const api = spawn(npm, ['run', 'api'], {
  cwd: root,
  stdio: 'inherit',
  shell: true,
  env: { ...process.env, DOCSLY_DESKTOP: '1', DOCSLY_STATIC_DIR: dist },
})

const waitForServer = async () => {
  for (let attempt = 0; attempt < 120; attempt += 1) {
    try {
      const response = await fetch('http://127.0.0.1:8000/api/health/')
      if (response.ok) return true
    } catch {
      void attempt
    }
    await new Promise((resolveWait) => setTimeout(resolveWait, 250))
  }
  return false
}

const shutdown = (code) => {
  api.kill()
  process.exit(code)
}

api.on('exit', (code) => {
  if (code && code !== 0) shutdown(code)
})

if (!(await waitForServer())) {
  console.error('Serwer API nie odpowiada na http://127.0.0.1:8000 — sprawdź logi powyżej.')
  shutdown(1)
}

if (!existsSync(dist)) console.warn('Brak katalogu dist — uruchom najpierw npm run build.')

const desktop = spawn(tauri, ['tauri', 'dev'], { cwd: root, stdio: 'inherit', shell: true })
desktop.on('exit', (code) => shutdown(code ?? 0))
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => shutdown(0))
