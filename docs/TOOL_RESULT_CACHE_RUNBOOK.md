# 工具结果缓存运行手册

## 缓存内容

缓存记录应包含 tool_name、query_hash、query_summary、mode、source_url_or_ref、raw_result_path、summary、created_at、expires_at、evidence_level、failure_reason、requires_real_tool_run。

## 规则

- dry_run cache 不能当作真实证据。
- failed tool call 也要缓存 failure_reason。
- 缓存命中时必须记录 reused_cache=true。
- 过期缓存不能直接作为 high evidence。
- 缓存不能包含 secret、token、credential、private 数据。

## CLI

```powershell
python -m orchestrator.tool_result_cache list
python -m orchestrator.tool_result_cache show <cache_id>
python -m orchestrator.tool_result_cache validate
python -m orchestrator.tool_result_cache purge-expired --dry-run
```

## 审核

缓存只减少重复请求，不降低审批要求。real_tool 仍然默认 ask。
