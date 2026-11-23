"""Day 31 练习：使用 Python 检查 PostgreSQL 数据库连接与表结构。

前置依赖：
    pip install "psycopg[binary]" python-dotenv

运行方式：
    # 使用默认本地连接串
    python check_connection.py

    # 或通过环境变量指定连接串（PowerShell 示例）
    $env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/tasks_db"
    python check_connection.py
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
    """从环境变量读取 PostgreSQL 连接串，未设置时回退到默认值。

    注意：psycopg.connect() 接收标准的 ``postgresql://...``，
    如果环境变量里是 SQLAlchemy 风格的 ``postgresql+psycopg://...``，
    需要先把 ``+psycopg`` 去掉再传给 psycopg。
    """
    raw_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    # TODO: 如果 raw_url 以 "postgresql+psycopg://" 开头，将其规范化为 "postgresql://"
    # 提示：raw_url.replace("postgresql+psycopg://", "postgresql://", 1)
    return raw_url


def check_postgres_connection(dsn: str) -> dict[str, Any]:
    """连接 PostgreSQL，返回数据库版本、当前库/用户以及 public schema 下的表名列表。

    Args:
        dsn: PostgreSQL 连接字符串。

    Returns:
        包含以下键的字典：
        - ``version`` (str): PostgreSQL 版本字符串
        - ``database`` (str): 当前连接的数据库名
        - ``user`` (str): 当前连接用户名
        - ``tables`` (list[str]): public schema 中的表名列表（按名称排序）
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
