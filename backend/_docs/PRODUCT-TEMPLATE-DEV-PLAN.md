# 商品模板（Product Template）开发方案

**文档版本：** D1.0 · 方案阶段
**对应 PRD：** VendSolution 商品模板 PRD V1.0
**结论先行：** 本期真正的工程难点不是页面，而是三件事——**原料跨租户 ID 重绑定、机器级配置物化隔离、单机唯一生效约束**。三项都成立，页面只是外壳。
**状态：** 仅方案，未改动任何现有代码或页面。

---

## 1. 现状核查（代码基线）

对当前仓库的实际代码做了逐项核查，结论如下。这一节决定了方案为什么这样排期。

| PRD 要求 | 现有代码状态 | 差距 |
|---|---|---|
| 独立商品模板实体 | 不存在。`machine-detail.html` 的「货道&商品展示」Tab 是 iframe 加载 `DESIGN-料仓商品-表格列表.html` | 需从零建模板域 |
| 租户级原料库 | 不存在。配方里原料是字符串标签，如 `ingredient:'可可粉 · 粉料'` | **无原料主键，无法做 ID 重绑定** |
| 原料稳定身份 / 映射 | 不存在 | 需新增全局原料目录 |
| 机器模板兼容关系 | `MACHINE_TPL` 是展示常量，含 `bins[].comp`，但无兼容检查逻辑 | PRD 说"复用现有检查"，实际不存在，需新建 |
| 分组 / 标签 | `GROUPS` / `TAGS` / `GROUP_BIND` / `TAG_BIND` 是全局常量，无租户、模板维度 | 需按模板重新归属 |
| 价格与模板解耦 | 商品价格 `price` 直接内嵌在商品数据里（出现 81 处） | 需在数据模型中预留解耦位 |
| 租户授权关系 | `TENANT_LIST` 仅展示数据，无组织树、无授权模型 | 需定义关联关系来源 |
| 单机唯一生效 | 无任何约束 | 需数据库层约束 |

**技术底座：** `server.js` 只提供静态文件服务，无 API、无数据库、无登录态。当前仓库是**交互原型**，不是可运行业务系统。

**由此推出两条工作线：**
- **研发线**：在真实后端按第 3 节建数据层，按第 4 节实现机制。
- **原型线**：在本仓库用独立单文件 + `localStorage` 模拟数据层，用于评审和验收演示（见第 6 节）。

---

## 2. 架构决策（六条）

| # | 决策 | 理由 |
|---|---|---|
| D1 | 模板存"定义"，机器存"实例"，应用即物化复制 | 满足"应用后互不影响"，且避免实时引用带来的跨租户污染 |
| D2 | 原料为**租户级共享实体**，配方为**机器级独立副本**，二者通过 `material_id` 引用 | 同时满足"同租户原料复用"与"配方独立修改" |
| D3 | 原料身份用**全局目录 + 稳定键**，不靠名称 | PRD 7.3 明确要求；名称仅作候选键，冲突走人工匹配 |
| D4 | 版本快照不可变，发布即冻结；覆盖=新版本，另存=新模板 | 满足 AC-08 / AC-09，且历史应用可追溯 |
| D3' | 单机唯一生效用**数据库约束**保证，不靠前端判断 | PRD 14.4 明确要求 |
| D5 | 应用全过程单事务，失败整体回滚 | PRD 10.5 要求不得出现不完整配置 |
| D6 | 价格不写入模板生效字段，仅存参考价，机器实例独立维护售价 | 为未来 Pricing Template 解耦 |

---

## 3. 数据模型

PRD 给出 6 张表，其中缺 3 类关键实体，建议补齐后再动工。

### 3.1 PRD 既有表（保留关系与约束）

