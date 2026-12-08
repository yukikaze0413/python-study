"""Day 10 练习：使用生成器、推导式、lambda、enumerate 和 zip 实现日志逐行分析器。

运行方式：
    python exercise.py

要求：
- 必须使用生成器（yield）逐行流式读取日志文件，严禁使用 read() 或 readlines() 一次性载入全部内容。
- 正确跳过空行和格式损坏的行（见 sample.log 中的测试数据）。
- 练习使用列表推导式、字典推导式、lambda 排序、enumerate() 和 zip()。
"""

import os
import types

DEFAULT_LOG_PATH = os.path.join(os.path.dirname(__file__), "sample.log")


def read_log_lines(filepath):
    """生成器函数：逐行读取日志文件，跳过空行，产出 (行号, 去除首尾空白后的行文本)。

    提示：
    - 使用 with open(filepath, "r", encoding="utf-8") as f:
    - 用 enumerate(f, start=1) 同时拿到行号和每一行
    - 如果 line.strip() 为空则 continue，否则 yield (line_no, cleaned_line)
    """
    # TODO: 实现逐行读取生成器
    with open(filepath,"r",encoding="utf-8") as f:
        for idx,value in enumerate(f,start=1):
            if not value.strip():
                continue
            else:
                yield (idx,value.strip()) 


def parse_log_stream(line_stream):
    """生成器函数：将 (line_no, raw_line) 流解析为结构化日志字典流。

    每行正常格式：
        "2026-12-02 09:02:23 | ERROR | auth | Token expired for user_id=42"

    解析后产出的字典格式：
        {
            "line_no": int,
            "timestamp": str,
            "level": str,      # 统一转为大写，如 "ERROR"
            "module": str,
            "message": str,
        }

    边界情况：
    - 如果按 "|" 拆分（提示：raw_line.split("|", maxsplit=3)）后长度不是 4，直接跳过该行。
    """
    # TODO: 实现流式解析生成器
    for idx,value in line_stream :
        if not len(value.split("|",maxsplit = 3))==4 :
            continue
        else:
            yield  {
                        "line_no": idx,
                        "timestamp": value.split("|")[0].strip(),
                        "level": value.split("|")[1].strip().upper(),      
                        "module": value.split("|")[2].strip(),
                        "message": value.split("|")[3].strip(),
                    }


def filter_by_level(record_stream, target_level):
    """生成器函数：从日志记录流中惰性筛选出指定 level（忽略大小写）的记录。"""
    # TODO: 遍历 record_stream，满足条件时 yield record
    for value in record_stream:
        if value["level"].upper() == target_level.upper():
            yield value
        else:
            continue


def analyze_logs(filepath):
    """单遍流式统计日志信息，返回统计结果字典。

    返回字典必须包含以下键：
    - "total_valid": int，有效日志总条数
    - "level_counts": dict，各日志级别计数，例如 {"INFO": 10, "ERROR": 6, ...}
    - "module_counts": dict，各模块日志计数，例如 {"api": 7, "auth": 4, ...}
    - "top_modules": list[tuple]，按日志数降序排列的 (module, count) 列表（请用 lambda 排序）
    - "error_messages": list[str]，所有 ERROR 级别日志的格式化列表：
        "第{line_no}行 [{module}] {message}"
    - "level_ratios": dict，使用字典推导式计算各级别占比（保留 2 位小数，如 round(cnt / total, 2)）
    """
    # TODO: 串联 read_log_lines -> parse_log_stream，单遍扫描完成统计
    # 提示：
    # 1. 在单次 for 循环中同时累计 total_valid、level_counts、module_counts 和 error_records
    # 2. 用 sorted(module_counts.items(), key=lambda x: x[1], reverse=True) 得到 top_modules
    # 3. 用列表推导式生成 error_messages
    # 4. 用字典推导式生成 level_ratios（注意处理 total_valid == 0 防止除零）
    line_stream = read_log_lines(filepath)
    record_stream = parse_log_stream(line_stream)
    total_valid = 0
    level_counts = {}
    module_counts = {}
    error_records = []
    for r in record_stream:
        total_valid+=1
        level = r["level"]
        module = r["module"]
        level_counts[level] = level_counts.get(level, 0) + 1
        module_counts[module] = module_counts.get(module, 0) + 1
        if level == "ERROR":
            error_records.append(r)
    top_modules = sorted(module_counts.items(),key=lambda m:m[1],reverse=True)
    error_messages =[f"第{e["line_no"]}行 [{e["module"]}] {e["message"]}" for e in error_records]
    level_ratios = (
        {
            level: round(cnt / total_valid, 2)
            for level, cnt in level_counts.items()
        }
        if total_valid > 0
        else {}
    )
    return {
        "total_valid": total_valid,
        "level_counts": level_counts,
        "module_counts": module_counts,
        "top_modules": top_modules,
        "error_messages": error_messages,
        "level_ratios": level_ratios,
    }


