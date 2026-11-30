# vivo-health-sync · staging 部署交接文档

> 交接日期：2026-11-30 ｜ 交接方：Linus（数码科技）｜ 执行方：宿主侧 Bot（有服务器 SSH 权限）
> **项目性质：全新独立项目。与 JenBook 无任何代码/部署/数据库关联（仅工程规范参考）。执行时严禁触碰 JenBook 仓与生产环境。**

## 1. 项目一句话

vivo WATCH GT（CA7/蓝河系统）健康数据每日监控：手表 App 读数 → HTTPS 上传 → 独立后端（FastAPI + SQLite）落库 → 查询 API 供日报/监控。

## 2. 现状（全部已验证）

| 项 | 状态 | 位置 |
|---|---|---|
| 代码仓 | https://github.com/jdaaaaaavid/vivo-health-sync（public，master @ 2bcd5a5） | GitHub |
| 本地检出 | ~/Documents/vivo-health-sync | David 的 Mac |
| 后端 | FastAPI + SQLAlchemy(async) + SQLite(aiosqlite)，alembic 迁移 0001 | backend/ |
| 测试 | ruff ✓ / mypy 0 错 / pytest 17 passed / 覆盖率 92.8% | — |
| 手表 App | v0.2.0 源码已入仓（watch/src，148 行 Home 页：读数+统计+上传） | watch/ |
| rpk 包 | dist/com.linus.healthsync.debug.0.2.0.rpk（已构建，待真机侧载） | dist/ |
| 部署物 | deploy/{Dockerfile, docker-compose.health.yml, deploy-steps.md} | deploy/ |
| 上游待办 | 手表真机实测（读数回调/网络白名单/上传打通）——侧载后进行 | — |

## 3. 部署需求

- **目标机**：124.222.9.165（staging；与 JenBook 同机，但完全独立）
- **形态**：独立容器 `health-api`（监听 127.0.0.1:8210）+ SQLite 文件持久化（volume 挂载 `deploy/data/`）——**零 MySQL 依赖，无需建库建表权限**
- **反代**：`health.fixtt.site` → 127.0.0.1:8210（Caddy，与 web-staging 共用反代进程）
- **DNS**：`health.fixtt.site` A 记录 → 124.222.9.165（先查是否已有记录/通配）
- **依赖原因**：手表端硬编码上传地址 `https://health.fixtt.site/api/v1/health/sync`，域名不通则手表无法上传

## 4. 部署步骤（服务器上执行）

```bash
# 1) 取代码（public 免凭据；服务器到 github.com 的 git clone 偶发 GnuTLS 抖动，失败换备选）
cd /opt
git clone https://github.com/jdaaaaaavid/vivo-health-sync.git
# 备选（tarball，实测可用）:
#   curl -sL https://api.github.com/repos/jdaaaaaavid/vivo-health-sync/tarball/master -o /tmp/hs.tgz
#   mkdir -p /opt/vivo-health-sync && tar xzf /tmp/hs.tgz -C /opt/vivo-health-sync --strip-components=1

# 2) 生成 .env（两个随机 token，只此一份；值勿回显到日志）
cd /opt/vivo-health-sync/deploy
cat > .env <<EOF
HEALTH_DEVICE_TOKEN=$(openssl rand -hex 24)
HEALTH_ADMIN_TOKEN=$(openssl rand -hex 24)
EOF
chmod 600 .env

# 3) 构建并启动（独立容器 health-api，仅绑定 127.0.0.1:8210）
docker compose -f docker-compose.health.yml up -d --build

# 4) 建表（SQLite，容器内执行）
docker exec health-api alembic upgrade head

# 5) 内网验证
curl -s http://127.0.0.1:8210/health
# 期望: {"status":"ok","database":"connected","backend_version":"0.2.0"}
```

## 5. Caddy 反代

