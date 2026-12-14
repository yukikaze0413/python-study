r"""Day 59（第 12 周）动手练习：Research Agent 统一配置管理脚手架（基于 Pydantic Settings v2）。

学习目标 / 业务背景：
    在生产级 Research Agent 系统中，FastAPI 服务、LLM 客户端、RAG 检索引擎、
    PostgreSQL/Redis 存储与 Langfuse 可观测平台往往涉及数十个环境变量。
    本练习基于 12-Factor App 理念与 Pydantic Settings v2，构建强类型、启动期 Fail-Fast
    （尽早暴露非法配置）且具备密钥防泄露能力的统一配置中心。

前置依赖与运行方式：
    1. 安装依赖（如尚未安装）：
       pip install pydantic pydantic-settings
    2. 在 Windows PowerShell 中运行自测：
       python .\week12-research-agent-capstone\day59-architecture-settings\settings_template.py
       # 或进入本文件所在目录后运行：
       python .\settings_template.py

任务清单（按顺序完成 7 处 TODO）：
    1. RAGConfig.validate_chunk_bounds         —— 校验 chunk_overlap 严格小于 chunk_size
    2. DatabaseConfig.validate_database_url    —— 校验数据库连接协议必须为 postgresql 或 sqlite
    3. ObservabilityConfig.validate_langfuse_keys —— 开启 Langfuse 时强制校验公私钥完整
    4. AppSettings.validate_prod_safety        —— 生产环境（prod）禁止开启 debug=True
    5. AppSettings.safe_summary                —— 输出脱敏后的启动配置摘要（绝不泄露密钥）
    6. get_settings                            —— 基于 lru_cache 返回全局配置单例
    7. render_env_example                      —— 生成可提交 Git 仓库的 .env.example 模板

核心工具与函数参数速查（API Reference）：
    1. pydantic.BaseModel
       - 签名: class MyConfig(BaseModel): ...
       - 作用: 定义强类型子配置模型，实例化时自动做类型转换与字段约束校验。
       - 异常: 校验失败统一抛出 pydantic.ValidationError。

    2. pydantic.Field(default=..., *, default_factory=None, min_length=None,
                      max_length=None, ge=None, gt=None, le=None, lt=None,
                      description=None)
       - 参数说明:
         * default: 字段默认值；传入 `...`（Ellipsis）表示必填字段。
         * default_factory: 无参可调用对象（如 `RAGConfig`、`list`），每次实例化动态生成默认对象，避免可变默认值共享。
         * min_length / max_length: 字符串或容器长度边界。
         * ge / gt / le / lt: 数值范围校验（>=、>、<=、<）。
         * description: 字段说明（会出现在 JSON Schema / 文档中）。
       - 返回值: FieldInfo 元数据对象。

    3. pydantic.SecretStr(secret_value: str)
       - 作用: 自动脱敏存储敏感字符串（API Key、Secret Key）。
       - 关键方法与行为:
         * str(secret) / repr(secret) -> "**********" / "SecretStr('**********')"（防止误打印日志）。
         * secret.get_secret_value() -> str: 显式获取明文字符串（仅在传给 SDK 或校验非空时调用）。
       - 注意事项: `SecretStr("")` 或 `SecretStr("   ")` 在布尔上下文中并非总是满足业务非空要求，
         校验密钥非空时应检查 `secret is not None and bool(secret.get_secret_value().strip())`。

    4. pydantic.field_validator(*fields: str, mode: Literal["before", "after", "plain", "wrap"] = "after")
       - 签名: 需与 `@classmethod` 配合装饰 `def validate_x(cls, value: T) -> T`
       - 参数说明:
         * *fields: 要校验的一个或多个字段名（字符串）。
         * mode: `"after"`（默认，先做类型解析再执行本函数）；`"before"`（在类型转换前处理原始输入）。
       - 返回值: 必须返回校验/清洗后的字段值 `value`。
       - 异常: 在函数内抛出 `ValueError` 或 `AssertionError`，Pydantic 会自动捕获并聚合为 `ValidationError`。

    5. pydantic.model_validator(*, mode: Literal["before", "after", "wrap"])
       - 签名: `mode="after"` 时装饰普通实例方法 `def validate_model(self) -> Self`
       - 作用: 执行跨字段联合校验（如同时读取 `self.chunk_overlap` 与 `self.chunk_size`）。
       - 返回值: `mode="after"` 时**必须返回 `self`**，否则模型实例化结果会变成 `None`！
       - 异常: 校验不通过时抛出 `ValueError`（自动转为 `ValidationError`）。

    6. pydantic_settings.BaseSettings & SettingsConfigDict(...)
       - 关键配置参数（SettingsConfigDict）:
         * env_file: str | Path | None = ".env" —— 本地环境变量文件路径（文件不存在时静默忽略）。
         * env_file_encoding: str = "utf-8" —— Windows 下务必显式指定 utf-8 避免 GBK 解码乱码。
         * env_nested_delimiter: str = "__" —— 嵌套模型分隔符（如 `LLM__API_KEY` 映射到 `llm.api_key`）。
         * extra: Literal["ignore", "allow", "forbid"] = "ignore" —— 忽略 .env 中未声明的无关环境变量。
       - 优先级: 显式构造传参 > 操作系统环境变量（os.environ）> .env 文件 > 模型字段默认值。

    7. functools.lru_cache(maxsize: int | None = 128, typed: bool = False)
       - 作用: 缓存函数返回值；配合 `maxsize=1` 实现无参配置加载函数 `get_settings()` 的进程级单例。
       - 常用方法: `get_settings.cache_clear()` —— 单元测试修改 `os.environ` 后必须清空缓存再重新加载！

    8. urllib.parse.urlparse(urlstring: str) -> ParseResult / str.split(sep, maxsplit)
       - 作用: 从 `database_url`（如 `postgresql+psycopg://user:pwd@host:5432/db`）安全提取协议名
         `scheme`（如 `"postgresql+psycopg"`），避免在日志摘要中泄露密码和主机地址。
       - 注意事项: `urlparse(url).scheme` 在缺少 `://` 时可能返回空字符串，需做好兜底。

    9. typing.Literal[...]
       - 作用: 将字段取值限制在固定常量集合内（如 `Literal["dev", "staging", "prod"]`），超出范围自动报错。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseModel):
    """LLM 调用相关配置。"""

    provider: Literal["openai", "deepseek", "anthropic", "compatible"] = "openai"
    model_name: str = Field(default="gpt-4o-mini", min_length=1)
    api_key: SecretStr = Field(..., description="LLM API Key（必填，自动脱敏）")
    base_url: str = Field(default="https://api.openai.com/v1")
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    timeout_seconds: float = Field(default=45.0, gt=0.0, le=300.0)
    max_retries: int = Field(default=3, ge=0, le=10)


class RAGConfig(BaseModel):
    """RAG 文档切分与检索相关配置。"""

    embedding_model: str = Field(default="text-embedding-3-small", min_length=1)
    chunk_size: int = Field(default=800, ge=100, le=4000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)
    top_k: int = Field(default=6, ge=1, le=30)
    score_threshold: float = Field(default=0.35, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_chunk_bounds(self) -> "RAGConfig":
        """校验切分参数：chunk_overlap 必须严格小于 chunk_size。

        Args:
            self: 已完成单字段类型与范围校验的 RAGConfig 实例。

        Returns:
            RAGConfig: 校验通过后的当前配置实例 `self`（Pydantic model_validator(mode="after") 强制要求返回 self）。

        Raises:
            ValueError: 当 `self.chunk_overlap >= self.chunk_size` 时抛出，
                错误消息中必须同时包含 `chunk_overlap` 与 `chunk_size` 的当前值。

        实现步骤与边界条件:
            1. 比较 `self.chunk_overlap` 与 `self.chunk_size`。
            2. 边界用例：`chunk_overlap == chunk_size`（例如 500 vs 500）同样非法，因为滑动窗口步长
               `chunk_size - chunk_overlap` 将为 0，导致切分死循环，因此必须严格 `<`。
            3. 条件不满足时 `raise ValueError(f"...")`；满足时务必 `return self`。
        """
        # TODO: 当 self.chunk_overlap >= self.chunk_size 时抛出 ValueError
        # 提示: 错误信息中请明确打印 chunk_overlap 和 chunk_size 的当前值
        raise NotImplementedError("请实现 RAGConfig.validate_chunk_bounds 校验逻辑")


class DatabaseConfig(BaseModel):
    """PostgreSQL 与 Redis 存储配置。"""

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/research_agent",
        description="PostgreSQL 连接字符串",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis 连接字符串",
    )
    pool_size: int = Field(default=10, ge=1, le=100)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """校验数据库连接协议必须为 postgresql 或 sqlite（仅用于单测）。

        Args:
            cls: DatabaseConfig 类本身（`@field_validator` 配合 `@classmethod` 自动传入）。
            value (str): 待校验的数据库连接字符串，例如
                `"postgresql+psycopg://postgres:postgres@localhost:5432/research_agent"`
                或 `"sqlite:///:memory:"`。

        Returns:
            str: 校验通过（可去除首尾空白）后的数据库连接字符串。

        Raises:
            ValueError: 当 `value` 不以 `"postgresql"` 或 `"sqlite"` 开头（例如 `"mysql://..."`
                或空字符串）时抛出。

        实现步骤与边界条件:
            1. 先对 `value` 去除首尾空白（如 `cleaned = value.strip()`）。
            2. 使用 `cleaned.startswith(("postgresql", "sqlite"))` 检查协议前缀
               （注意 `startswith` 支持传入前缀元组；可兼容 `postgresql://`、`postgresql+psycopg://`、
               `postgresql+asyncpg://`、`sqlite:///` 等驱动写法）。
            3. 不符合时抛出 `ValueError`（避免在错误信息中把含密码的完整 URL 原样打印出去，只提示非法协议即可）。
            4. 符合时返回 `cleaned`（或 `value`）。
        """
        # TODO: 检查 value 是否以 "postgresql" 或 "sqlite" 开头，否则抛出 ValueError
        raise NotImplementedError("请实现 DatabaseConfig.validate_database_url")


class ObservabilityConfig(BaseModel):
    """Langfuse 监控与日志配置。"""

    langfuse_enabled: bool = False
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @model_validator(mode="after")
    def validate_langfuse_keys(self) -> "ObservabilityConfig":
        """若开启了 langfuse_enabled，则必须同时配置 public_key 和 secret_key。

        Args:
            self: 已完成字段解析的 ObservabilityConfig 实例。

        Returns:
            ObservabilityConfig: 校验通过后的 `self`。

        Raises:
            ValueError: 当 `self.langfuse_enabled` 为 `True`，但 `langfuse_public_key` 缺失/为空白，
                或 `langfuse_secret_key` 为 `None`/明文为空白时抛出。

        实现步骤与边界条件:
            1. 若 `not self.langfuse_enabled`，直接 `return self`（关闭可观测时允许密钥留空）。
            2. 若开启，则分别检查：
               - `public_ok = bool(self.langfuse_public_key and self.langfuse_public_key.strip())`
               - `secret_ok = bool(self.langfuse_secret_key and self.langfuse_secret_key.get_secret_value().strip())`
            3. 任一不满足时抛出清晰的 `ValueError`，提示缺失的环境变量名
               （`OBS__LANGFUSE_PUBLIC_KEY` / `OBS__LANGFUSE_SECRET_KEY`）。
            4. 校验通过后务必 `return self`。
        """
        # TODO: 实现当 langfuse_enabled=True 时检查密钥完整性的逻辑
        raise NotImplementedError("请实现 ObservabilityConfig.validate_langfuse_keys")


class AppSettings(BaseSettings):
    """Research Agent 顶层统一配置。

    支持通过双下划线嵌套环境变量覆盖，例如：
        LLM__MODEL_NAME=gpt-4o
        LLM__API_KEY=sk-xxxx
        RAG__CHUNK_SIZE=1000
        DB__DATABASE_URL=postgresql+psycopg://...
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app_name: str = "Research Agent"
    app_env: Literal["dev", "staging", "prod"] = "dev"
    debug: bool = True
    max_agent_steps: int = Field(default=12, ge=1, le=50)
    max_concurrent_tools: int = Field(default=3, ge=1, le=10)

    llm: LLMConfig
    rag: RAGConfig = Field(default_factory=RAGConfig)
    db: DatabaseConfig = Field(default_factory=DatabaseConfig)
    obs: ObservabilityConfig = Field(default_factory=ObservabilityConfig)

    @model_validator(mode="after")
    def validate_prod_safety(self) -> "AppSettings":
        """生产环境安全守卫：prod 环境下禁止开启 debug 模式。

        Args:
            self: 已完成全部子模型（llm/rag/db/obs）校验的 AppSettings 实例。

        Returns:
            AppSettings: 校验通过后的 `self`。

        Raises:
            ValueError: 当 `self.app_env == "prod"` 且 `self.debug is True` 时抛出。

        实现步骤与边界条件:
            1. 检查 `if self.app_env == "prod" and self.debug:`。
            2. 若命中则抛出 `ValueError`，明确提示生产环境必须将 `DEBUG` 设为 `false`
               （避免 FastAPI / 调试器在生产暴露堆栈详情与内部状态）。
            3. `dev` 与 `staging` 环境允许 `debug=True` 或 `debug=False`。
            4. 校验通过后务必 `return self`。
        """
        # TODO: 如果 self.app_env == "prod" 且 self.debug 为 True，抛出 ValueError
        raise NotImplementedError("请实现 AppSettings.validate_prod_safety")

    def safe_summary(self) -> dict[str, object]:
        """返回可安全打印到启动日志的配置摘要（绝不包含明文密钥）。

        Args:
            self: 当前 AppSettings 配置实例。

        Returns:
            dict[str, object]: 脱敏后的启动配置摘要字典，至少包含以下 6 个键：
                - `"app_name"` (str): 应用名称（`self.app_name`）
                - `"app_env"` (str): 运行环境（`self.app_env`）
                - `"llm_model"` (str): 使用的 LLM 模型名（`self.llm.model_name`）
                - `"rag_top_k"` (int): RAG 检索返回条数（`self.rag.top_k`）
                - `"db_scheme"` (str): 数据库协议名，如 `"postgresql+psycopg"` 或 `"sqlite"`
                - `"langfuse_enabled"` (bool): 是否开启 Langfuse 监控（`self.obs.langfuse_enabled`）

        Raises:
            无。

        实现步骤与边界条件:
            1. 从 `self.db.database_url` 安全提取协议名 `db_scheme`：
               可用 `self.db.database_url.split("://", 1)[0]` 或 `urllib.parse.urlparse(self.db.database_url).scheme`。
            2. 组装并返回包含上述 6 个键的普通 `dict`。
            3. 安全底线：返回值中严禁包含 `self.llm.api_key`（哪怕脱敏字符串也不要放）、
               `self.obs.langfuse_secret_key`、`self.db.database_url` 完整连接串（含数据库账号密码）
               或 `self.db.redis_url`（可能含 Redis 密码）。
        """
        # TODO: 返回包含 app_name, app_env, llm_model, rag_top_k, db_scheme, langfuse_enabled 的字典
        # 提示: 不要直接把 api_key 或含密码的完整 database_url 暴露出来
        raise NotImplementedError("请实现 AppSettings.safe_summary")


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """获取全局唯一配置实例（测试时可调用 get_settings.cache_clear() 重置）。

    Args:
        无。

    Returns:
        AppSettings: 从操作系统环境变量及 `.env` 文件加载并通过全量校验的全局配置单例。

    Raises:
        pydantic.ValidationError: 当必填项缺失（如 `LLM__API_KEY`）或任意校验规则失败时抛出。

    实现步骤与边界条件:
        1. 直接实例化并返回 `AppSettings()`（Pydantic Settings 会自动读取 `os.environ` 与 `.env`）。
        2. 因为函数被 `@lru_cache(maxsize=1)` 装饰，首次调用后结果会被缓存；
           在单元测试修改 `os.environ` 之前，调用方需先执行 `get_settings.cache_clear()`。
    """
    # TODO: 返回 AppSettings() 实例
    raise NotImplementedError("请实现 get_settings")


