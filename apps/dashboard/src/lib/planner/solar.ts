/**
 * Sun on a node's solar panel: how much of the sky the ground and the
 * buildings around a spot leave open, which way and how steeply the panel
 * should face there, and whether it then collects enough to run the node
 * through the darkest month.
 *
 * The model: the skyline around the spot, read from the terrain pack; the
 * sun's path on one typical day of each month; the long-term monthly sunshine
 * for Tripoli (PVGIS), split into direct and scattered light. Direct light
 * counts only while the sun stands above the skyline; scattered light counts
 * in proportion to the open sky. It knows nothing of trees, balcony roofs,
 * water tanks, or dust on the panel. See docs/planner.md.
 */

import { antennaAltitude, type Antenna } from './link.ts';
import { metresPerDegree } from './radio.ts';
import type { TerrainPack } from './terrain.ts';
import type { PanelFacing, SunVerdict } from './types.ts';

const RAD = Math.PI / 180;
const EARTH_RADIUS_M = 6_371_000;

/**
 * Sunshine on flat open ground, by month: energy per day in kWh/m2, and the
 * share of it that arrives scattered by the sky instead of straight from the
 * sun. Means of 2005 to 2023 at 34.44 N, 35.83 E from PVGIS-SARAH3 (European
 * Commission, Joint Research Centre). The darkest December of those years
 * had 73% of the mean.
 */
export interface Climate {
  flatKwhM2Day: readonly number[];
  scatteredShare: readonly number[];
}

export const TRIPOLI_CLIMATE: Climate = {
  flatKwhM2Day: [2.56, 3.42, 4.7, 6.1, 7.2, 7.99, 7.95, 7.11, 5.9, 4.31, 3.14, 2.47],
  scatteredShare: [0.44, 0.42, 0.39, 0.35, 0.31, 0.26, 0.24, 0.27, 0.29, 0.35, 0.37, 0.42],
};

/** What the node's power side can do and what the node draws. Estimates until measured. */
export interface PowerSettings {
  /** Rated power of the panel in full sun, watts. */
  panelW: number;
  /**
   * Share of the panel's rated energy that reaches the battery: the charger
   * holds the panel off its best voltage, the panel runs hot, and it gets dusty.
   */
  efficiency: number;
  /** Power drawn while asleep, watts. */
  sleepW: number;
  /** Energy for one reading: fan and laser warm-up, measurement, radio. Joules. */
  readingJ: number;
  /** Seconds between readings. */
  intervalS: number;
  /** The darkest month must bring this many times the need to be called good. */
  reserve: number;
}

/**
 * A 5 W panel into the T-Beam's own charger (AXP2101). One reading: the PMS7003 (0.5 W behind a
 * boost converter) and the ESP32 for about 35 s, roughly 32 J. Asleep: about
 * 1 mA. At a reading every 5 minutes that is 2.6 Wh a day.
 */
export const DEFAULT_POWER: PowerSettings = {
  panelW: 5,
  efficiency: 0.65,
  sleepW: 0.004,
  readingJ: 32,
  intervalS: 300,
  reserve: 1.5,
};

/** Slower reading rhythms to fall back on where the sun is short, seconds. */
const SLOWER_INTERVALS_S = [600, 900, 1800, 3600];

export function dailyNeedWh(power: PowerSettings, intervalS = power.intervalS): number {
  return power.sleepW * 24 + (power.readingJ * (86_400 / intervalS)) / 3600;
}

// ---- the skyline -----------------------------------------------------------

/** Directions the skyline is measured in: one every 5 degrees. */
const BEARINGS = 72;
const BEARING_STEP = 360 / BEARINGS;

export interface SkylineOptions {
  /** Buildings this close are left out, as for a radio path: the node is fixed to one. */
  clearRadiusM?: number;
  /** How far to look, metres. */
  reachM?: number;
}

/**
 * How high the ground and the buildings stand above the horizontal, seen from
 * a point, in each direction: radians, clockwise from north. Zero or less
 * means an open horizon.
 */
