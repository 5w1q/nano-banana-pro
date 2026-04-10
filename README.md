# Nano Banana PRO - 局域网部署指南

## 快速启动

### 方式一：手动启动
双击 `start.bat` 启动服务

### 方式二：开机自启动
1. 双击 `install_autostart.bat` 安装开机自启动
2. 重启电脑后服务会自动运行

### 停止服务
双击 `stop.bat` 停止所有服务

---

## 局域网访问配置

### 1. 获取本机 IP 地址
打开命令行，输入：
```
ipconfig
```
找到 `IPv4 地址`，例如：`192.168.1.100`

### 2. 修改前端配置
编辑 `frontend\.env.production` 文件：
```
NEXT_PUBLIC_API_URL=http://192.168.1.100:8000
```
将 `192.168.1.100` 替换为你的实际 IP 地址

### 3. 修改后端 CORS 配置
后端已配置为允许所有来源访问，无需修改

### 4. 构建前端（首次部署或配置变更后）
```bash
cd frontend
npm install
npm run build
```

### 5. 启动服务
双击 `start.bat`

---

## 访问地址

| 服务 | 本机访问 | 局域网访问 |
|------|----------|------------|
| 前端 | http://localhost:3000 | http://192.168.1.100:3000 |
| 后端 | http://localhost:8000 | http://192.168.1.100:8000 |

---

## 防火墙配置

如果局域网其他电脑无法访问，需要开放防火墙端口：

### 方式一：通过 PowerShell（管理员权限）
```powershell
# 开放前端端口 3000
netsh advfirewall firewall add rule name="Nano Banana Frontend" dir=in action=allow protocol=tcp localport=3000

# 开放后端端口 8000
netsh advfirewall firewall add rule name="Nano Banana Backend" dir=in action=allow protocol=tcp localport=8000
```

### 方式二：通过 Windows 防火墙设置
1. 控制面板 → Windows Defender 防火墙 → 高级设置
2. 入站规则 → 新建规则
3. 选择"端口" → TCP → 特定本地端口：3000, 8000
4. 允许连接 → 完成

---

## 目录结构

```
nano-banana-pro/
├── backend/                 # 后端代码
│   ├── app/                 # 应用模块
│   ├── main.py              # 入口文件
│   └── requirements.txt     # Python 依赖
├── frontend/                # 前端代码
│   ├── app/                 # Next.js 应用
│   ├── package.json         # Node 依赖
│   └── .env.production      # 生产环境配置
├── start.bat                # 启动脚本
├── stop.bat                 # 停止脚本
├── install_autostart.bat    # 安装开机自启动
└── start_silent.vbs         # 静默启动脚本
```

---

## 常见问题

### Q: 局域网访问显示"无法访问此网站"
A: 检查防火墙是否开放端口 3000 和 8000

### Q: 前端无法连接后端 API
A: 确认 `.env.production` 中的 `NEXT_PUBLIC_API_URL` 配置正确

### Q: 开机自启动不生效
A: 检查 Startup 文件夹中是否有快捷方式，路径：`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`

---

## 技术栈

- **前端**: Next.js 14 + React 18 + Tailwind CSS
- **后端**: FastAPI + Redis + SQLite
- **AI 模型**: Nano Banana PRO / Seedream 4.5 / Z-Image
