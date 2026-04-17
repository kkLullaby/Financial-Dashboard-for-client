# 阶段 1 检查清单

- [ ] 已执行 `cloudflared tunnel login`
- [ ] `~/.cloudflared/cert.pem` 已生成
- [ ] 已执行 `cloudflared tunnel create stock-quant-screen`
- [ ] 已记录 Tunnel UUID
- [ ] `cloudflared tunnel list` 能看到 `stock-quant-screen`

## 验收标准

- `cloudflared` 不再报 origin cert 缺失错误
- 命名隧道已成功创建
- 隧道 UUID 已记录到下一阶段

## 交接提示

如果你要把工作交给我继续，请把 Tunnel UUID 发给我，我会继续阶段 2。
