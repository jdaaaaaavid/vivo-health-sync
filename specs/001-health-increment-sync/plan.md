# Plan 001: 技术方案

## 架构

```
vivo WATCH GT (BlueOS 蓝河 App, watch/)
  ├─ blueos.health.health → 当日统计 + 最近采样（回调式，15s 超时保护）
  ├─ @blueos.network.fetch → HTTPS POST /api/v1/health/sync（X-Device-Token）
  └─ K-V 缓冲（失败入队，成功清队，启动时补传）
        │ HTTPS (Caddy 终结 TLS)
        ▼
staging 服务器 124.222.9.165（独立容器 health-api，端口 8210）
  └─ FastAPI backend/
       ├─ POST /api/v1/health/sync   设备令牌 → upsert health_daily + insert health_samples
       ├─ GET  /api/v1/health/daily  管理令牌 → 最近 N 天聚合
       └─ GET  /health               公开版本+DB 连通
       └─ MySQL（服务器 mysql84 容器内新建库 healthy）
```

## 目录结构

```
vivo-health-sync/
├── backend/
│   ├── alembic/versions/0001_initial.py
│   ├── app/
│   │   ├── main.py                # FastAPI(version="0.2.0") + lifespan
│   │   ├── core/{config,database,security,snowflake}.py
│   │   ├── models/health.py       # HealthDaily / HealthSample
│   │   ├── schemas/health.py
│   │   ├── services/health.py     # upsert_sync / query_daily
│   │   └── api/health.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_services/test_health_sync.py
│   │   └── test_api/test_health_endpoints.py
│   ├── alembic.ini  requirements.txt  pyproject.toml(mypy/ruff 配置)
├── watch/                         # 蓝河 App（src/manifest.json + pages + assets）
├── deploy/                        # Dockerfile + compose + Caddy 片段 + 服务器操作清单
├── specs/001-health-increment-sync/{spec,plan,tasks}.md
└── .specify/
```

## 数据模型

```sql
health_daily:
  id BIGINT PK(Snowflake 显式), date DATE NOT NULL,
  resting_hr INT NULL, spo2_min INT NULL, stress_avg INT NULL,
  steps INT NULL, calories INT NULL,
  sleep_status_minutes INT NULL,           -- 当日睡眠状态合计分钟(SLEEP_STATUS 可得,分期不可得)
  source VARCHAR(16) NOT NULL DEFAULT 'watch_app',
  updated_at DATETIME auto,
  UNIQUE(date, source)

health_samples:
  id BIGINT PK(Snowflake 显式), ts DATETIME NOT NULL,
  hr INT NULL, spo2 INT NULL, stress INT NULL,
  created_at DATETIME auto,
  KEY idx_ts(ts)
```

- Snowflake 主键：服务端生成（手表不上报 id），参考 JenBook 模式（worker/datacenter 双段 63bit）
- upsert：MySQL `INSERT ... ON DUPLICATE KEY UPDATE`（业务键 uk(date,source)），samples 按 id 去重（手表为每条采样生成稳定 uuid 存 K-V）

## 鉴权设计（0.2.0 静态令牌）

- 设备令牌：`X-Device-Token: <DEVICE_TOKEN>`（env 注入容器，手表端首次配对写入 K-V）
- 管理令牌：`Authorization: Bearer <ADMIN_TOKEN>`（查询/日报用）
- 常量时间比较（secrets.compare_digest）

## 测试策略

- pytest + pytest-asyncio；MySQL 测试库 `healthy_test`（VM 连 host.orb.internal:3307，与 JenBook 测试库隔离）
- 服务层：幂等（双上传单行）、窗口过滤、空态
- API 层：401/403/422/200、聚合正确性
- 不 mock DB（同 JenBook 纯 DB 口径）

## 部署设计（staging）

- `deploy/Dockerfile`：python 3.11-slim + requirements；`deploy/docker-compose.health.yml`：health-api 容器（8210）+ 复用服务器 mysql84（不新建 MySQL 容器，新建库 `healthy`）
- Caddy：`health.fixtt.site` → reverse_proxy 127.0.0.1:8210（域名证书走现有通配体系；DNS A 记录需 David 在 DNS 控制台加）
- 服务器侧执行通道：VM 无 ssh key——部署清单脚本备齐后，由 Javis 宿主代执行或 David 手动（部署是唯一需要外部通道的环节，代码与测试全部本地闭环）

## 版本

backend `app/main.py version="0.2.0"`；watch `manifest.json versionName 0.2.0 / versionCode 2`。二者同步 bump。
