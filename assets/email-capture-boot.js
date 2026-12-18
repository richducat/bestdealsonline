// Classic script so the Vite homepage build does not try to bundle the module.
// Registers immediately, before React replaces the crawlable form, so a fast
// submit cannot fall through to the mailto action while Firestore is loading.
(function () {
  var ready = false

  function markReady() {
    ready = true
  }

  document.addEventListener(
    'submit',
    function (event) {
      var form = event.target
      if (!form || !form.hasAttribute || !form.hasAttribute('data-email-capture')) return
      if (ready) return
      event.preventDefault()
      event.stopPropagation()
      import('/assets/email-capture.js')
        .then(function (mod) {
          markReady()
          return mod.handleSubmit(event)
        })
        .catch(function () {
          var status = form.querySelector('[data-email-status]')
          if (status) {
            status.textContent =
              "The list didn't load. Email contact@bestdealsonline.us and we'll add you."
          }
        })
    },
    true
  )

  import('/assets/email-capture.js').then(markReady).catch(function () {})
})()