export function skyline(
  pack: TerrainPack,
  at: Antenna,
  options: SkylineOptions = {},
): Float32Array {
  const clear = options.clearRadiusM ?? 12;
  const reach = options.reachM ?? 8000;
  const eye = antennaAltitude(pack, at);
  const per = metresPerDegree(at.lat);
  const out = new Float32Array(BEARINGS);
  for (let b = 0; b < BEARINGS; b++) {
    const bearing = b * BEARING_STEP * RAD;
    const dLat = Math.cos(bearing) / per.lat;
    const dLon = Math.sin(bearing) / per.lon;
    let highest = 0;
    // Close in, look every 4 m: a building is the size of a few cells. Further
    // out only hills and large blocks still matter, so the steps grow.
    for (let d = clear, step = 4; d <= reach; d += step) {
      const lat = at.lat + dLat * d;
      const lon = at.lon + dLon * d;
      if (!pack.contains(lat, lon)) break;
      const top = pack.groundAt(lat, lon) + pack.buildingAt(lat, lon);
      // The Earth curves away under a distant hill.
      const slope = (top - (d * d) / (2 * EARTH_RADIUS_M) - eye) / d;
      if (slope > highest) highest = slope;
      if (d > 400) step *= 1.05;
    }
    out[b] = Math.atan(highest);
  }
  return out;
}

/** The skyline's height in any direction, between the measured ones. Radians in, radians out. */
function skylineAt(line: Float32Array, bearing: number): number {
  const x = ((((bearing / RAD) % 360) + 360) % 360) / BEARING_STEP;
  const i = Math.floor(x) % BEARINGS;
  const f = x - Math.floor(x);
  return line[i] * (1 - f) + line[(i + 1) % BEARINGS] * f;
}

/** Share of the sky's scattered light that still reaches a flat surface under this skyline. */
export function openSky(line: Float32Array): number {
  let sum = 0;
  for (const h of line) sum += Math.cos(Math.max(0, h)) ** 2;
  return sum / line.length;
}

// ---- the sun ---------------------------------------------------------------

/** A day near the middle of each month whose sun stands for the month's average. */
const TYPICAL_DAY = [17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344];
/** The sun's path is walked in steps of this many minutes. */
const STEP_MIN = 15;
const STEPS = (24 * 60) / STEP_MIN;

/** Where the sun stands: unit vector east, north, up. `hour` is solar time, noon at 12. */
export function sunVector(
  lat: number,
  dayOfYear: number,
  hour: number,
): { east: number; north: number; up: number } {
  const tilt = 23.44 * RAD * Math.sin(((2 * Math.PI) / 365) * (284 + dayOfYear));
  const turn = (hour - 12) * 15 * RAD;
  const phi = lat * RAD;
  return {
    east: -Math.cos(tilt) * Math.sin(turn),
    north: Math.cos(phi) * Math.sin(tilt) - Math.sin(phi) * Math.cos(tilt) * Math.cos(turn),
    up: Math.sin(phi) * Math.sin(tilt) + Math.cos(phi) * Math.cos(tilt) * Math.cos(turn),
  };
}

/** Strength of direct sunlight on a clear day, facing the sun, W/m2 (Meinel, Kasten-Young). */
function clearBeam(up: number): number {
  const height = Math.asin(up) / RAD;
  const airMass = 1 / (up + 0.50572 * (height + 6.07995) ** -1.6364);
  return 1353 * 0.7 ** (airMass ** 0.678);
}

/**
 * The year's light at one spot, ready to be laid on a panel facing any way:
 * every step of every typical day with the sun up, direct light already cut
 * where the skyline hides the sun.
 */
export interface SunYear {
  /** Per step: month, the sun's direction, and direct light facing the sun, kWh/m2 in that step. */
  month: Uint8Array;
  east: Float32Array;
  north: Float32Array;
  up: Float32Array;
  beam: Float32Array;
  count: number;
  /** Per month: scattered light on a flat surface under this skyline, kWh/m2 a day. */
  scattered: Float32Array;
  /** Per month: hours with the sun above the skyline, and above an open horizon. */
  sunHours: Float32Array;
  dayHours: Float32Array;
  line: Float32Array;
}

