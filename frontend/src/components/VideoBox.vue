<template>
  <div class="card-img-top">
    <video
      class="video-player"
      :class="{ fluid }"
      :src="videoUrl"
      :poster="posterUrl"
      :autoplay="autoplay"
      :controlslist="defaultFullScreenToggle ? 'nodownload' : 'nodownload nofullscreen'"
      controls
      muted
      playsinline
      preload="none"
      @timeupdate="onTimeUpdate"
    ></video>
    <div class="buttons-container">
      <a
        v-if="downloadBtn"
        class="action-btn"
        role="button"
        title="Download"
        @click="$emit('download')"
      >
        <i class="fas fa-download" aria-hidden="true"></i>
      </a>
      <a
        v-if="fullscreenBtn"
        class="action-btn"
        role="button"
        title="Full screen"
        @click="$emit('fullscreen')"
      >
        <i class="fa fa-expand" aria-hidden="true"></i>
      </a>
      <a
        v-if="exitFullscreenBtn"
        class="action-btn"
        role="button"
        title="Exit full screen"
        @click="$emit('exitFullscreen')"
      >
        <i class="fa fa-times" aria-hidden="true"></i>
      </a>
    </div>
  </div>
</template>

<script>
export default {
  name: 'VideoBox',
  props: {
    videoUrl: {
      type: String,
      required: true,
    },
    posterUrl: {
      type: String,
      default: null,
    },
    fullscreenBtn: {
      type: Boolean,
      default: true,
    },
    exitFullscreenBtn: {
      type: Boolean,
      default: false,
    },
    downloadBtn: {
      type: Boolean,
      default: false,
    },
    fluid: {
      type: Boolean,
      default: true,
    },
    autoplay: {
      type: Boolean,
      default: false,
    },
    defaultFullScreenToggle: {
      type: Boolean,
      default: false,
    },
  },

  emits: ['download', 'fullscreen', 'exitFullscreen', 'timeupdate'],

  methods: {
    onTimeUpdate({ target }) {
      this.$emit('timeupdate', target.currentTime / target.duration)
    },
  },
}
</script>

<style lang="sass" scoped>
.card-img-top
  position: relative
  background-color: black

  .video-player
    display: block
    width: 100%
    object-fit: contain

    &.fluid
      aspect-ratio: 16 / 9

  .buttons-container
    position: absolute
    top: 0
    right: 0
    padding: 0.5rem
    background-color: rgba(0,0,0,0.7)

  a.action-btn
    padding: 0.5rem
    color: rgba(255,255,255,0.5)
    font-size: 1.5rem
    transition: all .3s ease-out
    &:hover
      color: rgba(255,255,255,0.9)
</style>
