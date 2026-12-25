import { h, render } from 'vue'
import Swal from 'sweetalert2/dist/sweetalert2.esm.js'

import { getLocalPref, setLocalPref } from '@src/lib/pref'

// Set when the page's app is created, so that components shown in a dialog get
// the same plugins and globals as the ones on the page.
let appContext = null

const openModal = (modalOptions, onReady, onGone) =>
  Swal.fire({
    ...modalOptions,
    customClass: {
      container: 'dark-backdrop',
    },
    html: '<div id="replace-here"></div>',
    willOpen: (el) => onReady(el.querySelector('#replace-here')),
    didDestroy: onGone,
  })

const openModalWithComponent = (component, props, modalOptions) => {
  let holder

  return openModal(
    modalOptions,
    (el) => {
      holder = el
      holder.removeAttribute('id')
      const vnode = h(component, props)
      vnode.appContext = appContext
      render(vnode, holder)
    },
    () => render(null, holder)
  )
}

const openModalWithElement = (element, props, modalOptions) =>
  openModal(modalOptions, (el) => el.replaceWith(element))

const DismissableToast = (swalOpt, dismissKey) => {
  if (!getLocalPref(dismissKey, false)) {
    const opt = {
      ...swalOpt,
      position: 'top-end',
      confirmButtonText: "Gotcha! Don't show this again.",
    }
    return Swal.fire(opt).then(function (result) {
      if (result.value) {
        setLocalPref(dismissKey, true)
        console.log(result)
      }
    })
  }
}

const swal = Object.assign(Swal.mixin({}), {
  openModalWithComponent,
  openModalWithElement,
  DismissableToast,

  Confirm: Swal.mixin({
    title: 'Are you sure?',
    showCancelButton: true,
    confirmButtonText: 'Yes',
    cancelButtonText: 'No',
    customClass: {
      container: 'dark-backdrop',
    },
  }),

  Toast: Swal.mixin({
    toast: true,
    position: 'top-end',
    showConfirmButton: false,
    timer: 5000,
  }),

  Reject: Swal.mixin({
    icon: 'error',
    customClass: {
      container: 'dark-backdrop error-alert',
    },
  }),

  Prompt: Swal.mixin({
    customClass: {
      container: 'dark-backdrop',
    },
  }),

  install(app) {
    appContext = app._context
    app.config.globalProperties.$swal = swal
  },
})

export default swal
