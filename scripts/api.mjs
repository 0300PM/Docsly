import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')

const desktopEnv = () => {
  const dist = resolve(root, 'dist')
  const configured = process.env.DOCSLY_STATIC_DIR
  return {
    DOCSLY_STATIC_DIR: configured ?? (existsSync(resolve(dist, 'index.html')) ? dist : ''),
  }
}
const profile = process.env.DOCSLY_API_PROFILE === 'debug' ? 'debug' : 'release'
const binary = resolve(root, 'server/target', profile, 'docsly-api')
const candidates = process.platform === 'win32' ? [`${binary}.exe`] : [binary, `${binary}.exe`]
const executable = candidates.find((candidate) => existsSync(candidate))

if (!executable) {
  console.error(`Brak serwera API (profil ${profile}). Uruchom najpierw: npm run api:build`)
  process.exit(1)
}

const settings = process.env.DOCSLY_DESKTOP === '1' ? desktopEnv() : {}
const child = spawn(executable, [], {
  cwd: root,
  stdio: 'inherit',
  env: { ...process.env, ...settings },
})
child.on('exit', (code) => process.exit(code ?? 0))
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => child.kill(signal))
}
