import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const built = spawnSync('cargo', ['build', '--release', '--manifest-path', 'server/Cargo.toml'], {
  cwd: root,
  stdio: 'inherit',
})
process.exit(built.status ?? 1)
