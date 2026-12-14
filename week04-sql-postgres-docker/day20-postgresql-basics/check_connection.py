"""Day 20（第 4 周）动手练习：使用 Python (psycopg 3) 检查 PostgreSQL 数据库连接与表结构。

学习目标 / 业务背景：
    在引入 ORM 之前，后端工程师必须掌握用原生驱动（psycopg 3）直连 PostgreSQL、
    规范化不同框架的连接串（DSN）、安全管理连接与游标生命周期（Context Manager），
    以及通过系统目录（information_schema）做数据库环境自检与排错。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install "psycopg[binary]" python-dotenv
    2. 确保 PostgreSQL 容器正在运行且已执行 init_tasks_db.sql 建表。
    3. 运行脚本：
       # 使用默认本地连接串
       python week04-sql-postgres-docker/day20-postgresql-basics/check_connection.py

       # 或通过环境变量指定连接串（支持 postgresql:// 与 postgresql+psycopg:// 两种前缀）
       $env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/tasks_db"
       python week04-sql-postgres-docker/day20-postgresql-basics/check_connection.py

任务清单：
    1. get_database_url()：读取 DATABASE_URL 环境变量，将 SQLAlchemy 风格前缀规范化为 psycopg 格式。
    2. check_postgres_connection(dsn)：连接 PostgreSQL 并查询版本、当前库/用户以及 public schema 基础表列表。

核心工具与函数参数速查（API Reference）：
    1. os.getenv(key: str, default: str | None = None) -> str | None
       - 参数：key 为环境变量名；default 为未设置时的默认值（默认 None）。
       - 返回值：字符串值；注意若环境变量已设为空字符串 ""，os.getenv 会返回 "" 而非 default。

    2. dotenv.load_dotenv(dotenv_path: StrPath | None = None, *, override: bool = False, encoding: str = "utf-8") -> bool
       - 参数：dotenv_path 默认向上查找 .env；override=False 表示不覆盖终端里已显式设置的环境变量。
       - 返回值：是否成功加载到 .env 文件（bool）。

    3. str.startswith(prefix: str | tuple[str, ...]) -> bool
       str.replace(old: str, new: str, count: int = -1) -> str
       - 参数：count=1 可保证仅替换开头前缀一次，避免误改密码或路径中偶然出现的子串。
       - 返回值：新字符串（原字符串不变）。

    4. psycopg.connect(conninfo: str = "", *, autocommit: bool = False, connect_timeout: int | None = None, **kwargs) -> psycopg.Connection
       - 参数：
         * conninfo (str)：标准 libpq 连接 URI，如 "postgresql://user:pass@host:5432/dbname"
           （注意：不支持 SQLAlchemy 的 "+psycopg" 驱动后缀！）。
         * connect_timeout (int | None)：建连超时秒数（如 5），防止网络不通时无限卡死。
         * autocommit (bool)：默认 False，开启隐式事务块。
       - 返回值：psycopg.Connection 对象，支持 with 上下文管理（正常退出自动 commit 并关闭，异常时自动 rollback 并关闭）。
       - 常见异常：psycopg.OperationalError（主机不可达、密码错误、目标库不存在、连接超时）。

    5. conn.cursor() -> psycopg.Cursor
       cur.execute(query: str, params: Sequence | Mapping | None = None) -> Cursor
       cur.fetchone() -> tuple[Any, ...] | None
       cur.fetchall() -> list[tuple[Any, ...]]
       - 参数：query 为 SQL 字符串；params 为参数化占位符值（严禁用 f-string 拼用户输入！）。
       - 返回值：
         * fetchone() 返回单行元组（如 ("PostgreSQL 16.2 ...",)），无数据时返回 None（取值前应做空判断）。
         * fetchall() 返回元组列表（如 [("tasks",), ("users",)]），无数据时返回 []。
       - 注意：cursor 同样建议用 with conn.cursor() as cur: 管理，确保服务器端游标资源及时释放。

    6. PostgreSQL 系统函数与元数据视图：
       - SELECT version();                         -> 单列文本：PostgreSQL 完整版本与编译平台信息
       - SELECT current_database(), current_user;  -> 两列文本：当前连接的数据库名与认证角色名
       - information_schema.tables                 -> 标准元数据视图，筛选
         WHERE table_schema = 'public' AND table_type = 'BASE TABLE' 可排除视图与系统内部表。

    7. sys.exit(status: int | str | None = 0) -> NoReturn
       - 作用：以指定退出码结束进程（0 表示成功，非 0 表示失败，便于 CI/CD 脚本判断执行结果）。
"""

from __future__ import annotations

import os
import sys
from typing import Any

# 可选：如果项目根目录或当前目录存在 .env 文件，自动加载环境变量
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/tasks_db"


