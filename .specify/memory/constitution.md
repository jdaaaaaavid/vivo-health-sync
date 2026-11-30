# 项目章程 · vivo-health-sync

> 生效：2026-11-30 ｜ 批准：David（speckit 启动指令）

## 项目定位
vivo WATCH GT（CA7/蓝河）健康数据增量采集与每日监控：手表 App 读取 → HTTPS 上传 → MySQL 落库 → 企微日报。**只记增量**（历史回填已明确不做，2026-11-30 David 指示）。

## 技术约束
1. 后端：Python 3.11 + FastAPI + SQLAlchemy 2（async）+ MySQL 8.4 + alembic；架构分层与命名对齐 JenBook 规范（api/services/models/schemas/core 五层、Snowflake 主键显式赋值、迁移单线）
2. 手表端：蓝河应用（类 Web 范式 JS），编译用 VM 工具链 `jax build`（见技能 blueos-watch-dev），产物 rpk 走蓝盒助手侧载
3. 鉴权：0.2.0 用静态令牌（设备令牌上传 / 管理令牌查询），Header 传递；升级 JWT 不在本期
4. 传输：仅 HTTPS（服务器 Caddy 终结 TLS）；健康数据不得出现在日志明文里
5. 测试：pytest 全量绿 + 逐文件覆盖率 ≥80% + mypy + ruff 是每次交付门禁；测试库独立命名 `_test` 后缀

## 架构底线
- 手表端永不保存凭据明文（令牌首配对写入 K-V 存储）
- 服务端幂等：同一份数据重复上传不产生重复行（以 (date, source) 为业务键）
- 数据库不存原始 GPS/位置类数据（本服务只收健康标量）
- 独立于 JenBook 部署（独立容器/独立库），不共享业务数据库

## 版本口径
- backend 与 watch App 版本号同步演进（0.2.0 起对齐）；backend 版本单一数据源 `app/main.py`，watch 单一数据源 `watch/src/manifest.json` versionCode/versionName
