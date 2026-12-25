<template>
  <div class="obico-gauge-container">
    <span id="title" :style="{ color: titleColor }">{{ titleText }}</span>
    <div class="obico-gauge">
      <svg width="240" height="240" viewBox="-120 -120 240 240" aria-hidden="true">
        <path class="plate" :d="arc(94, 114)" />
        <path
          v-for="(color, index) in colors.bands"
          :key="index"
          :d="arc(95, 112, index * 60 + 0.7, index * 60 + 59.3)"
          :fill="color"
        />
        <line
          v-for="angle in [15, 30, 45, 75, 90, 105, 135, 150, 165]"
          :key="angle"
          class="tick"
          x1="-112"
          x2="-104"
          :transform="`rotate(${angle})`"
        />
        <g class="needle" :style="{ transform: `rotate(${needleAngle}deg)` }">
          <path d="M -101 -1 L 24 -2.5 V 0 H -101 Z" :fill="colors.needleShade" />
          <path d="M -101 1 L 24 2.5 V 0 H -101 Z" :fill="colors.needle" />
        </g>
        <circle class="hub" r="11" />
      </svg>
    </div>
    <hr />
  </div>
</template>

<script>
import { Themes } from '@static/js/color-scheme'
import { currentThemeValue } from '@src/lib/color-scheme-controller'

export default {
  name: 'FailureDetectionGauge',
  props: {
    normalizedP: {
      type: Number,
      required: true,
    },

    isWatching: {
      type: Boolean,
      default: true,
    },
  },

  computed: {
    colors() {
      if (this.isWatching) {
        return { bands: ['#5cb85c', '#f0ad4e', '#d9534f'], needle: '#f59084', needleShade: '#c4a09b' }
      }
      return currentThemeValue() === Themes.Light
        ? { bands: ['#929292', '#b7b7b7', '#7b7b7b'], needle: '#2d3e4f', needleShade: '#2d3e4f' }
        : { bands: ['#8395a7', '#a8bacc', '#6c7e90'], needle: '#ffffff', needleShade: '#ffffff' }
    },
    needleAngle() {
      return Math.min(Math.max(this.value, 0), 100) * 1.8
    },
    value() {
      return this.normalizedP * 100
    },
    titleText() {
      if (!this.isWatching) {
        return `${this.$i18next.t('Not Watching')}`
      }
      switch (this.level()) {
        case 0:
          return `${this.$i18next.t('Looking Good')}`
        case 1:
          return `${this.$i18next.t('Fishy...')}`
        case 2:
          return `${this.$i18next.t('Failing!')}`
        default:
          return `${this.$i18next.t("Looking Good")}`
      }
    },
    titleColor() {
      if (!this.isWatching) {
        return 'var(--color-text-secondary)'
      }
      switch (this.level()) {
        case 0:
          return '#5cb85c'
        case 1:
          return '#f0ad4e'
        case 2:
          return '#d9534f'
        default:
          return '#5cb85c'
      }
    },
  },

  methods: {
    // A band of the half circle, in degrees from its left end
    arc(inner, outer, from = 0, to = 180) {
      const point = (radius, angle) => {
        const radians = (angle * Math.PI) / 180
        return `${-radius * Math.cos(radians)} ${-radius * Math.sin(radians)}`
      }
      return (
        `M ${point(outer, from)} A ${outer} ${outer} 0 0 1 ${point(outer, to)} ` +
        `L ${point(inner, to)} A ${inner} ${inner} 0 0 0 ${point(inner, from)} Z`
      )
    },
    level() {
      if (this.value > 66) {
        return 2
      } else if (this.value > 33) {
        return 1
      } else {
        return 0
      }
    },
  },
}
</script>

<style lang="sass" scoped>
#title
  position: absolute
  left: 0px
  text-align: center
  width: 100%
  top: 50%

.obico-gauge-container
  position: relative
  padding: 0 16px
  .obico-gauge
    text-align: center
    padding: 8px
    margin-bottom: -150px
    pointer-events: none
  .plate
    fill: #EBEBEB
  .tick
    stroke: #666
  .needle
    transition: transform .5s cubic-bezier(.34, 1.56, .64, 1)
    filter: drop-shadow(1px 1px 2px rgba(0, 0, 0, .25))
  .hub
    fill: #EBEBEB
    stroke: #D5D5D5
    stroke-width: 2
  hr
    background-color: #EBEBEB
    height: 1px
    margin-top: 15px
</style>
