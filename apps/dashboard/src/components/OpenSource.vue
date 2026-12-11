<script setup lang="ts">
/**
 * "This is open source, and here are the people building it": the link to the
 * code, its stars and forks, and everyone who has contributed. The figures
 * come from GitHub when this part of the page scrolls into view.
 */
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { useLocale } from '../composables/useLocale';
import { loadFigures, REPO_URL, type RepoFigures } from '../lib/github';
import AppIcon from './AppIcon.vue';

const { t, n } = useLocale();
const root = ref<HTMLElement | null>(null);
const figures = ref<RepoFigures | null>(null);
let watcher: IntersectionObserver | null = null;

onMounted(() => {
  if (!root.value) return;
  watcher = new IntersectionObserver(
    (entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      watcher?.disconnect();
      void loadFigures().then((loaded) => (figures.value = loaded));
    },
    { rootMargin: '400px' },
  );
  watcher.observe(root.value);
});
onBeforeUnmount(() => watcher?.disconnect());
</script>

<template>
  <section id="open" ref="root" aria-labelledby="open-title" class="shell scroll-mt-20 pb-8">
    <div class="panel p-6 sm:p-10">
      <div class="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
        <div class="max-w-xl">
          <h2 id="open-title" class="text-2xl font-semibold sm:text-3xl">
            {{ t('open.title') }}
          </h2>
          <p class="mt-2 text-ink-2">{{ t('open.body') }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <a :href="REPO_URL" target="_blank" rel="noopener" class="btn btn-primary">
            <AppIcon name="github" />
            {{ t('open.star') }}
            <span v-if="figures" class="num inline-flex items-center gap-1 ps-1">
              <AppIcon name="star" class="text-sm" />
              {{ n(figures.stars) }}
              <span class="sr-only">{{ t('open.stars') }}</span>
            </span>
          </a>
          <a :href="`${REPO_URL}/issues`" target="_blank" rel="noopener" class="btn btn-quiet">
            {{ t('open.issues') }}
            <AppIcon name="external" />
          </a>
          <a
            :href="`${REPO_URL}/blob/main/CONTRIBUTING.md`"
            target="_blank"
            rel="noopener"
            class="btn btn-quiet"
          >
            {{ t('open.contribute') }}
            <AppIcon name="external" />
          </a>
        </div>
      </div>

      <div v-if="figures && figures.contributors.length" class="mt-8 border-t pt-6">
        <h3 class="text-sm font-medium text-ink-2">
          {{ t('open.people', { count: n(figures.contributors.length) }) }}
          <span v-if="figures.forks" class="text-ink-3">
            · {{ t('open.forks', { count: n(figures.forks) }) }}
          </span>
        </h3>
        <ul class="mt-3 flex flex-wrap gap-x-5 gap-y-3">
          <li v-for="person in figures.contributors" :key="person.login">
            <a
              :href="person.url"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-2 text-sm hover:text-ink"
            >
              <img
                :src="person.avatar"
                alt=""
                width="32"
                height="32"
                loading="lazy"
                class="size-8 rounded-full bg-sunken"
              />
              <span dir="ltr">{{ person.login }}</span>
            </a>
          </li>
        </ul>
        <p class="mt-4 text-sm text-ink-3">{{ t('open.yours') }}</p>
      </div>
    </div>
  </section>
</template>
