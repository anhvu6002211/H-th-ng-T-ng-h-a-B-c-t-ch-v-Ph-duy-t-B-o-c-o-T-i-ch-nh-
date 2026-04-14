import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useNavigate } from 'react-router-dom';
import { Upload, FileText, CheckCircle, AlertCircle, X, Loader } from 'lucide-react';
import { documentsAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function UploadPage() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const navigate = useNavigate();

  const onDrop = useCallback((acceptedFiles) => {
    const newFiles = acceptedFiles.map((file) => ({
      file,
      name: file.name,
      size: file.size,
      status: 'pending',  // pending | uploading | done | error
      progress: 0,
      error: null,
      documentId: null,
    }));
    setFiles((prev) => [...prev, ...newFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
    },
    maxSize: 50 * 1024 * 1024, // 50MB
    multiple: true,
  });

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const uploadAll = async () => {
    setUploading(true);
    const results = [];

    for (let i = 0; i < files.length; i++) {
      if (files[i].status === 'done') continue;

      // Update status to uploading
      setFiles((prev) => prev.map((f, idx) =>
        idx === i ? { ...f, status: 'uploading', progress: 0 } : f
      ));

      try {
        const res = await documentsAPI.upload(files[i].file, (e) => {
          const progress = Math.round((e.loaded * 100) / e.total);
          setFiles((prev) => prev.map((f, idx) =>
            idx === i ? { ...f, progress } : f
          ));
        });

        setFiles((prev) => prev.map((f, idx) =>
          idx === i ? { ...f, status: 'done', progress: 100, documentId: res.data.id } : f
        ));
        results.push({ success: true, name: files[i].name });
      } catch (err) {
        const errorMsg = err.response?.data?.detail || 'Upload thất bại';
        setFiles((prev) => prev.map((f, idx) =>
          idx === i ? { ...f, status: 'error', error: errorMsg } : f
        ));
        results.push({ success: false, name: files[i].name, error: errorMsg });
      }
    }

    setUploading(false);
    const successCount = results.filter((r) => r.success).length;
    if (successCount > 0) {
      toast.success(`Đã upload ${successCount}/${results.length} file thành công`);
    }
    if (successCount < results.length) {
      toast.error(`${results.length - successCount} file upload thất bại`);
    }
  };

  const formatSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const statusIcon = (status) => {
    switch (status) {
      case 'uploading': return <Loader size={18} className="spin" style={{ color: 'var(--primary-400)' }} />;
      case 'done': return <CheckCircle size={18} style={{ color: 'var(--success)' }} />;
      case 'error': return <AlertCircle size={18} style={{ color: 'var(--danger)' }} />;
      default: return <FileText size={18} style={{ color: 'var(--text-tertiary)' }} />;
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h1>Upload tài liệu</h1>
        <p>Kéo thả hoặc chọn file PDF, JPG, PNG để bóc tách dữ liệu tài chính</p>
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? 'active' : ''}`}
        id="dropzone-area"
      >
        <input {...getInputProps()} />
        <div className="dropzone-icon">
          <Upload size={32} />
        </div>
        <div className="dropzone-text">
          {isDragActive ? 'Thả file ở đây...' : 'Kéo thả file hoặc click để chọn'}
        </div>
        <div className="dropzone-subtext">
          Hỗ trợ: PDF, JPG, PNG — Tối đa 50MB/file
        </div>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="card" style={{ marginTop: 24 }}>
          <div className="card-header">
            <span className="card-title">
              {files.length} file đã chọn
            </span>
            <div style={{ display: 'flex', gap: 8 }}>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setFiles([])}
                disabled={uploading}
              >
                Xoá tất cả
              </button>
              <button
                id="btn-upload-all"
                className="btn btn-primary btn-sm"
                onClick={uploadAll}
                disabled={uploading || files.every((f) => f.status === 'done')}
              >
                {uploading ? 'Đang upload...' : 'Upload tất cả'}
              </button>
            </div>
          </div>

          <div style={{ padding: 16 }}>
            {files.map((f, i) => (
              <div
                key={i}
                className="animate-fade-in"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 12,
                  padding: '12px 8px',
                  borderBottom: i < files.length - 1 ? '1px solid var(--border-color)' : 'none',
                }}
              >
                {statusIcon(f.status)}

                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{
                    fontSize: 14, fontWeight: 500,
                    color: 'var(--text-primary)',
                    whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
                  }}>
                    {f.name}
                  </div>
                  <div style={{ fontSize: 12, color: 'var(--text-tertiary)', marginTop: 2 }}>
                    {formatSize(f.size)}
                    {f.error && <span style={{ color: 'var(--danger)', marginLeft: 8 }}>{f.error}</span>}
                    {f.status === 'done' && (
                      <a
                        href={`/documents/${f.documentId}`}
                        style={{ marginLeft: 8, color: 'var(--primary-400)' }}
                        onClick={(e) => { e.preventDefault(); navigate(`/documents/${f.documentId}`); }}
                      >
                        Xem kết quả →
                      </a>
                    )}
                  </div>

                  {/* Progress bar */}
                  {f.status === 'uploading' && (
                    <div className="progress-bar" style={{ marginTop: 6 }}>
                      <div className="progress-bar-fill" style={{ width: `${f.progress}%` }} />
                    </div>
                  )}
                </div>

                {f.status === 'pending' && (
                  <button
                    onClick={() => removeFile(i)}
                    style={{
                      background: 'none', border: 'none', cursor: 'pointer',
                      color: 'var(--text-tertiary)', padding: 4,
                    }}
                  >
                    <X size={16} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <style>{`
        .spin { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
