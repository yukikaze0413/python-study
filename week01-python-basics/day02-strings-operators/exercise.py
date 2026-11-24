"""
Day 2 练习：字符串清洗与文本统计工具

任务目标：
1. 实现字符串空白清洗与归一化（clean_text）。
2. 实现字符分类统计（count_characters）。
3. 实现词数统计与关键词检索（analyze_words）。
4. 实现简单的敏感词打码（mask_sensitive）。
5. 使用 f-string 输出格式化统计报告，并验证空字符串、特殊字符等边界情况。

运行方式：
    python exercise.py
"""


def clean_text(text):
    """去除首尾空白，并将中间连续多个空白折叠为单个空格。

    示例:
        clean_text("  Hello   Python\\tWorld  ") -> "Hello Python World"
        clean_text("   ") -> ""
    """
    # TODO: 实现文本清洗逻辑
    # 提示：可以巧妙结合 text.split() 和 " ".join(...) 一行搞定！
    return " ".join(text.split())



def count_characters(text):
    """统计文本中的字符分布，返回一个字典。

    返回字典结构示例:
        {
            "total": 总字符数,
            "non_space": 非空白字符数,
            "letters": 字母/汉字字符数,
            "digits": 数字字符数,
            "others": 其他字符数（不含空白，如标点符号）,
        }
    """
    # TODO: 初始化计数器并遍历 text 中的每个字符 ch
    # 提示：
    # 1. 使用 ch.isspace()、ch.isalpha()、ch.isdigit() 分类判断
    # 2. 注意顺序：非空白字符中，既不是字母也不是数字的归为 others
    # 3. 返回包含以上 5 个键的字典
    keys = ["total","non_space","letters","digits","others"]
    d = dict.fromkeys(keys,0)
    d["total"] = len(text)
    for i in range(len(text)):
        if text[i].isdigit():
            d["digits"]+=1
        elif text[i].isalpha():
            d["letters"]+=1
        elif not text[i].isspace():
            d["others"]+=1
    d["non_space"]=d["digits"]+d["letters"]+d["others"]
    return d


def analyze_words(text, keyword=""):
    """统计文本词数，并判断指定关键词是否出现及出现次数（不区分大小写）。

    返回字典结构示例:
        {
            "word_count": 单词数量 (int),
            "keyword_found": 是否包含关键词 (bool),
            "keyword_count": 关键词出现次数 (int),
        }
    """
    # TODO:
    # 1. 使用 text.split() 切分单词，计算 word_count（空字符串应为 0）
    # 2. 如果 keyword 去掉空白后不为空：
    #    - 将 text 和 keyword 都转为小写 (.lower())
    #    - 使用 in 判断 keyword_found，使用 .count() 计算 keyword_count
    # 3. 如果 keyword 为空，则 keyword_found 为 False，keyword_count 为 0
    d = {
        "word_count":0,
        "keyword_found":False,
        "keyword_count":0
        }
    split_text = text.split()
    d["word_count"]=len(split_text)
    processed_keyword =keyword.strip().lower()
    if processed_keyword == "":
        return d
    if processed_keyword in text.lower():
        d["keyword_found"] = True
    d["keyword_count"]=text.lower().count(processed_keyword)
    return d 
  


def mask_sensitive(text, sensitive_words=["password", "secret", "token"]):
    """将文本中出现的敏感词替换为 '***' 并返回新字符串。

    参数:
        text (str): 原始文本
        sensitive_words (list): 敏感词列表，例如 ["secret", "password"]
    """
    # TODO: 遍历 sensitive_words，用 .replace() 将命中的敏感词替换为 "***"
    # 提示：先实现区分大小写的版本，学有余力再思考如何处理大小写变体
    safetext = text
    for s_word in sensitive_words:
        if not s_word:
            continue
        sword_len=len(s_word)
        while s_word.lower() in safetext.lower():
            flag = safetext.lower().find(s_word.lower())
            safetext = safetext[:flag]+"***"+safetext[flag+sword_len:]
    return safetext


def format_report(text, keyword="",sensitive_words=["password", "secret", "token"]):
    """使用 f-string 生成美观的文本统计报告字符串。"""
    # TODO:
    # 1. 调用 clean_text、count_characters、analyze_words
    # 2. 用 f-string 拼出清晰的报表（可用 "=" * 40 做分割线）
    # 3. 展示：原文、清洗后文本、总字符数、非空白字符数、字母数、数字数、其他符号数、单词数
    # 4. 如果传入了 keyword，额外展示关键词检索结果
    cleantext = clean_text(text)
    safetext = mask_sensitive(cleantext,sensitive_words)
    textdict = count_characters(cleantext)
    keydict = analyze_words(cleantext,keyword)
    sep="="*40
    lines = [
        sep,
        f"原文：{text:<}",
        sep,
        f"清洗后文本：{safetext:<}",
        sep,
    ]
    for key,val in textdict.items():
        lines.append(f"{key}:{val}")
    lines.append(sep)
    for key,val in keydict.items():
            lines.append(f"{key}:{val}")
    lines.append(sep)

    return "\n".join(lines)


def run_self_tests():
    """内置边界测试，写完函数后可以取消注释或直接运行验证。"""
    test_cases = [
        ("  Hello   Python 3.11!  ", "python"),
        ("", "test"),
        ("     \t  \n  ", ""),
        ("!@#$ 12345 ???", "123"),
        ("你好 Python, AI Agent 第1周!", "agent"),
    ]
    print("=== 开始运行边界用例测试 ===")
    for raw_text, kw in test_cases:
        report = format_report(raw_text, kw)
        print(report)
        print()


def main():
    print("=== Day 2 字符串处理与文本统计工具 ===")
    # 先跑一遍边界用例，再进入交互输入
    # TODO: 完成上述函数后，可以取消下一行注释自动测试边界情况
    run_self_tests()

    user_text = input("请输入一段待分析的文本（直接回车可测试空字符串）：")
    keyword = input("请输入要检索的关键词（可选，直接回车跳过）：")
    

    # TODO:
    # 1. 调用 mask_sensitive 对 ["password", "secret", "token"] 打码
    # 2. 调用 format_report 生成报告并打印
    # 3. 额外打印文本的反转结果（使用切片 [::-1]）和首尾字符（注意空字符串防越界！）
    print(f"你输入了 {len(user_text)} 个字符，关键词为 '{keyword}'。")
    print(f"{format_report(user_text,keyword,)}")


if __name__ == "__main__":
    main()
