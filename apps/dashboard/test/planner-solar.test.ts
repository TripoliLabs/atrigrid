import { describe, expect, it } from 'vitest';
import { analyzePlan } from '../src/lib/planner/plan';
import {
  analyzeSolar,
  compassPoint,
  dailyNeedWh,
  DEFAULT_POWER,
  openSky,
  skyline,
  sunVector,
} from '../src/lib/planner/solar';
import { adviseNode, suggestNodes } from '../src/lib/planner/suggest';
import { TerrainPack, type TerrainHeader } from '../src/lib/planner/terrain';
import { DEFAULT_RADIO, type Site } from '../src/lib/planner/types';

/**
 * A 0.02 x 0.02 degree square of flat ground at 20 m. Building cells are about
 * 5.5 m north to south and 4.6 m west to east; row 0 is the north edge.
 */
function makePack(building: (row: number, col: number) => number = () => 0): TerrainPack {
  const header: TerrainHeader = {
    version: 1,
    name: 'test',
    created: '2026-01-01',
    bbox: { south: 34.4, west: 35.8, north: 34.42, east: 35.82 },
    ground: { rows: 41, cols: 41, scale: 0.1 },
    buildings: { rows: 400, cols: 400, scale: 0.5 },
    sources: [],
  };
  const b = new Uint8Array(400 * 400);
  for (let r = 0; r < 400; r++) for (let c = 0; c < 400; c++) b[r * 400 + c] = building(r, c) * 2;
  return new TerrainPack(header, new Int16Array(41 * 41).fill(200), b);
}

/** The middle of the square: row 200, column 200. */
const spot = { lat: 34.41, lon: 35.81, heightM: 3, mount: 'ground' as const };
const DEG = 180 / Math.PI;

describe('the sun', () => {
  it('stands due south at noon, at the height the latitude and the season give', () => {
    // Equinox: 90 - 34.41 = 55.6 degrees. Midwinter: 23.4 lower. Midsummer: 23.4 higher.
    const march = sunVector(34.41, 80, 12);
    expect(Math.asin(march.up) * DEG).toBeCloseTo(55.6, 0);
    expect(march.east).toBeCloseTo(0, 5);
    expect(march.north).toBeLessThan(0);
    expect(Math.asin(sunVector(34.41, 355, 12).up) * DEG).toBeCloseTo(32.2, 0);
    expect(Math.asin(sunVector(34.41, 172, 12).up) * DEG).toBeCloseTo(79.0, 0);
  });

  it('rises in the east and sets in the west', () => {
    expect(sunVector(34.41, 80, 7).east).toBeGreaterThan(0.9);
    expect(sunVector(34.41, 80, 17).east).toBeLessThan(-0.9);
    expect(sunVector(34.41, 80, 0).up).toBeLessThan(0);
  });
});

describe('the skyline', () => {
  it('is open on flat ground and rises where a building stands', () => {
    expect(openSky(skyline(makePack(), spot))).toBeCloseTo(1, 3);
    // A 60 m block, 30 to 60 m south of the spot: 57 m above the panel, 30 m away.
    const pack = makePack((r, c) => (r >= 206 && r <= 211 && c >= 150 && c <= 250 ? 60 : 0));
    const line = skyline(pack, spot);
    const south = line[180 / 5] * DEG;
    expect(south).toBeGreaterThan(55);
    expect(south).toBeLessThan(65);
    expect(line[0]).toBe(0);
    expect(openSky(line)).toBeLessThan(0.9);
  });

  it('leaves out the building the node is fixed to, and looks over it from the roof', () => {
    const block = makePack((r, c) => (r >= 199 && r <= 200 && c >= 199 && c <= 200 ? 30 : 0));
    expect(openSky(skyline(block, spot))).toBeCloseTo(1, 3);
    const wide = makePack((r, c) => (r >= 180 && r <= 220 && c >= 180 && c <= 220 ? 30 : 0));
    // Three metres up inside a large building: walled in. On its roof: open sky.
    expect(openSky(skyline(wide, spot))).toBeLessThan(0.2);
    expect(openSky(skyline(wide, { ...spot, mount: 'roof', heightM: 1 }))).toBeCloseTo(1, 3);
  });
});

