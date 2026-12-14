# 视频转写与学习笔记生成系统

> 仓库地址：https://github.com/Socratesqingqi/video_summary

## 本机环境基线

- Python 3.12.x（本机 Anaconda Python 3.12.7）
- Node.js 22.x、npm 10.x（本机 22.23.2、10.9.8）
- uv 0.11.x

## 本轮实际改动

- 补齐 DashScope、阿里云 SDK 与文件上传依赖，提供环境变量示例。
- 支持 SQLite 本地启动，同时保留 MySQL 配置入口；固定读取 backend/.env。
- 上传接口增加扩展名、空文件和大小校验，缺少云配置时明确提示。
- 修复模型返回空结果或拒绝生成时仍被标记为任务成功的问题。
- 增加 /health、自动化测试和 Windows 启动脚本；检查结果不等于云服务可用。

## Windows 本地启动

在项目根目录打开 PowerShell：

```powershell
uv venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.\start-backend.ps1
```

脚本首次启动会从 backend/.env.example 创建不纳入 Git 的 backend/.env，并生成随机本地密钥。
也可以手工复制并填写环境变量。SQLite 仅用于快速本地开发，不表示已完成 MySQL 兼容性验证。

前端在另一个窗口启动：

```powershell
.\start-frontend.ps1
```

后端文档：http://127.0.0.1:8000/docs 。前端地址以 Vite 输出为准，默认端口 5173。

## 哪些可以验证 哪些还需要配置

- 无云密钥：可以启动后端、查看文档和健康检查、构建前端并运行自动化测试。
- 真实视频总结：需要系统 ffmpeg，以及阿里云语音识别、OSS、DashScope 的有效配置；可能产生费用。
- 注册与找回密码：还需要可用 SMTP 配置。未提供默认账户，也不会绕过邮箱验证。
- 自动化测试替代外部服务响应，不调用付费云服务；不能当成真实视频总结成功的证据。

运行检查：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm.cmd run build
```

## 当前边界

任务仍保存在进程内存中，重启会丢失；转码和 OSS 上传仍发生在返回任务 ID 之前；取消是协作式的，不能中止已经提交给云服务的调用。原有认证、权限隔离、密码存储和限流尚待专项改进，当前版本不要公网部署。上传大小检查是应用层检查，不能代替反向代理的请求体大小限制。

## 从哪一条代码开始学习

先定位 backend/app/api/summary.py 的 start_task，再沿 to_mp3_bytes、upload_bytes_and_get_url、_run_task、fileTrans、summarize_text 跟踪一次请求。先学会用测试复现“空总结不能算成功”，再进行下一项二次开发。

下面保留上游原始说明作为参考；如果与本地启动方式冲突，以本节和实际代码为准。上游说明中的完成度不代表本地均已验证。

---

# 智能视频总结系统

一个基于 FastAPI 的前后端隔离的智能视频总结系统，支持视频上传、语音转写和AI文本总结功能。  
前端使用Vue3，后端使用Python，


## 项目结构

```
video-sum/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/          # API路由层
│   │   ├── core/         # 核心配置（数据库、配置）
│   │   ├── models/       # 数据模型
│   │   ├── services/     # 业务服务层
│   │   └── main.py       # 应用入口
│   └── init_db.py        # 数据库初始化
└── frontend/             # 前端应用
    ├── src/
    │   ├── views/        # 页面组件
    │   ├── router/      # 路由配置
    │   └── main.js      # 应用入口
    └── package.json     # 依赖配置
