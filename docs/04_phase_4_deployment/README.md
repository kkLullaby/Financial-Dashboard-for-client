# 阶段 4：启动服务与本地稳定性验证

本阶段先在本地运行，不做服务器迁移。目标是确认启动脚本、验证脚本和浏览器访问都稳定，再连续观察几天。

## 目标

- 启动 Streamlit
- 启动 Cloudflare Tunnel
- 用验证脚本确认配置无误
- 通过浏览器确认域名可访问
- 连续观察一段时间，确保没有反复重连或启动失败

## 操作步骤

### 1. 启动服务

```bash
bash start_app.sh
```

预期结果：

- 本地 `http://localhost:8501` 可访问
- 如果本地已具备 Cloudflare 配置，Tunnel 会尝试启动

### 2. 执行验证脚本【需要用户操作】

```bash
bash scripts/verify_domain_binding.sh
```

预期结果：脚本输出 `[OK]` 或 `[WARN]`，没有直接报错退出。

### 3. 浏览器访问【需要用户操作】

```text
https://financialdashboardforclient.kklullabyopenclaw.xyz
```

确认页面能正常打开。

### 4. 观察日志

查看：

- `/tmp/streamlit_app.log`
- `/tmp/cloudflared_streamlit.log`

## 需要交接的信息

- `start_app.sh` 是否启动成功
- 验证脚本输出
- 浏览器是否能打开域名
- 日志里是否有重复报错

## 与后续阶段的依赖关系

- 本地连续运行稳定后，再考虑迁移到服务器
- 如果本地验证不稳，先不要进入服务器部署
