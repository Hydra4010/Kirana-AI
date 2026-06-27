import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { dashboardApi } from '../api/endpoints';
import { useAuth } from '../context/AuthContext';
import { StockBadge } from '../components/Badges';
import {
  Package, TrendingDown, AlertTriangle, ClipboardList,
  IndianRupee, ShoppingBag, RefreshCw, ArrowRight
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

function CustomTooltip({ active, payload, label }) {
  if (active && payload?.length) {
    return (
      <div className="custom-tooltip">
        <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginBottom: '4px' }}>{label}</p>
        {payload.map((entry) => (
          <p key={entry.name} style={{ color: entry.color, fontWeight: 600 }}>
            {entry.name}: {entry.value}
          </p>
        ))}
      </div>
    );
  }
  return null;
}

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await dashboardApi.getStats();
      setStats(res.data);
    } catch (e) {
      console.error(e);
    }
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const greet = () => {
    const h = new Date().getHours();
    if (h < 12) return '🌅 Good Morning';
    if (h < 17) return '☀️ Good Afternoon';
    return '🌙 Good Evening';
  };

  const statCards = stats ? [
    { label: 'Total Products', value: stats.stats.total_products, icon: '📦', accent: '#6C63FF' },
    { label: 'Low Stock', value: stats.stats.low_stock_count, icon: '⚠️', accent: '#F59E0B' },
    { label: 'Out of Stock', value: stats.stats.out_of_stock_count, icon: '🚫', accent: '#EF4444' },
    { label: 'Pending Orders', value: stats.stats.pending_orders, icon: '📋', accent: '#3B82F6' },
    { label: "Today's Revenue", value: `₹${stats.stats.todays_sales_revenue.toFixed(0)}`, icon: '💰', accent: '#22C55E' },
    { label: 'Items Sold Today', value: stats.stats.total_items_sold_today, icon: '🛍️', accent: '#F97316' },
  ] : [];

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">{greet()}, {user?.name?.split(' ')[0]}!</h1>
          <p className="page-subtitle">Here's what's happening at {user?.store_name} today.</p>
        </div>
        <button className="btn btn-secondary" onClick={load} disabled={loading}>
          <RefreshCw size={16} style={{ animation: loading ? 'spin 1s linear infinite' : 'none' }} />
          Refresh
        </button>
      </div>

      {/* Stat cards */}
      {loading ? (
        <div className="stat-grid">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="stat-card loading-shimmer" style={{ height: '100px' }} />
          ))}
        </div>
      ) : (
        <div className="stat-grid">
          {statCards.map((card) => (
            <div key={card.label} className="stat-card" style={{ '--card-accent': card.accent }}>
              <div className="stat-label">{card.label}</div>
              <div className="stat-value">{card.value}</div>
              <div className="stat-icon">{card.icon}</div>
            </div>
          ))}
        </div>
      )}

      <div className="grid-2" style={{ gap: '24px' }}>
        {/* Low stock alerts */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 style={{ fontSize: '1.125rem', fontWeight: 700 }}>
              <AlertTriangle size={18} style={{ display: 'inline', color: '#F59E0B', marginRight: '8px' }} />
              Low Stock Alerts
            </h2>
            <button className="btn btn-sm btn-secondary" onClick={() => navigate('/inventory')}>
              View All <ArrowRight size={14} />
            </button>
          </div>

          {loading ? (
            <div className="loading-shimmer" style={{ height: '180px' }} />
          ) : stats?.low_stock_products?.length ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {stats.low_stock_products.slice(0, 6).map((product) => (
                <div key={product.product_id} style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                  padding: '12px 14px', background: 'var(--bg-elevated)',
                  borderRadius: 'var(--radius-md)', border: '1px solid var(--border)',
                }}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{product.name}</div>
                    <div className="text-xs text-muted">{product.category}</div>
                  </div>
                  <StockBadge status={product.status} stock={product.current_stock} />
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state" style={{ padding: '30px' }}>
              <div className="empty-state-icon">✅</div>
              <div className="empty-state-title">All stock levels healthy!</div>
            </div>
          )}
        </div>

        {/* Recent ML alerts */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 style={{ fontSize: '1.125rem', fontWeight: 700 }}>
              🤖 AI Forecast Alerts
            </h2>
            <button className="btn btn-sm btn-secondary" onClick={() => navigate('/forecasts')}>
              Run Forecast <ArrowRight size={14} />
            </button>
          </div>

          {loading ? (
            <div className="loading-shimmer" style={{ height: '180px' }} />
          ) : stats?.recent_alerts?.length ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {stats.recent_alerts.map((alert, i) => (
                <div key={i} style={{
                  padding: '14px', background: 'rgba(245, 158, 11, 0.08)',
                  border: '1px solid rgba(245, 158, 11, 0.2)',
                  borderRadius: 'var(--radius-md)',
                }}>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '6px' }}>
                    {alert.product_name}
                  </div>
                  <div className="text-xs" style={{ display: 'flex', gap: '16px', color: 'var(--text-secondary)' }}>
                    <span>📦 Stock: <strong>{alert.current_stock}</strong></span>
                    <span>📈 Forecast: <strong>{alert.forecast_7day?.toFixed(0)}</strong>/7d</span>
                    <span>✅ Reorder: <strong>{alert.recommended_reorder}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state" style={{ padding: '30px' }}>
              <div className="empty-state-icon">📊</div>
              <div className="empty-state-title">No forecasts yet</div>
              <div className="empty-state-desc">Run AI forecast to get restock recommendations</div>
            </div>
          )}
        </div>
      </div>

      {/* Quick actions */}
      <div className="card" style={{ marginTop: '24px' }}>
        <h2 style={{ fontSize: '1.125rem', fontWeight: 700, marginBottom: '16px' }}>⚡ Quick Actions</h2>
        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
          {[
            { label: '+ Record Sales', path: '/sales', cls: 'btn-primary' },
            { label: '📦 Update Stock', path: '/inventory', cls: 'btn-secondary' },
            { label: '🤖 Run AI Forecast', path: '/forecasts', cls: 'btn-secondary' },
            { label: '+ Add Product', path: '/products', cls: 'btn-secondary' },
            { label: '📋 View Orders', path: '/purchase-orders', cls: 'btn-secondary' },
            { label: '💬 WhatsApp Demo', path: '/whatsapp', cls: 'btn-secondary' },
          ].map(({ label, path, cls }) => (
            <button key={path} className={`btn ${cls}`} onClick={() => navigate(path)}>
              {label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
