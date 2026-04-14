import { useEffect, useState } from 'react';
import { dashboardAPI } from '../services/api';
import {
  FileText, Clock, CheckCircle, XCircle, Activity, CalendarDays, BarChart3
} from 'lucide-react';

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardAPI.getStats()
      .then((res) => setStats(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="empty-state"><p>Đang tải...</p></div>;
  }

  const statCards = [
    { label: 'Tổng tài liệu', value: stats?.total_documents || 0, icon: FileText, variant: 'primary' },
    { label: 'Đang xử lý', value: stats?.processing || 0, icon: Clock, variant: 'info' },
    { label: 'Chờ duyệt', value: stats?.pending_review || 0, icon: Activity, variant: 'warning' },
    { label: 'Đã duyệt', value: stats?.approved || 0, icon: CheckCircle, variant: 'success' },
    { label: 'Từ chối', value: stats?.rejected || 0, icon: XCircle, variant: 'danger' },
    { label: 'Hôm nay', value: stats?.documents_today || 0, icon: CalendarDays, variant: 'primary' },
  ];

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>Tổng quan hệ thống bóc tách & phê duyệt tài liệu tài chính</p>
      </div>

      <div className="stats-grid">
        {statCards.map((card, i) => (
          <div className="stat-card" key={i} style={{ animationDelay: `${i * 50}ms` }}>
            <div className={`stat-icon ${card.variant}`}>
              <card.icon size={24} />
            </div>
            <div>
              <div className="stat-value">{card.value}</div>
              <div className="stat-label">{card.label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Confidence Overview */}
      <div className="card" style={{ marginTop: 24 }}>
        <div className="card-header">
          <span className="card-title">
            <BarChart3 size={18} style={{ marginRight: 8, verticalAlign: 'middle' }} />
            Độ tin cậy trung bình
          </span>
        </div>
        <div className="card-body">
          <div className="confidence-meter" style={{ maxWidth: 400 }}>
            <div className="confidence-bar" style={{ height: 12 }}>
              <div
                className={`confidence-fill ${
                  (stats?.avg_confidence || 0) >= 0.8 ? 'high' :
                  (stats?.avg_confidence || 0) >= 0.6 ? 'medium' : 'low'
                }`}
                style={{ width: `${(stats?.avg_confidence || 0) * 100}%` }}
              />
            </div>
            <span className="confidence-value" style={{ fontSize: 18, fontWeight: 700 }}>
              {((stats?.avg_confidence || 0) * 100).toFixed(1)}%
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
