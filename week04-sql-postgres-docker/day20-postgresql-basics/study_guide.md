# Day 20｜12 月 22 日：PostgreSQL 建表约束与连接检查

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 能通过本地安装或 Docker 部署并运行 PostgreSQL 服务。
> - 能使用 `psql` 管理数据库与用户/角色，理解连接字符串（DSN）的组成。
> - 熟悉 PostgreSQL 常用数据类型与约束（主键、外键、`NOT NULL`、`UNIQUE`、`CHECK`、`DEFAULT`），能独立创建任务管理数据库和数据表。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | PostgreSQL 安装或 Docker 部署；数据库（Database）和用户（Role/User）管理 | 本机成功运行 PostgreSQL 16，并能通过 `psql` 登录 |
| 10:15–12:15 | DDL 建表；PostgreSQL 常用数据类型；主键、外键与各类约束 | 能用精准的数据类型和约束设计真实业务表 |
| 14:00–14:45 | 补全并执行 `init_tasks_db.sql`，创建任务管理数据库与数据表 | 数据库中成功建好 `users` 和 `tasks` 表，约束验证生效 |
| 14:45–15:15 | 补全并运行 `check_connection.py`，用 Python 验证数据库连接，填写 `notes.md` | Python 脚本正常连通 PostgreSQL 并输出版本号与表清单 |

---

## 一、核心知识精讲

### 1. 为什么 AI Agent / FastAPI 后端普遍首选 PostgreSQL？

- **严格可靠**：完全遵循 ACID，支持强大的约束、事务与并发控制。
- **生态全面**：原生支持 `JSONB`（存 Agent 工具参数、结构化日志极方便）、数组、全文检索，还可以通过 `pgvector` 扩展直接支持向量相似度检索（后续 RAG 阶段也能无缝衔接！）。
- **行业标准**：几乎所有现代 Python / AI 工程实习岗位都默认使用 PostgreSQL。

### 2. 启动 PostgreSQL（推荐 Docker 一键启动，也可用本地安装包）

使用 Docker 运行 PostgreSQL 16（最干净、最不容易污染 Windows 环境）：

```powershell
docker run --name pg-study `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=postgres `
  -e POSTGRES_DB=tasks_db `
  -p 5432:5432 `
  -d postgres:16
```

进入容器内的 `psql` 命令行客户端：

```powershell
docker exec -it pg-study psql -U postgres -d tasks_db
```

常用 `psql` 元命令（以反斜杠 `\` 开头，不需要分号）：

| 命令 | 作用 |
|---|---|
| `\l` | 列出所有数据库 |
| `\c tasks_db` | 切换到 `tasks_db` 数据库 |
| `\du` | 列出所有用户/角色 |
| `\dt` | 列出当前数据库的所有表 |
| `\d tasks` | 查看 `tasks` 表的详细结构、索引和约束 |
| `\q` | 退出 `psql` |

### 3. 数据库、用户与连接字符串（DSN）

在生产环境中，通常不会直接用超级管理员 `postgres` 跑应用，而是为项目创建专用用户和数据库：

```sql
-- 创建专用角色（用户）
CREATE USER task_app WITH PASSWORD 'strong_dev_password';

-- 创建数据库并指定拥有者
CREATE DATABASE tasks_db OWNER task_app;