export function sunYear(
  lat: number,
  line: Float32Array,
  climate: Climate = TRIPOLI_CLIMATE,
): SunYear {
  const size = 12 * STEPS;
  const year: SunYear = {
    month: new Uint8Array(size),
    east: new Float32Array(size),
    north: new Float32Array(size),
    up: new Float32Array(size),
    beam: new Float32Array(size),
    count: 0,
    scattered: new Float32Array(12),
    sunHours: new Float32Array(12),
    dayHours: new Float32Array(12),
    line,
  };
  const hours = STEP_MIN / 60;
  const sky = openSky(line);
  for (let m = 0; m < 12; m++) {
    const first = year.count;
    // A clear day's direct light on flat open ground, to set the month's real share against.
    let clearFlat = 0;
    for (let s = 0; s < STEPS; s++) {
      const sun = sunVector(lat, TYPICAL_DAY[m], (s + 0.5) * hours);
      if (sun.up <= 0.01) continue;
      const beam = (clearBeam(sun.up) / 1000) * hours;
      clearFlat += beam * sun.up;
      year.dayHours[m] += hours;
      const hidden = Math.asin(sun.up) <= skylineAt(line, Math.atan2(sun.east, sun.north));
      if (hidden) continue;
      year.sunHours[m] += hours;
      const i = year.count++;
      year.month[i] = m;
      year.east[i] = sun.east;
      year.north[i] = sun.north;
      year.up[i] = sun.up;
      year.beam[i] = beam;
    }
    // Clouds and haze: scale the clear day down to the direct light the month really brings.
    const direct = climate.flatKwhM2Day[m] * (1 - climate.scatteredShare[m]);
    const scale = clearFlat > 0 ? direct / clearFlat : 0;
    for (let i = first; i < year.count; i++) year.beam[i] *= scale;
    year.scattered[m] = climate.flatKwhM2Day[m] * climate.scatteredShare[m] * sky;
  }
  return year;
}

/** Light on a panel facing a given way, per month, kWh/m2 a day. */
export function panelLight(
  year: SunYear,
  facing: PanelFacing,
  out = new Float32Array(12),
): Float32Array {
  const lean = facing.tiltDeg * RAD;
  const turn = facing.azimuthDeg * RAD;
  const east = Math.sin(lean) * Math.sin(turn);
  const north = Math.sin(lean) * Math.cos(turn);
  const up = Math.cos(lean);
  // A leaning panel sees less of the sky.
  const skyShare = (1 + up) / 2;
  for (let m = 0; m < 12; m++) out[m] = year.scattered[m] * skyShare;
  for (let i = 0; i < year.count; i++) {
    const facingSun = year.east[i] * east + year.north[i] * north + year.up[i] * up;
    if (facingSun > 0) out[year.month[i]] += year.beam[i] * facingSun;
  }
  return out;
}

const darkest = (light: Float32Array): number => {
  let least = Number.POSITIVE_INFINITY;
  for (const v of light) if (v < least) least = v;
  return least;
};

/**
 * The facing that brings the most light in the darkest month: that month
 * decides whether the node lasts the year. Searched in steps of 45 and 15
 * degrees, then refined to 5.
 */
export function bestFacing(year: SunYear): PanelFacing {
  const light = new Float32Array(12);
  let best: PanelFacing = { azimuthDeg: 180, tiltDeg: 0 };
  let bestLight = -1;
  const tryFacing = (azimuthDeg: number, tiltDeg: number): void => {
    if (tiltDeg < 0 || tiltDeg > 90) return;
    const azimuth = ((azimuthDeg % 360) + 360) % 360;
    const least = darkest(panelLight(year, { azimuthDeg: azimuth, tiltDeg }, light));
    // Between equals, keep the earlier one: the answer must not flicker.
    if (least > bestLight + 1e-6) {
      bestLight = least;
      best = { azimuthDeg: azimuth, tiltDeg };
    }
  };
  tryFacing(180, 0);
  for (let azimuth = 0; azimuth < 360; azimuth += 45)
    for (let tilt = 15; tilt <= 90; tilt += 15) tryFacing(azimuth, tilt);
  for (const [dAz, dTilt] of [
    [15, 5],
    [5, 5],
  ]) {
    const centre = best;
    for (let i = -2; i <= 2; i++)
      for (let j = -2; j <= 2; j++)
        if (i !== 0 || j !== 0) tryFacing(centre.azimuthDeg + i * dAz, centre.tiltDeg + j * dTilt);
  }
  return best;
}

// ---- the verdict -----------------------------------------------------------

export interface SolarReport {
  verdict: SunVerdict;
  /** The facing the figures are for: the one set on the node, or the best one. */
  facing: PanelFacing;
  /** True when `facing` was set by hand on the node. */
  fixed: boolean;
  /** The best facing at this spot. */
  best: PanelFacing;
  /** Energy into the battery per day, by month, Wh. */
  harvestWh: number[];
  /** The darkest month (0 = January), what it brings a day, and what the best facing would bring. */
  darkestMonth: number;
  darkestWh: number;
  bestDarkestWh: number;
  /** What the node draws a day at its normal rhythm, Wh. */
  needWh: number;
  /** Where the verdict is not good: the fastest slower rhythm that would be, seconds. */
  slowerIntervalS: number | null;
  /** Hours of direct sun a day in December, March and June, and with an open horizon. */
  sunHours: { winter: number; equinox: number; summer: number };
  dayHours: { winter: number; equinox: number; summer: number };
  /** Share of the sky left open, 0 to 1. */
  openSky: number;
  /** The skyline: degrees above the horizontal, one value every 5 degrees clockwise from north. */
  skylineDeg: number[];
  /** The spot lies outside the terrain data. */
  outside: boolean;
}