```

## 系统功能

### 用户认证
- 用户注册（邮箱验证码）
- 用户登录（JWT认证）
- 找回密码（邮箱验证码）

### 用户管理
- 用户资料管理（头像、性别、生日等）
- 会员类型管理（普通用户/VIP用户）尚未实现，接入实际支付有点困难

### 视频总结
- 视频文件上传（支持 mp4、mov、avi、mkv、webm 格式）
- 视频转音频（自动转换为 mp3）
- 语音转文字（基于阿里云智能语音识别）
- AI文本总结（基于通义千问大模型）
- 异步任务处理（支持任务状态查询和取消）
- 结果导出（Markdown格式）

## 技术栈

- **Web框架**: FastAPI
- **数据库**: MySQL + SQLAlchemy ORM
- **认证**: JWT (JSON Web Token)
- **语音识别**: 阿里云智能语音识别
- **AI总结**: 通义千问 (DashScope)
- **文件存储**: 阿里云OSS
- **视频转码**: ffmpeg-python

## 安装依赖

```bash
pip install -r app/requirements.txt
```
## 数据库配置
### **1. users（用户表）**

**用途**：存储注册用户的基础信息。
**字段说明**：

| 字段名           | 含义               |
| ------------- | ---------------- |
| `id`          | 主键，自增用户ID        |
| `username`    | 用户名              |
| `email`       | 邮箱地址（用于登录或验证码发送） |
| `password`    | 用户密码（通常加密存储）     |
| `created_at`  | 创建时间             |
| `updated_at`  | 更新时间             |
| `member_type` | 会员类型（如普通用户、VIP等） |

---

### **2. user_profiles（用户资料表）**

**用途**：扩展用户的个性化资料，与 `users` 表通过 `user_id` 关联。
**字段说明**：

| 字段名          | 含义               |
| ------------ | ---------------- |
| `id`         | 主键               |
| `user_id`    | 外键，对应 `users.id` |
| `avatar_url` | 头像 URL           |
| `gender`     | 性别（可能是枚举或字符串）    |
| `birth_date` | 出生日期             |

---

### **3. verification_codes（邮箱验证码表）**

**用途**：保存邮箱验证码信息，用于注册、登录或找回密码等。
**字段说明**：

| 字段名          | 含义             |
| ------------ | -------------- |
| `id`         | 主键             |
| `email`      | 目标邮箱           |
| `code`       | 验证码内容          |
| `expires_at` | 过期时间           |
| `used`       | 是否已使用（布尔值或标志位） |
| `created_at` | 创建时间           |

---

### **4. payment_orders（支付订单表）**

**用途**：存储用户的充值或付费订单信息，目前尚未实现沙盒支付，
**字段说明**：

| 字段名              | 含义                          |
| ---------------- | --------------------------- |
| `id`             | 主键                          |
| `user_id`        | 外键，对应 `users.id`            |
| `order_no`       | 订单号（唯一）                     |
| `amount`         | 金额                          |
| `description`    | 订单描述（例如“购买会员月卡”）            |
| `status`         | 订单状态（如 pending、paid、failed） |
| `transaction_id` | 第三方支付平台的交易号                 |
| `created_at`     | 创建时间                        |
| `paid_at`        | 支付完成时间                      |
| `updated_at`     | 更新时间                        |

---

## 环境配置

### 1. 复制环境变量文件

```bash
cp .env.example .env
```

### 2. 编辑 `.env` 文件

配置以下环境变量：
位于backend文件夹下!
```env
# 数据库配置
DATABASE_URL=mysql+pymysql://用户名:密码@主机:端口/数据库名
SECRET_KEY=your-secret-key-here

# SMTP邮件配置（用于发送验证码）
SMTP_HOST=smtp.example.com
SMTP_PORT=465
SMTP_USER=no-reply@example.com
SMTP_PASSWORD=your-smtp-password
SMTP_FROM=no-reply@example.com
SMTP_USE_SSL=true
SMTP_STARTTLS=false

# 阿里云语音识别配置
ALIYUN_AK_ID=your-access-key-id
ALIYUN_AK_SECRET=your-access-key-secret
ALIYUN_APP_KEY=your-app-key

# 通义千问API配置
DASHSCOPE_API_KEY=your-dashscope-api-key

# 阿里云OSS配置（用于文件存储）
OSS_ENDPOINT=https://oss-cn-shanghai.aliyuncs.com
OSS_BUCKET=your-bucket-name
OSS_PUBLIC_DOMAIN=https://your-bucket.oss-cn-shanghai.aliyuncs.com
```

### 3. 创建数据库

```sql
CREATE DATABASE video_sum_db;
```

## 初始化数据库

```bash
python init_db.py
```

## 启动服务

### 开发模式（自动重载）

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 生产模式

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API访问

- **服务地址**: http://127.0.0.1:8000
- **API文档 (Swagger)**: http://127.0.0.1:8000/docs
- **API文档 (ReDoc)**: http://127.0.0.1:8000/redoc

## API接口说明

### 认证接口 (`/api/auth`)
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `POST /api/auth/send-code` - 发送邮箱验证码
- `POST /api/auth/reset-password` - 重置密码

### 用户接口 (`/api/user`)
- `GET /api/user/profile` - 获取用户资料
- `PUT /api/user/profile` - 更新用户资料
- `POST /api/user/avatar` - 上传头像

### 视频总结接口 (`/api/summary`)
- `POST /api/summary/start` - 提交视频总结任务（上传视频文件）
- `GET /api/summary/status` - 查询任务状态
- `POST /api/summary/cancel` - 取消任务

## 使用流程

1. **用户注册/登录**: 通过邮箱注册账号并登录系统
2. **上传视频**: 在生成页面选择并上传视频文件（支持拖拽上传）
3. **等待处理**: 系统自动进行视频转码、语音识别和文本总结
4. **查看结果**: 查看转写文本和AI生成的总结
5. **导出结果**: 将总结结果导出为Markdown文件

## 注意事项

- 视频文件会自动转换为mp3格式并上传到OSS
- 任务处理为异步执行，可通过任务ID查询进度
- 支持任务取消功能（最佳努力取消）
- 所有文件存储在阿里云OSS，请确保OSS配置正确

## 开发说明

- 任务状态存储在内存中（开发环境），生产环境建议使用Redis或数据库
- 支持CORS跨域请求
- 使用JWT进行用户认证，Token通过Header传递
