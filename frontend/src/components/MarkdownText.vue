<template>
  <!-- markdown-it escapes any HTML in the text -->
  <div v-html="html"></div>
</template>

<script>
import MarkdownIt from 'markdown-it'

const markdown = new MarkdownIt({ html: false, linkify: true, breaks: true })

export default {
  name: 'MarkdownText',

  props: {
    text: {
      type: String,
      default: '',
    },
  },

  computed: {
    html() {
      return markdown.render(this.text || '')
    },
  },
}
</script>
