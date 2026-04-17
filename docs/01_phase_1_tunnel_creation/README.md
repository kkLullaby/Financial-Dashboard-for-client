# 阶段 1：创建 Cloudflare 命名隧道

本阶段只做本地和 Cloudflare 控制台相关准备，不涉及服务器迁移。目标是创建名为 `stock-quant-screen` 的命名隧道，并拿到后续配置要用的 Tunnel UUID。

## 目标

- 确认本地 `cloudflared` 可用
- 完成 `cloudflared tunnel login`
- 创建命名隧道 `stock-quant-screen`
- 记录 Tunnel UUID，供后续阶段写入 `.deploy.env`

## 操作步骤

### 1. 登录 Cloudflare【需要用户操作】

```bash
cloudflared tunnel login
```

预期结果：浏览器打开 Cloudflare 登录页，登录后本地生成 `~/.cloudflared/cert.pem`。

### 2. 创建命名隧道【需要用户操作】

```bash
cloudflared tunnel create stock-quant-screen
```

预期结果：输出 Tunnel UUID，并在 `~/.cloudflared/` 下生成对应的凭据文件。

### 3. 确认隧道列表

```bash
cloudflared tunnel list
```

预期结果：能看到 `stock-quant-screen`。

## 需要交接的信息

完成后请把以下信息交给下一阶段：

- Tunnel UUID
- `cloudflared tunnel list` 的输出结果
- `~/.cloudflared/cert.pem` 是否已生成

## 与后续阶段的依赖关系

- 阶段 2 需要 Tunnel UUID
- 阶段 3 需要命名隧道已存在
- 阶段 4 需要配置文件和路由都准备好
