<template>
  <li role="presentation">
    <button type="button" role="menuitem" class="dropdown-item" @click.stop="$emit('click', $event)">
      <slot></slot>
    </button>
  </li>
</template>

<script>
// A dropdown item that keeps the menu open, for menus where several can be picked
export default {
  name: 'DropdownOption',

  emits: ['click'],
}
</script>