def render_env_example() -> str:
    """生成可供 GitHub 仓库提交的 .env.example 模板文本。

    Args:
        无。

    Returns:
        str: 多行 `KEY=VALUE` 格式（可含 `#` 分组注释）的环境变量模板字符串，示例键名包括：
            - `APP_NAME`、`APP_ENV`、`DEBUG`、`MAX_AGENT_STEPS`、`MAX_CONCURRENT_TOOLS`
            - `LLM__PROVIDER`、`LLM__MODEL_NAME`、`LLM__API_KEY`、`LLM__BASE_URL`
            - `RAG__EMBEDDING_MODEL`、`RAG__CHUNK_SIZE`、`RAG__CHUNK_OVERLAP`、`RAG__TOP_K`
            - `DB__DATABASE_URL`、`DB__REDIS_URL`
            - `OBS__LANGFUSE_ENABLED`、`OBS__LANGFUSE_PUBLIC_KEY`、`OBS__LANGFUSE_SECRET_KEY`

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用静态模板字符串（不要读取 `os.environ` 中的真实值，避免把测试或本机真实密钥写入模板！）。
        2. 敏感字段（如 `LLM__API_KEY`、`OBS__LANGFUSE_SECRET_KEY`）必须使用明显占位符
           （如 `sk-your-openai-api-key-here`、`sk-lf-your-secret-key`）。
        3. 嵌套配置键名必须严格遵循 `AppSettings.model_config` 中的双下划线分隔符 `__`
           （例如 `LLM__API_KEY` 而非 `LLM_API_KEY`）。
    """
    # TODO: 返回多行字符串，列出 APP_ENV、DEBUG、LLM__API_KEY、RAG__CHUNK_SIZE、
    # DB__DATABASE_URL、DB__REDIS_URL、OBS__LANGFUSE_ENABLED 等示例配置（密钥使用占位符）
    raise NotImplementedError("请实现 render_env_example")


