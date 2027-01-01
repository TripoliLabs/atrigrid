<script setup lang="ts">
/**
 * The two-minute film about Atrigrid, in the reader's language (its captions are part
 * of the picture). Only the still loads with the page: the film is several megabytes,
 * and mobile data is expensive, so nothing of it is fetched until play is pressed.
 */
import { computed, nextTick, ref, watch } from 'vue';
import poster960 from '../assets/film/poster-960.webp';
import poster1920 from '../assets/film/poster-1920.webp';
import { imageQuality } from '../composables/useImageQuality';
import { useLocale } from '../composables/useLocale';

/**
 * The film is too heavy for git: it is put on the server once, by
 * deploy/scripts/upload-film.sh. Browsers keep it for a year, so a new cut needs a new folder.
 * To play it locally, keep a copy in public/film/ (ignored by git).
 */
const FILM = '/film/2027-01b';

const { t, locale } = useLocale();
const playing = ref(false);
const failed = ref(false);
const video = ref<HTMLVideoElement | null>(null);

/**
 * The 1080p copy is AV1, which older devices cannot play and small phones decode
 * slowly: they get the 720p H.264 one, which plays everywhere.
 */
const sources = computed(() => {
  const film = `${FILM}/${locale.value}`;
  const small = { src: `${film}-720.mp4`, type: 'video/mp4; codecs="avc1.64001f, mp4a.40.2"' };
  const wide = imageQuality() === 'high' && window.matchMedia('(min-width: 48rem)').matches;
  return wide
    ? [{ src: `${film}-1080.mp4`, type: 'video/mp4; codecs="av01.0.08M.10, mp4a.40.2"' }, small]
    : [small];
});

async function play(): Promise<void> {
  failed.value = false;
  playing.value = true;
  await nextTick();
  video.value?.focus();
  // Refused autoplay is fine: the player's own controls are on screen.
  video.value?.play().catch(() => undefined);
}

/** The browser tries the sources in order; an error on the last one means none of them plays. */
function onSourceError(index: number): void {
  if (index < sources.value.length - 1) return;
  playing.value = false;
  failed.value = true;
}

// A change of language is a different film: back to the still.
watch(locale, () => {
  playing.value = false;
  failed.value = false;
});
</script>

<template>
  <section
    id="film"
    aria-labelledby="film-title"
    class="film scroll-mt-14 text-white sm:scroll-mt-16"
  >
    <!-- beside the film on a wide screen, above it otherwise -->
    <div
      class="shell flex flex-col gap-8 pt-12 pb-4 sm:pt-16 lg:flex-row lg:items-end lg:gap-10 xl:gap-14"
    >
      <div class="lg:w-56 lg:shrink-0 lg:pb-2 xl:w-64">
        <h2
          id="film-title"
          class="text-[clamp(1.75rem,1.3rem+1.8vw,2.75rem)] leading-tight font-semibold tracking-[-0.02em]"
        >
          {{ t('mission.film.title') }}
        </h2>
        <p class="mt-3 text-lg text-white/80">{{ t('mission.film.lede') }}</p>
        <p v-if="failed" role="alert" class="mt-3 font-medium text-[#8fdcf0]">
          {{ t('mission.film.failed') }}
        </p>
      </div>
      <!-- never taller than a laptop screen, so the play button is always in view -->
      <div
        class="relative aspect-video w-full overflow-hidden rounded-panel bg-black lg:max-w-[calc((var(--stable-vh,1svh)*100-10rem)*16/9)] lg:min-w-0 lg:flex-1"
      >
        <video
          v-if="playing"
          ref="video"
          class="size-full"
          controls
          playsinline
          tabindex="-1"
          :poster="poster1920"
          :aria-label="t('mission.film.label')"
        >
          <source
            v-for="(s, i) in sources"
            :key="s.src"
            :src="s.src"
            :type="s.type"
            @error="onSourceError(i)"
          />
        </video>
        <button
          v-else
          type="button"
          class="group absolute inset-0 size-full cursor-pointer focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-[#8fdcf0]"
          :aria-label="t('mission.film.play')"
          @click="play"
        >
          <img
            :src="poster960"
            :srcset="`${poster960} 960w, ${poster1920} 1920w`"
            sizes="(min-width: 76rem) 72rem, 100vw"
            width="1920"
            height="1080"
            alt=""
            decoding="async"
            loading="lazy"
            class="size-full object-cover transition-transform duration-700 ease-out-soft motion-safe:group-hover:scale-[1.02]"
          />
          <span
            class="absolute start-4 bottom-4 inline-flex min-h-12 items-center gap-3 rounded-full bg-white py-2 ps-4 pe-5 font-medium text-[#0c2231] shadow-lg sm:start-8 sm:bottom-8 sm:min-h-14 sm:text-lg"
          >
            <!-- play signs point right in Arabic too -->
            <svg viewBox="0 0 24 24" class="size-5" fill="currentColor" aria-hidden="true">
              <path
                d="M7 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L8.5 3.64A1 1 0 0 0 7 4.5Z"
              />
            </svg>
            {{ t('mission.film.play') }}
            <span class="num font-normal text-[#526b7a]">{{ t('mission.film.length') }}</span>
          </span>
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* The statement below shares this navy: together they are the page's one dark moment. */
.film {
  background: #0c2231;
}
</style>
