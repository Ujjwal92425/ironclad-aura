// Shared by the env modules (sky, ground, canal, lamps): noise, textures, stone geometry, terrain height.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { BOUNDS, CANAL } from './layout.js';

export const smooth = THREE.MathUtils.smoothstep;
export const CANAL_END = 58;   // the canal leaves town through a water gate this far east and west

export function rng(seed) {
  let s = seed >>> 0;
  return () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
}

// tiling value-noise FBM, sampled with u, v in 0..1
export function makeFbm(seed, base = 4, octaves = 5) {
  const r = rng(seed), grid = new Float32Array(256 * 256);
  for (let i = 0; i < grid.length; i++) grid[i] = r();
  const value = (x, y, p) => {
    const xi = Math.floor(x), yi = Math.floor(y);
    let fx = x - xi, fy = y - yi;
    fx *= fx * (3 - 2 * fx); fy *= fy * (3 - 2 * fy);
    const at = (i, j) => grid[(((j % p) + p) % p) * 256 + (((i % p) + p) % p)];
    return (at(xi, yi) * (1 - fx) + at(xi + 1, yi) * fx) * (1 - fy) + (at(xi, yi + 1) * (1 - fx) + at(xi + 1, yi + 1) * fx) * fy;
  };
  return (u, v) => {
    let sum = 0, amp = 0.5, p = base;
    for (let o = 0; o < octaves; o++, p *= 2, amp *= 0.5) sum += amp * value(u * p, v * p, Math.min(p, 256));
    return sum / (1 - amp * 2);
  };
}

export function dataTexture(size, fill, { srgb = false, repeat = true } = {}) {
  const data = new Uint8Array(size * size * 4);
  for (let j = 0, k = 0; j < size; j++) {
    for (let i = 0; i < size; i++, k += 4) {
      const c = fill(i / size, j / size);
      data[k] = c[0] * 255; data[k + 1] = c[1] * 255; data[k + 2] = c[2] * 255; data[k + 3] = (c[3] ?? 1) * 255;
    }
  }
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

const texCache = new Map();
export function loadTexture(renderer, file, srgb = false) {
  if (!texCache.has(file)) {
    texCache.set(file, new THREE.TextureLoader()
      .loadAsync(new URL(`../../assets/town/textures/${file}.webp`, import.meta.url).href)
      .then((t) => {
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
        if (srgb) t.colorSpace = THREE.SRGBColorSpace;
        return t;
      }));
  }
  return texCache.get(file);
}

// { map, normalMap, arm } for one of the Poly Haven sets
export async function pbrMaps(renderer, name) {
  const [map, normalMap, arm] = await Promise.all([
    loadTexture(renderer, `${name}_diff`, true), loadTexture(renderer, `${name}_nor`), loadTexture(renderer, `${name}_arm`),
  ]);
  return { map, normalMap, arm };
}

export async function stoneMaterial(renderer, name, extra = {}) {
  const { map, normalMap, arm } = await pbrMaps(renderer, name);
  return new THREE.MeshStandardMaterial({
    map, normalMap, roughnessMap: arm, aoMap: arm, roughness: 1, metalness: 0, vertexColors: true, ...extra,
  });
}

// world-space box mapping: every triangle is projected along its dominant normal axis (metres / tile)
export function boxUV(geo, tile) {
  const p = geo.attributes.position, uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), e = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    n.subVectors(c, b).cross(e.subVectors(a, b));
    const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    for (let k = 0; k < 3; k++) {
      const v = [a, b, c][k];
      const u = ax >= ay && ax >= az ? v.z : v.x;
      const w = ay >= ax && ay >= az ? v.z : v.y;
      uv[(i + k) * 2] = u / tile; uv[(i + k) * 2 + 1] = w / tile;
    }
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

export function paint(geo, r, g = r, b = r) {
  const n = geo.attributes.position.count, col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) col.set([r, g, b], i * 3);
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return geo;
}

// One weathered block: rounded edges, each corner pushed about a little, its own shade.
export function stoneBlock(r, w, h, d, { bevel = 0.025, jitter = 0.012, shade = 0.22 } = {}) {
  const geo = new RoundedBoxGeometry(w, h, d, 1, Math.min(bevel, w / 2.2, h / 2.2, d / 2.2));
  const g = geo.index ? geo.toNonIndexed() : geo;
  const p = g.attributes.position, seed = r() * 100;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const n = (k) => Math.sin(Math.sign(x) * (12.9 + k) + Math.sign(y) * (78.2 + k) + Math.sign(z) * (37.7 + k) + seed + k);
    p.setXYZ(i, x + n(1) * jitter, y + n(2) * jitter, z + n(3) * jitter);
  }
  const s = 1 - shade / 2 + r() * shade, warm = (r() - 0.5) * 0.06;
  g.deleteAttribute('uv');
  g.computeVertexNormals();
  return paint(g, s * (1 + warm), s, s * (1 - warm));
}

export function merged(geos, tile) {
  const g = mergeGeometries(geos.map((x) => {
    const n = x.index ? x.toNonIndexed() : x;
    if (!n.attributes.color) paint(n, 1);
    if (tile) n.deleteAttribute('uv');      // boxUV makes them again below
    return n;
  }));
  return tile ? boxUV(g, tile) : g;
}

// 0 everywhere the town is; rolls up into hills outside it, so the edge of the world is never seen
const hillNoise = makeFbm(77, 4, 5);
export function terrainHeight(x, z) {
  const dx = Math.max(BOUNDS.minX - 9 - x, 0, x - BOUNDS.maxX - 9);
  const dz = Math.max(BOUNDS.minZ - 7 - z, 0, z - BOUNDS.maxZ - 6);
  const d = Math.hypot(dx, dz);
  if (d <= 0) return 0;
  const n = hillNoise(x / 190 + 0.37, z / 190 + 0.11);
  let h = smooth(d, 2, 55) * (5 + 22 * n * n) + smooth(d, 40, 150) * 16 * n;
  // a shallow valley to the north keeps the castle in view; the canal leaves through a gap in the hills
  if (z < BOUNDS.minZ) h *= 1 - 0.6 * (1 - smooth(Math.abs(x), 18, 60));
  const fromCanal = Math.abs(z - (CANAL.minZ + CANAL.maxZ) / 2);
  h *= THREE.MathUtils.lerp(smooth(fromCanal, 5, 26), 1, smooth(Math.abs(x), CANAL_END + 1, CANAL_END + 20));
  // the castle's own crag
  h += 16 * Math.exp(-((x - 34) ** 2 + (z + 185) ** 2) / 1100);
  return h;
}
