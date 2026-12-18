// Weekly deals signup. Same Firestore `leads` collection as /deal-check.html.
// If Firestore is unreachable, keep the address on this device and say so.
// With JavaScript off, the form falls through to mailto:contact@bestdealsonline.us.

import { saveLead } from './bdo-account.js'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function ensureStyles() {
  if (document.getElementById('bdo-email-capture-style')) return
  const style = document.createElement('style')
  style.id = 'bdo-email-capture-style'
  style.textContent = `
    .bdo-email{box-sizing:border-box;margin:1.5rem auto;max-width:40rem;background:#fff;color:#382c22;border:1px solid #ede0ce;border-radius:1.25rem;padding:1.25rem 1.25rem 1rem;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
    .bdo-email h2{margin:0 0 .35rem;font-size:1.35rem;line-height:1.25;font-weight:700}
    .bdo-email p{margin:.35rem 0 0;font-size:1rem;line-height:1.45}
    .bdo-email form{margin-top:.85rem}
    .bdo-email-field{display:flex;flex-direction:column;align-items:flex-start;gap:.25rem;margin-block-end:1rem}
    .bdo-email label{font-weight:700;font-size:1rem}
    .bdo-email input[type="email"]{width:100%;box-sizing:border-box;font:inherit;font-size:max(1rem,1em);min-height:48px;padding:.75rem;border:1px solid #767676;border-radius:.75rem;background:#fff;color:#382c22}
    .bdo-email input[type="email"]:focus-visible{outline:3px solid #9a4826;outline-offset:2px}
    .bdo-email input[type="email"]:user-invalid{border-color:#9a4826;background:#fff7f4}
    .bdo-email button[type="submit"]{min-height:48px;padding:.75rem 1.25rem;border:0;border-radius:999px;background:#b85c38;color:#faf5ee;font:inherit;font-size:1rem;font-weight:700;cursor:pointer}
    .bdo-email button[type="submit"]:focus-visible{outline:3px solid #382c22;outline-offset:2px}
    .bdo-email button[type="submit"]:disabled{opacity:.7;cursor:progress}
    .bdo-email-fine{margin-top:.75rem;font-size:.875rem;color:#6b584a}
    .bdo-email-fine a{color:#9a4826}
    .bdo-email [data-email-status]{min-height:1.4em;font-weight:600}
    .bdo-hp{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}
  `
  document.head.appendChild(style)
}

function statusEl(form) {
  return form.querySelector('[data-email-status]')
}

function setStatus(form, message) {
  const status = statusEl(form)
  if (status) status.textContent = message
}

function reportSignup(source, method) {
  window.dispatchEvent(
    new CustomEvent('bdo-email-signup', {
      detail: { source: source || 'weekly-deals', method },
    })
  )
}

export async function handleSubmit(event) {
  const form = event.target
  if (!(form instanceof HTMLFormElement) || !form.hasAttribute('data-email-capture')) return
  event.preventDefault()

  const input = form.querySelector('input[type="email"]')
  const button = form.querySelector('button[type="submit"]')
  const honeypot = form.querySelector('input[name="company"]')
  if (!input || !button) return

  if (honeypot && String(honeypot.value || '').trim()) {
    setStatus(form, "You're on the list. Watch for one weekly note — no fake sales.")
    form.reset()
    return
  }

  const email = String(input.value || '').trim()
  if (!input.checkValidity() || !EMAIL_RE.test(email)) {
    input.setAttribute('aria-invalid', 'true')
    input.setCustomValidity('Enter an email address in the format you@example.com.')
    input.reportValidity()
    setStatus(form, 'Enter an email address in the format you@example.com.')
    input.focus()
    return
  }
  input.setCustomValidity('')
  input.removeAttribute('aria-invalid')

  const source = form.getAttribute('data-source') || 'weekly-deals'
  const previousLabel = button.textContent
  button.disabled = true
  button.textContent = 'Sending…'
  setStatus(form, '')

  try {
    await saveLead({
      lookingFor: 'weekly real deals',
      email,
      source: `weekly:${source}`.slice(0, 50),
      url: window.location.href.slice(0, 480),
    })
    reportSignup(source, 'firestore')
    form.reset()
    setStatus(form, "You're on the list. One email a week — real deals, no fake sales.")
  } catch (_) {
    try {
      const key = 'bdo.weeklyEmailQueue'
      const queue = JSON.parse(localStorage.getItem(key) || '[]')
      queue.push({ email, source, at: Date.now() })
      localStorage.setItem(key, JSON.stringify(queue.slice(-20)))
    } catch (__) {}
    reportSignup(source, 'local_fallback')
    setStatus(
      form,
      "We saved this on your device, but the list didn't confirm. Submit again in a moment, or email contact@bestdealsonline.us."
    )
  } finally {
    button.disabled = false
    button.textContent = previousLabel
  }
}

function onInput(event) {
  const input = event.target
  if (!input || !input.matches || !input.matches('input[type="email"]')) return
  const form = input.form
  if (!form || !form.hasAttribute('data-email-capture')) return
  input.setCustomValidity('')
  if (input.validity.valid) input.removeAttribute('aria-invalid')
}

function onSubmit(event) {
  handleSubmit(event)
}

ensureStyles()
document.addEventListener('submit', onSubmit)
document.addEventListener('input', onInput)
