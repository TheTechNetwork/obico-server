<template>
  <section class="notifications">
    <h2 class="section-title">{{ $t("Notifications") }}</h2>

    <!-- FIXME: reuse NotificationSettingSwitch -->
    <div v-if="theme === 'web'" class="row">
      <div class="col-12 col-form-label">
        <saving-animation
          :errors="errorMessages.notification_enabled"
          :saving="saving.notification_enabled"
        >
          <div class="form-check form-check-inline">
            <input
              id="id_notification_enabled"
              v-model="notificationsEnabled"
              type="checkbox"
              class="form-check-input"
            />
            <label class="form-check-label" for="id_notification_enabled">
              {{$t("Enable notifications")}}
            </label>
          </div>
        </saving-animation>
      </div>
    </div>
    <div v-else>
      <saving-animation
        :errors="errorMessages.notification_enabled"
        :saving="saving.notification_enabled"
      >
        <div class="mobile-setting-item-wrapper">
          <div class="setting-item-text">
            <label for="id_notification_enabled">{{ $t("Enable notifications") }}</label>
          </div>
          <div class="setting-item-switch">
            <on-off-toggle
              v-model="notificationsEnabled"
              :theme="theme"
            />
          </div>
        </div>
      </saving-animation>
    </div>
  </section>
</template>

<script>
import OnOffToggle from '@src/components/OnOffToggle.vue'
import SavingAnimation from '@src/components/SavingAnimation.vue'
import { mobilePlatform } from '@src/lib/page-context'

export default {
  name: 'GeneralNotifications',

  components: {
    OnOffToggle,
    SavingAnimation,
  },

  props: {
    errorMessages: {
      type: Object,
      required: true,
    },
    saving: {
      type: Object,
      required: true,
    },
    user: {
      type: Object,
      required: true,
    },
  },

  emits: ['updateSetting'],

  data() {
    return {
      notificationsEnabled: this.user.notification_enabled,
    }
  },

  computed: {
    // FIXME: remove after NotificationSettingSwitch reuse
    theme() {
      const platform = mobilePlatform()
      if (!platform) {
        return 'web'
      } else {
        return platform === 'ios' ? 'ios' : 'material'
      }
    },
  },

  watch: {
    notificationsEnabled: function (newVal, prevVal) {
      this.$emit('updateSetting', 'notification_enabled', newVal)
    },
  },
}
</script>

<style lang="sass" scoped>
// FIXME: remove after NotificationSettingSwitch reuse
.setting-description
  font-size: 14px
  margin-bottom: 0
.mobile-setting-item-wrapper
  display: flex
  align-items: center
  gap: .5rem
  padding: 10px 0
  border-bottom: 1px solid var(--color-divider)
  &.is-subcategory
    margin-left: 1rem
  .setting-item-text
    flex: 1
  .setting-item-switch
    flex: 0 0 1
  label
    margin-bottom: 0
</style>