| 表 | 关键字段 | 必须保留的约束 |
|---|---|---|
| `product_template` | id, owner_tenant_id, name, status, current_version_id | 同名校验限定在 owner 范围内 |
| `template_version` | id, template_id, version_number, snapshot, change_summary | 发布后不可变 |
| `template_machine_compatibility` | template_id, machine_template_id, machine_type | 关联时校验同设备类型 |
| `template_application` | template_id, template_version_id, machine_id, tenant_id, machine_product_config_id, is_active, status | **同机最多一条 Active** |
| `machine_product_config` | machine_id, source_template_id, source_version_id, config_snapshot | 一机一实例 |
| `material_copy_mapping` | source_tenant_id, source_material_id, target_tenant_id, target_material_id | 三元组唯一 |

### 3.2 建议补充的三张表（PRD 未给，但不可或缺）

| 表 | 关键字段 | 作用 |
|---|---|---|
| `material_identity` | id, canonical_name, category, spec, unit, barcode, supplier_sku | **跨租户稳定身份**，解决"不能只按名称判断" |
| `tenant_material` | id, tenant_id, identity_id, name, attributes | 租户自己的原料主数据，映射的落点 |
| `template_item_binding` | template_version_id, entity_type, entity_id, sort | 模板版本与商品/分组/标签/配方的显式归属，支撑快照与隔离 |

### 3.3 关键约束（数据库层，不能只靠前端）

```sql
-- 单机唯一生效：PostgreSQL
CREATE UNIQUE INDEX uq_app_active_machine
  ON template_application (machine_id) WHERE is_active = 1;

-- MySQL 8 等价写法（生成列 + 唯一索引）
ALTER TABLE template_application
  ADD active_key BIGINT GENERATED ALWAYS AS
    (CASE WHEN is_active = 1 THEN machine_id ELSE NULL END) STORED,
  ADD UNIQUE KEY uq_machine_active (active_key);

-- 原料映射唯一
UNIQUE (source_tenant_id, source_material_id, target_tenant_id);
```

`material_copy_mapping` 同样加唯一约束，保证重复应用时复用映射，不重复建原料。

其余约束：`material_identity(barcode)` 与 `(supplier_id, supplier_sku)` 唯一；`product_template(owner_tenant_id, name)` 唯一；`template_compatibility.machine_type = machine_template.type` 检查；`tenant_material.tenant_id` 外键保证租户隔离。

---

## 4. 核心机制详细设计

### 4.1 原料稳定身份与跨租户重绑定（最高优先级）

这是 PRD 第 7 章的核心，也是最容易做错的地方。PRD 明确"不能只根据名称判断"，因此必须引入身份目录。

**识别优先级：**

1. `barcode`（条码 / 供应商 SKU）——强身份，命中即复用
2. `supplier_sku + supplier_id`
3. 归一化名称 + 规格 + 单位（去空格、全半角、大小写、同义词表）

**复制时判定流程：**

```
源原料 → 查 identity（按优先级）
  ├─ 有稳定身份 → 查目标租户是否已有同 identity 的原料
  │                 ├─ 有 → 复用目标 material_id，写映射
  │                 └─ 无 → 在目标租户新建原料，写映射
  └─ 无稳定身份 / 匹配歧义 → 进入人工匹配队列，暂停事务，提示用户确认
```

**硬规则：** 任何情况下都不得让目标租户的配方继续持有源租户的 `material_id`。事务提交前做一次全量断言扫描，发现跨租户引用即中断。

### 4.2 模板版本与不可变快照

- `TemplateVersion.snapshot` 保存该版本的完整 JSON（商品、规格、分组、标签、配方、原料依赖、兼容机器）。
- 发布后快照只读；任何修改都产生新版本。
- **覆盖** = Template ID 不变，版本号递增，旧版本保留。
- **另存** = 生成新 Template ID，归当前操作租户所有。
- 机器实例记录 `source_version_id`，模板发新版本后机器配置不变；"重新应用"是一次全新的应用事务，前置差异预览。

### 4.3 应用事务与单机唯一（必须原子）

单个事务内按顺序执行，任一步失败整体回滚：

