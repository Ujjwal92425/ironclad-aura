// Twelve houses from four models (assets/town/houses.glb, built by models/town/houses/scripts).
// One BatchedMesh per material, so the whole town of houses is ~17 draw calls, culled per house.
// Walls are not listed as colliders here: collision.js builds them from layout.HOUSES.
// Only the things standing in front of a wall (barrels, grindstone) are.

const URL_GLB = new URL('../../assets/town/houses.glb', import.meta.url).href;
const LOD_NEAR = 62, LOD_FAR = 68; // metres; two values so a house on the edge does not flicker
const OPEN = 1.5;                  // door swing, radians, inwards

// [x, z, r] in model space; keep in step with build_houses.py
const YARD = {
  tavern: [[-3.75, 4.09, 0.3], [-3.1, 4.05, 0.26]],
  smithy: [[3.5, 3.63, 0.3]],
};

// per-variant paint: plaster limewash, roof, shutters, door
const VARIANTS = [
  { plaster: [1.0, 0.98, 0.94], roof: [1.0, 1.0, 1.0], shutter: [0.42, 0.62, 0.45], door: [1.0, 0.92, 0.82] },
  { plaster: [1.0, 0.80, 0.50], roof: [0.72, 0.68, 0.66], shutter: [0.36, 0.52, 0.80], door: [0.55, 0.72, 0.60] },
  { plaster: [0.98, 0.68, 0.55], roof: [0.95, 0.82, 0.70], shutter: [0.90, 0.30, 0.22], door: [0.80, 0.45, 0.35] },
];

