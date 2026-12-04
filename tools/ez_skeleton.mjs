// Runs EZ-Tree's branching algorithm headless and writes each tree's skeleton (no textures, no meshes) as JSON.
//
//   node tools/ez_skeleton.mjs <ez-tree package dir> < specs.json > skeletons.json
//
// specs.json: [{"name": ..., "options": {EZ-Tree options, partial}}]. The output maps name -> {branches: [{level,
// rings: [[x, y, z, radius], ...]}], leaves: [[ox, oy, oz, ax, ay, az, bx, by, bz, size], ...]} in metres, z up
// (EZ-Tree is y up: (x, y, z) -> (x, -z, y)). Leaf: origin, growth axis a, across axis b.
//
// Only the generation code of @dgreenheck/ez-tree is used (MIT, Copyright (c) 2024 Daniel Greenheck: see its
// LICENSE); its bark and leaf textures are not (they are photo scans). The package is installed outside the repo
// (npm i @dgreenheck/ez-tree).
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const pkg = path.resolve(process.argv[2]);
globalThis.document = { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, style: {} }) };
const { Tree } = await import(pathToFileURL(path.join(pkg, 'build', 'ez-tree.es.js')).href);
const THREE = await import(pathToFileURL(path.resolve(pkg, '..', '..', 'three', 'build', 'three.module.js')).href);

const up = (x, y, z) => [x, -z, y];
const r3 = (a) => a.map((v) => Math.round(v * 1000) / 1000);
let rec;
const genBranch = Tree.prototype.generateBranch;
Tree.prototype.generateBranch = function (b) {
  const v0 = this.branches.verts.length;
  genBranch.call(this, b);
  const v = this.branches.verts, n = b.segmentCount + 1, rings = [];
  for (let i = 0; i <= b.sectionCount; i++) {
    const c = [0, 0, 0], p = [];
    for (let j = 0; j < b.segmentCount; j++) {
      const k = v0 + (i * n + j) * 3;
      p.push([v[k], v[k + 1], v[k + 2]]);
      for (let d = 0; d < 3; d++) c[d] += v[k + d] / b.segmentCount;
    }
    const r = p.reduce((s, q) => s + Math.hypot(q[0] - c[0], q[1] - c[1], q[2] - c[2]), 0) / p.length;
    rings.push(r3([...up(...c), r]));
  }
  rec.branches.push({ level: b.level, rings });
};
const genLeaf = Tree.prototype.generateLeaf;
Tree.prototype.generateLeaf = function (origin, orientation) {
  const k = this.leaves.verts.length;
  genLeaf.call(this, origin, orientation);
  const l = this.leaves.verts, size = Math.hypot(l[k] - l[k + 3], l[k + 1] - l[k + 4], l[k + 2] - l[k + 5]);
  const e = new THREE.Matrix4().makeRotationFromEuler(orientation).elements;   // columns: x, y, z axes
  rec.leaves.push(r3([...up(origin.x, origin.y, origin.z), ...up(e[4], e[5], e[6]), ...up(e[0], e[1], e[2]), size]));
};

const out = {};
for (const s of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  rec = { branches: [], leaves: [] };
  const t = new Tree();
  t.options.copy(s.options);
  t.generate();
  out[s.name] = rec;
}
process.stdout.write(JSON.stringify(out));
