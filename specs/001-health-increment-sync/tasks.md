# Tasks 001

- [T1] backend 脚手架：core/{config,database,security,snowflake}.py + main.py(0.2.0) + /health；requirements/pyproject(mypy+ruff 配置) —— 验证:uvicorn 可启动,/health 返回 version
- [T2] models/health.py（两表, Snowflake 显式 id）+ alembic init + 0001_initial 迁移 —— 验证:对空测试库 upgrade head 成功
- [T3] services/health.py（upsert_sync 幂等 + query_daily）+ schemas —— 验证:服务层测试
- [T4] api/health.py（sync 鉴权 401/403 + daily 查询）—— 验证:API 测试
- [T5] tests/（conftest + 服务层幂等/窗口/空态 + API 鉴权/聚合）—— 验证:全量 pytest 绿,coverage ≥80%/文件
- [T6] watch v0.2.0：manifest（health/fetch features + READ_HEALTH_DATA 权限）+ Home 页（读数展示+手动同步按钮）+ 上传逻辑 + K-V 缓冲 —— 验证:jax build 无 [ERROR],rpk 结构完整
- [T7] 门禁全跑（最终 HEAD）:pytest --cov / mypy / ruff / check-openapi 无（本期无前端契约,跳过）—— 验证:四绿
- [T8] 部署物:Dockerfile + compose + deploy 清单 + Caddy 片段；服务器侧执行（需宿主/Javis 通道）—— 验证:staging /health 返回 0.2.0 + 真实手表数据可查
- [T9] Converge：spec/plan/tasks 与实现一致性差异报告
