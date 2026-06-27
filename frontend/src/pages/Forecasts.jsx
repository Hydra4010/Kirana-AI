import { useState, useEffect } from 'react';
import { forecastsApi, productsApi, suppliersApi, ordersApi } from '../api/endpoints';
import { StockBadge, ModelBadge } from '../components/Badges';
import Modal from '../components/Modal';
import toast from 'react-hot-toast';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, ReferenceLine, Area, AreaChart
} from 'recharts';
import { TrendingUp, RefreshCw, AlertTriangle, ShoppingBag } from 'lucide-react';

function ForecastChart({ forecast }) {
  const data = forecast.map((f) => ({
    date: f.date.slice(5),
    qty: parseFloat(f.predicted_qty.toFixed(1)),
  }));

  return (
    <div className="chart-wrapper">
      <ResponsiveContainer>
        <AreaChart data={data}>
          <defs>
            <linearGradient id="fcGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6C63FF" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#6C63FF" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis dataKey="date" tick={{ fill: '#9B9BC0', fontSize: 11 }} axisLine={false} />
          <YAxis tick={{ fill: '#9B9BC0', fontSize: 11 }} axisLine={false} />
          <Tooltip
            contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-active)', borderRadius: '8px' }}
            labelStyle={{ color: 'var(--text-muted)' }}
            itemStyle={{ color: '#8B85FF' }}
          />
          <Area type="monotone" dataKey="qty" stroke="#6C63FF" strokeWidth={2.5} fill="url(#fcGrad)" dot={{ fill: '#6C63FF', r: 4 }} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function Forecasts() {
  const [forecasts, setForecasts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [selected, setSelected] = useState(null);
  const [orderModal, setOrderModal] = useState(null);
  const [suppliers, setSuppliers] = useState([]);
  const [selectedSupplier, setSelectedSupplier] = useState('');
  const [orderQty, setOrderQty] = useState(0);

  const load = async () => {
    setLoading(true);
    try {
      const [fRes, sRes] = await Promise.all([forecastsApi.list(), suppliersApi.list()]);
      setForecasts(fRes.data.forecasts || []);
      setSuppliers(sRes.data || []);
    } catch {}
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const generateAll = async () => {
    setGenerating(true);
    try {
      const res = await forecastsApi.generate(null, false);
      toast.success(`Generated forecasts for ${res.data.total_products} products`);
      load();
    } catch (err) {
      toast.error('Error generating forecasts');
    }
    setGenerating(false);
  };

  const generateOne = async (productId) => {
    try {
      const res = await forecastsApi.generate(productId, false);
      toast.success(`Forecast updated for ${res.data.product_name}`);
      load();
    } catch {
      toast.error('Error generating forecast');
    }
  };

  const placeOrder = async () => {
    if (!selectedSupplier || !orderQty) return;
    try {
      const res = await ordersApi.create({
        product_id: orderModal.product_id,
        supplier_id: selectedSupplier,
        quantity_ordered: parseInt(orderQty),
        notes: `Created from forecast — ${orderModal.product_name}`,
      });
      toast.success(`PO ${res.data.po_number} created!`);
      setOrderModal(null);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Error creating order');
    }
  };

  const alertCount = forecasts.filter((f) => f.alert_triggered).length;

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">AI Forecasts</h1>
          <p className="page-subtitle">
            {alertCount > 0 ? `⚠️ ${alertCount} product(s) need restocking` : '7-day demand predictions using ML'}
          </p>
        </div>
        <button className="btn btn-primary" onClick={generateAll} disabled={generating}>
          <RefreshCw size={16} style={{ animation: generating ? 'spin 1s linear infinite' : 'none' }} />
          {generating ? 'Generating...' : 'Run All Forecasts'}
        </button>
      </div>

      {loading ? (
        <div className="card loading-shimmer" style={{ height: '300px' }} />
      ) : forecasts.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon"><TrendingUp size={64} /></div>
            <div className="empty-state-title">No forecasts yet</div>
            <div className="empty-state-desc">Click "Run All Forecasts" to generate AI-powered demand predictions</div>
            <button className="btn btn-primary" style={{ marginTop: '16px' }} onClick={generateAll} disabled={generating}>
              {generating ? 'Generating...' : '🤖 Generate Now'}
            </button>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {forecasts
            .sort((a, b) => b.alert_triggered - a.alert_triggered)
            .map((fc) => (
              <div key={fc.id} className="card" style={{
                border: fc.alert_triggered ? '1px solid rgba(245, 158, 11, 0.3)' : '1px solid var(--border)',
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px' }}>
                  <div style={{ flex: 1 }}>
                    <div className="flex items-center gap-3" style={{ marginBottom: '6px' }}>
                      <h3 style={{ fontWeight: 700, fontSize: '1.05rem' }}>{fc.product_name}</h3>
                      {fc.alert_triggered && (
                        <span className="badge badge-warning">
                          <AlertTriangle size={11} /> Restock Needed
                        </span>
                      )}
                      <ModelBadge model={fc.model_used} />
                    </div>
                    <div className="flex gap-4 text-sm" style={{ flexWrap: 'wrap' }}>
                      <span>📦 Stock: <strong>{fc.current_stock}</strong></span>
                      <span>📈 7-Day: <strong>{fc.total_7day_forecast?.toFixed(0)}</strong></span>
                      <span>✅ Reorder: <strong style={{ color: 'var(--warning)' }}>{fc.recommended_reorder_qty}</strong></span>
                      <span className="text-muted">Updated: {new Date(fc.generated_at).toLocaleString('en-IN')}</span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button className="btn btn-sm btn-secondary" onClick={() => setSelected(selected?.id === fc.id ? null : fc)}>
                      {selected?.id === fc.id ? 'Hide Chart' : '📊 View Chart'}
                    </button>
                    <button className="btn btn-sm btn-secondary" onClick={() => generateOne(fc.product_id)}>
                      <RefreshCw size={13} />
                    </button>
                    {fc.recommended_reorder_qty > 0 && (
                      <button
                        className="btn btn-sm btn-success"
                        onClick={() => { setOrderModal(fc); setOrderQty(fc.recommended_reorder_qty); setSelectedSupplier(''); }}
                      >
                        <ShoppingBag size={13} /> Create Order
                      </button>
                    )}
                  </div>
                </div>

                {selected?.id === fc.id && fc.forecast?.length > 0 && (
                  <div style={{ marginTop: '20px', paddingTop: '20px', borderTop: '1px solid var(--border)' }}>
                    <ForecastChart forecast={fc.forecast} />
                    <div style={{ display: 'flex', gap: '12px', marginTop: '12px', flexWrap: 'wrap' }}>
                      {fc.forecast.map((f) => (
                        <div key={f.date} style={{
                          padding: '8px 12px', background: 'var(--bg-elevated)',
                          borderRadius: 'var(--radius-md)', textAlign: 'center', flex: 1, minWidth: '80px',
                        }}>
                          <div className="text-xs text-muted">{f.date.slice(5)}</div>
                          <div style={{ fontWeight: 700, color: 'var(--primary-light)' }}>{f.predicted_qty.toFixed(0)}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
        </div>
      )}

      <Modal open={!!orderModal} onClose={() => setOrderModal(null)} title="Create Purchase Order">
        {orderModal && (
          <div>
            <div style={{
              padding: '14px', background: 'var(--bg-elevated)', borderRadius: 'var(--radius-md)',
              marginBottom: '20px', border: '1px solid var(--border)',
            }}>
              <div style={{ fontWeight: 700 }}>{orderModal.product_name}</div>
              <div className="text-sm text-muted" style={{ marginTop: '4px' }}>
                Current Stock: {orderModal.current_stock} · Recommended: {orderModal.recommended_reorder_qty}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Supplier</label>
              <select className="form-input" value={selectedSupplier} onChange={(e) => setSelectedSupplier(e.target.value)}>
                <option value="">Select supplier</option>
                {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Quantity to Order</label>
              <input type="number" className="form-input" value={orderQty} onChange={(e) => setOrderQty(e.target.value)} min={1} />
            </div>

            <div className="flex gap-3" style={{ justifyContent: 'flex-end' }}>
              <button className="btn btn-secondary" onClick={() => setOrderModal(null)}>Cancel</button>
              <button className="btn btn-primary" onClick={placeOrder} disabled={!selectedSupplier}>
                Create Purchase Order
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
