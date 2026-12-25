<template>
  <div class="dropzone">
    <div class="dz-message needsclick">
      <slot></slot>
    </div>
  </div>
</template>

<script>
import Dropzone from 'dropzone'
import 'dropzone/dist/dropzone.css'

export default {
  name: 'GCodeUploader',

  props: {
    options: {
      type: Object,
      required: true,
    },
  },

  emits: ['queueComplete', 'uploadError', 'sending'],

  watch: {
    options(options) {
      Object.assign(this.dropzone.options, options)
    },
  },

  mounted() {
    // Not reactive: Dropzone compares the File objects it holds
    this.dropzone = new Dropzone(this.$el, this.options)
    this.dropzone.on('queuecomplete', () => {
      // Clearing the list below can empty the queue again
      if (this.dropzone.files.length) {
        this.$emit('queueComplete', {
          accepted: this.dropzone.getAcceptedFiles().length,
          rejected: this.dropzone.getRejectedFiles().length,
        })
      }
    })
    this.dropzone.on('error', (...args) => this.$emit('uploadError', ...args))
    this.dropzone.on('sending', (...args) => this.$emit('sending', ...args))
  },

  beforeUnmount() {
    this.dropzone.destroy()
  },

  methods: {
    removeAllFiles() {
      this.dropzone.removeAllFiles()
    },
  },
}
</script>

<style lang="sass" scoped>
.dropzone :deep(.dz-message)
  margin: 2em 0
</style>
