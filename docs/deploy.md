# 部署说明

> 校园失物招领平台 · 李其蔓 2024214355（班级号 13002403）  
> 目标环境：腾讯云轻量应用服务器（Ubuntu 22.04，2 核 2G，公网 IP `49.232.36.190`），端口 **8002**

## 1 服务器准备

```bash
sudo apt-get update
# 1）Python 虚拟环境工具
sudo apt-get install -y python3-venv python3-pip git curl
# 2）Node 20（Vite 6 需要 Node 18+，Ubuntu 自带 12 无法构建）
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs
# 如果 apt 报 libnode-dev 冲突：
#   sudo apt-get remove -y libnode-dev nodejs-doc libnode72 && sudo apt-get install -y nodejs
node -v    # 期望 v20.x
```

## 2 拉取代码并构建

```bash
sudo mkdir -p /opt && cd /opt
sudo git clone https://github.com/RangerCao/CampusLostFound-dev.git
# 仓库转给本人后把上面的 RangerCao 换成对应账号
sudo chown -R $USER:$USER /opt/CampusLostFound-dev
cd /opt/CampusLostFound-dev

python3 -m venv .venv
.venv/bin/pip install -U pip -q
.venv/bin/pip install -r requirements-prod.txt -q

# 前端构建（产物输出到 web/dist，由后端托管）
cd web && npm ci && npm run build && cd ..

# 初始化演示数据（首次必须执行；之后会生成 lostfound.db）
.venv/bin/python -m server.seed
```

## 3 启动服务

先用前台命令验证一次：

```bash
.venv/bin/uvicorn server.main:app --host 0.0.0.0 --port 8002 --workers 2
curl -s http://127.0.0.1:8002/api/stats/overview | head -c 200
```

确认没问题后交给 systemd 常驻：

```bash
sudo tee /etc/systemd/system/lostfound.service > /dev/null <<'EOF'
[Unit]
Description=Campus LostFound platform (FastAPI + static web)
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/CampusLostFound-dev
Environment="PORT=8002"
ExecStart=/opt/CampusLostFound-dev/.venv/bin/uvicorn server.main:app --host 0.0.0.0 --port 8002 --workers 2
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now lostfound.service
systemctl status lostfound.service --no-pager
```

## 4 放行端口

轻量应用服务器控制台 → 实例详情 → **防火墙** → 添加规则：协议 TCP、端口 **8002**、策略允许。  
（本机已占用 8000 给图书借阅系统、8001 给项目管理系统，本系统使用 8002。）

## 5 公网验证

浏览器打开 <http://49.232.36.190:8002>：

- 首页显示 11 条演示启事与统计数字；
- 用 `chenlu / member123` 登录后可以发布启事；
- 用 `zhouyi / member123` 提交认领申请、`chenlu` 审批通过并确认归还完成；
- 用 `admin / admin123` 登录 → 数据概览。

## 6 更新代码

```bash
cd /opt/CampusLostFound-dev
git pull
.venv/bin/pip install -r requirements-prod.txt -q
cd web && npm ci && npm run build && cd ..
sudo systemctl restart lostfound.service
```

## 7 排错

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 首页返回 `{"error":"前端尚未构建"}` | `web/dist/index.html` 不存在 | 回到 `web` 目录执行 `npm ci && npm run build` |
| `npm run build` 报 `SyntaxError: Unexpected reserved word` | Node 版本低于 18 | 按第 1 节安装 Node 20；apt 冲突时先卸 `libnode-dev` |
| 外网打不开，本机 curl 通 | 防火墙未放行 8002 | 控制台 → 防火墙 → 添加 TCP 8002 规则 |
| 500 报 `no such table` | 没有初始化数据库 | 执行 `.venv/bin/python -m server.seed` 后重启服务 |
| 端口被占用 `Address already in use` | 8002 上已有进程 | `ss -lntp \| grep 8002` 找到进程后停掉或换端口 |
| 登录后接口全 401 | 令牌过期（默认 7 天）或清过缓存 | 重新登录；或设置 `TOKEN_TTL_HOURS` 调长 |
