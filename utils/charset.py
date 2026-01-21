"""
Character set utilities for dictionary generation
"""
import re
import string

# 预定义字符集
DIGITS = "0123456789"
LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SPECIAL_CHARS = "!@#$%^&*()-_=+[]{}|;:,.<>?/"
COMMON_SPECIAL = "!@#$%^&*"
EXTENDED_SPECIAL = "()-_=+[]{}|;:,.<>?/"

# 规则引擎字符集映射 (类Crunch语法)
RULE_MAPPING = {
    '@': list(LOWERCASE),           # 小写字母
    ',': list(UPPERCASE),           # 大写字母
    '%': list(DIGITS),              # 数字
    '^': list(COMMON_SPECIAL),      # 常用特殊符号
    '&': list(EXTENDED_SPECIAL),    # 扩展特殊符号
    '?': list(LOWERCASE + UPPERCASE + DIGITS),  # 字母数字混合
    '*': list(LOWERCASE + UPPERCASE + DIGITS + COMMON_SPECIAL),  # 所有常用字符
}

# 为了向后兼容，提供别名
CHARSET_MAPPING = RULE_MAPPING

# 高级规则映射 (支持更复杂的模式)
ADVANCED_RULE_MAPPING = {
    # 字符类型
    'L': list(LOWERCASE),           # 小写字母 (Lower)
    'U': list(UPPERCASE),           # 大写字母 (Upper)
    'D': list(DIGITS),              # 数字 (Digit)
    'S': list(COMMON_SPECIAL),      # 特殊符号 (Special)
    'A': list(LOWERCASE + UPPERCASE),  # 字母 (Alpha)
    'N': list(DIGITS),              # 数字 (Numeric)
    'X': list(LOWERCASE + UPPERCASE + DIGITS),  # 字母数字 (AlphaNumeric)
    'P': list(COMMON_SPECIAL),      # 标点符号 (Punctuation)
    'W': list(LOWERCASE + UPPERCASE + DIGITS + '_'),  # 单词字符 (Word)
    'H': list('0123456789abcdef'),  # 十六进制 (Hex)
    'B': list('01'),                # 二进制 (Binary)
    'O': list('01234567'),          # 八进制 (Octal)
}

def get_charset(digits=False, lower=False, upper=False, special=False, custom=""):
    """
    根据选项返回字符集

    Args:
        digits: 是否包含数字
        lower: 是否包含小写字母
        upper: 是否包含大写字母
        special: 是否包含特殊字符
        custom: 自定义字符集

    Returns:
        字符集字符串
    """
    charset = ""
    if digits:
        charset += DIGITS
    if lower:
        charset += LOWERCASE
    if upper:
        charset += UPPERCASE
    if special:
        charset += SPECIAL_CHARS
    if custom:
        # 添加自定义字符但避免重复
        for char in custom:
            if char not in charset:
                charset += char

    return charset

