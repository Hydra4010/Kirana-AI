import { useState, useEffect } from 'react';
import { productsApi, salesApi } from '../api/endpoints';
import toast from 'react-hot-toast';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { ShoppingCart, Plus, Minus, Save } from 'lucide-react';

function CustomTooltip({ active, payload, label }) {
  if (active && payload?.length) {
    return (
      <div className="custom-tooltip">
        <p className="text-xs text-muted">{label}</p>
        <p style={{ color: '#6C63FF', fontWeight: 600 }}>Qty: {payload[0]?.value}</p>
      </div>
    );
  }
  return null;
}

export default function Sales() {
  const [products, setProducts] = useState([]);
  const [sales, setSales] = useState({});
  const [recentSales, setRecentSales] = useState([]);
  const [today, setToday] = useState(new Date().toISOString().split('T')[0]);
  const [saving, setSaving] = useState(false);
  const [chartData, setChartData] = useState([]);

  useEffect(() => {
    const load = async () => {
      const [pRes, sRes] = await Promise.all([
        productsApi.list(),
        salesApi.list({ days: 30 }),
      ]);
      setProducts(pRes.data.products || []);
      setRecentSales(sRes.data.sales?.slice(0, 20) || []);

      // Build 7-day chart data
      const sevenDaysAgo = new Date();
      const dayMap = {};
      for (let i = 6; i >= 0; i--) {
        const d = new Date(); d.setDate(d.getDate() - i);
        const key = d.toISOString().split('T')[0];
        dayMap[key] = { date: key.slice(5), revenue: 0 };
      }
      (sRes.data.sales || []).forEach((s) => {
        if (dayMap[s.date]) dayMap[s.date].revenue += s.revenue;
      });
      setChartData(Object.values(dayMap));
    };
    load();
  }, []);

  const setQty = (id, qty) => {
    setSales((prev) => ({
      ...prev,
      [id]: Math.max(0, parseInt(qty) || 0),
    }));
  };

  const submit = async () => {
    const items = Object.entries(sales)
      .filter(([, qty]) => qty > 0)
      .map(([product_id, quantity_sold]) => ({ product_id, quantity_sold }));

    if (items.length === 0) {
      toast.error('Add at least one sale entry');
      return;
    }

    setSaving(true);
    try {
      const res = await salesApi.record({ date: today, sales: items });
      toast.success(`Recorded ${res.data.records_saved} sale(s) successfully!`);
      setSales({});
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Error recording sales');
    }
    setSaving(false);
  };

  const totalItems = Object.values(sales).reduce((a, b) => a + (b || 0), 0);
  const totalRevenue = products.reduce((acc, p) => {
    const qty = sales[p.id] || 0;
    return acc + qty * p.selling_price;
  }, 0);

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Record Sales</h1>
        <p className="page-subtitle">Enter daily sales quantities for each product</p>
      </div>

      <div className="grid-2" style={{ gap: '24px', marginBottom: '24px' }}>
        {/* Sales form */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 style={{ fontSize: '1.1rem', fontWeight: 700 }}>
              <ShoppingCart size={18} style={{ display: 'inline', marginRight: '8px', color: 'var(--primary-light)' }} />
              Daily Sales Entry
            </h2>
            <input
              type="date"
              className="form-input"
              style={{ width: 'auto' }}
              value={today}
              max={new Date().toISOString().split('T')[0]}
              onChange={(e) => setToday(e.target.value)}
            />
          </div>

          <div style={{ maxHeight: '420px', overflowY: 'auto', paddingRight: '4px' }}>
            {products.map((product) => (
              <div key={product.id} style={{
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                padding: '12px 14px', background: 'var(--bg-elevated)',
                borderRadius: 'var(--radius-md)', marginBottom: '8px',
                border: sales[product.id] > 0 ? '1px solid rgba(108, 99, 255, 0.3)' : '1px solid var(--border)',
                transition: 'border-color 0.2s',
              }}>
                <div style={{ flex: 1, overflow: 'hidden' }}>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem' }} className="truncate">{product.name}</div>
                  <div className="text-xs text-muted">Stock: {product.current_stock} · ₹{product.selling_price}/{product.unit}</div>
                </div>
                <div className="flex items-center gap-2" style={{ marginLeft: '12px' }}>
                  <button className="btn btn-sm btn-secondary btn-icon" onClick={() => setQty(product.id, (sales[product.id] || 0) - 1)}>
                    <Minus size={13} />
                  </button>
                  <input
                    type="number"
                    min={0}
                    value={sales[product.id] || ''}
                    onChange={(e) => setQty(product.id, e.target.value)}
                    placeholder="0"
                    style={{
                      width: '60px', textAlign: 'center', background: 'var(--bg-card)',
                      border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)',
                      color: 'var(--text-primary)', padding: '6px 4px', fontWeight: 600,
                    }}
                  />
                  <button className="btn btn-sm btn-secondary btn-icon" onClick={() => setQty(product.id, (sales[product.id] || 0) + 1)}>
                    <Plus size={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Summary */}
          {totalItems > 0 && (
            <div style={{
              marginTop: '16px', padding: '14px 16px',
              background: 'rgba(108, 99, 255, 0.1)', borderRadius: 'var(--radius-md)',
              border: '1px solid rgba(108, 99, 255, 0.2)',
            }}>
              <div className="flex justify-between text-sm">
                <span className="text-secondary">Total Items Sold</span>
                <span style={{ fontWeight: 700 }}>{totalItems}</span>
              </div>
              <div className="flex justify-between text-sm" style={{ marginTop: '4px' }}>
                <span className="text-secondary">Estimated Revenue</span>
                <span style={{ fontWeight: 700, color: 'var(--accent-green)' }}>₹{totalRevenue.toFixed(2)}</span>
              </div>
            </div>
          )}

          <button
            className="btn btn-primary w-full"
            style={{ marginTop: '16px' }}
            onClick={submit}
            disabled={saving || totalItems === 0}
          >
            <Save size={16} />
            {saving ? 'Saving...' : `Save Sales (${totalItems} items)`}
          </button>
        </div>

        {/* Charts & recent */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="card">
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '16px' }}>📊 7-Day Revenue</h3>
            <div className="chart-wrapper">
              <ResponsiveContainer>
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="date" tick={{ fill: '#9B9BC0', fontSize: 12 }} axisLine={false} />
                  <YAxis tick={{ fill: '#9B9BC0', fontSize: 12 }} axisLine={false} tickFormatter={(v) => `₹${v}`} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="revenue" fill="#6C63FF" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card">
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '12px' }}>🕐 Recent Sales</h3>
            <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
              {recentSales.length ? recentSales.map((s) => (
                <div key={s.id} style={{
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  padding: '8px 0', borderBottom: '1px solid var(--border)',
                }}>
                  <div>
                    <div style={{ fontSize: '0.875rem', fontWeight: 600 }}>{s.product_name}</div>
                    <div className="text-xs text-muted">{s.date}</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.875rem', fontWeight: 600 }}>{s.quantity_sold} units</div>
                    <div className="text-xs text-muted">₹{s.revenue.toFixed(0)}</div>
                  </div>
                </div>
              )) : (
                <div className="text-sm text-muted text-center" style={{ padding: '20px' }}>No recent sales</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
