# 阶段 3 排障

## 1. 找不到隧道

### 处理方法

先回到阶段 1 检查：

```bash
cloudflared tunnel list
```

确认命名隧道是否真的创建成功。

## 2. Public Hostname 保存失败

### 可能原因

- 域名未加入 Cloudflare
- 隧道配置未完成
- 页面网络错误

### 处理方法

刷新页面后重新保存，或者确认阶段 2 是否已经完成。

## 3. DNS 记录未出现

### 处理方法

等待几分钟后再看一次 Cloudflare DNS 页，必要时检查 Public Hostname 是否保存成功。

## 交接提示

如果 Cloudflare UI 有报错，请把报错文本发给我，我帮你继续分析。
