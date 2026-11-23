"""Day 85 练习：Research Agent 统一配置管理脚手架（基于 Pydantic Settings v2）。

目标：
    将分散在 FastAPI、Agent、RAG、PostgreSQL、Redis、Langfuse 中的环境变量
    统一收敛到一个强类型、启动期 Fail-Fast 的配置中心。

依赖安装（如尚未安装）：
    pip install pydantic pydantic-settings

运行方式：
    python settings_template.py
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
        """校验切分参数：chunk_overlap 必须严格小于 chunk_size。"""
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
        """校验数据库连接协议必须为 postgresql 或 sqlite（仅用于单测）。"""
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
        """若开启了 langfuse_enabled，则必须同时配置 public_key 和 secret_key。"""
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
        """生产环境安全守卫：prod 环境下禁止开启 debug 模式。"""
        # TODO: 如果 self.app_env == "prod" 且 self.debug 为 True，抛出 ValueError
        raise NotImplementedError("请实现 AppSettings.validate_prod_safety")

    def safe_summary(self) -> dict[str, object]:
        """返回可安全打印到启动日志的配置摘要（绝不包含明文密钥）。"""
        # TODO: 返回包含 app_name, app_env, llm_model, rag_top_k, db_scheme, langfuse_enabled 的字典
        # 提示: 不要直接把 api_key 或含密码的完整 database_url 暴露出来
        raise NotImplementedError("请实现 AppSettings.safe_summary")


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """获取全局唯一配置实例（测试时可调用 get_settings.cache_clear() 重置）。"""
    # TODO: 返回 AppSettings() 实例
    raise NotImplementedError("请实现 get_settings")


def render_env_example() -> str:
    """生成可供 GitHub 仓库提交的 .env.example 模板文本。"""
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
