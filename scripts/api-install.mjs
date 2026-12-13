import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const venv = resolve(root, 'backend/.venv')
const windows = process.platform === 'win32'
const candidates = [resolve(venv, 'Scripts/python.exe'), resolve(venv, 'bin/python')]

const run = (command, args) => spawnSync(command, args, { cwd: root, stdio: 'inherit' })

if (!candidates.some((candidate) => existsSync(candidate))) {
  const created = run(windows ? 'python' : 'python3', ['-m', 'venv', venv])
  if (created.status !== 0) process.exit(created.status ?? 1)
}

const interpreter = candidates.find((candidate) => existsSync(candidate))
const installed = run(interpreter, ['-m', 'pip', 'install', '-r', 'backend/requirements.txt'])
process.exit(installed.status ?? 0)
