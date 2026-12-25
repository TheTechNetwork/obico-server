<template>
  <b-modal
    id="b-modal-confirm-delete"
    ref="modal"
    centered
    size="sm"
    no-header
    focus="ok"
    ok-variant="danger"
    :ok-title="$t('Delete')"
    :cancel-title="$t('Cancel')"
    @ok="deleteItem"
    @hidden="isOpen = false"
  >
    {{ $t('Are you sure?') }}
  </b-modal>
</template>

<script>
import urls from '@config/server-urls'
import axios from 'axios'

export default {
  name: 'DeleteConfirmationModal',

  props: {
    item: {
      type: Object,
      default: null,
    },
  },

  emits: ['deleted'],

  data() {
    return {
      isOpen: false,
    }
  },

  methods: {
    show() {
      this.isOpen = true
      this.$refs.modal.show()
    },
    async deleteItem() {
      try {
        const url = this.item.filename
          ? urls.gcodeFile(this.item.id)
          : urls.gcodeFolder(this.item.id)
        await axios.delete(url)
      } catch (error) {
        this.errorDialog(error, `${this.$i18next.t('Failed to delete item')}`)
        return
      }

      this.$emit('deleted')
    },
  },
}
</script>

<style lang="sass">
#b-modal-confirm-delete
  .modal-body
    font-size: 1.125rem
    text-align: center
  .modal-footer
    justify-content: center
</style>
