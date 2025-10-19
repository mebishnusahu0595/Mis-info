const out = id => document.getElementById(id)
const write = txt => { out('output').textContent = JSON.stringify(txt, null, 2) }

// Auto-set API base: if the page origin is different or file://, default to http://127.0.0.1:8000
const detectedBase = (window.location.protocol === 'file:' || window.location.hostname === '' ) ? 'http://127.0.0.1:8000' : ''
const base = window.API_BASE || detectedBase || ''

function renderResult(res){
  if(!res) return write('No result')
  const outEl = document.getElementById('output')
  outEl.innerHTML = ''
  const h = document.createElement('div')
  h.innerHTML = `<strong>Label:</strong> ${res.label} <span style="margin-left:12px"><strong>Confidence:</strong> ${res.confidence}</span>`
  outEl.appendChild(h)
  if(res.explanation){
    const ex = document.createElement('div')
    ex.innerHTML = `<h4>Explanation</h4><p>${(res.explanation||'').replace(/\n/g,'<br>')}</p>`
    outEl.appendChild(ex)
  }
  if(res.sources && res.sources.length){
    const s = document.createElement('div')
    s.innerHTML = '<h4>Sources</h4>'
    res.sources.forEach(src=>{
      const item = document.createElement('div')
      item.style.borderTop='1px solid #eee'
      item.style.padding='6px 0'
      item.innerHTML = `<strong>${src.source || src.title || 'source'}</strong>: ${src.snippet || src.title || ''} <a href='${src.url || ''}' target='_blank' rel='noopener'>link</a>`
      s.appendChild(item)
    })
    outEl.appendChild(s)
  }
  if(res.evidence && res.evidence.length){
    const e = document.createElement('div')
    e.innerHTML = '<h4>Evidence</h4>'
    res.evidence.forEach(ev=>{
      const item = document.createElement('div')
      item.style.border='1px solid #ddd'
      item.style.padding='8px'
      item.style.margin='6px 0'
      item.innerHTML = `<div><strong>sim:</strong> ${ev.sim_score.toFixed(2)} <strong>nli:</strong> ${ev.nli?ev.nli.label:''}</div><div>${ev.evidence}</div>`
      e.appendChild(item)
    })
    outEl.appendChild(e)
  }
  if(res.text){
    const t = document.createElement('div')
    t.innerHTML = '<h4>Source text (truncated)</h4><pre style="background:#fafafa;padding:8px">'+res.text.substring(0,4000)+'</pre>'
    outEl.appendChild(t)
  }
}

// Post-ID based verification removed: UI now accepts only URL/text for verification

document.getElementById('btnCollect').addEventListener('click', async ()=>{
  const url = out('rssUrl').value
  if(!url){write('Enter RSS URL');return}
  write('Collecting...')
  try{
    const res = await fetch(`${base}/collect/`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({platform:'rss', params:{urls:[url]}})})
    const j = await res.json()
    write(j)
  }catch(e){write({error:e.toString()})}
})

document.getElementById('btnVerifyRaw').addEventListener('click', async ()=>{
  const url = out('verifyUrl').value
  const text = out('verifyText').value
  if(!url && !text){write('Enter URL or paste text');return}
  write('Verifying...')
  try{
    const save = document.getElementById('saveFlag').checked
    const res = await fetch(`${base}/verify/raw`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url: url||undefined, text: text||undefined, save})})
    const ct = res.headers.get('content-type') || ''
    if(!res.ok){
      // Try to show server error body for debugging
      const txt = await res.text()
      write({status: res.status, ok: res.ok, content_type: ct, body: txt})
      return
    }
    if(ct.includes('application/json')){
      const txt = await res.text()
      try{
        const j = JSON.parse(txt)
        renderResult(j)
      }catch(parseErr){
        write({error: 'Failed to parse JSON', parseError: parseErr.toString(), raw: txt})
      }
    }else{
      // Non-JSON response (likely HTML). Show raw text to help debug.
      const txt = await res.text()
      write({warning: 'Expected JSON but server returned non-JSON', status: res.status, content_type: ct, body: txt})
    }
  }catch(e){
    write({error: e.toString()})
  }
})