export interface SolarSite extends Antenna {
  panel?: PanelFacing;
}

function harvest(year: SunYear, facing: PanelFacing, power: PowerSettings): number[] {
  return Array.from(panelLight(year, facing), (kwh) => kwh * power.panelW * power.efficiency);
}

export function analyzeSolar(
  pack: TerrainPack,
  site: SolarSite,
  power: PowerSettings = DEFAULT_POWER,
  climate: Climate = TRIPOLI_CLIMATE,
): SolarReport {
  const line = skyline(pack, site);
  const year = sunYear(site.lat, line, climate);
  const best = bestFacing(year);
  const facing = site.panel ?? best;
  const harvestWh = harvest(year, facing, power);
  const darkestWh = Math.min(...harvestWh);
  const needWh = dailyNeedWh(power);
  const verdict: SunVerdict =
    darkestWh >= needWh * power.reserve ? 'good' : darkestWh >= needWh ? 'marginal' : 'poor';
  const slowerIntervalS =
    verdict === 'good'
      ? null
      : (SLOWER_INTERVALS_S.find((s) => darkestWh >= dailyNeedWh(power, s) * power.reserve) ??
        null);
  const pick = (hours: Float32Array): SolarReport['sunHours'] => ({
    winter: hours[11],
    equinox: hours[2],
    summer: hours[5],
  });
  return {
    verdict,
    facing,
    fixed: site.panel !== undefined,
    best,
    harvestWh,
    darkestMonth: harvestWh.indexOf(darkestWh),
    darkestWh,
    bestDarkestWh: site.panel ? Math.min(...harvest(year, best, power)) : darkestWh,
    needWh,
    slowerIntervalS,
    sunHours: pick(year.sunHours),
    dayHours: pick(year.dayHours),
    openSky: openSky(line),
    skylineDeg: Array.from(line, (h) => Math.max(0, h / RAD)),
    outside: !pack.contains(site.lat, site.lon),
  };
}

/** Answers already worked out, per terrain pack: a plan is judged again on every edit. */
const remembered = new WeakMap<TerrainPack, Map<string, SolarReport>>();

/** `analyzeSolar` with the default power figures, remembered per spot, height and facing. */
export function solarFor(pack: TerrainPack, site: SolarSite): SolarReport {
  let known = remembered.get(pack);
  if (!known) remembered.set(pack, (known = new Map()));
  const key = `${site.lat},${site.lon},${site.heightM},${site.mount},${site.panel?.azimuthDeg},${site.panel?.tiltDeg}`;
  let report = known.get(key);
  if (!report) {
    if (known.size > 5000) known.clear();
    report = analyzeSolar(pack, site);
    known.set(key, report);
  }
  return report;
}

/** The sun's path on the typical day of a month, for drawing: bearing and height in degrees. */
export function sunPath(lat: number, month: number): { azimuthDeg: number; heightDeg: number }[] {
  const out: { azimuthDeg: number; heightDeg: number }[] = [];
  for (let hour = 4; hour <= 20; hour += 0.25) {
    const sun = sunVector(lat, TYPICAL_DAY[month], hour);
    if (sun.up <= 0) continue;
    out.push({
      azimuthDeg: (Math.atan2(sun.east, sun.north) / RAD + 360) % 360,
      heightDeg: Math.asin(sun.up) / RAD,
    });
  }
  return out;
}

const COMPASS = [
  'n',
  'nne',
  'ne',
  'ene',
  'e',
  'ese',
  'se',
  'sse',
  's',
  'ssw',
  'sw',
  'wsw',
  'w',
  'wnw',
  'nw',
  'nnw',
] as const;
export type CompassPoint = (typeof COMPASS)[number];

/** The nearest of the sixteen compass points. */
export function compassPoint(azimuthDeg: number): CompassPoint {
  return COMPASS[Math.round((((azimuthDeg % 360) + 360) % 360) / 22.5) % 16];
}

const SUN_RANK: Record<SunVerdict, number> = { good: 2, marginal: 1, poor: 0 };
export const sunRank = (verdict: SunVerdict): number => SUN_RANK[verdict];
