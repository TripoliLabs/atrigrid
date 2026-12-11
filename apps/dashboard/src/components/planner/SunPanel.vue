<script setup lang="ts">
/**
 * Sun on one node's solar panel: the verdict, which way to face the panel,
 * the skyline around the spot with the sun's path across it, and what the
 * panel collects each month against what the node uses.
 */
import { computed } from 'vue';
import { useLocale } from '../../composables/useLocale';
import { compassPoint, type SolarReport, sunPath } from '../../lib/planner/solar';
import type { PanelFacing, SunVerdict } from '../../lib/planner/types';

const props = defineProps<{ report: SolarReport; lat: number; editable: boolean }>();
/** The facing fixed on the node; unset while the best facing is assumed. */
const panel = defineModel<PanelFacing | undefined>('panel');

const { t, n, locale } = useLocale();

const COLOR: Record<SunVerdict, string> = {
  good: '#1f9d55',
  marginal: '#d98a00',
  poor: '#d23b34',
};

const monthName = (month: number, style: 'long' | 'narrow' = 'long'): string =>
  new Intl.DateTimeFormat(locale.value === 'ar' ? 'ar-LB' : locale.value, {
    month: style,
    timeZone: 'UTC',
  }).format(Date.UTC(2026, month, 15));
const hours = (value: number): string => t('planner.sun.hours', { value: n(value, 1) });
const wh = (value: number): string => t('planner.sun.wh', { value: n(value, 1) });
const facingWords = (facing: PanelFacing): string =>
  facing.tiltDeg === 0
    ? t('planner.sun.flat')
    : t('planner.sun.facing', {
        compass: t(`planner.sun.compass.${compassPoint(facing.azimuthDeg)}`),
        bearing: n(facing.azimuthDeg, 0),
        tilt: n(facing.tiltDeg, 0),
      });

function setFixed(fixed: boolean): void {
  panel.value = fixed ? { ...props.report.best } : undefined;
}
function setFacing(key: keyof PanelFacing, raw: string): void {
  const value = Number(raw);
  if (!panel.value || !Number.isFinite(value)) return;
  const limit = key === 'tiltDeg' ? 90 : 360;
  panel.value = { ...panel.value, [key]: Math.min(limit, Math.max(0, value)) };
}

// ---- the skyline, seen facing south: east on the left, west on the right -----
const W = 320;
const H = 130;
const PAD = { l: 22, r: 6, t: 6, b: 18 };
const FROM = 50;
const TO = 310;
const TOP = 80;
const x = (bearing: number): number =>
  PAD.l + ((bearing - FROM) / (TO - FROM)) * (W - PAD.l - PAD.r);
const y = (height: number): number =>
  PAD.t + (1 - Math.min(height, TOP) / TOP) * (H - PAD.t - PAD.b);

const skylinePath = computed(() => {
  const line = props.report.skylineDeg;
  let d = `M${x(FROM)},${y(0)}`;
  for (let bearing = FROM; bearing <= TO; bearing += 5)
    d += ` L${x(bearing).toFixed(1)},${y(line[(bearing / 5) % 72]).toFixed(1)}`;
  return `${d} L${x(TO)},${y(0)} Z`;
});
const paths = computed(() =>
  [11, 2, 5].map((month) => ({
    month,
    d: sunPath(props.lat, month)
      .filter((p) => p.azimuthDeg >= FROM && p.azimuthDeg <= TO)
      .map((p, i) => `${i ? 'L' : 'M'}${x(p.azimuthDeg).toFixed(1)},${y(p.heightDeg).toFixed(1)}`)
      .join(' '),
    // Label each path at its highest point, due south.
    top: y(Math.max(...sunPath(props.lat, month).map((p) => p.heightDeg))),
  })),
);

// ---- what each month brings ----------------------------------------------------
const scale = computed(() => Math.max(...props.report.harvestWh, props.report.needWh * 1.6));
const bars = computed(() =>
  props.report.harvestWh.map((value, month) => ({
    month,
    value,
    share: value / scale.value,
    color:
      value >= props.report.needWh * 1.5
        ? COLOR.good
        : value >= props.report.needWh
          ? COLOR.marginal
          : COLOR.poor,
  })),
);
</script>

