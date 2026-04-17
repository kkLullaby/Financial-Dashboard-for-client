# 阶段 2 排障

## 1. 生成脚本报 `Missing TUNNEL_UUID`

### 原因

- `.deploy.env` 没填 UUID
- 没有把 UUID 作为参数传给脚本

### 处理方法

```bash
bash scripts/generate_cloudflared_config.sh 你的TunnelUUID
```

## 2. `config.yml` 没生成

### 原因

- `.deploy.env` 路径不对
- `PUBLIC_DOMAIN` 或 `CF_TUNNEL_NAME` 为空

### 处理方法

```bash
cat .deploy.env
```

确认三项都存在后再重试。

## 3. `hostname` 和域名不一致

### 原因

- `.deploy.env` 里填写的域名不是最终子域名

### 处理方法

把 `PUBLIC_DOMAIN` 统一改成最终访问域名，再重新生成 `config.yml`。

## 交接提示

如果出现配置问题，请把 `.deploy.env` 和 `~/.cloudflared/config.yml` 的相关片段发给我，我帮你继续排查。
