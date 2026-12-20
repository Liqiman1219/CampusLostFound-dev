# CampusLostFound-dev · 校园失物招领平台

> 软件工程 实验三 & 四 —— 基于项目管理平台的软件系统完整开发实践  
> 作者：李其蔓　学号 2024214355　班级号 13002403　重庆邮电大学 软件工程学院

**一句话**：把「丢了东西 / 捡到东西」发成一条启事，别人能搜到、能留言提供线索、能在线提交认领申请；发布者审批后线下交接，最后点一下「确认归还完成」，全程留痕、可统计。

## 访问与账号

- 公网地址：<http://49.232.36.190:8002>
- 演示账号
  - 管理员：`admin` / `admin123`（李其蔓）
  - 普通用户：`chenlu` / `member123`（陈露）、`sunhao` / `member123`（孙浩）、`zhouyi` / `member123`（周怡）

## 系统做什么

1. **账号**：注册、登录、退出；登录后以 Bearer 令牌访问接口，令牌有效期 7 天。
2. **启事**：发布寻物 / 招领启事（类型、标题、分类、地点、发生日期、描述），支持修改、下架、重新上架、删除。
3. **检索**：按关键词（标题 / 描述 / 地点）、类型、分类筛选，分页浏览；检索条件同步到 URL，刷新不丢失。
4. **认领闭环**：非发布者对「展示中」的启事提交认领申请 → 发布者通过（同启事其他待处理申请自动驳回，启事进入「认领中」）或驳回 → 线下交接后点「确认归还完成」，启事与申请同时结束。
5. **线索留言**：登录用户可在启事下补充线索，启事结束或下架后不可再留言。
6. **统计概览**（管理员）：启事总数、三状态数量、完成率、分类分布、待处理申请数、最新启事列表。

技术栈：Vue 3 + Vite 6 ｜ FastAPI + SQLAlchemy 2 ｜ SQLite ｜ uvicorn；前端构建产物 `web/dist` 由后端托管，对外只有一个端口。

## 三步跑起来

```bash
# 1）后端依赖与演示数据（Python 3.11+）
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m server.seed              # 6 分类 / 4 账号 / 11 条启事 / 7 条认领申请 / 4 条线索

# 2）前端构建（需要 Node 18+）
cd web && npm ci && npm run build && cd ..

# 3）启动（5000 端口；生产用 uvicorn server.main:app --port 8002）
python -m server.main
```

浏览器打开 <http://127.0.0.1:5000> 即可；接口文档在 <http://127.0.0.1:5000/api/docs>。

## 目录结构

```
CampusLostFound-dev/
├── server/                    后端（FastAPI）
│   ├── main.py                入口：uvicorn server.main:app
│   ├── seed.py                演示数据脚本
│   ├── app/
│   │   ├── __init__.py        create_app()：路由、异常处理、静态托管与 SPA 回退
│   │   ├── config.py  db.py   配置与数据库连接
│   │   ├── models.py          User（Member / Admin 单表继承）、Category、Item、Claim、Clue
│   │   ├── schemas.py         Pydantic 请求校验模型
│   │   ├── security.py        PBKDF2 口令散列、HMAC-SHA256 签名令牌
│   │   ├── serializers.py     模型 → 字典
│   │   ├── deps.py            会话、当前用户、管理员依赖
│   │   ├── services/          item_service / claim_service / stats_service（业务规则唯一实现处）
│   │   └── routers/           auth / items / claims / stats
│   └── tests/                 pytest：conftest.py + test_api.py（15 个用例）
├── web/                       前端（Vue 3 + Vite）
│   └── src/{api.js, ui.js, router.js, styles.css, components/, views/}
├── docs/
│   ├── design/                UML 三图（SVG + 2 倍 PNG）与生成脚本 render_uml.py
│   ├── shots/                 界面与平台截图（lf-*.png）
│   ├── wiki/                  《系统设计说明》《开发记录》原文
│   ├── report/                实验报告（Markdown）
│   ├── plan.md                任务拆分与迭代计划
│   └── deploy.md              部署说明与排错
├── requirements.txt / requirements-prod.txt
└── README.md
```

## 接口一览（前缀 `/api`）

```
认证   POST /auth/register   POST /auth/login   POST /auth/logout   GET /auth/me
分类   GET  /categories     POST /categories（管理员）
启事   GET  /items?q=&type=&category_id=&status=&mine=&page=&page_size=
       GET  /items/{id}     POST /items     PUT /items/{id}     DELETE /items/{id}
       POST /items/{id}/close    POST /items/{id}/reopen
认领   GET  /items/{id}/claims（发布者/管理员）   POST /items/{id}/claims
       GET  /claims/my      POST /claims/{id}/approve   /reject   /complete
线索   GET  /items/{id}/clues      POST /items/{id}/clues
统计   GET  /stats/overview
```

统一错误体：`{"error": "提示语", "details": [...]}`；状态码 400 参数/业务校验失败、401 未登录、403 无权限、404 不存在。

## 状态机

- 启事 `status`：`published 展示中 → claiming 认领中 → completed 已完成`，展示中可 `closed 已下架` 并可 `重新上架`；没有已通过认领记录时允许删除。
- 认领申请 `status`：`pending → approved / rejected`，`approved → completed`。

## 测试

```bash
.venv/bin/python -m pytest server/tests -q     # 15 passed
```

覆盖：注册登录与令牌、参数校验、启事发布与分类校验、检索分页筛选、编辑/下架/重新上架、认领申请规则、通过后自动驳回其他申请、仅发布者可见全部申请、驳回后回到展示中、确认归还完成并锁定启事、删除规则、线索留言、统计概览、管理员分类权限、按状态给出被拒原因。

## 分支与合并

- `feature/frontend-views`：七个页面视图在分支上开发，`--no-ff` 合并回 `main`（合并提交 `8f19e43`）。
- `feature/claim-status-hints`：按启事状态给出认领被拒原因；与 `main` 在 `server/app/services/claim_service.py` 的 `apply_claim()` 同一处冲突，手工合并为 `3b8d501`（`merge: 解决认领申请状态提示语的合并冲突`）。
- 提交类型前缀：`feat / fix / refactor / docs / style / test / chore / merge`；提交者 `李其蔓 <2024214355@stu.cqupt.edu.cn>`。

## 设计图与文档

- 用例图：`docs/design/uml-usecase.png`（3 参与者、13 用例、3 处 «include»、1 处 «extend»）
- 类图：`docs/design/uml-class.png`（6 个类 + 2 个子类，含继承、1 对多、多对多）
- 状态图：`docs/design/uml-state.png`（启事 4 状态 + 终态，标注迁移事件与约束）
- Wiki 原文：`docs/wiki/system-design.md`、`docs/wiki/dev-log.md`
- 迭代计划：`docs/plan.md`　部署说明：`docs/deploy.md`　实验报告：`docs/report/实验报告.md`
