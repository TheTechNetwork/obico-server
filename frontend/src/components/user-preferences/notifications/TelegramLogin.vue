<template>
  <div></div>
</template>

<script>
// Telegram's own login button: https://core.telegram.org/widgets/login
export default {
  name: 'TelegramLogin',

  props: {
    botName: {
      type: String,
      required: true,
    },
  },

  emits: ['login'],

  mounted() {
    window.onTelegramAuth = (user) => this.$emit('login', user)

    const script = document.createElement('script')
    script.async = true
    script.src = 'https://telegram.org/js/telegram-widget.js?22'
    script.setAttribute('data-telegram-login', this.botName)
    script.setAttribute('data-size', 'large')
    script.setAttribute('data-userpic', 'true')
    script.setAttribute('data-request-access', 'write')
    script.setAttribute('data-onauth', 'onTelegramAuth(user)')
    this.$el.appendChild(script)
  },

  beforeUnmount() {
    delete window.onTelegramAuth
  },
}
</script>
