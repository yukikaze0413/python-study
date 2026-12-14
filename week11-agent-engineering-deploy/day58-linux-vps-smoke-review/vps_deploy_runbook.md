# Debian VPS 部署操作手册（Runbook）

> 适用系统：Debian 12 (Bookworm) / Ubuntu 22.04+
> 目标栈：Docker Compose（FastAPI + PostgreSQL + Redis）+ 可选 Nginx 反向代理

---

## 1. 服务器初始化与安全基线

```bash
# 更新软件包索引
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl git ca-certificates gnupg ufw

# 配置 UFW 防火墙（务必先放行 SSH！）
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
# 若暂未配 Nginx、直接调试 8000 端口，可临时放行（上线 Nginx 后记得 delete）
# sudo ufw allow 8000/tcp
sudo ufw enable
sudo ufw status verbose
```

> **安全提醒**：绝不执行 `ufw allow 5432` 或 `ufw allow 6379`！数据库和缓存仅在 Docker 内部网络访问。

---

## 2. 安装 Docker Engine 与 Docker Compose 插件

参考官方 Debian 安装流程（https://docs.docker.com/engine/install/debian/）：

```bash
# 添加 Docker 官方 GPG 密钥与软件源后安装
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 设置开机自启，并将当前用户加入 docker 组（需重新登录 SSH 生效）
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

# 重新登录后验证
docker --version
docker compose version
```

---

## 3. 拉取代码并配置 `.env`

```bash
mkdir -p ~/apps && cd ~/apps
git clone <你的项目仓库地址> research-agent
cd research-agent

# 基于模板创建生产 .env 并填入真实密钥（绝不把 .env 推回 Git）
cp .env.example .env
nano .env
chmod 600 .env
```

---

## 4. 启动与验证服务

```bash
# 1. 校验 compose 配置
docker compose config -q

# 2. 构建并后台启动
docker compose up -d --build

# 3. 检查 3 个容器状态均为 running / healthy
docker compose ps

# 4. 本机健康检查
curl -i http://127.0.0.1:8000/health

# 5. 查看实时日志（确认无启动报错）
docker compose logs -f --tail=100 api
```

---

## 5. （可选加分）Nginx 反向代理配置示例

安装 Nginx：`sudo apt install -y nginx`，新建 `/etc/nginx/sites-available/research-agent`：

```nginx
server {
    listen 80;
    server_name your-domain.example.com;  # 或替换为 VPS 公网 IP

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Agent 思考与流式输出需要更长读取超时并关闭缓冲
        proxy_read_timeout 120s;
        proxy_buffering off;
    }
}
```

启用配置并重载：

```bash
sudo ln -sf /etc/nginx/sites-available/research-agent /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

> 如有域名，可进一步使用 Certbot 自动签发免费 Let's Encrypt HTTPS 证书：`sudo apt install -y certbot python3-certbot-nginx && sudo certbot --nginx -d your-domain.example.com`。

---

## 6. 日常运维、排错与回滚速查

- **查看容器资源占用**：`docker stats --no-stream`
- **查看磁盘占用**：`df -h` 与 `docker system df`
- **清理无用悬空镜像**：`docker image prune -f`
- **筛选错误日志**：`docker compose logs --since=30m api | grep -iE "error|exception|timeout"`
- **快速回滚到上一个提交**：
  ```bash
  git log -n 5 --oneline
  git checkout <上一个稳定 commit>
  docker compose up -d --build
  ```

---

## 7. 我的本次 VPS 部署验收记录（请填写）

| 检查项 | 状态（PASS / FAIL） | 备注 / 截图路径 |
|---|---|---|
| Debian VPS SSH 密钥登录正常 | | |
| UFW 防火墙已启用且未暴露 5432/6379 | | |
| `.env` 权限为 `600` 且未纳入 Git | | |
| `docker compose ps` 三服务均 healthy/up | | |
| 公网访问 `/health` 返回 200 | | |
| 能通过 `docker compose logs` 定位测试错误 | | |
