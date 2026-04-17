# 阶段 2 检查清单

- [ ] `.deploy.env` 中的 `PUBLIC_DOMAIN` 已填写
- [ ] `.deploy.env` 中的 `CF_TUNNEL_NAME` 已填写
- [ ] `.deploy.env` 中的 `TUNNEL_UUID` 已填写
- [ ] 已执行 `bash scripts/generate_cloudflared_config.sh <UUID>`
- [ ] `~/.cloudflared/config.yml` 已生成
- [ ] `config.yml` 中的 hostname 与 `PUBLIC_DOMAIN` 一致

## 验收标准

- 配置文件不是空白模板
- 域名和隧道 UUID 一一对应
- 后续脚本读取 `.deploy.env` 不会失败

## 交接提示

如果你要把工作交给我继续，请把 `.deploy.env` 当前内容和 `config.yml` 生成结果发给我。
