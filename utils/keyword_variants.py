"""
关键词变体生成器
支持生成关键词的各种大小写组合和变形
"""
import random
import itertools
import re
from typing import List, Set
try:
    from pypinyin import lazy_pinyin, Style
    PYPINYIN_AVAILABLE = True
except ImportError:
    PYPINYIN_AVAILABLE = False

class KeywordVariantGenerator:
    """关键词变体生成器类"""
    
    def __init__(self):
        """初始化变体生成器"""
        # Leet语替换映射
        self.leet_mapping = {
            'a': ['a', '@', '4'],
            'e': ['e', '3'],
            'i': ['i', '1', '!'],
            'o': ['o', '0'],
            's': ['s', '$', '5'],
            't': ['t', '7'],
            'l': ['l', '1'],
            'g': ['g', '9'],
            'b': ['b', '6'],
            'z': ['z', '2']
        }
        
        # 常见的分隔符
        self.separators = ['', '_', '-', '.', '@']
        
        # 常见的数字后缀
        self.number_suffixes = [
            '1', '12', '123', '1234', '12345', '123456',
            '2024', '2025', '2023', '2022', '2021', '2020',
            '01', '02', '03', '04', '05', '06', '07', '08', '09', '10',
            '00', '11', '22', '33', '44', '55', '66', '77', '88', '99',
            '666', '888', '999', '000', '111', '222', '333', '444', '555'
        ]
        
        # 常见的特殊符号后缀
        self.special_suffixes = ['!', '@', '#', '$', '%', '&', '*', '!!', '@@', '##']
    
    def generate_case_variants(self, keyword: str, max_variants: int = 20) -> List[str]:
        """
        生成关键词的大小写变体
        
        Args:
            keyword: 原始关键词
            max_variants: 最大变体数量
            
        Returns:
            大小写变体列表
        """
        if not keyword:
            return []
        
        variants = set()
        
        # 基础变体
        variants.add(keyword.lower())
        variants.add(keyword.upper())
        variants.add(keyword.capitalize())
        variants.add(keyword.title())
        
        # 如果关键词长度适中，生成随机大小写组合
        if 3 <= len(keyword) <= 12:
            # 生成一些随机的大小写组合
            for _ in range(min(max_variants - 4, 16)):
                variant = self._generate_random_case(keyword)
                variants.add(variant)
        
        # 特殊模式
        if len(keyword) > 2:
            # 首字母大写，其余小写
            variants.add(keyword[0].upper() + keyword[1:].lower())
            
            # 最后一个字母大写
            variants.add(keyword[:-1].lower() + keyword[-1].upper())
            
            # 交替大小写
            alternating = ""
            for i, char in enumerate(keyword):
                if i % 2 == 0:
                    alternating += char.lower()
                else:
                    alternating += char.upper()
            variants.add(alternating)
            
            # 反向交替大小写
            reverse_alternating = ""
            for i, char in enumerate(keyword):
                if i % 2 == 0:
                    reverse_alternating += char.upper()
                else:
                    reverse_alternating += char.lower()
            variants.add(reverse_alternating)
        
        # 转换为列表并限制数量
        result = list(variants)[:max_variants]
        return result
    
    def _generate_random_case(self, keyword: str) -> str:
        """
        生成随机大小写组合
        
        Args:
            keyword: 原始关键词
            
        Returns:
            随机大小写的关键词
        """
        result = ""
        for char in keyword:
            if char.isalpha():
                if random.choice([True, False]):
                    result += char.upper()
                else:
                    result += char.lower()
            else:
                result += char
        return result
    
    def generate_leet_variants(self, keyword: str, max_variants: int = 10) -> List[str]:
        """
        生成Leet语变体
        
        Args:
            keyword: 原始关键词
            max_variants: 最大变体数量
            
        Returns:
            Leet语变体列表
        """
        if not keyword:
            return []
        
        variants = set()
        keyword_lower = keyword.lower()
        
        # 生成所有可能的Leet组合（限制数量以避免过多）
        leet_chars = []
        for char in keyword_lower:
            if char in self.leet_mapping:
                leet_chars.append(self.leet_mapping[char])
            else:
                leet_chars.append([char])
        
        # 如果可能的组合太多，随机选择一些
        total_combinations = 1
        for chars in leet_chars:
            total_combinations *= len(chars)
        
        if total_combinations <= max_variants:
            # 生成所有组合
            for combination in itertools.product(*leet_chars):
                variants.add(''.join(combination))
        else:
            # 随机生成一些组合
            variants.add(keyword_lower)  # 保留原始
            for _ in range(max_variants - 1):
                variant = ""
                for chars in leet_chars:
                    variant += random.choice(chars)
                variants.add(variant)
        
        return list(variants)
    
    def generate_suffix_variants(self, keyword: str, max_variants: int = 30) -> List[str]:
        """
        生成带后缀的变体
        
        Args:
            keyword: 原始关键词
            max_variants: 最大变体数量
            
        Returns:
            带后缀的变体列表
        """
        if not keyword:
            return []
        
        variants = set()
        
        # 数字后缀
        for suffix in self.number_suffixes[:15]:  # 限制数量
            variants.add(f"{keyword}{suffix}")
            variants.add(f"{keyword.lower()}{suffix}")
            variants.add(f"{keyword.capitalize()}{suffix}")
        
        # 特殊符号后缀
        for suffix in self.special_suffixes[:10]:  # 限制数量
            variants.add(f"{keyword}{suffix}")
            variants.add(f"{keyword.lower()}{suffix}")
            variants.add(f"{keyword.capitalize()}{suffix}")
        
        # 转换为列表并限制数量
        result = list(variants)[:max_variants]
        return result
    
    def generate_separator_variants(self, keywords: List[str], max_variants: int = 20) -> List[str]:
        """
        生成带分隔符的组合变体
        
        Args:
            keywords: 关键词列表
            max_variants: 最大变体数量
            
        Returns:
            分隔符组合变体列表
        """
        if len(keywords) < 2:
            return []
        
        variants = set()
        
        # 取前几个关键词进行组合
        for i in range(min(len(keywords), 3)):
            for j in range(i + 1, min(len(keywords), 4)):
                keyword1 = keywords[i]
                keyword2 = keywords[j]
                
                # 不同的分隔符组合
                for sep in self.separators:
                    # 正向组合
                    variants.add(f"{keyword1}{sep}{keyword2}")
                    variants.add(f"{keyword1.lower()}{sep}{keyword2.lower()}")
                    variants.add(f"{keyword1.capitalize()}{sep}{keyword2.capitalize()}")
                    
                    # 反向组合
                    variants.add(f"{keyword2}{sep}{keyword1}")
                    variants.add(f"{keyword2.lower()}{sep}{keyword1.lower()}")
                    variants.add(f"{keyword2.capitalize()}{sep}{keyword1.capitalize()}")
        
        # 转换为列表并限制数量
        result = list(variants)[:max_variants]
        return result
    
    def generate_date_variants(self, keyword: str, max_variants: int = 15) -> List[str]:
        """
        生成带日期的变体

        Args:
            keyword: 原始关键词
            max_variants: 最大变体数量

        Returns:
            带日期的变体列表
        """
        if not keyword:
            return []

        variants = set()

        # 常见的年份
        years = ['2024', '2025', '2023', '2022', '2021', '2020', '24', '25', '23', '22']

        # 常见的月份
        months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']

        # 年份组合
        for year in years[:8]:
            variants.add(f"{keyword}{year}")
            variants.add(f"{keyword.lower()}{year}")
            variants.add(f"{keyword.capitalize()}{year}")

        # 月份组合（选择一些常见的）
        for month in months[:6]:
            variants.add(f"{keyword}{month}")
            if years:  # 确保years不为空
                variants.add(f"{keyword}{years[0][:2]}{month}")  # 如2024 -> 24

        # 转换为列表并限制数量
        result = list(variants)[:max_variants]
        return result

    def generate_reverse_variants(self, keyword: str) -> List[str]:
        """
        生成关键词前后缀翻转变体

        Args:
            keyword: 原始关键词

        Returns:
            翻转变体列表
        """
        if not keyword or len(keyword) < 4:
            return []

        variants = set()

        # 完全翻转
        variants.add(keyword[::-1])
        variants.add(keyword[::-1].capitalize())

        # 前后部分交换
        mid = len(keyword) // 2
        if mid > 1:
            front = keyword[:mid]
            back = keyword[mid:]
            variants.add(f"{back}{front}")
            variants.add(f"{back.capitalize()}{front}")
            variants.add(f"{back}{front.capitalize()}")

        # 首尾字符交换
        if len(keyword) > 2:
            chars = list(keyword)
            chars[0], chars[-1] = chars[-1], chars[0]
            variants.add(''.join(chars))

        return list(variants)

    def convert_chinese_to_pinyin_abbreviation(self, chinese_text: str) -> List[str]:
        """
        将中文转换为拼音缩写

        Args:
            chinese_text: 中文文本

        Returns:
            拼音缩写列表
        """
        if not chinese_text or not PYPINYIN_AVAILABLE:
            return []

        abbreviations = set()

        # 检查是否包含中文字符
        if not re.search(r'[\u4e00-\u9fff]', chinese_text):
            return []

        try:
            # 获取拼音首字母
            pinyin_list = lazy_pinyin(chinese_text, style=Style.FIRST_LETTER)
            if pinyin_list:
                # 生成缩写
                abbrev = ''.join(pinyin_list).lower()
                if abbrev and abbrev.isalpha():
                    abbreviations.add(abbrev)
                    abbreviations.add(abbrev.upper())
                    abbreviations.add(abbrev.capitalize())

                    # 如果缩写长度合适，生成一些变体
                    if 2 <= len(abbrev) <= 8:
                        # 前几个字母大写
                        if len(abbrev) >= 2:
                            abbreviations.add(abbrev[:2].upper() + abbrev[2:].lower())
                        if len(abbrev) >= 3:
                            abbreviations.add(abbrev[:3].upper() + abbrev[3:].lower())

            # 获取完整拼音并生成缩写
            full_pinyin = lazy_pinyin(chinese_text, style=Style.NORMAL)
            if full_pinyin:
                # 每个字的首字母
                first_letters = ''.join(py[0] for py in full_pinyin if py and py[0].isalpha())
                if first_letters and first_letters.isalpha():
                    abbreviations.add(first_letters.lower())
                    abbreviations.add(first_letters.upper())
                    abbreviations.add(first_letters.capitalize())

        except Exception as e:
            print(f"[!] 中文转拼音错误: {e}")
            return []

        return list(abbreviations)

    def generate_company_abbreviation_variants(self, company_name: str, keyword: str) -> List[str]:
        """
        生成公司名简拼组合变体（支持中文转拼音）

        Args:
            company_name: 公司名称
            keyword: 关键词

        Returns:
            简拼组合变体列表
        """
        if not company_name or not keyword:
            return []

        variants = set()
        abbreviations = []

        # 检查是否包含中文
        if re.search(r'[\u4e00-\u9fff]', company_name):
            # 中文转拼音缩写
            chinese_abbrevs = self.convert_chinese_to_pinyin_abbreviation(company_name)
            abbreviations.extend(chinese_abbrevs)
        else:
            # 英文单词首字母缩写
            words = re.findall(r'\b\w+', company_name)
            if len(words) > 1:
                abbrev = ''.join(word[0].lower() for word in words)
                abbreviations.extend([abbrev, abbrev.upper(), abbrev.capitalize()])

        # 生成组合变体
        for abbrev in abbreviations:
            if abbrev and abbrev.isalpha():
                # 基础组合
                variants.add(f"{abbrev}_{keyword}")
                variants.add(f"{abbrev}{keyword}")
                variants.add(f"{keyword}_{abbrev}")
                variants.add(f"{keyword}{abbrev}")

                # 带特殊符号的组合
                variants.add(f"@{abbrev}")
                variants.add(f"@{abbrev.lower()}")
                variants.add(f"{abbrev}@")
                variants.add(f"{abbrev.lower()}@")

                # 带数字的组合
                for suffix in ['123', '2024', '2025', '666', '888']:
                    variants.add(f"{abbrev}{suffix}")
                    variants.add(f"{abbrev.lower()}{suffix}")
                    variants.add(f"@{abbrev}{suffix}")
                    variants.add(f"@{abbrev.lower()}{suffix}")

        return list(variants)

    def generate_advanced_leet_variants(self, keyword: str, max_variants: int = 15) -> List[str]:
        """
        生成高级Leet语变体（更复杂的替换规则）

        Args:
            keyword: 原始关键词
            max_variants: 最大变体数量

        Returns:
            高级Leet语变体列表
        """
        if not keyword:
            return []

        # 扩展的Leet语映射
        advanced_leet_mapping = {
            'a': ['a', '@', '4', '/\\'],
            'e': ['e', '3', '€'],
            'i': ['i', '1', '!', '|'],
            'o': ['o', '0', '()'],
            's': ['s', '$', '5', 'z'],
            't': ['t', '7', '+'],
            'l': ['l', '1', '|'],
            'g': ['g', '9', '6'],
            'b': ['b', '6', '8'],
            'z': ['z', '2'],
            'h': ['h', '#'],
            'n': ['n', '/\\/'],
            'u': ['u', 'v'],
            'v': ['v', '\\/'],
            'w': ['w', 'vv', '\\/\\/'],
            'x': ['x', '><'],
            'c': ['c', '(', '<'],
            'd': ['d', '|)'],
            'f': ['f', '|='],
            'k': ['k', '|<'],
            'm': ['m', '/\\/\\'],
            'p': ['p', '|*'],
            'r': ['r', '|2'],
            'y': ['y', '`/']
        }

        variants = set()
        keyword_lower = keyword.lower()

        # 生成部分Leet替换（不是所有字符都替换）
        for i in range(min(max_variants, 10)):
            variant = ""
            for char in keyword_lower:
                if char in advanced_leet_mapping and random.choice([True, False]):
                    # 随机选择一个替换
                    replacements = advanced_leet_mapping[char]
                    variant += random.choice(replacements)
                else:
                    variant += char
            variants.add(variant)

        # 生成特定模式的Leet替换
        patterns = [
            # 只替换元音
            lambda c: advanced_leet_mapping.get(c, [c])[0] if c in 'aeiou' else c,
            # 只替换辅音
            lambda c: advanced_leet_mapping.get(c, [c])[0] if c not in 'aeiou' else c,
            # 替换前半部分
            lambda c, i: advanced_leet_mapping.get(c, [c])[0] if i < len(keyword_lower) // 2 else c,
            # 替换后半部分
            lambda c, i: advanced_leet_mapping.get(c, [c])[0] if i >= len(keyword_lower) // 2 else c
        ]

        for pattern in patterns:
            variant = ""
            for i, char in enumerate(keyword_lower):
                if len(pattern.__code__.co_varnames) > 1:  # 需要索引参数
                    variant += pattern(char, i)
                else:
                    variant += pattern(char)
            variants.add(variant)

        return list(variants)[:max_variants]
    
    def generate_all_variants(self, keyword: str, max_total: int = 100, company_name: str = "") -> List[str]:
        """
        生成关键词的所有类型变体

        Args:
            keyword: 原始关键词
            max_total: 最大总变体数量
            company_name: 公司名称（用于生成简拼组合）

        Returns:
            所有变体的列表
        """
        if not keyword:
            return []

        all_variants = set()

        # 添加原始关键词
        all_variants.add(keyword)

        # 大小写变体
        case_variants = self.generate_case_variants(keyword, max_total // 6)
        all_variants.update(case_variants)

        # 基础Leet语变体
        leet_variants = self.generate_leet_variants(keyword, max_total // 8)
        all_variants.update(leet_variants)

        # 高级Leet语变体
        advanced_leet_variants = self.generate_advanced_leet_variants(keyword, max_total // 8)
        all_variants.update(advanced_leet_variants)

        # 后缀变体
        suffix_variants = self.generate_suffix_variants(keyword, max_total // 4)
        all_variants.update(suffix_variants)

        # 日期变体
        date_variants = self.generate_date_variants(keyword, max_total // 8)
        all_variants.update(date_variants)

        # 翻转变体
        reverse_variants = self.generate_reverse_variants(keyword)
        all_variants.update(reverse_variants)

        # 公司名简拼组合（如果提供了公司名）
        if company_name:
            company_variants = self.generate_company_abbreviation_variants(company_name, keyword)
            all_variants.update(company_variants)

        # 转换为列表并限制总数量
        result = list(all_variants)[:max_total]
        return result


def generate_keyword_variants(keyword: str, max_variants: int = 50) -> List[str]:
    """
    便捷函数：生成关键词的所有变体
    
    Args:
        keyword: 原始关键词
        max_variants: 最大变体数量
        
    Returns:
        变体列表
    """
    generator = KeywordVariantGenerator()
    return generator.generate_all_variants(keyword, max_variants)


def generate_multi_keyword_variants(keywords: List[str], max_variants: int = 100) -> List[str]:
    """
    便捷函数：为多个关键词生成变体和组合
    
    Args:
        keywords: 关键词列表
        max_variants: 最大变体数量
        
    Returns:
        所有变体的列表
    """
    generator = KeywordVariantGenerator()
    all_variants = set()
    
    # 为每个关键词生成变体
    for keyword in keywords:
        variants = generator.generate_all_variants(keyword, max_variants // len(keywords))
        all_variants.update(variants)
    
    # 生成关键词组合
    if len(keywords) > 1:
        separator_variants = generator.generate_separator_variants(keywords, max_variants // 4)
        all_variants.update(separator_variants)
    
    # 转换为列表并限制数量
    result = list(all_variants)[:max_variants]
    return result


if __name__ == "__main__":
    # 测试代码
    test_keywords = ["spaceship", "github", "admin"]
    
    generator = KeywordVariantGenerator()
    
    for keyword in test_keywords:
        print(f"\n关键词: {keyword}")
        
        # 大小写变体
        case_variants = generator.generate_case_variants(keyword, 10)
        print(f"大小写变体: {case_variants[:5]}...")
        
        # Leet语变体
        leet_variants = generator.generate_leet_variants(keyword, 5)
        print(f"Leet语变体: {leet_variants}")
        
        # 后缀变体
        suffix_variants = generator.generate_suffix_variants(keyword, 10)
        print(f"后缀变体: {suffix_variants[:5]}...")
    
    # 测试多关键词组合
    print(f"\n多关键词组合:")
    multi_variants = generate_multi_keyword_variants(test_keywords[:2], 20)
    print(f"组合变体: {multi_variants[:10]}...")
