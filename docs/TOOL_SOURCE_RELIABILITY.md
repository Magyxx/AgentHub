# 工具来源可信度

## 可信度原则

- 官方文档和官方仓库优先。
- 论文可作为高价值证据，但需要确认发布时间、版本和适用范围。
- 社区帖、博客、论坛内容只能作为线索，不能单独作为 high evidence。
- dry_run 不能超过 low evidence。
- 无来源结论必须标记 unsupported。
- 多个重复来源必须归并到同一个 dedup_group。
- 新技术热点不能直接进入 backlog，必须先经过 Codex evaluation。

## Evidence Level

- low：dry_run、单一社区来源、无充分来源、仅用于闭环验证。
- medium：fixture、官方仓库摘要、论文摘要、多个来源互相支持但仍需人工确认。
- high：官方文档、官方仓库、正式论文或多个高可信来源互相支持，并且未过期。

## 人工复核

以下情况必须 requires_human_review=true：

- 来源类型 unknown。
- 结论影响 permission、approval、executor、tool、merge、DB write。
- 需要接入真实联网工具。
- 证据来自社区或博客且没有官方来源支持。
