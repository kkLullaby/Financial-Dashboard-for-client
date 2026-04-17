# 阶段 2：本地配置与配置文件生成

本阶段只处理本地配置，不迁移服务器。目标是把 Tunnel UUID、公共域名和 cloudflared 配置文件准备好。

## 目标

- 更新 `.deploy.env`
- 填入 `TUNNEL_UUID` 和 `PUBLIC_DOMAIN`
- 生成 `~/.cloudflared/config.yml`
- 确认配置文件内容与域名一致

## 操作步骤

### 1. 编辑 `.deploy.env`【需要用户操作】

把下面几项写好：

```env
PUBLIC_DOMAIN=financialdashboardforclient.kklullabyopenclaw.xyz
CF_TUNNEL_NAME=stock-quant-screen
TUNNEL_UUID=你的TunnelUUID
CF_CONFIG_FILE=/home/kk/.cloudflared/config.yml
```

### 2. 生成 cloudflared 配置【需要用户操作】

```bash
bash scripts/generate_cloudflared_config.sh 你的TunnelUUID
```

预期结果：生成 `~/.cloudflared/config.yml`。

### 3. 检查配置文件

```bash
cat ~/.cloudflared/config.yml
```

应包含：

- `tunnel: <你的UUID>`
- `credentials-file: /home/kk/.cloudflared/<你的UUID>.json`
- `hostname: financialdashboardforclient.kklullabyopenclaw.xyz`

## 需要交接的信息

- `.deploy.env` 是否已更新
- Tunnel UUID 是否已写入
- `config.yml` 是否已生成

## 与后续阶段的依赖关系

- 阶段 3 需要 `config.yml` 已存在
- 阶段 4 需要 `.deploy.env` 和 `config.yml` 都正确
