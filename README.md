# 🔍 Financial Extraction System
# Hệ thống Tự động hóa Bóc tách và Phê duyệt Báo cáo Tài chính

## Tổng quan

Hệ thống cho phép:
- **Upload** tài liệu tài chính (PDF báo giá, hóa đơn)
- **Tự động bóc tách** dữ liệu bằng AI (Docling + Gemini Flash)
- **Phê duyệt** qua quy trình nhiều cấp (tự động + thủ công)
- **Theo dõi realtime** tiến độ xử lý qua WebSocket

## Tech Stack

| Thành phần | Công nghệ |
|:---|:---|
| Backend API | FastAPI (Python 3.12) |
| Task Queue | Celery + Redis |
| PDF Extraction | Docling (IBM Research) |
| LLM | Gemini 2.5 Flash |
| Database | PostgreSQL + JSONB |
| Frontend | React + Vite |
| Monitoring | Flower |

## Cài đặt & Chạy

### Yêu cầu
- Docker & Docker Compose
- Gemini API Key ([https://aistudio.google.com](https://aistudio.google.com))

### Bước 1: Clone & Config

```bash
# Clone project
git clone <repo-url>
cd financial-extraction

# Cấu hình environment
cp .env.example .env
# Mở .env và điền GEMINI_API_KEY
```

### Bước 2: Chạy với Docker Compose

```bash
docker compose up --build
```

### Bước 3: Truy cập

| Service | URL |
|:---|:---|
| Frontend | [http://localhost:3000](http://localhost:3000) |
| Backend API Docs | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Flower (Celery Monitor) | [http://localhost:5555](http://localhost:5555) |

### Chạy riêng (Development)

```bash
# Terminal 1: Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2: Celery Worker
cd backend
celery -A app.workers.celery_app worker -l info

# Terminal 3: Frontend
cd frontend
npm install --legacy-peer-deps
npm run dev

# Redis & PostgreSQL (Docker)
docker compose up redis postgres
```

## API Endpoints

| Method | Endpoint | Mô tả |
|:---|:---|:---|
| POST | `/api/v1/auth/register` | Đăng ký |
| POST | `/api/v1/auth/login` | Đăng nhập |
| GET | `/api/v1/auth/me` | Thông tin user |
| POST | `/api/v1/documents/upload` | Upload file |
| GET | `/api/v1/documents/` | Danh sách tài liệu |
| GET | `/api/v1/documents/{id}` | Chi tiết tài liệu |
| POST | `/api/v1/documents/{id}/review` | Phê duyệt/Từ chối |
| GET | `/api/v1/dashboard/stats` | Thống kê |

## Cấu trúc thư mục

```
├── backend/              # FastAPI + Celery
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic (Gemini)
│   │   ├── workers/      # Celery tasks (Docling)
│   │   ├── rules/        # Approval rules engine
│   │   └── core/         # Auth, WebSocket
│   └── requirements.txt
├── frontend/             # React + Vite
│   └── src/
│       ├── pages/        # Dashboard, Upload, Documents
│       ├── components/   # Layout, shared components
│       ├── hooks/        # useAuth
│       └── services/     # API client
├── docker-compose.yml
└── .env
```