def get_database_url() -> str:
    """从环境变量读取 PostgreSQL 连接串并规范化为 psycopg 3 可接受的格式。

    Args:
        无（内部读取环境变量 ``DATABASE_URL``，未设置时回退到 ``DEFAULT_DATABASE_URL``）。

    Returns:
        str: 标准 PostgreSQL 连接字符串（以 ``postgresql://`` 开头，不含 ``+psycopg``）。

    Raises:
        无（未设置环境变量时安全回退到本地默认开发连接串）。

    实现步骤与边界条件：
        1. 读取 ``raw_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)``（建议同时处理空字符串/空白，回退默认值）。
        2. 判断若 ``raw_url`` 以 ``"postgresql+psycopg://"`` 开头，使用
           ``raw_url.replace("postgresql+psycopg://", "postgresql://", 1)`` 仅替换前缀一次。
        3. 若已是标准 ``"postgresql://"`` 或 ``"postgres://"``，直接原样返回即可。
    """
    raw_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    # TODO: 如果 raw_url 以 "postgresql+psycopg://" 开头，将其规范化为 "postgresql://"
    # 提示：raw_url.replace("postgresql+psycopg://", "postgresql://", 1)
    return raw_url


def check_postgres_connection(dsn: str) -> dict[str, Any]:
    """连接 PostgreSQL，返回数据库版本、当前库/用户以及 public schema 下的表名列表。

    Args:
        dsn (str): 标准 PostgreSQL 连接字符串，例如
            ``"postgresql://postgres:postgres@localhost:5432/tasks_db"``。

    Returns:
        dict[str, Any]: 包含以下 4 个固定键的诊断字典：
            - ``"version"`` (str): PostgreSQL 版本字符串（来自 ``SELECT version()``）
            - ``"database"`` (str): 当前连接的数据库名（来自 ``current_database()``）
            - ``"user"`` (str): 当前连接用户名（来自 ``current_user``）
            - ``"tables"`` (list[str]): ``public`` schema 中的所有基础表名（按字母升序排列）
        示例::

            {
                "version": "PostgreSQL 16.4 ...",
                "database": "tasks_db",
                "user": "postgres",
                "tables": ["tasks", "users"],
            }

    Raises:
        RuntimeError: 未安装 ``psycopg`` 驱动包时抛出。
        psycopg.OperationalError: 数据库未启动、端口不通、账号密码错误、库不存在或超时（5 秒）时抛出。
        psycopg.Error: SQL 执行失败时抛出。

    实现步骤与边界条件：
        1. 使用 ``with psycopg.connect(dsn, connect_timeout=5) as conn:`` 建立带超时的连接。
        2. 在连接块内使用 ``with conn.cursor() as cur:`` 创建游标：
           - 执行 ``SELECT version();``，通过 ``cur.fetchone()`` 取第 0 列（注意处理返回 None 的类型收窄）。
           - 执行 ``SELECT current_database(), current_user;``，解包 ``database, user``。
           - 执行 ``information_schema.tables`` 查询，用列表推导式 ``[row[0] for row in cur.fetchall()]``
             提取表名字符串列表（注意不要直接返回元组列表 ``[("tasks",), ...]``！）。
        3. 空库边界：若尚未建表，``tables`` 应返回空列表 ``[]`` 而非报错。
    """
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError(
            '未安装 psycopg，请先运行: pip install "psycopg[binary]"'
        ) from exc

    # TODO: 使用 with psycopg.connect(dsn, connect_timeout=5) as conn: 建立连接
    #   1. 使用 with conn.cursor() as cur: 创建游标
    #   2. 执行 SELECT version(); 获取版本号
    #   3. 执行 SELECT current_database(), current_user; 获取当前数据库名和用户名
    #   4. 执行以下查询获取 public schema 中的所有基础表：
    #      SELECT table_name
    #      FROM information_schema.tables
    #      WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
    #      ORDER BY table_name;
    #   5. 组装并返回包含 version / database / user / tables 的字典
    #
    # 提示：cur.fetchone() 返回单行元组，cur.fetchall() 返回元组列表。
    _ = psycopg  # 占位，完成 TODO 后可删除
    raise NotImplementedError("请先完成 check_postgres_connection 中的 TODO")


def main() -> int:
    """命令行入口：执行连接自检并打印诊断信息。"""
    dsn = get_database_url()
    print(f"正在尝试连接 PostgreSQL: {dsn}")

    try:
        info = check_postgres_connection(dsn)
    except NotImplementedError as exc:
        print(f"[未完成] {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"[连接失败] {type(exc).__name__}: {exc}")
        print("\n排错建议：")
        print("  1. 确认 PostgreSQL 服务或 Docker 容器正在运行（docker ps）")
        print("  2. 核对主机、端口（默认 5432）、用户名、密码与数据库名")
        print("  3. 检查是否先创建了目标数据库（如 tasks_db）")
        return 1

    print("\n[连接成功] PostgreSQL 环境诊断信息：")
    print(f"  - 数据库版本 : {info['version']}")
    print(f"  - 当前数据库 : {info['database']}")
    print(f"  - 当前用户   : {info['user']}")
    print(f"  - 已有数据表 : {info['tables']}")

    expected_tables = {"users", "tasks"}
    missing = expected_tables - set(info["tables"])
    if missing:
        print(f"\n[提示] 尚未检测到表：{sorted(missing)}，请先执行 init_tasks_db.sql。")
    else:
        print("\n[验收通过] 已检测到 users 和 tasks 表！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
