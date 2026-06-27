import { useState, useEffect } from 'react';
import { ordersApi } from '../api/endpoints';
import { OrderStatusBadge } from '../components/Badges';
import toast from 'react-hot-toast';
import { ClipboardList, Check, X, Truck, Trash2 } from 'lucide-react';

export default function PurchaseOrders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');

  const load = async () => {
    setLoading(true);
    const res = await ordersApi.list(statusFilter ? { status: statusFilter } : {});
    setOrders(res.data.orders || []);
    setLoading(false);
  };

  useEffect(() => { load(); }, [statusFilter]);

  const action = async (fn, successMsg) => {
    try {
      await fn();
      toast.success(successMsg);
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Error');
    }
  };

  const counts = {
    Pending: orders.filter(o => o.status === 'Pending').length,
    Confirmed: orders.filter(o => o.status === 'Confirmed').length,
    Delivered: orders.filter(o => o.status === 'Delivered').length,
    Rejected: orders.filter(o => o.status === 'Rejected').length,
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Purchase Orders</h1>
        <p className="page-subtitle">Track and manage all restock orders ({orders.length} total)</p>
      </div>

      {/* Summary row */}
      <div className="stat-grid" style={{ marginBottom: '20px' }}>
        {[
          { label: 'Pending', value: counts.Pending, accent: '#F59E0B' },
          { label: 'Confirmed', value: counts.Confirmed, accent: '#3B82F6' },
          { label: 'Delivered', value: counts.Delivered, accent: '#22C55E' },
          { label: 'Rejected', value: counts.Rejected, accent: '#EF4444' },
        ].map((c) => (
          <div key={c.label} className="stat-card" style={{ '--card-accent': c.accent, cursor: 'pointer' }}
            onClick={() => setStatusFilter(statusFilter === c.label ? '' : c.label)}>
            <div className="stat-label">{c.label}</div>
            <div className="stat-value">{c.value}</div>
          </div>
        ))}
      </div>

      {/* Filter */}
      <div className="flex gap-2" style={{ marginBottom: '16px' }}>
        {['', 'Pending', 'Confirmed', 'Delivered', 'Rejected'].map((s) => (
          <button
            key={s}
            className={`btn btn-sm ${statusFilter === s ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setStatusFilter(s)}
          >
            {s || 'All Orders'}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card loading-shimmer" style={{ height: '300px' }} />
      ) : orders.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon"><ClipboardList size={64} /></div>
            <div className="empty-state-title">No purchase orders</div>
            <div className="empty-state-desc">Orders will appear here when created from forecasts or manually</div>
          </div>
        </div>
      ) : (
        <div className="card" style={{ padding: 0 }}>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>PO Number</th>
                  <th>Product</th>
                  <th>Supplier</th>
                  <th>Qty</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Notes</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id}>
                    <td>
                      <code style={{ color: 'var(--primary-light)', fontWeight: 700, fontSize: '0.85rem' }}>
                        {order.po_number}
                      </code>
                    </td>
                    <td style={{ fontWeight: 600 }}>{order.product_name}</td>
                    <td className="text-secondary">{order.supplier_name}</td>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{order.quantity_ordered}</span>
                      <span className="text-muted text-xs"> units</span>
                    </td>
                    <td><OrderStatusBadge status={order.status} /></td>
                    <td className="text-sm text-muted">
                      {new Date(order.created_at).toLocaleDateString('en-IN')}
                      {order.delivered_at && (
                        <div className="text-xs" style={{ color: 'var(--success)' }}>
                          Delivered: {new Date(order.delivered_at).toLocaleDateString('en-IN')}
                        </div>
                      )}
                    </td>
                    <td className="text-sm text-muted" style={{ maxWidth: '150px' }}>
                      <span className="truncate" style={{ display: 'block' }}>{order.notes || '—'}</span>
                    </td>
                    <td>
                      <div className="flex gap-1" style={{ flexWrap: 'wrap' }}>
                        {order.status === 'Pending' && <>
                          <button className="btn btn-sm btn-success btn-icon" title="Confirm"
                            onClick={() => action(() => ordersApi.confirm(order.id), 'Order confirmed!')}>
                            <Check size={13} />
                          </button>
                          <button className="btn btn-sm btn-danger btn-icon" title="Reject"
                            onClick={() => action(() => ordersApi.reject(order.id), 'Order rejected')}>
                            <X size={13} />
                          </button>
                        </>}
                        {order.status === 'Confirmed' && (
                          <button className="btn btn-sm btn-primary" onClick={() =>
                            action(() => ordersApi.deliver(order.id), '✅ Marked delivered! Stock updated.')}>
                            <Truck size={13} /> Delivered
                          </button>
                        )}
                        {(order.status === 'Rejected' || order.status === 'Delivered') && (
                          <button className="btn btn-sm btn-danger btn-icon" title="Delete"
                            onClick={() => action(() => ordersApi.delete(order.id), 'Order deleted')}>
                            <Trash2 size={13} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
