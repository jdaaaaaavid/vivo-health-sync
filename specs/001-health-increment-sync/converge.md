# Converge 001 —— 规格与实现一致性报告

> 2026-11-30 ｜ commit eecef86 ｜ 最终 HEAD 门禁四绿（ruff / mypy / 17 passed / coverage 92.5%）

## 一致性核对

| Spec 条款 | 实现 | 状态 |
| :--- | :--- | :--- |
| FR-1 手表读取+上传+缓冲 | watch v0.2.0：getRecentSamples（15s 超时保护）+ fetch POST + **内存缓冲** | ⚠️ 部分——K-V **持久化**缓冲延后 0.3.0（blueos.storage.local 的 API 形态未在文档确认，待真机验证后实现；0.2.0 为内存缓冲，重启丢失待传队列——**与 spec 的差异已在此登记**） |
| FR-2 服务端接收幂等 | POST /health/sync：ODKU 按 (date,source) + client_sample_id 显式去重 | ✅ |
| FR-3 查询端点 | GET /health/daily?days=N（clamp [1,90]） | ✅ |
| FR-4 /health | version 0.2.0 + DB 连通探测 | ✅ |
| FR-5 手表状态展示 | Home 页三卡片（读取/订阅/上传）+ 同步按钮 | ✅ |
| 验收 1-5 | 鉴权 401/403、幂等去重、days clamp、空态、编译零 [ERROR]、门禁四绿 | ✅ |
| 验收 6 staging 真实数据 | **待部署**（deploy/deploy-steps.md 就绪，缺服务器通道：Javis 宿主代执行或 David 手动） | ⏸️ |

## 发现并修复的实现期问题（防再犯）

1. `database.py` 漏定义 `Base`（首测 ImportError）——脚手架模板化后不会复发
2. conftest `db_session` 误用 pymysql 同步 URL 建 async session——拆 `_ROOT_SYNC_URL`/`_TEST_ASYNC_URL` 双常量
3. MySQL `ON DUPLICATE KEY UPDATE` 路径 `inserted_primary_key` 不可靠（lastrowid 语义）→ 改业务键回查
4. **测试库跨运行残留**：TRUNCATE 只在 session 级不够，改为 function 级 autouse 清表（固定 client_sample_id 跨测试撞车实测踩中）
5. aiomysql 连接 flag 影响 ODKU rowcount 语义 → 放弃 rowcount 计数，改显式存在性检查

## 与 spec 的已知差异（已登记，不阻塞交付）

- FR-1 K-V 持久化缓冲 → 内存缓冲（0.3.0 补，依赖真机确认 storage API）
- 睡眠分期不在本期（spec 边界明确）
