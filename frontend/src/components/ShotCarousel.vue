<template>
  <carousel
    ref="carousel"
    v-model="current"
    height="auto"
    :transition="500"
    :wrap-around="shots.length > 1"
    @slide-end="$emit('change', $event.currentSlideIndex)"
  >
    <slide v-for="(shot, i) in shots" :key="shot.id">
      <slot :shot="shot" :index="i"></slot>
    </slide>
    <template #addons>
      <div class="dots">
        <button
          v-for="(shot, i) in shots"
          :key="shot.id"
          type="button"
          :class="dotClass(shot, i)"
          :aria-label="String(i + 1)"
          @click="$refs.carousel.slideTo(i)"
        >
          &bull;
        </button>
      </div>
    </template>
  </carousel>
</template>

<script>
import { Carousel, Slide } from 'vue3-carousel'
import 'vue3-carousel/carousel.css'

// Snapshots shown one at a time, with a dot for each that tells if it was answered
export default {
  name: 'ShotCarousel',

  components: {
    Carousel,
    Slide,
  },

  props: {
    shots: {
      type: Array,
      required: true,
    },
  },

  emits: ['change'],

  data() {
    return {
      current: 0,
    }
  },

  methods: {
    prev() {
      this.$refs.carousel.prev()
    },
    next() {
      this.$refs.carousel.next()
    },
    dotClass(shot, i) {
      if (i === this.current) {
        return 'visiting'
      }
      return shot.answered_at || shot.labels ? 'text-success' : 'unvisited'
    },
  },
}
</script>

<style lang="sass" scoped>
:deep(.carousel__slide)
  display: block
  text-align: left

.dots
  text-align: center

  button
    padding: 0 .5rem
    border: 0
    background: none
    font-size: 1rem

.visiting
  color: var(--color-primary)

.unvisited
  color: var(--color-divider)
</style>