-- 授予权限（PostgreSQL 15+ 默认收紧了 public schema 的 CREATE 权限）
\c tasks_db
GRANT ALL ON SCHEMA public TO task_app;
```

标准连接字符串（后续 SQLAlchemy 与 Docker Compose 都会用到）：

```text
postgresql+psycopg://<username>:<password>@<host>:<port>/<database>
示例：postgresql+psycopg://task_app:strong_dev_password@localhost:5432/tasks_db
```

### 4. PostgreSQL 常用数据类型

| 分类 | PostgreSQL 推荐类型 | 说明 / 对应 Python 类型 |
|---|---|---|
| 自增主键 | `INTEGER GENERATED ALWAYS AS IDENTITY` 或 `SERIAL` | 现代 PG 推荐 `IDENTITY`，等价自增整数（`int`） |
| 文本 | `VARCHAR(n)` / `TEXT` | 有限长标题用 `VARCHAR(200)`，长描述用 `TEXT`（PG 中两者性能无差异） |
| 整数 / 浮点 | `INTEGER` / `BIGINT` / `NUMERIC(10, 2)` | 金额/精确小数用 `NUMERIC`，普通小数可用 `DOUBLE PRECISION` |
| 布尔 | `BOOLEAN` | `TRUE` / `FALSE`（`bool`） |
| 时间戳 | `TIMESTAMPTZ`（`TIMESTAMP WITH TIME ZONE`） | **强烈推荐带时区的时间戳**，避免 UTC/北京时间错乱 |
| 半结构化 | `JSONB` | 二进制 JSON，可建索引，非常适合存扩展元数据 |

### 5. 建表 DDL 与五大约束

约束让数据库本身成为“最后一道数据质量防线”，即便 API 代码出 Bug，脏数据也写不进库：

```sql
-- 示例表：项目笔记（非今日练习表，仅演示语法）
CREATE TABLE notebooks (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_email VARCHAR(255) NOT NULL UNIQUE,
    title       VARCHAR(120) NOT NULL CHECK (char_length(trim(title)) > 0),
    visibility  VARCHAR(20)  NOT NULL DEFAULT 'private'
                CHECK (visibility IN ('private', 'team', 'public')),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

五大核心约束速记：
1. **`PRIMARY KEY`**：主键（唯一且非空）。
2. **`FOREIGN KEY ... REFERENCES ... ON DELETE ...`**：外键，维护跨表引用完整性。
   - `ON DELETE CASCADE`：父记录删除时自动级联删除子记录。
   - `ON DELETE RESTRICT`（默认近似行为）：只要还有子记录，就禁止删除父记录。
   - `ON DELETE SET NULL`：父记录删除时把子表外键设为 `NULL`。
3. **`NOT NULL`**：不允许空值。
4. **`UNIQUE`**：列值全表唯一（如用户邮箱、用户名）。
5. **`CHECK (...)`**：自定义业务规则校验（如 `priority BETWEEN 1 AND 3`、`status IN (...)`）。

---

## 二、动手练习说明

### 任务 1：编写并执行任务管理数据库初始化脚本（`init_tasks_db.sql`）
打开本目录下的 [`init_tasks_db.sql`](./init_tasks_db.sql)，按其中的 `-- TODO:` 提示补全：
1. `users` 表：包含 `id`（自增主键）、`username`（非空唯一）、`email`（非空唯一）、`is_active`（布尔，默认 `TRUE`）、`created_at`（`TIMESTAMPTZ`，默认 `NOW()`）。
2. `tasks` 表：包含 `id`（自增主键）、`title`（非空且不能是纯空白）、`description`（`TEXT`，可空）、`status`（默认 `'todo'`，加 `CHECK` 限制为 `'todo' / 'in_progress' / 'done'`）、`priority`（默认 `2`，加 `CHECK` 限制在 `1..3`）、`user_id`（外键关联 `users(id)`，设置合理的 `ON DELETE` 策略）、`created_at`、`updated_at`。
3. 插入至少 2 个用户和 3 条任务，并**刻意尝试插入一条违反约束的数据**（如 `priority = 99` 或不存在的 `user_id = 999`），亲眼看到 PostgreSQL 拒绝写入并报错！

在 `psql` 中执行脚本示例（Docker 方式）：
```powershell
Get-Content .\init_tasks_db.sql | docker exec -i pg-study psql -U postgres -d tasks_db
```

### 任务 2：用 Python 检查数据库连接（`check_connection.py`）
1. 在你的虚拟环境中安装 PostgreSQL 驱动（psycopg v3）：
   ```powershell
   pip install "psycopg[binary]" python-dotenv
   ```
2. 打开 [`check_connection.py`](./check_connection.py)，补全其中的 `# TODO:`：
   - 从环境变量 `DATABASE_URL` 读取连接串（并给出本地默认值）。
   - 使用 `psycopg.connect(...)` 建立连接并执行 `SELECT version();`、`SELECT current_database(), current_user;`。
   - 查询 `information_schema.tables` 列出 `public` schema 下已经创建的所有表名，确认 `users` 和 `tasks` 存在。
   - 捕获 `psycopg.OperationalError`，给出友好的排错提示。
3. 运行 `python check_connection.py`，确认输出正常。

---

## 三、常见坑与排错指南

1. **宿主机端口 `5432` 已被占用**
   - **症状**：`docker run -p 5432:5432 ...` 报错 `Bind for 0.0.0.0:5432 failed: port is already allocated`。
   - **排查**：说明本机已装过本地 PostgreSQL 服务。要么停掉本地服务，要么把宿主机映射端口改为 `-p 5433:5432`，连接串端口同步改 `5433`。
2. **`password authentication failed for user "postgres"`**
   - **排查**：确认环境变量/连接串里的密码与启动容器时 `-e POSTGRES_PASSWORD=...` 一致；如果宿主机本机也装了 PG，可能连到本机服务而非 Docker 容器了。
3. **忘记分号导致 `psql` 一直卡在 `tasks_db-#`**
   - **现象**：输入 SQL 按回车没反应，提示符从 `tasks_db=#` 变成了 `tasks_db-#`。
   - **原因**：多行 SQL 尚未以英文分号 `;` 结束。补一个 `;` 回车或按 `Ctrl+C` 即可取消当前输入。
4. **Windows PowerShell 中导入 SQL 中文乱码**
   - **修复**：确保 `.sql` 文件保存为 UTF-8（无 BOM），并在 `psql` 或客户端中保持 `client_encoding = 'UTF8'`；PowerShell 可先执行 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`。
5. **PostgreSQL 15+ 新建普通用户无法在 `public` schema 建表**
   - **症状**：`ERROR: permission denied for schema public`。
   - **修复**：用 `postgres` 超级用户切到目标库后执行 `GRANT ALL ON SCHEMA public TO your_user;`。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 PostgreSQL 中，Database、Schema（如 `public`）和 Table 三者是什么层级关系？
2. 为什么时间戳字段通常推荐使用 `TIMESTAMPTZ` 而不是不带时区的 `TIMESTAMP`？
3. 外键的 `ON DELETE CASCADE`、`ON DELETE RESTRICT` 和 `ON DELETE SET NULL` 分别表示什么行为？在“用户-任务”场景下你会如何选择？
4. 既然 FastAPI 里已经有了 Pydantic 做数据验证，为什么还要在数据库层加 `NOT NULL`、`UNIQUE` 和 `CHECK` 约束？
5. 一条完整的 PostgreSQL 连接字符串包含哪几个核心部分？

---

## 五、延伸阅读

- PostgreSQL 官方文档 — Data Types：<https://www.postgresql.org/docs/current/datatype.html>
- PostgreSQL 官方文档 — Constraints：<https://www.postgresql.org/docs/current/ddl-constraints.html>
- psycopg 3 官方文档（Python PostgreSQL 驱动）：<https://www.psycopg.org/psycopg3/docs/basic/usage.html>
