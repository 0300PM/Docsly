import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const python = [
  resolve(root, 'backend/.venv/Scripts/python.exe'),
  resolve(root, '.venv/Scripts/python.exe'),
  resolve(root, 'backend/.venv/bin/python'),
].find((candidate) => existsSync(candidate))

if (!python) {
  console.error('Brak środowiska Pythona. Uruchom najpierw: npm run api:install')
  process.exit(1)
}

const child = spawn(
  python,
  ['-m', 'uvicorn', 'main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', '8000'],
  { cwd: root, stdio: 'inherit' },
)

child.on('exit', (code) => process.exit(code ?? 0))
