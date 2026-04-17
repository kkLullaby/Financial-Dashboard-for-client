# 阶段 3：Cloudflare 路由配置

本阶段只在 Cloudflare 控制台做绑定，不涉及服务器迁移。目标是把命名隧道和 `financialdashboardforclient.kklullabyopenclaw.xyz` 绑定起来。

## 目标

- 在 Cloudflare Zero Trust 中找到隧道
- 添加 Public Hostname
- 让 Cloudflare 自动生成对应路由
- 确认域名能指向本地 `http://localhost:8501`

## 操作步骤

### 1. 打开 Zero Trust【需要用户操作】

访问：

```text
https://one.dash.cloudflare.com/
```

### 2. 找到隧道【需要用户操作】

依次进入：

- Networks
- Tunnels
- `stock-quant-screen`

### 3. 添加 Public Hostname【需要用户操作】

填写以下内容：

- Domain: `financialdashboardforclient.kklullabyopenclaw.xyz`
- Service: `http://localhost:8501`

保存后等待 Cloudflare 创建路由。

### 4. 检查 DNS

回到 DNS 记录页确认是否出现 CNAME 或 Tunnel 路由记录。

## 需要交接的信息

- Public Hostname 是否已添加
- Cloudflare UI 中是否显示 Active
- DNS 是否已经生成记录

## 与后续阶段的依赖关系

- 阶段 4 需要路由已经存在
- 阶段 4 需要浏览器能访问该域名
