# 阶段 4 排障

## 1. `start_app.sh` 启动失败

### 处理方法

先看日志：

```bash
tail -n 100 /tmp/streamlit_app.log
tail -n 100 /tmp/cloudflared_streamlit.log
```

如果是配置问题，回到阶段 2 检查 `.deploy.env` 和 `config.yml`。

## 2. 本地能开，域名打不开

### 处理方法

先确认阶段 3 的路由是否已保存，再等 DNS 生效一段时间。

## 3. 验证脚本只输出 WARN

### 处理方法

如果只是 WARN 且本地可访问，可以先继续观察；如果出现 ERR，按具体报错修复。

## 4. tunnel 一直重连

### 处理方法

看 `cloudflared` 日志是否有认证或配置错误，必要时重新生成 `config.yml`。

## 交接提示

如果你想把本地运行转入服务器，先把连续稳定运行的日志片段发给我，我再帮你规划迁移步骤。
