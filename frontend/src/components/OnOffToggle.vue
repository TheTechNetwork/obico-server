<template>
  <label class="onoff-toggle" :class="[theme, { disabled }]">
    <input
      type="checkbox"
      role="switch"
      :checked="modelValue"
      :disabled="disabled"
      @change="$emit('update:modelValue', $event.target.checked)"
    />
    <span class="track"><span class="thumb"></span></span>
  </label>
</template>

<script>
// The on/off switch of the mobile apps' settings pages
export default {
  name: 'OnOffToggle',

  props: {
    modelValue: {
      type: Boolean,
      default: false,
    },
    theme: {
      // 'ios' or 'material'
      type: String,
      default: 'ios',
    },
    disabled: {
      type: Boolean,
      default: false,
    },
  },

  emits: ['update:modelValue'],
}
</script>

<style lang="sass" scoped>
.onoff-toggle
  --track-width: 48px
  --track-height: 24px
  --thumb-size: 22px
  --thumb-inset: 1px
  --track-on: var(--color-primary)
  --thumb-color: #fff
  display: inline-block
  position: relative
  margin: 0
  line-height: 0
  cursor: pointer

  &.material
    --track-width: 30px
    --track-height: 12px
    --thumb-size: 18px
    --thumb-inset: 0px
    --track-on: var(--color-primary-muted)
    --thumb-color: var(--color-primary)

  &.disabled
    cursor: default
    opacity: .5

  input
    position: absolute
    opacity: 0
    width: 100%
    height: 100%
    margin: 0
    cursor: inherit

  .track
    display: inline-flex
    align-items: center
    width: var(--track-width)
    height: var(--track-height)
    border-radius: var(--track-height)
    background: var(--color-divider)
    transition: background-color .2s

  .thumb
    width: var(--thumb-size)
    height: var(--thumb-size)
    flex-shrink: 0
    border-radius: 50%
    background: var(--thumb-color)
    box-shadow: 0 1px 3px rgba(0, 0, 0, .3)
    transform: translateX(var(--thumb-inset))
    transition: transform .2s

  input:checked + .track
    background: var(--track-on)

    .thumb
      transform: translateX(calc(var(--track-width) - var(--thumb-size) - var(--thumb-inset)))

  input:focus-visible + .track
    outline: 2px solid var(--color-primary)
    outline-offset: 2px
</style>