1. 校验模板状态为 Published，且目标机器类型在兼容列表内。
2. 执行兼容性检查（见 4.5），结果非 Compatible 且未获用户确认调整 → 中断。
3. 解析原料映射；目标租户缺原料且未人工匹配 → 中断。
4. 复制商品 SPU / 规格 / 分组 / 标签到机器实例。
5. 复制配方，把其中全部 `material_id` 改写为目标租户 ID。
6. 旧 `TemplateApplication` 置 `is_active=0`、`status=historical`，旧配置转历史快照。
7. 插入新 `TemplateApplication`（`is_active=1`）与 `MachineProductConfig`。
8. 写应用记录与审计日志。

**数据库层唯一约束（不可省略）：**

```sql
-- PostgreSQL
CREATE UNIQUE INDEX uq_app_active_machine
  ON template_application(machine_id) WHERE is_active = 1;

-- MySQL 8（生成列 + 唯一键）
ALTER TABLE template_application
  ADD active_key BIGINT GENERATED ALWAYS AS
    (CASE WHEN is_active = 1 THEN machine_id ELSE NULL END) STORED,
  ADD UNIQUE KEY uq_app_active_machine (active_key);
```

并发保护：对 `machine_id` 加行锁或乐观锁（version 字段），防止两台操作同时切换产生双 Active。

### 4.4 差异预览与合并冲突

- 匹配键：`SPU ID + 规格组合 key`。
- 差异类型：仅模板有（新增）、仅当前有（保留为本地商品）、两边都有但内容不同（冲突）。
- 冲突项必须逐条让用户选 `保留当前` / `采用模板`，不允许静默覆盖。
- Merge 后保留的本地商品标记 `source=local`，不计入任何模板应用记录，机器仍只有一套生效配置。
- Replace 不做逐条确认，但必须展示"将移除 N 个本地商品"的摘要。

### 4.5 兼容性检查

三档结果沿用 PRD：Compatible / Adjustment Required / Incompatible。

| 检查项 | 处理 |
|---|---|
| 设备类型 | 不一致直接 Incompatible |
| 机器模板是否在兼容关联表 | 不在 → Incompatible 或提示先建立关联 |
| 配方所需原料能否由该机器料仓提供 | 不一致 → Adjustment Required，列出具体料仓与原料 |
| 制作组件是否存在 | 缺失 → Incompatible |
| 执行逻辑是否满足 | 不满足 → Adjustment Required |

检查结果结构与现有机器配置页共用，不在模板页面重复实现料仓编辑。

### 4.6 权限与租户隔离

- 模板默认私有：`owner_tenant_id` 决定管理权。
- 授权模型：工厂 → 关联运营商，依赖现有租户关联关系（需研发确认组织树数据源，见第 7 节）。
- 所有查询强制带 `tenant_id` 过滤；服务层统一做归属校验，不依赖前端传参。
- 运营商可修改机器实例、可另存为新模板，但不可编辑工厂原模板。

---

## 5. 模块拆分与开发分期

按依赖顺序排期，而不是照搬 P0/P1 平铺。**数据底座必须先完成，否则后面全部返工。**

| 阶段 | 内容 | 对应优先级 | 前置依赖 |
|---|---|---|---|
| **S0 数据底座** | 9 张表、原料身份目录、唯一约束、审计字段、租户关联数据源 | P0 | 无 |
| **S1 模板生产端** | 新建模板 / 从现有商品保存为模板、依赖自动收集、完整性检查、分组标签复制、草稿与发布、版本快照 | P0 | S0 |
| **S2 模板消费端** | 兼容性检查、原料重绑定、差异预览、Replace / Merge、单机唯一切换事务、机器配置实例 | **P0 核心** | S0 + S1 |
| **S3 权限与授权** | 工厂 → 关联运营商授权、私有模板可见性、全链路租户隔离校验 | P0 | S0 |
| **S4 UI 页面** | 商品模板菜单、列表页、详情 6 Tab、机器商品配置页增强 | P0 主体 + P1 完善 | S1 / S2 / S3 |
| **S5 运维增强** | 状态四态管理、使用情况、应用历史、变更记录、复制失败重试 | P1 | S4 |

**关键路径：** S0 → S1 → S2 → S4。S3 可与 S1 并行。

**验收放最后：** 用 WSD Vietnam Coffee 场景跑 6 台机器矩阵，逐条对照 PRD 第 20 章 AC-01 ~ AC-12。

