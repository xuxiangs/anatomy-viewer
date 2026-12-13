# 部署到服务器

服务器只负责把文件发给浏览器，三维画面在每个访问者自己的电脑或手机上用显卡绘制。所以服务器**不需要显卡**，几乎不占 CPU，只要有 Python 3.7 以上（只用标准库）和约 40 MB 磁盘。

`dist/server/` 不引用任何外部网站，在内网和国内网络里都能用。

## 1. 生成并拷到服务器

在本机仓库根目录运行 `python dev.py build`，然后在 PowerShell 里执行以下命令。把文中的 `your-server` 换成你的 SSH 主机别名或 `用户名@服务器地址`。

```powershell
scp -r .\dist\server your-server:~/anatomy
```

## 2. 在服务器上后台运行

```bash
ssh your-server
tmux new -d -s anatomy 'python3 ~/anatomy/serve.py 8080 127.0.0.1'
```

- 查看：`tmux attach -t anatomy`，按 Ctrl-b d 退出但不停止服务。
- 停止：`tmux kill-session -t anatomy`。

## 3. 打开

**只给自己用（推荐，不用对外开端口）：**在本机另开一个 PowerShell，建立 SSH 隧道，并保持这个窗口不关：

```powershell
ssh -N -L 8080:localhost:8080 your-server
```

然后用浏览器打开 http://localhost:8080 。

**给同一内网或校园网的同学用：**改成监听所有地址：

```bash
tmux kill-session -t anatomy
tmux new -d -s anatomy 'python3 ~/anatomy/serve.py 8080 0.0.0.0'
```

别人用 `http://服务器内网IP:8080` 访问。前提是防火墙放行了 8080 端口。实验室服务器能不能对外开网页服务，先问管理员。

**放到公网：**需要公网 IP 或域名，建议用 nginx 或 Caddy 提供 HTTPS，把 `dist/server/` 作为静态目录。`data/` 可以设长缓存。国内服务器绑定域名需要备案。

`serve.py` 会自动压缩页面、清单和脚本（`.html`、`.json`、`.js`），页面从 1.64 MB 降到 0.32 MB。换用 nginx 时要自己打开，例如：

```nginx
gzip on;
gzip_types application/json text/javascript application/javascript;
```

网格数据（`.wasm`）已经压缩过，不要再压：否则 `Content-Length` 和实际读到的字节数对不上，页面上的下载进度会不准。

## 更新

在本机重新生成后，再执行一遍第 1 步覆盖就行，不用重启服务。页面每次打开都会检查更新，数据文件在浏览器里缓存一天。
