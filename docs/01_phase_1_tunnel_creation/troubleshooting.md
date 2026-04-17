# 阶段 1 排障

## 1. `cloudflared tunnel login` 失败

### 可能原因

- 本机无法访问 Cloudflare
- 浏览器没有打开登录页
- 已有残留认证文件冲突

### 处理方法

```bash
ls -la ~/.cloudflared/
cloudflared --version
```

如果网络异常，先确认浏览器可访问 Cloudflare 控制台。

## 2. `cloudflared tunnel create` 报错

### 可能原因

- 尚未执行登录
- 账户没有权限
- 同名隧道已经存在

### 处理方法

```bash
cloudflared tunnel list
```

如果已有同名隧道，先确认是否需要复用，避免重复创建。

## 3. 没有生成 `cert.pem`

### 处理方法

重新执行：

```bash
cloudflared tunnel login
```

成功后应看到 `~/.cloudflared/cert.pem`。

## 4. 登录提示 `Failed to write the certificate`

当你看到如下错误时，表示浏览器授权流程走到了最后，但证书没有自动写入目标路径：

```text
Failed to write the certificate.
Your browser will download the certificate instead.
```

### 处理方法

1. 在浏览器下载列表找到刚下载的证书文件（通常文件名是 `cert.pem`）。
2. 手动复制到目标路径：

```bash
mkdir -p ~/.cloudflared
cp /path/to/downloaded/cert.pem ~/.cloudflared/cert.pem
chmod 600 ~/.cloudflared/cert.pem
```

3. 验证文件是否存在：

```bash
ls -l ~/.cloudflared/cert.pem
cloudflared tunnel list
```

如果 `cloudflared tunnel list` 不再报 `origin certificate path` 错误，说明修复成功。

## 交接提示

如果排查完成，请把报错原文和 `cloudflared tunnel list` 的输出发给我，我继续帮你进入阶段 2。
