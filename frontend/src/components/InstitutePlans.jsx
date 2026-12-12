import { useState, useEffect } from 'react'
import api from '../api/axios'

const money = (n) => `₹${Number(n || 0).toLocaleString('en-IN')}`

// Teacher/institute view: create plans, pause/resume them, see subscribers + earnings.
// Props: flash (toast function)
export default function InstitutePlans({ flash }) {
  const [plans, setPlans] = useState([])
  const [stats, setStats] = useState(null)
  const [form, setForm] = useState({ name: '', description: '', price_monthly: '' })
  const [saving, setSaving] = useState(false)

  const load = async () => {
    try {
      const [p, s] = await Promise.all([
        api.get('/subscriptions/plans/mine'),
        api.get('/subscriptions/institute/subscribers'),
      ])
      setPlans(p.data)
      setStats(s.data)
    } catch (e) { /* empty state */ }
  }

  useEffect(() => { load() }, [])

  const createPlan = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.post('/subscriptions/plans', {
        name: form.name,
        description: form.description,
        price_monthly: parseFloat(form.price_monthly),
      })
      setForm({ name: '', description: '', price_monthly: '' })
      flash?.('Plan created!')
      load()
    } catch (err) {
      flash?.(err.response?.data?.detail || 'Could not create plan', 'error')
    }
    setSaving(false)
  }

  const toggle = async (id) => {
    try {
      await api.patch(`/subscriptions/plans/${id}/toggle`)
      load()
    } catch (err) {
      flash?.('Could not update plan', 'error')
    }
  }

  // Shared look for the form inputs
  const input = {
    width: '100%', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)',
    borderRadius: 10, padding: '10px 12px', color: 'white', fontSize: 13, outline: 'none', boxSizing: 'border-box',
  }
  const label = { fontSize: 11, color: '#9ca3af', marginBottom: 4, display: 'block' }
  const card = { background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 16 }

  return (
    <div>
      <div style={{ fontSize: 16, fontWeight: 600, color: 'white', marginBottom: 4 }}>🏫 Institute Plans</div>
      <div style={{ fontSize: 12, color: '#9ca3af', marginBottom: 16 }}>
        Sell a monthly plan that unlocks all your courses for a student.
      </div>

      {/* ── Earnings summary ── */}
      {stats && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(130px,1fr))', gap: 10, marginBottom: 16 }}>
          {[
            ['Active subscribers', stats.active_subscribers, '#a78bfa'],
            ['Gross revenue', money(stats.total_gross), '#60a5fa'],
            ['Platform fee', money(stats.total_fee), '#f59e0b'],
            ['Your earnings', money(stats.total_net), '#34d399'],
          ].map(([name, value, color]) => (
            <div key={name} style={{ ...card, textAlign: 'center', padding: 12 }}>
              <div style={{ fontSize: 20, fontWeight: 700, color }}>{value}</div>
              <div style={{ fontSize: 10, color: '#6b7280', textTransform: 'uppercase', letterSpacing: 0.5, marginTop: 2 }}>{name}</div>
            </div>
          ))}
        </div>
      )}

      <div style={{ display: 'grid', gap: 16, gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))' }}>
        {/* ── Create plan form ── */}
        <form onSubmit={createPlan} style={card}>
          <div style={{ color: 'white', fontWeight: 600, fontSize: 14, marginBottom: 12 }}>Create a plan</div>
          <div style={{ marginBottom: 10 }}>
            <label style={label}>Plan name</label>
            <input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
              style={input} placeholder="e.g. NEET Complete Monthly" />
          </div>
          <div style={{ marginBottom: 10 }}>
            <label style={label}>Description (optional)</label>
            <input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })}
              style={input} placeholder="What students get" />
          </div>
          <div style={{ marginBottom: 14 }}>
            <label style={label}>Price per month (₹)</label>
            <input required type="number" min="1" value={form.price_monthly}
              onChange={e => setForm({ ...form, price_monthly: e.target.value })}
              style={input} placeholder="999" />
          </div>
          <button type="submit" disabled={saving} className="btn-primary"
            style={{ width: '100%', color: 'white', padding: '10px 0', borderRadius: 12, fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
            {saving ? 'Creating…' : 'Create plan'}
          </button>
        </form>

        {/* ── Existing plans ── */}
        <div>
          <div style={{ color: '#9ca3af', fontSize: 12, marginBottom: 8 }}>Your plans ({plans.length})</div>
          <div style={{ display: 'grid', gap: 10 }}>
            {plans.length === 0 && <div style={{ color: '#6b7280', fontSize: 13 }}>No plans yet</div>}
            {plans.map(p => (
              <div key={p.id} style={{ ...card, opacity: p.is_active ? 1 : 0.6 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ color: 'white', fontWeight: 600, fontSize: 14 }}>{p.name}</div>
                    <div style={{ color: '#9ca3af', fontSize: 11 }}>
                      {p.course_count} courses · {p.active_subscribers} subscribers
                    </div>
                  </div>
                  <div style={{ color: '#a78bfa', fontWeight: 700, fontSize: 16, flexShrink: 0 }}>{money(p.price_monthly)}/mo</div>
                </div>
                <button onClick={() => toggle(p.id)}
                  style={{ marginTop: 10, background: 'rgba(255,255,255,0.06)', color: p.is_active ? '#f59e0b' : '#34d399', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, padding: '5px 12px', fontSize: 11, cursor: 'pointer' }}>
                  {p.is_active ? 'Pause selling' : 'Resume selling'}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Subscribers ── */}
      {stats && stats.subscribers.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <div style={{ color: '#9ca3af', fontSize: 12, marginBottom: 8 }}>Subscribers</div>
          <div style={{ display: 'grid', gap: 8 }}>
            {stats.subscribers.map((s, i) => (
              <div key={i} style={{ ...card, padding: 12, display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ color: 'white', fontSize: 13, fontWeight: 500 }}>{s.name}</div>
                  <div style={{ color: '#6b7280', fontSize: 11 }}>{s.email} · {s.plan}</div>
                </div>
                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <div style={{ fontSize: 11, fontWeight: 600, color: s.status === 'active' ? '#34d399' : '#f87171' }}>{s.status}</div>
                  <div style={{ fontSize: 10, color: '#6b7280' }}>
                    {new Date(s.expires_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}