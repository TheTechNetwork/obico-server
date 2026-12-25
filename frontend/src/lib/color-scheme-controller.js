import { reactive } from 'vue'
import { isLocalStorageSupported } from '@static/js/utils'
import {
  currentThemeValue as themeValue,
  defaultTheme,
  initTheme as init,
} from '@static/js/color-scheme'
import { syndicate } from '@src/lib/page-context'

export const theme = reactive({
  value: defaultTheme,
})

export function currentThemeValue(syndicate) {
  return themeValue(theme, syndicate)
}

export function initTheme() {
  const name = syndicate().name
  return init(currentThemeValue(name), name)
}

export function setTheme(newTheme) {
  theme.value = newTheme
  if (isLocalStorageSupported()) {
    localStorage.setItem('colorTheme', theme.value)
  }
  initTheme()
}
