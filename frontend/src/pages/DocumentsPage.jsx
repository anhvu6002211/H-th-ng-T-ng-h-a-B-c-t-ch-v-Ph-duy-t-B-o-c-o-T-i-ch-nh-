import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { documentsAPI } from '../services/api';
import { FileText, Search, ChevronLeft, ChevronRight } from 'lucide-react';

const STATUS_MAP = {
  uploaded: { label: 'Đã upload', badge: 'badge-neutral' },
  processing: { label: 'Đang xử lý', badge: 'badge-processing' },
  extraction_failed: { label: 'Lỗi', badge: 'badge-danger' },
  extracted: { label: 'Đã bóc tách', badge: 'badge-info' },
  pending_review: { label: 'Chờ duyệt', badge: 'badge-warning' },
  pending_manager: { label: 'Chờ TP duyệt', badge: 'badge-warning' },
  pending_director: { label: 'Chờ GĐ duyệt', badge: 'badge-warning' },
  approved: { label: 'Đã duyệt', badge: 'badge-success' },
  rejected: { label: 'Từ chối', badge: 'badge-danger' },
};

const TYPE_MAP = {
  quotation: 'Báo giá',
  invoice: 'Hóa đơn',
  unknown: 'Chưa xác định',
};

export default function DocumentsPage() {
  const [docs, setDocs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const pageSize = 15;

  useEffect(() => {
    setLoading(true);
    const params = { page, page_size: pageSize };
    if (statusFilter) params.status_filter = statusFilter;

    documentsAPI.list(params)
      .then((res) => {
        setDocs(res.data.items);
        setTotal(res.data.total);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [page, statusFilter]);

  const totalPages = Math.ceil(total / pageSize);

  const formatDate = (date) => {
    if (!date) return '—';
    return new Date(date).toLocaleDateString('vi-VN', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  };

  const formatAmount = (amount) => {
    if (!amount && amount !== 0) return '—';
    return new Intl.NumberFormat('vi-VN').format(amount) + 'đ';
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header" style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
        <div>
          <h1>Tài liệu</h1>
          <p>{total} tài liệu</p>
        </div>
        <button className="btn btn-primary" onClick={() => navigate('/upload')}>
          + Upload mới
        </button>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
        {[
          { value: '', label: 'Tất cả' },
          { value: 'processing', label: 'Đang xử lý' },
          { value: 'pending_review', label: 'Chờ duyệt' },
          { value: 'approved', label: 'Đã duyệt' },
          { value: 'rejected', label: 'Từ chối' },
        ].map((f) => (
          <button
            key={f.value}
            className={`btn btn-sm ${statusFilter === f.value ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => { setStatusFilter(f.value); setPage(1); }}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="card">
        <div className="table-wrapper">
          <table className="table">
            <thead>
              <tr>
                <th>Tên file</th>
                <th>Loại</th>
                <th>Trạng thái</th>
                <th>Tổng tiền</th>
                <th>Độ tin cậy</th>
                <th>Ngày upload</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6} style={{ textAlign: 'center', padding: 40, color: 'var(--text-tertiary)' }}>Đang tải...</td></tr>
              ) : docs.length === 0 ? (
                <tr><td colSpan={6} style={{ textAlign: 'center', padding: 40, color: 'var(--text-tertiary)' }}>
                  Không có tài liệu nào
                </td></tr>
              ) : docs.map((doc) => {
                const status = STATUS_MAP[doc.status] || STATUS_MAP.uploaded;
                return (
                  <tr
                    key={doc.id}
                    style={{ cursor: 'pointer' }}
                    onClick={() => navigate(`/documents/${doc.id}`)}
                  >
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <FileText size={18} style={{ color: 'var(--primary-400)', flexShrink: 0 }} />
                        <span style={{
                          color: 'var(--text-primary)', fontWeight: 500,
                          maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap', display: 'block',
                        }}>
                          {doc.filename}
                        </span>
                      </div>
                    </td>
                    <td>{TYPE_MAP[doc.document_type] || '—'}</td>
                    <td><span className={`badge ${status.badge}`}>{status.label}</span></td>
                    <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                      {formatAmount(doc.extracted_data?.grand_total || doc.extracted_data?.total_amount)}
                    </td>
                    <td>
                      {doc.confidence_score != null ? (
                        <div className="confidence-meter" style={{ width: 120 }}>
                          <div className="confidence-bar">
                            <div
                              className={`confidence-fill ${
                                doc.confidence_score >= 0.8 ? 'high' :
                                doc.confidence_score >= 0.6 ? 'medium' : 'low'
                              }`}
                              style={{ width: `${doc.confidence_score * 100}%` }}
                            />
                          </div>
                          <span className="confidence-value">
                            {(doc.confidence_score * 100).toFixed(0)}%
                          </span>
                        </div>
                      ) : '—'}
                    </td>
                    <td style={{ fontSize: 13 }}>{formatDate(doc.created_at)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div style={{
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            gap: 12, padding: 16, borderTop: '1px solid var(--border-color)',
          }}>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              <ChevronLeft size={16} />
            </button>
            <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
              Trang {page} / {totalPages}
            </span>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
            >
              <ChevronRight size={16} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
