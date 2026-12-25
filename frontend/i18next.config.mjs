import { defineConfig } from 'i18next-cli'
import { compileScript, compileTemplate, parse } from 'vue/compiler-sfc'

// i18next-cli reads JavaScript only, so hand it what the .vue files compile to
const vue = {
  name: 'vue',
  onLoad(source, filename) {
    if (!filename.endsWith('.vue')) return undefined
    const { descriptor } = parse(source, { filename })
    const { template, script } = descriptor
    return [
      script && compileScript(descriptor, { id: filename }).content,
      template && compileTemplate({ source: template.content, filename, id: filename }).code,
    ].join('\n')
  },
}

export default defineConfig({
  plugins: [vue],
  locales: [
    'en', 'zh-CN', 'zh-TW', 'ca', 'cs', 'de', 'es', 'fr', 'hu', 'it', 'ja', 'ko', 'nl', 'pl',
    'pt-BR', 'ru', 'sv', 'tr', 'uk',
  ],
  extract: {
    input: ['./src/**/*.vue', './src/**/*.js'],
    output: './src/i18n/locales/{{language}}.json',
    // The keys are the English texts, which contain dots and colons
    keySeparator: false,
    nsSeparator: false,
    functions: ['$t', '*.$t', '*.t'],
    defaultValue: '',
    sort: false,
  },
})
