<template>
  <div v-if="active" class="loading-overlay" :class="{ 'full-page': isFullPage }">
    <b-spinner :label="$t('Loading...')" class="spinner" />
  </div>
</template>

<script>
export default {
  name: 'LoadingOverlay',

  props: {
    active: {
      type: Boolean,
      default: false,
    },
    isFullPage: {
      type: Boolean,
      default: true,
    },
  },
}
</script>

<style lang="sass" scoped>
.loading-overlay
  position: absolute
  inset: 0
  z-index: 1050
  display: flex
  align-items: center
  justify-content: center
  background-color: rgba(255, 255, 255, .5)

  &.full-page
    position: fixed

  .spinner
    width: 4rem
    height: 4rem
    color: #000
</style>
