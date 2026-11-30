# Spec 001: 手表健康数据增量同步（v0.2.0）

## 用户故事

作为 David（vivo WATCH GT 用户），我希望手表自动把每日健康数据（静息心率/血氧/压力/步数/卡路里/睡眠状态）上传到我的数据库并收到每日日报，以便持续监控身体状态，且历史数据不需要导入。

## 功能需求

- FR-1 手表 App（蓝河）：通过 `blueos.health.health` 读取当日统计与最近采样，通过 HTTPS POST 上传到服务器；网络失败时本地 K-V 缓冲、恢复后补传
- FR-2 服务端接收：`POST /api/v1/health/sync`（设备令牌鉴权），幂等 upsert `health_daily`（按 date）并插入 `health_samples`（采样明细）
- FR-3 服务端查询：`GET /api/v1/health/daily?days=N`（管理令牌鉴权），返回最近 N 天每日聚合
- FR-4 健康检查：`GET /health` 公开返回 backend_version 与数据库连通性
- FR-5 手表页面展示同步状态（上次同步时间/结果）

## 非功能需求

- 幂等：同一 (date) 数据重复上传不产生重复行，updated_at 刷新
- 安全：健康数据不出现在日志；上传/查询全部令牌鉴权；仅 HTTPS
- 兼容：手表端对「回调式 API 无响应」做超时保护（15s），失败走缓冲不阻塞 UI

## 验收标准

1. 无/错设备令牌调用 sync → 401/403
2. 同一 payload 连续上传两次 → `health_daily` 仅 1 行且 updated_at 刷新、`health_samples` 采样行按 id 去重
3. `days` 缺省 7、clamp [1,90]；空库返回空数组不报错
4. 手表 App 在「模拟器/真机」编译通过（jax build 无 [ERROR]），rpk 结构完整（CERT/manifest/vru/build.txt）
5. 门禁：全量 pytest 绿、逐文件覆盖率 ≥80%、mypy 0、ruff 0
6. staging 部署后：真实手表数据 curl 可查（验收以落库行证明）

## 边界（本期不做）

- 历史数据导入/回填（明确取消）
- Web 展示面板、Grafana（企微日报先行）
- 睡眠分期（手表 API 不支持，Health Kit 云端 Phase 2 另立 spec）
- 多用户/多设备注册体系（单设备静态令牌）
- 生产环境部署（本期仅 staging；生产另需指示）

## 数据口径

- 「访问/播放」语义不适用本服务；指标口径：`duration_sec`→`stay` 类字段不存在，替代为 `health_daily` 各健康标量（字段见 plan.md 数据模型）
- 时间基准：UTC 存储，展示层转 Asia/Shanghai
