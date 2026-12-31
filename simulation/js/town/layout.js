// The one source of truth for where things are. Every town module imports it; only the coordinator edits it.
// Metres, +Y up, -Z is north (the castle). The meadow, spawn point and old tree stay where they were.

export const BOUNDS = { minX: -40, maxX: 40, minZ: -52, maxZ: 16 };
export const TREE = { x: -6.4, z: -4.4 };          // keep 4 m clear of props, stones and other trees
export const MEADOW = { minX: -16, maxX: 16, minZ: -9, maxZ: 16 };

export const SOUTH_STREET = { minZ: -23, maxZ: -17 };
export const CANAL = { minZ: -30, maxZ: -23, waterY: -1.0, bedY: -1.8 };
export const NORTH_STREET = { minZ: -36, maxZ: -30 };
export const LANE = { minX: -3, maxX: 3, minZ: -17, maxZ: -9 };   // cobbled path, meadow to bridge
export const BRIDGE = { x: 0, width: 3.5, minZ: -31.5, maxZ: -21.5, rise: 1.0 };

// ground height anywhere the knight or a townsperson can stand
export function heightAt(x, z) {
  if (Math.abs(x - BRIDGE.x) <= BRIDGE.width / 2 && z > BRIDGE.minZ && z < BRIDGE.maxZ) {
    return BRIDGE.rise * Math.sin(Math.PI * (z - BRIDGE.minZ) / (BRIDGE.maxZ - BRIDGE.minZ));
  }
  return 0;
}

export function walkable(x, z) {
  if (x < BOUNDS.minX || x > BOUNDS.maxX || z < BOUNDS.minZ || z > BOUNDS.maxZ) return false;
  if (z > CANAL.minZ && z < CANAL.maxZ) return Math.abs(x - BRIDGE.x) <= BRIDGE.width / 2 - 0.3; // parapets
  return true;
}

// Model footprints, width (x) by depth (z). Model origin: ground centre of the footprint, front faces +Z.
export const HOUSE_TYPES = {
  cottage: { node: 'House_Cottage', w: 7, d: 6 },
  townhouse: { node: 'House_Townhouse', w: 7, d: 7 },
  smithy: { node: 'House_Smithy', w: 9, d: 7 },
  tavern: { node: 'House_Tavern', w: 9, d: 8 },
};

// North row fronts the north street (faces south, yaw 0); south row fronts the south street (yaw PI).
const north = (type, x, variant) => ({ type, x, z: NORTH_STREET.minZ - HOUSE_TYPES[type].d / 2, yaw: 0, variant });
const south = (type, x, variant) => ({ type, x, z: SOUTH_STREET.maxZ + HOUSE_TYPES[type].d / 2, yaw: Math.PI, variant });
export const HOUSES = [
  north('townhouse', -30, 0), north('cottage', -20, 0), north('tavern', -10, 0), north('smithy', 0, 0),
  north('townhouse', 10, 1), north('cottage', 20, 1), north('tavern', 30, 1),
  south('smithy', -31, 1), south('cottage', -21, 2), south('townhouse', 10, 2), south('tavern', 21, 2), south('smithy', 32, 2),
];

export const LAMPS = [
  ...[-35, -25, -15, -5, 5, 15, 25, 35].map((x) => ({ x, z: -17.6 })),
  ...[-35, -25, -15, -5, 5, 15, 25, 35].map((x) => ({ x, z: -35.4 })),
  { x: -2.6, z: -22.2 }, { x: 2.6, z: -30.8 },
];

// yaw: direction a seated person faces (atan2(x, z)); both face the water
export const BENCHES = [
  { x: -16, z: -22.2, yaw: Math.PI }, { x: 15, z: -22.2, yaw: Math.PI },
  { x: -14, z: -30.8, yaw: 0 }, { x: 16, z: -30.8, yaw: 0 },
];

// Shared places: props are modelled here and people work here.
export const SPOTS = {
  anvil: { x: 1.5, z: -34.6, yaw: Math.PI },     // smith stands south of it facing north
  stall: { x: 8, z: -19.5, yaw: Math.PI },       // merchant behind it (south), customer in front
  well: { x: -10, z: -13, yaw: 0 },
  cart: { x: 26, z: -32, yaw: Math.PI / 2 },
  tavernTable: { x: -10, z: -34.5, yaw: 0 },
  sweeper: { x: 20, z: -34, yaw: 0 },
  chat: { x: -24, z: -20, yaw: 0 },
};

// walking loops for townspeople, closed polylines on walkable ground
export const ROUTES = [
  [[-36, -19], [-4, -19], [-4, -21], [-36, -21]],
  [[4, -20], [36, -20], [36, -18.5], [4, -18.5]],
  [[-36, -32.5], [-3, -32.5], [-3, -34], [-36, -34]],
  [[0.6, -18], [0.6, -34], [-0.6, -34], [-0.6, -18]],
];
