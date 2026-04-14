import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { documentsAPI } from '../services/api';
import {
  ArrowLeft, FileText, CheckCircle, XCircle, Edit3,
  Clock, Shield, AlertTriangle, Send
} from 'lucide-react';
import toast from 'react-hot-toast';

const STATUS_LABELS = {
  uploaded: 'Đã upload',
  processing: 'Đang xử lý',
  extraction_failed: 'Lỗi bóc tách',
  extracted: 'Đã bóc tách',
  pending_review: 'Chờ duyệt',
  pending_manager: 'Chờ Trưởng phòng',
  pending_director: 'Chờ Giám đốc',
  approved: 'Đã duyệt ✅',
  rejected: 'Từ chối ❌',
};

export default function DocumentDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [doc, setDoc] = useState(null);
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [comment, setComment] = useState('');
  const [reviewLoading, setReviewLoading] = useState(false);

  useEffect(() => {
    Promise.all([
      documentsAPI.get(id),
      documentsAPI.getApprovals(id),
    ])
      .then(([docRes, approvalsRes]) => {
        setDoc(docRes.data);
        setApprovals(approvalsRes.data);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  const handleReview = async (action) => {
    setReviewLoading(true);
    try {
      await documentsAPI.review(id, { action, comment: comment || null });
      toast.success(action === 'approved' ? 'Đã phê duyệt!' : 'Đã từ chối!');

      // Refresh data
      const [docRes, approvalsRes] = await Promise.all([
        documentsAPI.get(id),
        documentsAPI.getApprovals(id),
      ]);
      setDoc(docRes.data);
      setApprovals(approvalsRes.data);
      setComment('');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Đã xảy ra lỗi');
    } finally {
      setReviewLoading(false);
    }
  };

  const formatAmount = (val) => {
    if (!val && val !== 0) return '—';
    return new Intl.NumberFormat('vi-VN').format(val) + 'đ';
  };

  if (loading) {
    return <div className="empty-state"><p>Đang tải...</p></div>;
  }

  if (!doc) {
    return <div className="empty-state"><h3>Không tìm thấy tài liệu</h3></div>;
  }

  const data = doc.extracted_data || {};
  const isPending = ['pending_review', 'pending_manager', 'pending_director', 'extracted'].includes(doc.status);

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
        <button className="btn btn-ghost btn-sm" onClick={() => navigate('/documents')}>
          <ArrowLeft size={16} /> Quay lại
        </button>
        <div style={{ flex: 1 }}>
          <h1 style={{ fontSize: 20, fontWeight: 700, color: 'var(--text-primary)' }}>
            {doc.filename}
          </h1>
          <span style={{ fontSize: 13, color: 'var(--text-tertiary)' }}>
            {STATUS_LABELS[doc.status] || doc.status}
          </span>
        </div>
        {doc.confidence_score != null && (
          <div style={{
            padding: '6px 16px', borderRadius: 'var(--radius-full)',
            background: doc.confidence_score >= 0.8 ? 'rgba(16,185,129,0.15)' :
              doc.confidence_score >= 0.6 ? 'rgba(245,158,11,0.15)' : 'rgba(239,68,68,0.15)',
            color: doc.confidence_score >= 0.8 ? 'var(--success)' :
              doc.confidence_score >= 0.6 ? 'var(--warning)' : 'var(--danger)',
            fontWeight: 700, fontSize: 14,
          }}>
            {(doc.confidence_score * 100).toFixed(0)}% tin cậy
          </div>
        )}
      </div>

      {/* Split View */}
      <div className="split-view">
        {/* Left: PDF Viewer */}
        <div className="split-view-panel">
          <div className="split-view-panel-header">
            <FileText size={16} /> Tài liệu gốc
          </div>
          <div className="split-view-panel-body" style={{ padding: 0 }}>
            <iframe
              src={documentsAPI.getFileUrl(id)}
              style={{ width: '100%', height: '100%', border: 'none' }}
              title="PDF Viewer"
            />
          </div>
        </div>

        {/* Right: Extracted Data */}
        <div className="split-view-panel">
          <div className="split-view-panel-header">
            <Shield size={16} /> Dữ liệu trích xuất
          </div>
          <div className="split-view-panel-body">
            {doc.status === 'processing' ? (
              <div className="empty-state">
                <div className="empty-state-icon">
                  <Clock size={36} />
                </div>
                <h3>Đang xử lý...</h3>
                <p>Hệ thống đang bóc tách dữ liệu từ tài liệu. Vui lòng chờ.</p>
              </div>
            ) : doc.status === 'extraction_failed' ? (
              <div className="empty-state">
                <div className="empty-state-icon">
                  <AlertTriangle size={36} />
                </div>
                <h3>Lỗi bóc tách</h3>
                <p>{doc.processing_error || 'Đã xảy ra lỗi khi xử lý tài liệu.'}</p>
              </div>
            ) : (
              <>
                {/* Main fields */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 24 }}>
                  {[
                    { label: 'Loại tài liệu', value: data.document_type === 'quotation' ? 'Báo giá' : data.document_type === 'invoice' ? 'Hóa đơn' : data.document_type || '—' },
                    { label: 'Số tài liệu', value: data.document_number || '—' },
                    { label: 'Công ty', value: data.company_name || '—' },
                    { label: 'MST', value: data.tax_code || '—' },
                    { label: 'Ngày', value: data.date || '—' },
                    { label: 'Người mua', value: data.buyer_name || '—' },
                    { label: 'MST người mua', value: data.buyer_tax_code || '—' },
                    { label: 'Thanh toán', value: data.payment_method || '—' },
                  ].map((field, i) => (
                    <div key={i}>
                      <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 4 }}>
                        {field.label}
                      </div>
                      <div style={{ fontSize: 14, fontWeight: 500, color: 'var(--text-primary)' }}>
                        {field.value}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Amounts */}
                <div style={{
                  background: 'var(--bg-tertiary)', borderRadius: 'var(--radius-md)',
                  padding: 16, marginBottom: 24,
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: 14 }}>
                    <span style={{ color: 'var(--text-secondary)' }}>Thành tiền</span>
                    <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>
                      {formatAmount(data.total_amount)}
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontSize: 14 }}>
                    <span style={{ color: 'var(--text-secondary)' }}>VAT ({data.vat_rate || 0}%)</span>
                    <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>
                      {formatAmount(data.vat_amount)}
                    </span>
                  </div>
                  <div style={{
                    display: 'flex', justifyContent: 'space-between',
                    paddingTop: 8, borderTop: '1px solid var(--border-color)',
                    fontSize: 16,
                  }}>
                    <span style={{ color: 'var(--text-primary)', fontWeight: 700 }}>Tổng cộng</span>
                    <span style={{ color: 'var(--primary-400)', fontWeight: 800, fontSize: 18 }}>
                      {formatAmount(data.grand_total)}
                    </span>
                  </div>
                </div>

                {/* Line Items */}
                {data.line_items && data.line_items.length > 0 && (
                  <div style={{ marginBottom: 24 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 8, textTransform: 'uppercase' }}>
                      Chi tiết ({data.line_items.length} mục)
                    </div>
                    <div className="table-wrapper">
                      <table className="table" style={{ fontSize: 13 }}>
                        <thead>
                          <tr>
                            <th>#</th>
                            <th>Mô tả</th>
                            <th>ĐVT</th>
                            <th style={{ textAlign: 'right' }}>SL</th>
                            <th style={{ textAlign: 'right' }}>Đơn giá</th>
                            <th style={{ textAlign: 'right' }}>Thành tiền</th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.line_items.map((item, i) => (
                            <tr key={i}>
                              <td>{item.no || i + 1}</td>
                              <td style={{ color: 'var(--text-primary)', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                {item.description}
                              </td>
                              <td>{item.unit || '—'}</td>
                              <td style={{ textAlign: 'right' }}>{item.quantity}</td>
                              <td style={{ textAlign: 'right' }}>{formatAmount(item.unit_price)}</td>
                              <td style={{ textAlign: 'right', fontWeight: 600, color: 'var(--text-primary)' }}>
                                {formatAmount(item.amount)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Approval Section */}
                {isPending && (
                  <div style={{
                    borderTop: '1px solid var(--border-color)',
                    paddingTop: 20,
                  }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 12, textTransform: 'uppercase' }}>
                      Phê duyệt
                    </div>
                    <textarea
                      className="form-input"
                      placeholder="Ghi chú (tùy chọn)..."
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                      rows={3}
                      style={{ resize: 'vertical', marginBottom: 12 }}
                    />
                    <div style={{ display: 'flex', gap: 8 }}>
                      <button
                        id="btn-reject"
                        className="btn btn-danger"
                        onClick={() => handleReview('rejected')}
                        disabled={reviewLoading}
                      >
                        <XCircle size={16} /> Từ chối
                      </button>
                      <button
                        className="btn btn-ghost"
                        onClick={() => handleReview('request_edit')}
                        disabled={reviewLoading}
                      >
                        <Edit3 size={16} /> Yêu cầu sửa
                      </button>
                      <button
                        id="btn-approve"
                        className="btn btn-success"
                        onClick={() => handleReview('approved')}
                        disabled={reviewLoading}
                        style={{ marginLeft: 'auto' }}
                      >
                        <CheckCircle size={16} /> Phê duyệt
                      </button>
                    </div>
                  </div>
                )}

                {/* Approval History */}
                {approvals.length > 0 && (
                  <div style={{ marginTop: 24, borderTop: '1px solid var(--border-color)', paddingTop: 20 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 12, textTransform: 'uppercase' }}>
                      Lịch sử phê duyệt
                    </div>
                    {approvals.map((a, i) => (
                      <div key={i} style={{
                        display: 'flex', gap: 10, padding: '10px 0',
                        borderBottom: i < approvals.length - 1 ? '1px solid var(--border-color)' : 'none',
                      }}>
                        {a.action === 'approved' || a.action === 'auto_approved' ? (
                          <CheckCircle size={16} style={{ color: 'var(--success)', marginTop: 2 }} />
                        ) : a.action === 'rejected' ? (
                          <XCircle size={16} style={{ color: 'var(--danger)', marginTop: 2 }} />
                        ) : (
                          <AlertTriangle size={16} style={{ color: 'var(--warning)', marginTop: 2 }} />
                        )}
                        <div>
                          <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)' }}>
                            {a.action === 'auto_approved' ? '🤖 Tự động phê duyệt' :
                              a.action === 'auto_flagged' ? '🤖 Tự động đánh dấu' :
                                a.action === 'approved' ? 'Phê duyệt' :
                                  a.action === 'rejected' ? 'Từ chối' : 'Yêu cầu sửa'
                            }
                          </div>
                          {a.comment && (
                            <div style={{ fontSize: 12, color: 'var(--text-tertiary)', marginTop: 2 }}>
                              {a.comment}
                            </div>
                          )}
                          <div style={{ fontSize: 11, color: 'var(--text-tertiary)', marginTop: 4 }}>
                            {new Date(a.created_at).toLocaleString('vi-VN')}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
