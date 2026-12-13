---
name: deploy-server
description: Publish the server copy of the anatomy viewer (dist/server) to a Linux server and run it in tmux, then open it through an SSH tunnel. Use when asked to 部署, update the server, or share the viewer on a network.
---

# 部署到服务器

完整说明见 `docs/deployment.md`。服务器不需要显卡，有 Python 3.7 以上就行。

1. **生成：**`python dev.py build`，并按 `build-and-verify` 技能检查。
2. **拷贝：**在本机 PowerShell 里执行，`your-server` 是示例，请换成用户指定的 SSH 主机别名：
   `scp -r .\dist\server your-server:~/anatomy`
3. **启动或更新：**
   - 第一次部署：`ssh your-server "tmux new -d -s anatomy 'python3 ~/anatomy/serve.py 8080 127.0.0.1'"`。
   - 已经在运行：只需要第 2 步覆盖文件，不用重启。
   - 用 `ssh your-server "tmux ls"` 确认会话还在。
4. **访问：**
   - 本机建立隧道：`ssh -N -L 8080:localhost:8080 your-server`，然后打开 http://localhost:8080 ；
   - 给别人用时，监听地址改成 `0.0.0.0`，并确认防火墙和管理员许可。

## 注意

- 不要把私钥、密码写进仓库或命令行历史。SSH 用用户自己的配置。
- 对外开放端口、改服务器防火墙之前，先问用户。
- 如果运行环境（例如沙盒）连不上用户的服务器，就把要执行的命令交给用户自己在本机终端运行，不要设法绕过。
