import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const venv = resolve(root, 'backend/.venv')
const interpreters = [resolve(venv, 'Scripts/python.exe'), resolve(venv, 'bin/python')]
const run = (command, args) => spawnSync(command, args, { cwd: root, stdio: 'inherit' })

if (!interpreters.some((candidate) => existsSync(candidate))) {
  const system = process.platform === 'win32' ? 'python' : 'python3'
  const created = run(system, ['-m', 'venv', venv])
  if (created.status !== 0) process.exit(created.status ?? 1)
}

const python = interpreters.find((candidate) => existsSync(candidate))
const installed = run(python, ['-m', 'pip', 'install', '-r', 'backend/requirements.txt'])
process.exit(installed.status ?? 0)
