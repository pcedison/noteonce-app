// In-memory design exercise. No application imports, storage, network or billing.
const plans = new Set(['Pro', 'Pro-own-AI', 'AI+'])
const providers = new Set(['device', 'chatgpt-stub', 'claude-stub', 'compatible-stub', 'plus-stub'])
const periods = new Set(['day', 'week', 'month', 'year', 'anniversary'])

export function session() {
  let generation = 0, selected = null, account = null
  const receipts = new Map()
  const disable = () => { generation++; selected = null }
  return {
    switchAccount(id) { disable(); account = id },
    consent(id) { disable(); if (providers.has(id)) selected = id },
    revoke: disable,
    // A subscription alone must never enable a provider.
    async parse(question, fake, {online=true, timeout=100}={}) {
      const serial = ++generation
      if (!selected || (!account && selected !== 'device') || (!online && selected !== 'device') ||
          typeof question !== 'string' || !question.trim() || question.length > 200) return null
      let timer
      try {
        const adapter = fake[selected]
        const expiry = new Promise(resolve => { timer = setTimeout(() => resolve(null), timeout) })
        const result = await Promise.race([adapter(question), expiry])
        if (serial !== generation || !result || Object.keys(result).sort().join() !== 'intent,topic' ||
            !['buy','visit','text','remind'].includes(result.intent) ||
            typeof result.topic !== 'string' || !result.topic.trim() || !question.includes(result.topic)) return null
        // Only a proposal. Local semantic checks and confirmation remain mandatory where needed.
        return {intent:result.intent, topic:result.topic}
      } catch { return null } finally { clearTimeout(timer) }
    },
    restore(receipt) {
      if (!account || receipt.account !== account || !plans.has(receipt.plan) ||
          !Number.isSafeInteger(receipt.until)) return false
      const old = receipts.get(account)
      if (old && old.until >= receipt.until) return false
      receipts.set(account, {plan:receipt.plan, until:receipt.until, renew:true})
      return true
    },
    cancel() { const r = receipts.get(account); if (r) r.renew = false },
    rights(now) {
      const r = receipts.get(account)
      return {plan:r && now < r.until ? r.plan : 'Free', renew:Boolean(r?.renew && now < r.until),
              local:['add','search','backup','export']}
    }
  }
}

// Stable revision IDs. Concurrent branches stay visible until explicitly resolved.
export function replica(account) {
  const history = new Map()
  let enabled = false
  return {
    connect(value) { enabled = value === true },
    receive(event) {
      if (!enabled || event.account !== account || !event.id || !event.revision) return 'denied'
      const versions = history.get(event.id) ?? new Map()
      const prior = versions.get(event.revision)
      if (prior) return prior.parent === event.parent && prior.value === event.value ? 'duplicate' : 'collision'
      if (event.parent && !versions.has(event.parent)) return 'missing-base'
      if (event.value !== null && typeof event.value !== 'string') return 'denied'
      versions.set(event.revision, {parent:event.parent, value:event.value})
      history.set(event.id, versions)
      return 'stored'
    },
    heads(id) {
      const versions = history.get(id) ?? new Map()
      const parents = new Set([...versions.values()].map(v => v.parent))
      return [...versions].filter(([rev]) => !parents.has(rev)).map(([revision,v]) => ({revision,value:v.value}))
    },
    backup() { return structuredClone(history) }
  }
}

// Callers supply local calendar keys. UTC arithmetic avoids DST day-length changes.
function day(key) {
  if (typeof key !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(key)) return null
  const date = new Date(key + 'T00:00:00Z')
  return Number.isFinite(+date) && date.toISOString().slice(0,10) === key ? date : null
}

export function review(records, period, enabled, today) {
  if (!periods.has(period) || !enabled.has(period)) return null
  const now = day(today)
  if (!now) return null
  const monday = +now - ((now.getUTCDay()+6)%7)*86400000
  const inPeriod = key => {
    const date = day(key)
    if (!date || date > now) return false
    switch(period) {
      case 'day': return key === today
      case 'week': return +date >= monday
      case 'month': return key.slice(0,7) === today.slice(0,7)
      case 'year': return key.slice(0,4) === today.slice(0,4)
      case 'anniversary': return date < now && key.slice(5) === today.slice(5)
    }
  }
  const count = records.filter(n => n.private === false && !n.detail?.priv && n.done === true && inPeriod(n.date)).length
  return count ? {period,count} : null
}

export function preview(records, period, enabled, today) {
  const summary = review(records, period, enabled, today)
  if (!summary) return null
  let active = true
  const card = Object.freeze({style:'green', completed:summary.count, period:summary.period})
  return {card, finish(confirmed) {
    if (!active) return null
    active = false
    if (confirmed !== true) return null
    const current = review(records, period, enabled, today)
    return current?.count === card.completed ? {...card} : null
  }}
}