if __name__ == "__main__":
    import os
    from pydantic import ValidationError

    # 1. 准备合法的测试环境变量
    os.environ["APP_ENV"] = "dev"
    os.environ["DEBUG"] = "true"
    os.environ["LLM__API_KEY"] = "sk-test-secret-do-not-leak"
    os.environ["LLM__MODEL_NAME"] = "gpt-4o-mini"
    os.environ["RAG__CHUNK_SIZE"] = "800"
    os.environ["RAG__CHUNK_OVERLAP"] = "120"
    os.environ["OBS__LANGFUSE_ENABLED"] = "false"

    get_settings.cache_clear()
    settings = get_settings()
    summary = settings.safe_summary()
    print("启动配置摘要:", summary)
    assert "sk-test-secret-do-not-leak" not in str(summary), "安全漏洞：摘要泄露了明文 API Key！"

    # 2. 验证非法切分参数被拦截
    try:
        RAGConfig(chunk_size=500, chunk_overlap=500)
        raise AssertionError("预期应该抛出 ValidationError，但未抛出！")
    except ValidationError:
        print("[PASS] 非法 chunk_overlap 已被正确拦截")

    # 3. 验证生产环境 debug=True 被拦截
    try:
        AppSettings(
            app_env="prod",
            debug=True,
            llm=LLMConfig(api_key=SecretStr("sk-prod-test")),
        )
        raise AssertionError("预期 prod + debug=True 应该抛出 ValidationError！")
    except ValidationError:
        print("[PASS] prod 环境开启 debug 已被正确拦截")

    # 4. 验证 .env.example 渲染
    env_example = render_env_example()
    assert "LLM__API_KEY" in env_example
    assert "sk-test-secret-do-not-leak" not in env_example
    print("[PASS] .env.example 生成检查通过")