<template>
  <section class="mt-4 border-t pt-3 text-sm" :aria-label="t('planner.sun.title')">
    <h3 class="flex items-center justify-between gap-2 font-medium">
      {{ t('planner.sun.title') }}
      <span class="font-semibold" :style="{ color: COLOR[report.verdict] }">
        {{ t(`planner.sun.verdict.${report.verdict}`) }}
      </span>
    </h3>
    <p class="mt-1 text-ink-2">
      {{
        t('planner.sun.winter', {
          hours: hours(report.sunHours.winter),
          day: hours(report.dayHours.winter),
        })
      }}
      {{
        t('planner.sun.collects', {
          month: monthName(report.darkestMonth),
          wh: wh(report.darkestWh),
          need: wh(report.needWh),
        })
      }}
    </p>
    <p class="mt-2">
      <template v-if="report.fixed">
        {{ t('planner.sun.setTo', { facing: facingWords(report.facing) }) }}
        <span v-if="report.bestDarkestWh > report.darkestWh * 1.05 + 0.05" class="block text-ink-2">
          {{
            t('planner.sun.better', {
              facing: facingWords(report.best),
              wh: wh(report.bestDarkestWh),
            })
          }}
        </span>
      </template>
      <template v-else>{{ t('planner.sun.best', { facing: facingWords(report.best) }) }}</template>
    </p>
    <p v-if="report.verdict !== 'good'" class="mt-2 text-ink-2">
      {{
        report.slowerIntervalS
          ? t('planner.sun.slower', { minutes: n(report.slowerIntervalS / 60, 0) })
          : t('planner.sun.tooDark')
      }}
    </p>

    <!-- the skyline and the sun's path across it -->
    <figure class="mt-3">
      <svg :viewBox="`0 0 ${W} ${H}`" class="w-full" dir="ltr" role="img">
        <title>{{ t('planner.sun.chart') }}</title>
        <g class="text-ink-3" fill="currentColor" font-size="9">
          <template v-for="height in [0, 30, 60]" :key="height">
            <line
              :x1="PAD.l"
              :x2="W - PAD.r"
              :y1="y(height)"
              :y2="y(height)"
              stroke="currentColor"
              stroke-opacity="0.25"
            />
            <text :x="PAD.l - 4" :y="y(height) + 3" text-anchor="end">{{ n(height, 0) }}°</text>
          </template>
          <text
            v-for="[bearing, point] in [
              [90, 'e'],
              [180, 's'],
              [270, 'w'],
            ] as const"
            :key="point"
            :x="x(bearing)"
            :y="H - 5"
            text-anchor="middle"
          >
            {{ t(`planner.sun.compass.${point}`) }}
          </text>
        </g>
        <path
          v-for="p in paths"
          :key="p.month"
          :d="p.d"
          fill="none"
          stroke="#d98a00"
          stroke-width="1.5"
          :stroke-dasharray="p.month === 2 ? '4 3' : undefined"
        />
        <path :d="skylinePath" class="text-ink-2" fill="currentColor" fill-opacity="0.55" />
        <g font-size="9" fill="#d98a00" text-anchor="middle">
          <text v-for="p in paths" :key="p.month" :x="x(180)" :y="p.top - 3">
            {{ monthName(p.month) }}
          </text>
        </g>
      </svg>
      <figcaption class="text-xs text-ink-3">{{ t('planner.sun.chartNote') }}</figcaption>
    </figure>

    <!-- month by month -->
    <figure class="mt-3">
      <div class="relative flex h-16 items-end gap-0.5" dir="ltr">
        <div
          v-for="bar in bars"
          :key="bar.month"
          class="flex-1 rounded-t-[2px]"
          :style="{ height: `${Math.max(2, bar.share * 100)}%`, background: bar.color }"
          :title="`${monthName(bar.month)}: ${wh(bar.value)}`"
        />
        <div
          class="pointer-events-none absolute inset-x-0 border-t border-dashed border-ink"
          :style="{ bottom: `${(report.needWh / scale) * 100}%` }"
        />
      </div>
      <div class="flex gap-0.5 text-center text-[10px] text-ink-3" dir="ltr" aria-hidden="true">
        <span v-for="bar in bars" :key="bar.month" class="flex-1">
          {{ monthName(bar.month, 'narrow') }}
        </span>
      </div>
      <figcaption class="mt-1 text-xs text-ink-3">
        {{ t('planner.sun.barsNote', { need: wh(report.needWh) }) }}
      </figcaption>
    </figure>

    <!-- the panel's facing: the best one, or fixed by hand -->
    <fieldset :disabled="!editable" class="mt-3 grid gap-2">
      <label class="block">
        {{ t('planner.sun.panel') }}
        <select
          class="field mt-1 w-full"
          :value="report.fixed ? 'fixed' : 'best'"
          @change="setFixed(($event.target as HTMLSelectElement).value === 'fixed')"
        >
          <option value="best">{{ t('planner.sun.panelBest') }}</option>
          <option value="fixed">{{ t('planner.sun.panelFixed') }}</option>
        </select>
      </label>
      <div v-if="panel" class="grid grid-cols-2 gap-2">
        <label class="block">
          {{ t('planner.sun.bearing') }}
          <input
            type="number"
            min="0"
            max="360"
            step="5"
            class="field mt-1 w-full"
            :value="panel.azimuthDeg"
            @change="setFacing('azimuthDeg', ($event.target as HTMLInputElement).value)"
          />
        </label>
        <label class="block">
          {{ t('planner.sun.tilt') }}
          <input
            type="number"
            min="0"
            max="90"
            step="5"
            class="field mt-1 w-full"
            :value="panel.tiltDeg"
            @change="setFacing('tiltDeg', ($event.target as HTMLInputElement).value)"
          />
        </label>
      </div>
    </fieldset>
  </section>
</template>
