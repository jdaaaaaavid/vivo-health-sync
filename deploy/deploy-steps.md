# staging 部署操作清单（需宿主/Javis 通道——VM 无 ssh key）

> 代码与测试已本地闭环；本清单是唯一需要服务器通道的环节。执行者：Javis（宿主代执行）或 David 手动。

## 前置
- 服务器: 124.222.9.165（JenBook staging 同机）
- 仓库: jdaaaaaavid/vivo-health-sync（push 后 git clone 到服务器 /opt/vivo-health-sync）

## 步骤

1. **DNS**（David 在 DNS 控制台）：`health.fixtt.site` A 记录 → 124.222.9.165
2. **MySQL 建库**（mysql84 容器内）:
   ```bash
   docker exec -it mysql84 mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS healthy CHARACTER SET utf8mb4;"
   ```
3. **密钥注入**（三个环境变量,任选其一）: HEALTH_DB_PASSWORD / HEALTH_DEVICE_TOKEN / HEALTH_ADMIN_TOKEN
   - DEVICE_TOKEN: `openssl rand -hex 24` 生成（同时配到手表 App 首次配对——0.2.0 为占位逻辑,0.3.0 做配对 UI）
   - ADMIN_TOKEN: 同上另生成
4. **构建启动**:
   ```bash
   cd /opt/vivo-health-sync && git pull
   cd deploy && docker compose -f docker-compose.health.yml up -d --build
   ```
5. **alembic 迁移**:
   ```bash
   docker exec health-api alembic upgrade head
   ```
6. **Caddy 反代**（追加到现有 Caddyfile,复用通配证书）:
   ```
   health.fixtt.site {
       reverse_proxy 127.0.0.1:8210
   }
   ```
   然后 `caddy reload`（或容器重启）。
7. **验证**:
   ```bash
   curl -s https://health.fixtt.site/health
   # 期望: {"status":"ok","database":"connected","backend_version":"0.2.0"}
   curl -s -X POST https://health.fixtt.site/api/v1/health/sync \
     -H "X-Device-Token: <DEVICE_TOKEN>" -H "Content-Type: application/json" \
     -d '{"date":"2026-11-30","steps":100}'
   # 期望: {"code":0,"data":{"daily_id":1,"samples_inserted":0,"samples_skipped":0}}
   ```
8. **回滚**: `docker compose -f docker-compose.health.yml down`（独立容器,Caddy 段删除即回滚,不影响 JenBook 任何服务）
