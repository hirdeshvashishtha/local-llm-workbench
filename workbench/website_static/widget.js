(() => {
  const script = document.currentScript
  const endpoint = new URL('website-chat', script.src).href
  const host = document.createElement('div')
  const root = host.attachShadow({mode:'open'})
  const style = document.createElement('style')
  style.textContent = `
    :host { position:fixed; right:18px; bottom:18px; z-index:2147483000; font:14px system-ui,sans-serif; color:#17243a }
    button,input { font:inherit; padding:9px; border:1px solid #94a3b8; border-radius:8px }
    button { background:#1d4ed8; color:white; cursor:pointer }
    section { width:min(340px,85vw); background:white; border:1px solid #cbd5e1; border-radius:12px; padding:12px; box-shadow:0 5px 20px #0003; margin-bottom:8px }
    section[hidden] { display:none }
    #log { height:220px; overflow:auto; white-space:pre-wrap; overflow-wrap:anywhere }
    form { display:flex; gap:5px } input { min-width:0; flex:1 }
  `
  const panel = document.createElement('section')
  panel.hidden = true
  const title = document.createElement('strong')
  title.textContent = script.dataset.title || 'Website assistant'
  const log = document.createElement('div')
  log.id = 'log'
  log.setAttribute('aria-live','polite')
  const form = document.createElement('form')
  const input = document.createElement('input')
  input.placeholder = 'Ask a question'
  input.setAttribute('aria-label','Chat message')
  input.maxLength = 2000
  input.required = true
  const send = document.createElement('button')
  send.textContent = 'Send'
  form.append(input, send)
  panel.append(title, log, form)
  const toggle = document.createElement('button')
  toggle.textContent = 'Chat'
  toggle.setAttribute('aria-expanded','false')
  toggle.onclick = () => {
    panel.hidden = !panel.hidden
    toggle.setAttribute('aria-expanded', String(!panel.hidden))
    if (!panel.hidden) input.focus()
  }
  const messages = []
  function line(who, text) {
    const p = document.createElement('p')
    p.textContent = who + ': ' + text
    log.append(p)
    log.scrollTop = log.scrollHeight
  }
  form.onsubmit = async event => {
    event.preventDefault()
    const text = input.value.trim()
    if (!text || send.disabled) return
    line('You', text)
    input.value = ''
    send.disabled = true
    const next = [...messages, {role:'user', content:text}].slice(-6)
    try {
      const response = await fetch(endpoint, {
        method:'POST', credentials:'omit', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({messages:next}),
      })
      if (!response.ok) throw new Error('Chat unavailable (' + response.status + ')')
      const data = await response.json()
      line('Assistant', data.message)
      messages.splice(0, messages.length, ...[...next, {role:'assistant', content:data.message.slice(0,2000)}].slice(-6))
    } catch (error) {
      line('System', error.message)
    } finally { send.disabled = false; input.focus() }
  }
  root.append(style, panel, toggle)
  document.body.append(host)
})()