def parse_advanced_pattern(pattern):
    """
    解析高级模式规则，支持更复杂的语法

    支持的语法：
    - 基本占位符: @,%,^,& 等
    - 高级占位符: L,U,D,S,A,N,X,P,W,H,B,O
    - 重复语法: {n} 表示重复n次, {n,m} 表示重复n到m次
    - 范围语法: [a-z], [0-9], [abc] 等
    - 排除语法: [^abc] 表示除了abc之外的字符
    - 固定字符: 直接写入的字符

    Args:
        pattern: 模式字符串，如 "p@ss{2}[0-9]{2}"

    Returns:
        解析后的位置列表，每个位置包含可能的字符列表
    """
    positions = []
    i = 0

    while i < len(pattern):
        char = pattern[i]

        # 处理字符集范围 [...]
        if char == '[':
            end_bracket = pattern.find(']', i)
            if end_bracket == -1:
                raise ValueError(f"未找到匹配的']'在位置 {i}")

            bracket_content = pattern[i+1:end_bracket]
            char_set = parse_bracket_expression(bracket_content)

            # 检查是否有重复修饰符
            next_pos = end_bracket + 1
            repeat_info = parse_repeat_modifier(pattern, next_pos)

            if repeat_info:
                repeat_count, new_pos = repeat_info
                for _ in range(repeat_count):
                    positions.append(char_set)
                i = new_pos
            else:
                positions.append(char_set)
                i = end_bracket + 1

        # 处理重复修饰符 {n} 或 {n,m}
        elif char == '{':
            raise ValueError("重复修饰符必须跟在字符或字符集后面")

        # 处理高级占位符
        elif char in ADVANCED_RULE_MAPPING:
            char_set = ADVANCED_RULE_MAPPING[char]

            # 检查是否有重复修饰符
            repeat_info = parse_repeat_modifier(pattern, i + 1)

            if repeat_info:
                repeat_count, new_pos = repeat_info
                for _ in range(repeat_count):
                    positions.append(char_set)
                i = new_pos
            else:
                positions.append(char_set)
                i += 1

        # 处理基本占位符
        elif char in RULE_MAPPING:
            char_set = RULE_MAPPING[char]

            # 检查是否有重复修饰符
            repeat_info = parse_repeat_modifier(pattern, i + 1)

            if repeat_info:
                repeat_count, new_pos = repeat_info
                for _ in range(repeat_count):
                    positions.append(char_set)
                i = new_pos
            else:
                positions.append(char_set)
                i += 1

        # 处理固定字符
        else:
            # 检查是否有重复修饰符
            repeat_info = parse_repeat_modifier(pattern, i + 1)

            if repeat_info:
                repeat_count, new_pos = repeat_info
                for _ in range(repeat_count):
                    positions.append([char])
                i = new_pos
            else:
                positions.append([char])
                i += 1

    return positions

def parse_bracket_expression(bracket_content):
    """
    解析方括号内的字符集表达式

    支持：
    - 范围: a-z, A-Z, 0-9
    - 列举: abc, 123
    - 排除: ^abc (以^开头表示排除)
    - 混合: a-z0-9!@#

    Args:
        bracket_content: 方括号内的内容

    Returns:
        字符列表
    """
    if not bracket_content:
        return []

    # 处理排除模式
    exclude_mode = bracket_content.startswith('^')
    if exclude_mode:
        bracket_content = bracket_content[1:]

    char_set = set()
    i = 0

    while i < len(bracket_content):
        char = bracket_content[i]

        # 检查是否是范围表达式 (如 a-z)
        if i + 2 < len(bracket_content) and bracket_content[i + 1] == '-':
            start_char = char
            end_char = bracket_content[i + 2]

            # 生成范围内的所有字符
            for code in range(ord(start_char), ord(end_char) + 1):
                char_set.add(chr(code))

            i += 3
        else:
            char_set.add(char)
            i += 1

    # 如果是排除模式，从所有可打印字符中排除指定字符
    if exclude_mode:
        all_chars = set(string.printable.strip())
        char_set = all_chars - char_set

    return list(char_set)

def parse_repeat_modifier(pattern, start_pos):
    """
    解析重复修饰符 {n} 或 {n,m}

    Args:
        pattern: 完整模式字符串
        start_pos: 开始解析的位置

    Returns:
        (重复次数, 新位置) 或 None
    """
    if start_pos >= len(pattern) or pattern[start_pos] != '{':
        return None

    end_brace = pattern.find('}', start_pos)
    if end_brace == -1:
        raise ValueError(f"未找到匹配的'}}'在位置 {start_pos}")

    repeat_content = pattern[start_pos + 1:end_brace]

    # 解析重复次数
    if ',' in repeat_content:
        # 范围重复 {n,m} - 暂时只支持固定次数，取最小值
        parts = repeat_content.split(',')
        if len(parts) != 2:
            raise ValueError(f"无效的重复语法: {{{repeat_content}}}")

        try:
            min_repeat = int(parts[0].strip())
            max_repeat = int(parts[1].strip()) if parts[1].strip() else min_repeat
            # 暂时使用最小重复次数
            repeat_count = min_repeat
        except ValueError:
            raise ValueError(f"无效的重复次数: {{{repeat_content}}}")
    else:
        # 固定重复 {n}
        try:
            repeat_count = int(repeat_content.strip())
        except ValueError:
            raise ValueError(f"无效的重复次数: {{{repeat_content}}}")

    if repeat_count < 0:
        raise ValueError(f"重复次数不能为负数: {repeat_count}")

    return repeat_count, end_brace + 1