export async function create({ THREE, scene, loader, layout }) {
  const gltf = await loader.loadAsync(URL_GLB);
  const materials = new Map(); // name -> { material, geometries: Map(key -> BufferGeometry) }
  const models = {};           // kind -> { hinge, doorWidth, chimneys, names: Set }

  const collect = (node, key, door) => {
    // a node with several materials loads as a group of meshes; the Door child is not part of the house
    const prims = node.isMesh ? [node] : node.children.filter((c) => c.isMesh && (door || !c.name.startsWith('Door')));
    for (const p of prims) {
      const name = p.material.name;
      if (!materials.has(name)) materials.set(name, { material: p.material, geometries: new Map(), door: false });
      const entry = materials.get(name);
      entry.geometries.set(key, p.geometry);
      entry.door ||= door;
    }
  };

  for (const [type, info] of Object.entries(layout.HOUSE_TYPES)) {
    const near = gltf.scene.getObjectByName(info.node);
    const far = gltf.scene.getObjectByName(`${info.node}_LOD1`);
    const door = near.children.find((c) => c.name.startsWith('Door'));
    collect(near, `${type}0`, false);
    collect(far, `${type}1`, false);
    collect(door, `${type}door`, true);
    const box = new THREE.Box3().setFromObject(door);
    models[type] = {
      hinge: door.position.clone(),
      doorX: (box.min.x + box.max.x) / 2,
      chimneys: near.children.filter((c) => c.name.startsWith('Chimney')).map((c) => c.position.clone()),
    };
  }

  const houses = layout.HOUSES.map((h) => ({
    ...h,
    lod: 0,
    open: 0,
    wanted: 0,
    matrix: new THREE.Matrix4().makeRotationY(h.yaw).setPosition(h.x, 0, h.z),
    parts: [], // { mesh, id, geometry: [lod0 id | undefined, lod1 id | undefined] }
    doors: [], // { mesh, id }
  }));

  const colour = new THREE.Color();
  const tintOf = (name, v) =>
    ({ Plaster: v.plaster, Tiles: v.roof, Slate: v.roof, Shutter: v.shutter }[name] || [1, 1, 1]);

  for (const [name, { material, geometries, door }] of materials) {
    let vertices = 0, indices = 0;
    for (const g of geometries.values()) {
      vertices += g.attributes.position.count;
      indices += g.index.count;
    }
    for (const t of [material.map, material.normalMap, material.roughnessMap]) if (t) t.anisotropy = 8;
    const mesh = new THREE.BatchedMesh(houses.length * (door ? 2 : 1), vertices, indices, material);
    mesh.name = `houses_${name}`;
    mesh.castShadow = !name.startsWith('Glass');
    mesh.receiveShadow = true;
    const ids = new Map([...geometries].map(([key, g]) => [key, mesh.addGeometry(g)]));
    const first = ids.values().next().value;

    for (const h of houses) {
      const v = VARIANTS[h.variant % VARIANTS.length];
      const geometry = [ids.get(`${h.type}0`), ids.get(`${h.type}1`)];
      if (geometry[0] !== undefined || geometry[1] !== undefined) {
        const id = mesh.addInstance(geometry[0] ?? first);
        mesh.setMatrixAt(id, h.matrix);
        mesh.setColorAt(id, colour.setRGB(...tintOf(name, v)));
        h.parts.push({ mesh, id, geometry });
        mesh.setVisibleAt(id, geometry[0] !== undefined);
      }
      const doorGeometry = ids.get(`${h.type}door`);
      if (doorGeometry !== undefined) {
        const id = mesh.addInstance(doorGeometry);
        mesh.setColorAt(id, colour.setRGB(...(name === 'Wood' ? v.door : [1, 1, 1])));
        h.doors.push({ mesh, id });
      }
    }
    scene.add(mesh);
  }

  const swing = new THREE.Matrix4(), place = new THREE.Matrix4();
  const setDoor = (h) => {
    place.copy(h.matrix)
      .multiply(swing.makeTranslation(models[h.type].hinge))
      .multiply(swing.makeRotationY(h.open * OPEN));
    for (const d of h.doors) d.mesh.setMatrixAt(d.id, place);
  };
  houses.forEach(setDoor);

  const setLod = (h, lod) => {
    h.lod = lod;
    for (const p of h.parts) {
      const g = p.geometry[lod];
      p.mesh.setVisibleAt(p.id, g !== undefined);
      if (g !== undefined) p.mesh.setGeometryIdAt(p.id, g);
    }
    for (const d of h.doors) d.mesh.setVisibleAt(d.id, lod === 0); // the far model has its door built in
  };

  const interactables = houses.map((h) => {
    const front = new THREE.Vector3(models[h.type].doorX, 0, layout.HOUSE_TYPES[h.type].d / 2 + 0.35)
      .applyMatrix4(h.matrix);
    const item = {
      x: front.x,
      z: front.z,
      radius: 1.5,
      label: 'Open door',
      onUse() {
        h.wanted = h.wanted ? 0 : 1;
        item.label = h.wanted ? 'Close door' : 'Open door';
      },
    };
    return item;
  });

  const colliders = houses.flatMap((h) => (YARD[h.type] || []).map(([x, z, r]) => {
    const p = new THREE.Vector3(x, 0, z).applyMatrix4(h.matrix);
    return { x: p.x, z: p.z, r };
  }));

  // for chimney smoke (ambient.js)
  const chimneys = houses.flatMap((h) => models[h.type].chimneys.map((c) => c.clone().applyMatrix4(h.matrix)));

  // window glow
  const glass = (name) => materials.get(name)?.material;
  const lit = glass('Glass_Lit'), dim = glass('Glass_Dim'), forge = glass('Glass_Forge');
  for (const m of [lit, dim, forge]) if (m) m.emissive.setRGB(1, 1, 1);
  for (const m of [lit, dim]) if (m) Object.assign(m, { envMapIntensity: 3, roughness: 0.08 }); // sky in the panes by day
  const glow = (night, t) => {
    if (lit) lit.emissiveIntensity = 1.7 * night;
    if (dim) dim.emissiveIntensity = 0.2 * night;
    if (forge) forge.emissiveIntensity = (0.9 + 1.1 * night) * (1 + 0.1 * Math.sin(t * 9) + 0.07 * Math.sin(t * 23.7));
  };
  glow(0, 0);

  return {
    interactables,
    colliders,
    chimneys,
    houses, // read by tests: lod, open
    update(dt, ctx) {
      glow(ctx.time.night, ctx.elapsed);
      const { x, z } = ctx.camera.position;
      for (const h of houses) {
        const d = Math.hypot(h.x - x, h.z - z);
        if (h.lod === 0 && d > LOD_FAR) setLod(h, 1);
        else if (h.lod === 1 && d < LOD_NEAR) setLod(h, 0);
        if (h.open !== h.wanted) {
          const step = dt / 0.9;
          h.open += Math.max(-step, Math.min(step, h.wanted - h.open));
          setDoor(h);
        }
      }
    },
  };
}
