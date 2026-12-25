import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import {
  BAlert,
  BButton,
  BCard,
  BCardText,
  BCol,
  BCollapse,
  BContainer,
  BDropdown,
  BDropdownDivider,
  BDropdownItem,
  BDropdownText,
  BForm,
  BFormCheckbox,
  BFormGroup,
  BFormInput,
  BFormRadio,
  BFormRadioGroup,
  BFormSelect,
  BFormSelectOption,
  BInputGroup,
  BModal,
  BNavItem,
  BNavItemDropdown,
  BNavbar,
  BNavbarBrand,
  BNavbarNav,
  BNavbarToggle,
  BRow,
  BSpinner,
  BTab,
  BTabs,
  BTooltip,
  createBootstrap,
} from 'bootstrap-vue-next'
import { vBTooltip } from 'bootstrap-vue-next/directives/BTooltip'
import '@mdi/font/css/materialdesignicons.css'
import swal from '@src/lib/swal'
import setupSentry from '@src/lib/sentry'
import { initTheme } from '@src/lib/color-scheme-controller'
import DropdownOption from '@src/components/DropdownOption.vue'
import LoadingPlaceholder from '@src/components/LoadingPlaceholder.vue'
import SyndicateAwareSVG from '@src/components/SyndicateAwareSVG.vue'
import moment from 'moment'

import { library } from '@fortawesome/fontawesome-svg-core'
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome'
import I18NextVue from '@src/i18n/vue-plugin'
import {
  faStar,
  faFileCode,
  faCalendarDays,
  faChartPie,
  faMoneyCheckDollar,
  faCircleQuestion,
  faBell,
  faCog,
  faCirclePause,
  faCirclePlay,
  faCircleXmark,
  faPowerOff,
  faGear,
  faWandMagicSparkles,
  faRotateRight,
  faLayerGroup,
  faChevronDown,
  faRulerVertical,
  faCheck
} from '@fortawesome/free-solid-svg-icons'
import { faDiscord } from '@fortawesome/free-brands-svg-icons'
import { syndicate } from '@src/lib/page-context'
import { syndicateTextConstant } from '@src/config/syndicateText'
import { getLocalPref } from '@src/lib/pref'
import i18next from '@src/i18n/i18n.js'

const globalComponents = {
  BAlert,
  BButton,
  BCard,
  BCardText,
  BCol,
  BCollapse,
  BContainer,
  BDropdown,
  BDropdownDivider,
  BDropdownItem,
  BDropdownText,
  BForm,
  BFormCheckbox,
  BFormGroup,
  BFormInput,
  BFormRadio,
  BFormRadioGroup,
  BFormSelect,
  BFormSelectOption,
  BInputGroup,
  BModal,
  BNavItem,
  BNavItemDropdown,
  BNavbar,
  BNavbarBrand,
  BNavbarNav,
  BNavbarToggle,
  BRow,
  BSpinner,
  BTab,
  BTabs,
  BTooltip,
  DropdownOption,
  FontAwesomeIcon,
  LoadingPlaceholder,
  SyndicateAwareSVG,
}

const createObicoApp = (options) => {
  const app = createApp(options)

  app.config.globalProperties.$syndicate = syndicate().name
  app.config.globalProperties.$syndicateText =
    syndicateTextConstant[syndicate().name || 'base'] || syndicateTextConstant.base

  setupSentry(app)
  app.use(
    createBootstrap({
      // Some dialogs hold a whole page, which must not load until its dialog opens
      components: { BModal: { lazy: true, unmountLazy: true } },
    })
  )
  app.use(swal)
  app.use(I18NextVue, { i18next })
  app.mixin({
    methods: {
      errorDialog: function (errorObj, userMessage) {
        console.error('logError', errorObj)
        if (userMessage) {
          this.$swal.Reject.fire({
            title: `${this.$i18next.t('Error')}`,
            html: `<p style="line-height: 1.5; max-width: 400px; margin: 0 auto;">
              ${userMessage}.
              ${this.$i18next.t("Get help from")} <a href="https://obico.io/discord-obico-klipper">${this.$i18next.t("the {brandName} for Klipper support forum",{brandName:this.$syndicateText.brandName})}</a> ${this.$i18next.t("or")} <a href="https://obico.io/discord">${this.$i18next.t('the {brandName} general support forum',{brandName:this.$syndicateText.brandName})}</a> ${this.$i18next.t("if this error persists.")}
            </p>`,
            showConfirmButton: false,
            showCancelButton: true,
            cancelButtonText: 'Close',
          })
        }
      },
      getDocUrl(path) {
        return this.$syndicateText.docRoot + path;
      },
      getAppUrl(path) {
        if(path)
          return this.$syndicateText.appRoot + path;
        else
        return this.$syndicateText.appRoot;
      }
    },
  })

  app.directive('BTooltip', vBTooltip)
  Object.entries(globalComponents).forEach(([name, component]) => app.component(name, component))

  return app
}

export default (routes, components) => {
  initTheme()

  const router = createRouter({
    history: createWebHistory(),
    // Pages that Django puts in the template itself have no route of their own.
    routes: [...routes, { path: '/:page(.*)*', component: { render: () => null } }],
  })

  // Apply saved language preference on navigation
  router.beforeEach(() => {
    const savedLanguage = getLocalPref('user-language', null)

    if (savedLanguage && savedLanguage !== i18next.language) {
      i18next.changeLanguage(savedLanguage)
    }
  })

  library.add(
    faStar,
    faFileCode,
    faCalendarDays,
    faChartPie,
    faMoneyCheckDollar,
    faCircleQuestion,
    faBell,
    faCog,
    faDiscord,
    faRotateRight,
    faCirclePause,
    faCirclePlay,
    faCircleXmark,
    faPowerOff,
    faGear,
    faWandMagicSparkles,
    faLayerGroup,
    faChevronDown,
    faRulerVertical,
    faCheck
  )

  if (document.getElementById('app')) {
    const app = createObicoApp({ components }).use(router)

    // Pages read $route as soon as they are created, and the router finds the route first
    router.isReady().then(() => {
      window.app = app.mount('#app')
    })
  }

  // FIXME: make start of the week dynamic when/if it will be done in the backend
  moment.updateLocale('en', {
    week: {
      dow: 0, // Sunday is the first day of the week.
    },
  })
}
