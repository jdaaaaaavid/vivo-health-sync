# staging 部署操作清单

> 代码与测试已本地闭环；本清单由 staging-ops `health-deploy` op 自动执行（runner 在服务器上）。
> 存储为独立 SQLite（/opt/vivo-health-sync/deploy/data/health.db，volume 挂载），**零 MySQL 依赖**。

## 自动部分（health-deploy op 已覆盖）

1. clone/pull /opt/vivo-health-sync（私有仓，ephemeral token 不落日志）
2. 生成 deploy/.env（DEVICE/ADMIN 双 token，openssl 随机，已存在则不重建）
3. docker compose build + up（独立容器 health-api，127.0.0.1:8210）
4. alembic upgrade head（SQLite 建表）
5. 内网验证：/health + sync 幂等双调
6. Caddyfile 只读探测（为公网反代准备）

## 待人工/后续 op

1. **Caddy 反代**（health.fixtt.site → 127.0.0.1:8210）：需按探测到的 Caddyfile 结构追加站点段 + reload（动了 JenBook 共享反代，单独 op 谨慎做）
2. **DNS**：health.fixtt.site A 记录 → 124.222.9.165（若非通配解析，David 在 DNS 控制台加）
3. **DEVICE_TOKEN 配发到手表 App**（首配对写入，0.3.0 做配对 UI；当前 rpk 内占位）

## 验证

```bash
curl -s https://health.fixtt.site/health
# 期望: {"status":"ok","database":"connected","backend_version":"0.2.0"}
```

## 回滚

```bash
cd /opt/vivo-health-sync/deploy && docker compose -f docker-compose.health.yml down
# Caddy 段删除 + reload（独立容器，不影响 JenBook 任何服务）
# 数据保留: deploy/data/health.db（volume 文件）
```
