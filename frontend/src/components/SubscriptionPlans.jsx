import { useState, useEffect } from 'react'
import api from '../api/axios'

// Loads Razorpay's checkout script once (skips if already on the page)
function loadRazorpay() {
  return new Promise((resolve) => {
    if (window.Razorpay) return resolve(true)
    const s = document.createElement('script')
    s.src = 'https://checkout.razorpay.com/v1/checkout.js'
    s.onload = () => resolve(true)
    s.onerror = () => resolve(false)
    document.body.appendChild(s)
  })
}

// Student view: browse institute plans, subscribe, renew, see days left.
// Props: user, onChange (reload enrollments after a purchase), flash (toast)
export default function SubscriptionPlans({ user, onChange, flash }) {
  const [plans, setPlans] = useState([])
  const [mine, setMine] = useState([])
  const [loading, setLoading] = useState(true)
  const [busyId, setBusyId] = useState(null)

  const load = async () => {
    try {
      const [p, m] = await Promise.all([
        api.get('/subscriptions/plans/browse'),
        api.get('/subscriptions/my'),
      ])
      setPlans(p.data)
      setMine(m.data)
    } catch (e) { /* show empty state */ }
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  // Works for both first purchase and renewal (backend extends expiry)
  const subscribe = async (plan) => {
    setBusyId(plan.id)
    try {
      const ready = await loadRazorpay()
      if (!ready) throw new Error('Could not load the payment window. Check your internet.')

      const { data: order } = await api.post('/subscriptions/checkout', { plan_id: plan.id })

      const rzp = new window.Razorpay({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        order_id: order.order_id,
        name: 'Learnly',
        description: `${plan.name || plan.plan_name} - monthly plan`,
        prefill: { name: user?.name, email: user?.email },
        theme: { color: '#7c3aed' },
        // Razorpay calls this after a successful payment
        handler: async (resp) => {
          try {
            await api.post('/subscriptions/verify', { plan_id: plan.id, ...resp })
            flash?.('Subscription active! All courses unlocked 🎉')
            await load()
            onChange?.()
          } catch (e) {
            flash?.(e.response?.data?.detail || 'Verification failed', 'error')
          }
          setBusyId(null)
        },
        modal: { ondismiss: () => setBusyId(null) },
      })
      rzp.open()
    } catch (e) {
      flash?.(e.response?.data?.detail || e.message || 'Could not start payment', 'error')
      setBusyId(null)
    }
  }

  if (loading) {
    return <div style={{ color: '#6b7280', fontSize: 13, padding: 24, textAlign: 'center' }}>Loading plans…</div>
  }

  const active = mine.filter(s => s.status === 'active')

  return (
    <div>
      <div style={{ fontSize: 16, fontWeight: 600, color: 'white', marginBottom: 4 }}>⭐ Institute Plans</div>
      <div style={{ fontSize: 12, color: '#9ca3af', marginBottom: 16 }}>
        One monthly plan unlocks every course from an institute.
      </div>

      {/* ── Active subscriptions ── */}
      {active.length > 0 && (
        <div style={{ marginBottom: 20 }}>
          <div style={{ fontSize: 12, color: '#a78bfa', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: 1 }}>
            My subscriptions
          </div>
          <div style={{ display: 'grid', gap: 10 }}>
            {active.map(s => (
              <div key={s.id} style={{ background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)', borderRadius: 14, padding: 14 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ color: 'white', fontWeight: 600, fontSize: 14 }}>{s.plan_name}</div>
                    <div style={{ color: '#9ca3af', fontSize: 11 }}>{s.institute_name} · {s.course_count} courses</div>
                  </div>
                  <div style={{ textAlign: 'right', flexShrink: 0 }}>
                    <div style={{ color: s.days_left <= 3 ? '#f59e0b' : '#34d399', fontWeight: 700, fontSize: 18 }}>{s.days_left}d</div>
                    <div style={{ color: '#6b7280', fontSize: 10 }}>left</div>
                  </div>
                </div>
                {/* validity bar (based on a 30-day plan) */}
                <div style={{ height: 4, borderRadius: 10, background: 'rgba(255,255,255,0.08)', margin: '10px 0', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${Math.min(100, (s.days_left / 30) * 100)}%`, background: 'linear-gradient(90deg,#7c3aed,#06b6d4)' }} />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ fontSize: 11, color: '#9ca3af' }}>
                    Valid till {new Date(s.expires_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                  </div>
                  <button onClick={() => subscribe({ id: s.plan_id, name: s.plan_name })}
                    disabled={busyId === s.plan_id}
                    style={{ background: 'rgba(124,58,237,0.2)', color: '#a78bfa', border: '1px solid rgba(124,58,237,0.3)', borderRadius: 10, padding: '6px 14px', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}>
                    {busyId === s.plan_id ? 'Please wait…' : 'Renew +30 days'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Available plans ── */}
      <div style={{ fontSize: 12, color: '#a78bfa', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: 1 }}>
        Available plans
      </div>
      {plans.length === 0 && (
        <div className="glass" style={{ borderRadius: 16, padding: 32, textAlign: 'center' }}>
          <div style={{ fontSize: 36, marginBottom: 8 }}>🏫</div>
          <div style={{ color: '#9ca3af', fontSize: 13 }}>No institute plans yet</div>
        </div>
      )}
      <div style={{ display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fill,minmax(240px,1fr))' }}>
        {plans.map(p => (
          <div key={p.id} style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 16, display: 'flex', flexDirection: 'column' }}>
            <div style={{ fontSize: 11, color: '#a78bfa', marginBottom: 4 }}>🏫 {p.institute_name}</div>
            <div style={{ color: 'white', fontWeight: 700, fontSize: 15, marginBottom: 4 }}>{p.name}</div>
            {p.description && <div style={{ color: '#9ca3af', fontSize: 12, marginBottom: 8 }}>{p.description}</div>}
            <div style={{ color: '#6b7280', fontSize: 11, marginBottom: 10 }}>📚 All {p.course_count} courses included</div>
            <div style={{ marginTop: 'auto' }}>
              <div style={{ marginBottom: 10 }}>
                <span style={{ color: 'white', fontSize: 24, fontWeight: 800 }}>₹{p.price_monthly}</span>
                <span style={{ color: '#6b7280', fontSize: 12 }}> / month</span>
              </div>
              <button onClick={() => subscribe(p)} disabled={busyId === p.id}
                className="btn-primary"
                style={{ width: '100%', color: 'white', padding: '10px 0', borderRadius: 12, fontSize: 13, fontWeight: 600, cursor: 'pointer', opacity: busyId === p.id ? 0.6 : 1 }}>
                {busyId === p.id ? 'Please wait…' : p.subscribed ? 'Renew +30 days' : 'Subscribe'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}