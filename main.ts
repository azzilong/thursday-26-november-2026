// Thursday 26 November 2026 — The World in One Page (Node 22, stdlib only).
//
// Entry point for the make.fun news-image-20261126 bounty. It renders the
// front page and writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR):
//   1. Run the page renderer, tools/render.py (Python + Pillow, no network,
//      no clock, no randomness), which draws the 1024x1024 newspaper page
//      from the story data baked into that file and writes ./entry.png.
//   2. Copy the freshly rendered ./entry.png to the output directory.
// If the renderer cannot run in the sandbox (no python3, or a read-only
// checkout), fall back to the committed ./entry.png beside this file: it is
// the byte-identical output of the same renderer, so the result stays
// deterministic either way. The output directory is created, never deleted.
//
// Outside the grader's container, MAKEFUN_OUTPUT_DIR stands in for /output:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, existsSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const root = dirname(fileURLToPath(import.meta.url));
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const entryPng = join(root, 'entry.png');

mkdirSync(outDir, { recursive: true });

const rendered = spawnSync('python3', ['tools/render.py'], {
  cwd: root,
  stdio: 'inherit',
});
if (rendered.status !== 0 || !existsSync(entryPng)) {
  console.warn(
    'render step unavailable (status %s); using the committed entry.png',
    String(rendered.status),
  );
}
if (!existsSync(entryPng)) {
  throw new Error('entry.png missing: renderer failed and no committed copy exists');
}

copyFileSync(entryPng, join(outDir, 'entry.png'));
console.log('wrote %s', join(outDir, 'entry.png'));
