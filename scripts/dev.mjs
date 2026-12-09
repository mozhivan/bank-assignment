#!/usr/bin/env node
// Thin wrapper behind `pnpm run <command>`: finds Python, runs scripts/dev.py with
// the same arguments and live output, and exits with its exit code. All command
// logic lives in dev.py (plan §9.2). Node built-ins only.

import { spawn, spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const devPy = join(dirname(fileURLToPath(import.meta.url)), 'dev.py');

// python3 first (Linux, WSL, macOS), then python (Windows), then the Windows launcher.
// On Windows, `python3` may be the Microsoft Store alias, which exits non-zero, so a
// candidate only counts if `--version` succeeds and reports Python 3.
const candidates = [['python3'], ['python'], ['py', '-3']];

function findPython() {
  for (const [cmd, ...pre] of candidates) {
    const probe = spawnSync(cmd, [...pre, '--version'], { encoding: 'utf8', windowsHide: true });
    if (probe.status === 0 && /Python 3\./.test(`${probe.stdout}${probe.stderr}`)) return [cmd, pre];
  }
  return null;
}

const python = findPython();
if (!python) {
  console.error('[dev] error: Python 3 was not found (tried python3, python, py -3). Install Python 3.10 or newer.');
  process.exit(127);
}

const [cmd, pre] = python;
const child = spawn(cmd, [...pre, devPy, ...process.argv.slice(2)], { stdio: 'inherit', windowsHide: true });

// Ctrl+C reaches the child through the shared console; don't let it kill this wrapper first.
process.on('SIGINT', () => {});
child.on('exit', (code, signal) => process.exit(code ?? (signal === 'SIGINT' ? 130 : 1)));
child.on('error', (err) => {
  console.error(`[dev] error: could not start ${cmd}: ${err.message}`);
  process.exit(127);
});
