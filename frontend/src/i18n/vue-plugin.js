import { shallowRef } from 'vue'

const SLOT_NAME = /\{\s*([a-z0-9-]+)\s*\}/gi

// <i18next :translation="$t('Read {link} first')"><template #link>...</template></i18next>
// puts each slot where the translation names it.
function I18next({ translation }, { slots }) {
  const nodes = []
  let end = 0
  for (const match of translation.matchAll(SLOT_NAME)) {
    nodes.push(translation.slice(end, match.index))
    nodes.push(...(slots[match[1]]?.() ?? [match[0]]))
    end = match.index + match[0].length
  }
  nodes.push(translation.slice(end))
  return nodes
}
I18next.props = { translation: { type: String, required: true } }

// Gives every component $t, $i18next and <i18next>, and renders them again when the
// language changes.
export default {
  install(app, { i18next }) {
    const language = shallowRef(i18next.language)
    i18next.on('languageChanged', (newLanguage) => {
      language.value = newLanguage
    })

    const translated = {
      get: (target, prop) => {
        language.value // read, so that Vue knows the component depends on it
        const value = target[prop]
        return typeof value === 'function' ? value.bind(target) : value
      },
    }
    const reactive = new Proxy(i18next, translated)
    app.config.globalProperties.$i18next = reactive
    app.config.globalProperties.$t = (...args) => reactive.t(...args)
    // eslint-disable-next-line vue/multi-word-component-names
    app.component('i18next', I18next)
  },
}
