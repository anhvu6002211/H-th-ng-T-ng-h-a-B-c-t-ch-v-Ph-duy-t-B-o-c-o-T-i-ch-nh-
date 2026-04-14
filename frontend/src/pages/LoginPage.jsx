import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { FileText, Eye, EyeOff } from 'lucide-react';
import toast from 'react-hot-toast';

export default function LoginPage() {
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (isRegister) {
        await register(email, password, fullName);
        toast.success('Đăng ký thành công!');
      } else {
        await login(email, password);
        toast.success('Đăng nhập thành công!');
      }
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Đã xảy ra lỗi');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card animate-fade-in">
        <div className="login-logo">
          <div className="login-logo-icon">
            <FileText size={28} color="white" />
          </div>
          <h2>Financial Extraction</h2>
          <p>Hệ thống Bóc tách & Phê duyệt Tài chính</p>
        </div>

        <form onSubmit={handleSubmit}>
          {isRegister && (
            <div className="form-group animate-fade-in">
              <label className="form-label">Họ và tên</label>
              <input
                id="input-fullname"
                type="text"
                className="form-input"
                placeholder="Nguyễn Văn A"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              id="input-email"
              type="email"
              className="form-input"
              placeholder="email@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">Mật khẩu</label>
            <div style={{ position: 'relative' }}>
              <input
                id="input-password"
                type={showPassword ? 'text' : 'password'}
                className="form-input"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={6}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                style={{
                  position: 'absolute', right: 12, top: '50%',
                  transform: 'translateY(-50%)', background: 'none',
                  border: 'none', cursor: 'pointer', color: 'var(--text-tertiary)',
                }}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <button
            id="btn-submit"
            type="submit"
            className="btn btn-primary btn-lg"
            disabled={loading}
            style={{ width: '100%', marginTop: 8 }}
          >
            {loading ? '...' : isRegister ? 'Đăng ký' : 'Đăng nhập'}
          </button>
        </form>

        <p style={{
          textAlign: 'center', marginTop: 20,
          fontSize: 14, color: 'var(--text-tertiary)'
        }}>
          {isRegister ? 'Đã có tài khoản?' : 'Chưa có tài khoản?'}{' '}
          <a
            href="#"
            onClick={(e) => { e.preventDefault(); setIsRegister(!isRegister); }}
            style={{ color: 'var(--primary-400)', fontWeight: 600 }}
          >
            {isRegister ? 'Đăng nhập' : 'Đăng ký'}
          </a>
        </p>
      </div>
    </div>
  );
}