---

## 6. 原型演示方案（本仓库）

仓库无后端，若要在现有环境演示完整链路，建议新增一个独立单文件原型，不改动任何现有页面：

- 文件：`DESIGN-商品模板-完整流程.html`（新建）
- 用 `localStorage` 模拟 9 张表与租户数据
- 覆盖：模板列表 → 详情 6 Tab → 从现有商品保存模板 → 应用到机器（兼容性检查 / 差异预览 / 原料映射 / 结果矩阵）
- 原料映射用内置样例（奶粉 A：WSD `001` → Operator A `101` → Operator B `201`），直观呈现 ID 重绑定
- 机器实例修改互不影响的验证：两台机器用同一模板，改 A 不改 B

该原型仅用于评审和验收沟通，不代表生产实现。

---

## 7. 风险与待确认决策（需你或研发拍板）

| # | 问题 | 影响 | 建议 |
|---|---|---|---|
| Q1 | 现有原料有无稳定身份（条码 / 供应商编码 / 主数据 ID）？ | **决定 S0 能否启动**。当前配方里原料只是字符串 | 若没有，先补原料主数据，否则映射无法可靠自动完成 |
| Q2 | 价格字段如何解耦？现有商品内嵌 `price` | 影响模板数据结构 | 模板内只存参考价，机器实例独立维护售价 |
| Q3 | "重新应用新版本"走 Replace 还是 Merge？ | 影响 AC 设计 | 默认 Merge，逐条确认冲突；Replace 需显式选择 |
| Q4 | 原料人工匹配放在哪一步？ | 放事务内会长时间持锁 | 前置到差异预览阶段，确认后再开事务 |
| Q5 | PRD 说兼容性检查"复用现有逻辑"，但代码中未找到 | 可能是需求假设错误 | 请研发确认是否真的存在，不存在则纳入 S2 新建 |
| Q6 | 租户关联关系（工厂 → 运营商）的数据源是什么？ | 影响 S3 授权实现 | 确认是否复用现有组织树或租户表字段 |
| Q7 | 20 SPU × 多规格 × 多配方的复制耗时 | 单事务可能超时 | 先按单事务实现；压测不达标再改异步任务 + 状态机 |
| Q8 | 合并后保留的本地商品能否被其他模板应用引用？ | PRD 未定义 | 建议标记 `source=local`，不参与模板引用 |

---

## 8. 与验收标准的对应关系

| AC | 覆盖阶段 | 关键点 |
|---|---|---|
| AC-01 创建模板 | S1 | 依赖自动收集 + 完整性检查 |
| AC-02 关联机器模板 | S1 / S2 | 同类型限制在关联时与应用时双重校验 |
| AC-03 跨租户复制原料 | S0 / S2 | 依赖 material_identity 与映射表 |
| AC-04 同租户原料复用 | S0 / S2 | 映射命中即复用，不重复建 |
| AC-05 多机器应用 | S2 | 应用单位为单机 |
| AC-06 单机唯一生效 | S2 | 数据库唯一索引 + 事务 |
| AC-07 配置独立 | S2 | 物化复制，非引用 |
| AC-08 模板覆盖 | S1 | 新版本快照，机器不自动更新 |
| AC-09 另存新模板 | S1 | 新 Template ID |
| AC-10 机器不兼容 | S2 | 三档检查结果 |
| AC-11 模板停用 | S3 | 禁止新应用，存量不变 |
| AC-12 权限 | S3 | 私有模板 + 授权范围 |

---

## 9. 总结

1. **先建数据底座**：9 张表 + 原料身份目录，其中 3 张是 PRD 遗漏但必需的。
2. **核心是应用链路**：兼容性 → 差异 → 重绑定 → 物化 → 唯一切换，单事务原子提交。
3. **页面放在最后**：模板列表、详情、应用向导都依赖前四阶段的数据正确。
4. **本仓库先做演示原型**：用 localStorage 模拟，验证交互与验收场景，不改动现有页面。
5. **开工前必须回答 Q1**（原料身份来源），否则原料重绑定无法确定落地方式。