1. **探测** Caddyfile 位置（JenBook 现有反代配置所在，例如 `/projects/wemedia_extract/Caddyfile`，以 `grep -rl 'staging.fixtt.site'` 定位为准）
2. **追加**站点段（幂等：已存在则跳过；改前备份）：

```caddyfile
health.fixtt.site {
    reverse_proxy 127.0.0.1:8210
}
```

3. **reload**（沿用 JenBook 现有 reload 方式，通常是 `caddy reload --config <Caddyfile路径>`）
4. ⚠️ 这是共享反代文件：只追加、不改动任何既有站点段；改错会影响 JenBook 全站

## 6. DNS

查 `health.fixtt.site` 当前解析；若未指向 124.222.9.165，**需要 David 在 DNS 控制台**添加 A 记录（Bot 无 DNS 权限）。

## 7. 公网验收

```bash
curl -s https://health.fixtt.site/health
# 期望: {"status":"ok","database":"connected","backend_version":"0.2.0"}

# 上传幂等验证（同 payload 连发两次，第二次 samples_skipped 不变即幂等正确）
TOKEN=$(grep HEALTH_DEVICE_TOKEN /opt/vivo-health-sync/deploy/.env | cut -d= -f2)
for i in 1 2; do
  curl -s -X POST https://health.fixtt.site/api/v1/health/sync \
    -H "X-Device-Token: $TOKEN" -H "Content-Type: application/json" \
    -d '{"date":"2026-11-30","steps":100,"samples":[]}'
  echo ""
done
```

## 8. 红线（违反即事故）

1. **不动 JenBook**：不改 JenBook 仓任何文件、不重启 JenBook 容器/服务、不往 JenBook 数据库建库建表
2. token 值**不进 git、不落日志**；向 David 回报 token 时单独私信
3. `.env` 永不入库（.gitignore 已覆盖）
4. 回滚：`cd /opt/vivo-health-sync/deploy && docker compose -f docker-compose.health.yml down`，再删 Caddy 段 + reload；数据保留在 `deploy/data/health.db`（volume）

## 9. 完成后交付给 David

1. `HEALTH_DEVICE_TOKEN` / `HEALTH_ADMIN_TOKEN` 值（私信）
2. `curl https://health.fixtt.site/health` 输出原文
3. Caddyfile 追加段落的 diff 摘要

## 10. 接口契约（后续开发/联调用）

| 端点 | 鉴权 | 说明 |
|---|---|---|
| `POST /api/v1/health/sync` | Header `X-Device-Token` | body: `{date, resting_hr?, spo2_min?, stress_avg?, steps?, calories?, sleep_status_minutes?, samples?: [{client_sample_id, ts, hr?, spo2?, stress?}]}` → `{daily_id, samples_inserted, samples_skipped}`；health_daily 按 `(date, source=watch_app)` 幂等，samples 按 `client_sample_id` 去重 |
| `GET /api/v1/health/daily?days=N` | `Authorization: Bearer <ADMIN_TOKEN>` | 最近 N 天每日聚合（1-90，缺省 7），日期倒序 |
| `GET /health` | 公开 | `{status, database, backend_version}` |

表结构：`health_daily`（id Snowflake PK / date / resting_hr / spo2_min / stress_avg / steps / calories / sleep_status_minutes / source / updated_at，唯一键 date+source）；`health_samples`（id / client_sample_id 唯一 / ts / hr / spo2 / stress / created_at）。

## 11. 不在本次范围（后续排期）

- 手表真机实测：读数回调（blueos.health 15s 超时保护已写）、网络白名单、上传全链路——David 用**蓝盒助手**侧载 `dist/com.linus.healthsync.debug.0.2.0.rpk` 后进行
- 手表端 token 配置 UI（0.3.0；当前 DEVICE_TOKEN 需在真机侧载后手动写入/配置）
- 持久化缓冲（内存缓冲已实现，K-V 持久化待 0.3.0 评估 blueos.storage API）
