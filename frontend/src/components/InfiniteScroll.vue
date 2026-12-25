<template>
  <div>
    <slot></slot>
  </div>
</template>

<script>
import throttle from 'lodash/throttle'

// Calls handler while its content is in view, to load the next page of a list
export default {
  name: 'InfiniteScroll',

  props: {
    handler: {
      type: Function,
      required: true,
    },
    shouldHandle: {
      type: Boolean,
      default: true,
    },
    scrollContainerId: {
      // The element that scrolls, when it isn't the window
      type: String,
      default: null,
    },
  },

  mounted() {
    this.check()
    this.onScroll = throttle(this.check, 200)
    this.scrollContainer = document.getElementById(this.scrollContainerId) || window
    this.scrollContainer.addEventListener('scroll', this.onScroll)
    window.addEventListener('resize', this.onScroll)
  },

  beforeUnmount() {
    this.onScroll.cancel()
    this.scrollContainer.removeEventListener('scroll', this.onScroll)
    window.removeEventListener('resize', this.onScroll)
  },

  methods: {
    check() {
      const { top, bottom, left, right } = this.$el.getBoundingClientRect()
      const inView =
        bottom >= 0 && right >= 0 && top <= window.innerHeight && left <= window.innerWidth
      if (this.shouldHandle && inView) {
        this.handler()
      }
    },
  },
}
</script>