def format_report(stats):
    """将 analyze_logs 返回的统计结果格式化为可读的多行字符串报告。

    要求：
    - 至少使用一次 zip()（例如将 level_counts 的键与对应占比配对输出）
    - 至少使用一次 enumerate(..., start=1)（例如给模块排行榜或错误列表编号）
    """
    # TODO: 拼接并返回漂亮的文本报告字符串
    level_counts = stats["level_counts"]
    level_ratios = stats["level_ratios"]
    lines = [
        "=" * 40,
        "日志分析报告",
        "=" * 40,
        f"有效日志总条数: {stats['total_valid']}",
        "",
        "【日志级别分布】",
    ]

    for level, count, ratio in zip(
        level_counts.keys(),
        level_counts.values(),
        level_ratios.values(),
    ):
        lines.append(f"  - {level:<8} {count:>3} 条 ({ratio:.0%})")

    lines.append("")
    lines.append("【模块日志排行】")
    for rank, (module, count) in enumerate(stats["top_modules"], start=1):
        lines.append(f"  {rank}. {module:<12} {count} 条")

    lines.append("")
    lines.append(f"【ERROR 日志明细（共 {len(stats['error_messages'])} 条）】")
    if stats["error_messages"]:
        for idx, msg in enumerate(stats["error_messages"], start=1):
            lines.append(f"  {idx}. {msg}")
    else:
        lines.append("  （无 ERROR 日志）")

    return "\n".join(lines)


def run_self_tests():
    """验证生成器性质与统计结果准确性。"""
    # 1. 验证确实返回生成器对象（而不是提前把全部内容读成 list）
    raw_gen = read_log_lines(DEFAULT_LOG_PATH)
    assert isinstance(raw_gen, types.GeneratorType), "read_log_lines 必须是生成器函数（使用 yield）"

    parsed_gen = parse_log_stream(raw_gen)
    assert isinstance(parsed_gen, types.GeneratorType), "parse_log_stream 必须是生成器函数（使用 yield）"

    err_gen = filter_by_level(parsed_gen, "error")
    assert isinstance(err_gen, types.GeneratorType), "filter_by_level 必须是生成器函数（使用 yield）"
    errors = list(err_gen)
    assert len(errors) == 6, f"sample.log 中应有 6 条 ERROR 日志，实际解析到 {len(errors)} 条"

    # 2. 验证完整统计结果
    stats = analyze_logs(DEFAULT_LOG_PATH)
    assert stats["total_valid"] == 27, f"有效日志应为 27 条（跳过 2 空行 + 1 损坏行），实际为 {stats['total_valid']}"
    assert stats["level_counts"]["ERROR"] == 6
    assert stats["level_counts"]["WARNING"] == 5
    assert stats["level_counts"]["INFO"] == 12
    assert stats["level_counts"]["DEBUG"] == 4
    assert stats["top_modules"][0][0] == "api", f"日志最多的模块应为 api，实际为 {stats['top_modules'][0]}"
    assert len(stats["error_messages"]) == 6
    assert abs(sum(stats["level_ratios"].values()) - 1.0) < 0.05

    # 3. 打印报告
    report = format_report(stats)
    assert isinstance(report, str) and len(report) > 20
    print(report)
    print("\n全部自测通过！你已经掌握了生成器流式处理与 Python 常用高级特性。")


if __name__ == "__main__":
    run_self_tests()
