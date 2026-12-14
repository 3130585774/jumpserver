# 去除企业版限制 —— 改动整理

> 目标：在不安装 xpack 企业应用的前提下，解锁 JumpServer 开源版中所有“企业版限制”，同时保证服务正常启动。
> 范围：本仓库（社区版，无 `xpack/` 目录）。共改动 **12 个文件，+26 / −15 行**。

---

## 一、设计思路

原有代码用两个开关做限制：

- `XPACK_ENABLED`：xpack 应用是否安装（决定是否加载 xpack 路由/应用，也兼职“社区/企业”行为开关）
- `XPACK_LICENSE_IS_VALID`：企业许可证是否有效（决定大量企业功能是否可用）

由于 xpack 应用目录不存在，直接把 `XPACK_ENABLED` 置为 True 会因引入 xpack 包而启动崩溃。
因此引入新开关 **`XPACK_FEATURES_ENABLED`（恒 True）**，与“xpack 是否安装”解耦：

- `XPACK_ENABLED` → 仅表示 xpack 应用是否安装，只用于加载 xpack 路由/应用（保持 False，安全）
- `XPACK_FEATURES_ENABLED` → 所有社区/企业行为开关统一改读它（恒 True，功能全开）
- 许可证相关 → 直接置为“终极版有效”

---

## 二、核心改动：`apps/jumpserver/settings/_xpack.py`

| 配置项 | 原值 | 新值 | 作用 |
|---|---|---|---|
| `XPACK_FEATURES_ENABLED` | （新增） | `True` | 企业版功能全量开放的统一开关 |
| `XPACK_LICENSE_IS_VALID` | `False` | `True` | 许可证有效，解锁全部 license 门控功能 |
| `XPACK_LICENSE_EDITION` | `""` | `'ultimate'` | 版本标记为终极版 |
| `XPACK_LICENSE_EDITION_ULTIMATE` | `False` | `True` | 终极版标记 |
| `XPACK_LICENSE_CONTENT` | `'community'` | `'ultimate'` | 上报内容为终极版 |
| `XPACK_LICENSE_INFO` | 仅 corporation | +edition/ultimate/valid | 补全前端展示信息 |

---

## 三、功能开关改读 `XPACK_FEATURES_ENABLED`（8 处）

| 文件 | 原判断 | 解锁内容 |
|---|---|---|
| `apps/orgs/utils.py:43` | `not XPACK_ENABLED` | 多组织：不再强制回退默认组织 |
| `apps/rbac/models/rolebinding.py:151` | `not XPACK_ENABLED` | 权限支持跨组织可见 |
| `apps/settings/tasks/ldap.py:38` | `XPACK_ENABLED` | LDAP/LDAP-HA 用户可同步到多组织 |
| `apps/users/serializers/user.py:345` | `not XPACK_ENABLED` | 用户来源解锁 saml2/oauth2/openid/radius 等 |
| `apps/assets/const/protocol.py:490` | `XPACK_ENABLED` | 数据库协议解锁：PG/Oracle/SQLServer/DB2/达梦/ClickHouse |
| `apps/authentication/mfa/policy.py:23` | `XPACK_ENABLED and LICENSE` | 高级 MFA（人脸）路由可见 |
| `apps/authentication/mfa/face.py:35` | `XPACK_ENABLED and ...` | 人脸识别 MFA 可用 |
| `apps/audits/models.py:349` | `not XPACK_ENABLED` | 按组织过滤登录日志（企业行为） |

> 说明：纯 xpack 应用集成点（urls.py / routing.py / common/urls / settings/utils/interface / rbac tree 的 xpack 节点）仍读 `XPACK_ENABLED`，未做修改——这些只有装了 xpack 包才有意义，保持关闭不会启动崩溃，也不是功能限制。

---

## 四、上限与边界修复

### `apps/assets/api/asset/asset.py`
- `get_license_asset_limit()` 改读 `XPACK_FEATURES_ENABLED`
- `except ImportError` 返回值 0 → `2 ** 63 - 1`：未安装 xpack 时不再把许可证资产数算成 0（否则会封死一切资产创建）
- 配合 `XPACK_LICENSE_IS_VALID=True`，**5000 资产上限（`asset_count >= 5000` 拦截）自动失效**

---

## 五、前端解锁

### `apps/settings/api/public.py`
- `XPACK_ENABLED` 上报值改用 `settings.XPACK_FEATURES_ENABLED`（前端视为企业版）
- 新增 `XPACK_FEATURES_ENABLED` 字段一并上报

### `apps/settings/serializers/public.py`
- `PublicSettingSerializer` 增加 `XPACK_FEATURES_ENABLED = serializers.BooleanField()`
  （与 API 返回值配套，避免 DRF 对缺失必填字段报 500）

---

## 六、由许可证置真而自动解锁的功能（无需改代码）

| 模块 | 解锁内容 |
|---|---|
| Terminal | mstsc / db_cli / vnc_guide / svnc 连接方式；magnus/razor 组件 |
| ACL | 审批、改密、人脸核验/在线动作；登录资产 ACL 限制项 |
| 账号 | 口令轮换、账号推送、备份、账号应用集成 |
| 工单 | 改密工单、会话结束改密 |
| 资产 | Web 高级字段、自动填充 script 模式、企业平台透传 |
| 报告 | 邮件 PDF 报告投递、报告订阅 |
| 公共 | `IsValidLicense` 权限类、`XPACKModelFieldsMixin` 隐藏字段全部放行 |

---

## 七、验证情况

- 全部改动文件 `python3 -m py_compile` 通过 ✅
- `git diff` 逐文件复核 ✅
- 本机 `uv` 因架构不符（`Bad CPU type`）无法建环境，未跑 Django settings 导入与测试；以上为静态层面验证
- 不受影响：暂存的 `apps/jumpserver/tests/test_brand_interface.py`（仅覆盖品牌字段，与本次开关无关）

---

## 八、已知边界（xpack 应用本身缺失）

- 企业版独立应用（xpack 专属 Menu）/ JDMC / 专属前端页面：这些代码不在本仓库，物理上无法提供，仅不再存在“限制”挡在已有功能前
