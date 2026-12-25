<template>
  <div>
    <img
      v-show="theme === themes.Light"
      :src="imageUrl(themes.Light)"
      draggable="false"
      :alt="alt"
    />
    <img
      v-show="theme === themes.Dark"
      :src="imageUrl(themes.Dark)"
      draggable="false"
      :alt="alt"
    />
  </div>
</template>

<script>
import { Themes } from '@static/js/color-scheme'
import { currentThemeValue } from '@src/lib/color-scheme-controller'

const images = import.meta.glob('@static/img/**/*_{light,dark}-scheme.*', {
  eager: true,
  query: '?url',
  import: 'default',
})

export default {
  name: 'DarkLightImage',

  props: {
    path: {
      type: String, // i.e. 'logo/compact'
      required: true,
    },
    filename: {
      type: String, // i.e. 'logo-compact'
      required: true,
    },
    format: {
      type: String, // i.e. 'png'
      required: true,
    },
    alt: {
      type: String, // i.e. 'Logo'
      default: '',
    },
  },

  data() {
    return {
      themes: Themes,
    }
  },

  computed: {
    theme() {
      return currentThemeValue()
    },
  },

  methods: {
    imageUrl(theme) {
      const scheme = theme === Themes.Light ? 'light' : 'dark'
      return images[`/static/img/${this.path}/${this.filename}_${scheme}-scheme.${this.format}`]
    },
  },
}
</script>