describe('sun on a panel', () => {
  it('faces an unshaded panel south, steep enough for the winter sun', () => {
    const sun = analyzeSolar(makePack(), spot);
    expect(sun.verdict).toBe('good');
    expect(sun.fixed).toBe(false);
    expect(Math.abs(sun.best.azimuthDeg - 180)).toBeLessThanOrEqual(5);
    expect(sun.best.tiltDeg).toBeGreaterThanOrEqual(40);
    expect(sun.best.tiltDeg).toBeLessThanOrEqual(65);
    expect(sun.sunHours.winter).toBeCloseTo(sun.dayHours.winter, 5);
    expect(sun.dayHours.summer).toBeGreaterThan(sun.dayHours.winter + 4);
    // December is the darkest month and still brings the reserve asked for.
    expect([0, 11]).toContain(sun.darkestMonth);
    expect(sun.darkestWh).toBeGreaterThan(sun.needWh * DEFAULT_POWER.reserve);
    expect(sun.harvestWh[5]).toBeGreaterThan(sun.darkestWh);
    expect(sun.slowerIntervalS).toBeNull();
  });

  it('works out what the node draws', () => {
    // Asleep: 0.004 W for 24 h. 288 readings of 32 J: 2.56 Wh.
    expect(dailyNeedWh(DEFAULT_POWER)).toBeCloseTo(0.096 + 2.56, 2);
    expect(dailyNeedWh(DEFAULT_POWER, 900)).toBeLessThan(1);
  });

  it('finds a low node behind a tall building to the south short of sun all winter', () => {
    // 100 m tall, 30 m away, 460 m wide: the case of a tower in front of the panel.
    const pack = makePack((r, c) => (r >= 206 && r <= 215 && c >= 150 && c <= 250 ? 100 : 0));
    const sun = analyzeSolar(pack, spot);
    expect(sun.verdict).toBe('poor');
    expect(sun.sunHours.winter).toBe(0);
    expect(sun.darkestWh).toBeLessThan(sun.needWh);
    // The summer sun rises north of east and stands high, so some of it still gets in.
    expect(sun.sunHours.summer).toBeGreaterThan(sun.sunHours.winter);
    // The same tower to the north takes almost nothing.
    const north = makePack((r, c) => (r >= 185 && r <= 194 && c >= 150 && c <= 250 ? 100 : 0));
    expect(analyzeSolar(north, spot).verdict).toBe('good');
  });

  it('turns the panel away from a wall and towards the open side', () => {
    // A 40 m wall along the whole east side, 25 m away: the morning is lost.
    const pack = makePack((_r, c) => (c >= 206 && c <= 212 ? 40 : 0));
    const sun = analyzeSolar(pack, spot);
    expect(sun.best.azimuthDeg).toBeGreaterThan(185);
    expect(sun.sunHours.winter).toBeLessThan(sun.dayHours.winter - 2);
  });

  it('judges a facing set by hand and says what the best one would bring', () => {
    const north = analyzeSolar(makePack(), { ...spot, panel: { azimuthDeg: 0, tiltDeg: 60 } });
    expect(north.fixed).toBe(true);
    expect(north.facing).toEqual({ azimuthDeg: 0, tiltDeg: 60 });
    expect(north.verdict).toBe('poor');
    expect(north.bestDarkestWh).toBeGreaterThan(north.darkestWh * 3);
    expect(Math.abs(north.best.azimuthDeg - 180)).toBeLessThanOrEqual(5);
  });

  it('names compass points', () => {
    expect(compassPoint(0)).toBe('n');
    expect(compassPoint(180)).toBe('s');
    expect(compassPoint(165)).toBe('sse');
    expect(compassPoint(355)).toBe('n');
  });
});

describe('sun in the advice', () => {
  // Streets 55 m wide running east to west between rows of 60 m blocks: deep shade
  // all winter. One open square in the middle of the town.
  const canyon = (r: number, c: number): number => {
    const inSquare = r >= 150 && r < 250 && c >= 150 && c < 250;
    return !inSquare && r % 40 < 30 && c % 100 < 95 ? 60 : 0;
  };
  const pack = makePack(canyon);
  const gateway: Site = {
    id: 'g',
    kind: 'gateway',
    name: 'g',
    lat: 34.4117,
    lon: 35.8055,
    heightM: 6,
    mount: 'roof',
  };

  it('counts nodes by their sun in the plan report', () => {
    const shaded: Site = { ...spot, id: 'a', kind: 'node', name: 'a', lat: 34.41625, lon: 35.806 };
    const open: Site = { ...spot, id: 'b', kind: 'node', name: 'b' };
    const report = analyzePlan(pack, { radio: DEFAULT_RADIO, sites: [gateway, shaded, open] });
    expect(report.nodes[0].solar.verdict).toBe('poor');
    expect(report.nodes[1].solar.verdict).toBe('good');
    expect(report.sun).toEqual({ good: 1, marginal: 0, poor: 1 });
  });

  it('proposes node sites only where the panel gets enough sun', () => {
    const plan = { radio: DEFAULT_RADIO, sites: [gateway] };
    const withSun = suggestNodes(pack, plan, { count: 8, spacingM: 150 });
    const linkOnly = suggestNodes(pack, plan, { count: 8, spacingM: 150, sun: false });
    expect(withSun.suggestions.length).toBeGreaterThan(0);
    for (const s of withSun.suggestions) expect(s.solar.verdict).not.toBe('poor');
    expect(withSun.shaded).toBeGreaterThan(0);
    // Judged by the link alone, shaded streets are proposed too.
    expect(linkOnly.shaded).toBe(0);
    expect(linkOnly.suggestions.some((s) => s.solar.verdict === 'poor')).toBe(true);
    expect(suggestNodes(pack, plan, { count: 8, spacingM: 150 })).toEqual(withSun);
  });

  it('moves a shaded node into the sun when its link is no worse there', () => {
    // On the street just north of the square: 40 m south of it the square opens.
    const node: Site = { ...spot, id: 'n', kind: 'node', name: 'n', lat: 34.4129, lon: 35.81 };
    const plan = { radio: DEFAULT_RADIO, sites: [gateway, node] };
    const advice = adviseNode(pack, plan, 'n', 80, 10);
    expect(advice.sun.verdict).not.toBe('good');
    expect(advice.moves.length).toBeGreaterThan(0);
    expect(advice.moves[0].solar.verdict).toBe('good');
    expect(advice.moves[0].lat).toBeLessThan(node.lat);
  });

  it('says when the roof of the same building would do', () => {
    const node: Site = { ...spot, id: 'n', kind: 'node', name: 'n', lat: 34.4169, lon: 35.806 };
    expect(pack.buildingAt(node.lat, node.lon)).toBe(60);
    const advice = adviseNode(pack, { radio: DEFAULT_RADIO, sites: [gateway, node] }, 'n');
    expect(advice.sun.verdict).toBe('poor');
    expect(advice.roofSun?.verdict).toBe('good');
  });
});
