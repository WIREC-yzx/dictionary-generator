"""
基于网站特征的智能密码字典生成器
SiteTargetedDictBuilder - 根据目标网站域名特征生成密码字典
"""
import os
import re
import random
import requests
from bs4 import BeautifulSoup
from collections import Counter
from typing import List, Set, Dict
from tqdm import tqdm

from utils.domain_parser import DomainParser, extract_domain_keywords
from utils.keyword_variants import KeywordVariantGenerator, generate_multi_keyword_variants
from utils.file_utils import ensure_directory_exists
from config.weak_passwords import get_weak_passwords

class SiteTargetedDictBuilder:
    """基于网站特征的智能密码字典生成器"""
    
    def __init__(self, output_file="site_targeted_dict.txt", append_mode=False):
        """
        初始化生成器
        
        Args:
            output_file: 输出文件路径
            append_mode: 是否使用追加模式
        """
        self.output_file = output_file
        self.append_mode = append_mode
        self.domain_parser = DomainParser()
        self.variant_generator = KeywordVariantGenerator()
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_file)
        if output_dir:  # 只有当目录路径不为空时才创建
            ensure_directory_exists(output_dir)
        
        # 基础规则模板
        self.basic_rules = [
            "{keyword}",
            "{keyword}123",
            "{keyword}2024",
            "{keyword}2025",
            "{keyword}!",
            "{keyword}@",
            "{keyword}#",
            "{keyword}$",
            "{keyword}123!",
            "{keyword}2024!",
            "admin{keyword}",
            "{keyword}admin",
            "123{keyword}",
            "{keyword}666",
            "{keyword}888",
            "{keyword}000"
        ]

        # 特殊的公司缩写规则模板（针对中文转拼音的缩写）
        self.company_abbrev_rules = [
            "@{abbrev}",
            "@{abbrev}123",
            "@{abbrev}2024",
            "@{abbrev}2025",
            "@{abbrev}666",
            "@{abbrev}888",
            "@{abbrev}admin",
            "@{abbrev}test",
            "{abbrev}@",
            "{abbrev}@123",
            "{abbrev}@2024",
            "{abbrev}#123",
            "{abbrev}$123",
            "{abbrev}!123",
            "FC@123",
            "FC@2024",
            "FC@admin"
        ]
        
        # 日期规则模板
        self.date_rules = [
            "{keyword}{year}",
            "{keyword}{month}{year}",
            "{keyword}{day}{month}",
            "{keyword}{year}{month}",
            "{keyword}_{year}",
            "{keyword}-{year}",
            "{keyword}.{year}"
        ]
        
        # 分隔符规则模板
        self.separator_rules = [
            "{keyword1}_{keyword2}",
            "{keyword1}-{keyword2}",
            "{keyword1}.{keyword2}",
            "{keyword1}@{keyword2}",
            "{keyword1}{keyword2}",
            "{keyword2}_{keyword1}",
            "{keyword2}-{keyword1}",
            "{keyword2}.{keyword1}"
        ]
    
    def generate_from_domain(self, domain, company_name="", use_crawling=False, 
                           use_advanced=True, max_passwords=10000):
        """
        根据域名生成密码字典
        
        Args:
            domain: 目标域名
            company_name: 公司名称（可选）
            use_crawling: 是否使用网页爬虫提取关键词
            use_advanced: 是否使用高级规则
            max_passwords: 最大密码数量
            
        Returns:
            生成的密码数量
        """
        print(f"[+] 分析目标域名: {domain}")
        
        # 1. 从域名提取关键词
        domain_keywords = self.domain_parser.extract_keywords(domain)
        print(f"[+] 提取域名关键词: {domain_keywords}")
        
        all_keywords = domain_keywords.copy()
        
        # 2. 添加公司名关键词
        if company_name:
            company_keywords = self._extract_company_keywords(company_name)
            all_keywords.extend(company_keywords)
            print(f"[+] 添加公司关键词: {company_keywords}")
        
        # 3. 网页爬虫提取关键词（可选）
        if use_crawling:
            try:
                crawled_keywords = self._crawl_website_keywords(domain)
                all_keywords.extend(crawled_keywords)
                print(f"[+] 爬虫提取关键词: {crawled_keywords[:10]}...")
            except Exception as e:
                print(f"[!] 网页爬虫失败: {e}")
        
        # 4. 去重关键词
        unique_keywords = self._deduplicate_keywords(all_keywords)
        print(f"[+] 去重后关键词数量: {len(unique_keywords)}")
        
        # 5. 生成密码字典
        passwords = set()
        
        # 基础规则生成
        basic_passwords = self._generate_basic_passwords(unique_keywords)
        passwords.update(basic_passwords)
        print(f"[+] 基础规则生成: {len(basic_passwords)} 个密码")
        
        # 高级规则生成
        if use_advanced:
            advanced_passwords = self._generate_advanced_passwords(unique_keywords)
            passwords.update(advanced_passwords)
            print(f"[+] 高级规则生成: {len(advanced_passwords)} 个密码")
        
        # 6. 限制密码数量
        if len(passwords) > max_passwords:
            passwords = set(list(passwords)[:max_passwords])
            print(f"[+] 限制密码数量为: {max_passwords}")
        
        # 7. 写入文件
        total_written = self._write_passwords_to_file(passwords)
        print(f"[✓] 生成完成！共 {total_written} 个密码已保存至 {self.output_file}")
        
        return total_written
    
    def _extract_company_keywords(self, company_name):
        """
        从公司名提取关键词（支持中文转拼音缩写）

        Args:
            company_name: 公司名称

        Returns:
            关键词列表
        """
        keywords = []
        import re

        # 检查是否包含中文
        if re.search(r'[\u4e00-\u9fff]', company_name):
            # 中文公司名处理 - 生成拼音缩写
            chinese_abbrevs = self.variant_generator.convert_chinese_to_pinyin_abbreviation(company_name)
            keywords.extend(chinese_abbrevs)

            # 手动生成更多中文缩写变体（针对常见中文词汇）
            # 例如：风车邮箱系统 -> FC, FCYX, FCYXXT等
            chinese_chars = re.findall(r'[\u4e00-\u9fff]', company_name)
            if len(chinese_chars) >= 2:
                # 生成2-6个字符的缩写
                for length in range(2, min(7, len(chinese_chars) + 1)):
                    abbrev_chars = chinese_chars[:length]
                    # 转换为拼音首字母
                    try:
                        from pypinyin import lazy_pinyin, Style
                        pinyin_initials = [lazy_pinyin(char, style=Style.FIRST_LETTER)[0].upper()
                                         for char in abbrev_chars]
                        abbrev = ''.join(pinyin_initials)
                        if abbrev and abbrev.isalpha():
                            keywords.append(abbrev)  # 全大写
                            keywords.append(abbrev.lower())  # 全小写
                            keywords.append(abbrev.capitalize())  # 首字母大写
                    except:
                        pass

        else:
            # 英文公司名处理
            keywords.append(company_name)

            # 按空格分割
            words = company_name.split()
            keywords.extend(words)

            # 按常见分隔符分割
            for sep in ['-', '_', '.', '&']:
                if sep in company_name:
                    parts = company_name.split(sep)
                    keywords.extend(parts)

            # 生成简拼
            if len(words) > 1:
                abbreviation = ''.join(word[0].lower() for word in words if word)
                keywords.append(abbreviation)
                keywords.append(abbreviation.upper())

        # 清理和过滤 - 严格排除中文字符
        cleaned_keywords = []
        for keyword in keywords:
            keyword = keyword.strip()
            # 只保留纯英文字母和数字的关键词，严格排除中文
            if (len(keyword) >= 2 and
                keyword.replace('_', '').replace('-', '').replace('.', '').isalnum() and
                not re.search(r'[\u4e00-\u9fff]', keyword) and
                re.match(r'^[a-zA-Z0-9_.-]+$', keyword)):
                cleaned_keywords.append(keyword)

        return cleaned_keywords
    
    def _crawl_website_keywords(self, domain, max_keywords=20):
        """
        爬取网站内容提取关键词
        
        Args:
            domain: 域名
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        keywords = []
        
        try:
            # 构建URL
            if not domain.startswith(('http://', 'https://')):
                url = f"https://{domain}"
            else:
                url = domain
            
            # 发送请求
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10, verify=False)
            response.raise_for_status()
            
            # 解析HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取文本内容
            # 标题
            title = soup.find('title')
            if title:
                keywords.extend(self._extract_words_from_text(title.get_text()))
            
            # meta描述
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                keywords.extend(self._extract_words_from_text(meta_desc['content']))
            
            # 主要内容
            for tag in ['h1', 'h2', 'h3', 'p']:
                elements = soup.find_all(tag)
                for element in elements[:5]:  # 限制数量
                    keywords.extend(self._extract_words_from_text(element.get_text()))
            
            # 统计词频并返回最常见的
            word_counts = Counter(keywords)
            most_common = word_counts.most_common(max_keywords)
            
            return [word for word, count in most_common if len(word) > 2]
            
        except Exception as e:
            print(f"[!] 爬虫错误: {e}")
            return []
    
    def _extract_words_from_text(self, text):
        """
        从文本中提取有效单词（严格排除中文字符）

        Args:
            text: 文本内容

        Returns:
            单词列表
        """
        if not text:
            return []

        import re

        # 清理文本，只保留英文字母、数字和空格
        text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
        words = text.split()

        # 过滤有效单词
        valid_words = []
        for word in words:
            word = word.strip().lower()
            # 严格检查：只包含英文字母，长度3-15，不包含中文字符
            if (3 <= len(word) <= 15 and
                word.isalpha() and
                re.match(r'^[a-zA-Z]+$', word) and  # 只允许英文字母
                not re.search(r'[\u4e00-\u9fff]', word) and  # 排除中文字符
                word not in {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'man', 'way'}):
                valid_words.append(word)

        return valid_words
    
    def _deduplicate_keywords(self, keywords):
        """
        去重关键词（严格过滤中文字符）

        Args:
            keywords: 关键词列表

        Returns:
            去重后的关键词列表
        """
        import re
        unique_keywords = []
        seen = set()

        for keyword in keywords:
            keyword_clean = keyword.strip()
            keyword_lower = keyword_clean.lower()

            # 严格过滤：只保留纯英文字母和数字的关键词
            if (keyword_lower and
                keyword_lower not in seen and
                len(keyword_lower) >= 2 and
                re.match(r'^[a-zA-Z0-9_.-]+$', keyword_clean) and  # 只允许英文、数字和少量符号
                not re.search(r'[\u4e00-\u9fff]', keyword_clean)):  # 严格排除中文字符
                unique_keywords.append(keyword_clean)
                seen.add(keyword_lower)

        return unique_keywords
    
    def _generate_basic_passwords(self, keywords):
        """
        使用基础规则生成密码

        Args:
            keywords: 关键词列表

        Returns:
            密码集合
        """
        passwords = set()
        company_abbrevs = []
        domain_keywords = []

        # 分类关键词
        for keyword in keywords[:15]:  # 增加处理的关键词数量
            # 检查是否是公司缩写（通常是大写字母组合或包含多个大写字母）
            if (len(keyword) >= 2 and  # 降低最小长度要求
                keyword.isalpha() and
                len(keyword) <= 10 and
                (keyword.isupper() or
                 keyword.islower() or
                 keyword.capitalize() == keyword or
                 sum(1 for c in keyword if c.isupper()) >= 2)):  # 包含2个或以上大写字母
                company_abbrevs.append(keyword)
            else:
                domain_keywords.append(keyword)

        # 为域名关键词生成基础密码
        for keyword in domain_keywords:
            variants = self.variant_generator.generate_case_variants(keyword, 5)
            for variant in variants:
                for rule in self.basic_rules:
                    password = rule.format(keyword=variant)
                    if 3 <= len(password) <= 20:
                        passwords.add(password)

        # 为公司缩写生成特殊密码（重点优化）
        for abbrev in company_abbrevs:
            # 生成更多大小写变体
            abbrev_variants = [
                abbrev.upper(),  # 全大写：FC
                abbrev.lower(),  # 全小写：fc
                abbrev.capitalize(),  # 首字母大写：Fc
            ]

            # 如果缩写长度大于2，添加更多变体
            if len(abbrev) > 2:
                abbrev_variants.extend([
                    abbrev[:2].upper() + abbrev[2:].lower(),  # 前两个大写：FCyxxt
                    abbrev[:3].upper() + abbrev[3:].lower() if len(abbrev) > 3 else abbrev,  # 前三个大写
                ])

            # 常见的数字后缀（包括生日格式）
            common_numbers = ['123', '2024', '2025', '2023', '01', '02', '03', '04', '05', '06',
                            '07', '08', '09', '10', '11', '12', '88', '99', '666', '888', '2022']

            # 生日格式数字（8位完整格式）
            birthday_full = [
                '19900101', '19910202', '19920303', '19930404', '19940505', '19950606',
                '19960707', '19970808', '19980909', '19991010', '20000111', '20010212',
                '20020313', '20030414', '20040515', '20050616', '20060717', '20070818',
                '20080919', '20091020', '20101121', '20111222', '19851225', '19881008',
                '19920520', '19950314', '19980618', '20000101', '20050319', '19870925',
                # 添加用户提到的具体例子
                '20050319', '19980520', '19951225', '20001008', '19920618', '20030925'
            ]

            # 生日格式数字（6位短格式：YYMMDD）
            birthday_short = [
                '900101', '910202', '920303', '930404', '940505', '950606',
                '960707', '970808', '980909', '991010', '000111', '010212',
                '020313', '030414', '040515', '050616', '060717', '070818',
                '080919', '091020', '101121', '111222', '851225', '881008',
                '920520', '950314', '980618', '000101', '050319', '870925',
                # 添加用户提到的具体例子
                '050319', '980520', '951225', '001008', '920618', '030925'
            ]

            # 倒序生日格式（DDMMYYYY和DDMMYY）
            birthday_reverse_full = [
                '01011990', '02021991', '03031992', '04041993', '05051994', '06061995',
                '07071996', '08081997', '09091998', '10101999', '11112000', '12122001',
                '13132002', '14142003', '15152004', '16162005', '17172006', '18182007',
                '19192008', '20202009', '21212010', '22222011', '25121985', '08101988',
                '20051992', '14031995', '18061998', '01012000', '19032005', '25091987',
                # 添加用户提到的具体例子
                '19032005', '20051998', '25121995', '08102000', '18061992', '25092003'
            ]

            birthday_reverse_short = [
                '010190', '020291', '030392', '040493', '050594', '060695',
                '070796', '080897', '090998', '101099', '111100', '121201',
                '131302', '141403', '151504', '161605', '171706', '181807',
                '191908', '202009', '212110', '222211', '251285', '081088',
                '200592', '140395', '180698', '010100', '190305', '250987',
                # 添加用户提到的具体例子
                '190305', '200598', '251295', '081000', '180692', '250903'
            ]

            # 合并所有数字格式
            all_numbers = common_numbers + birthday_full + birthday_short + birthday_reverse_full + birthday_reverse_short

            # 常见符号
            symbols = ['@', '#', '!', '$', '%', '&', '*', '_', '-', '.']

            for variant in abbrev_variants:
                # 1. 缩写 + 常见数字
                for num in common_numbers:
                    passwords.add(f"{variant}{num}")

                # 2. 缩写 + 生日格式（完整8位）- 优先包含用户例子
                priority_birthdays_full = ['20050319', '19980520', '19951225', '20001008']
                for birthday in priority_birthdays_full:
                    passwords.add(f"{variant}{birthday}")

                for birthday in birthday_full[:10]:  # 限制数量避免过多
                    passwords.add(f"{variant}{birthday}")

                # 3. 缩写 + 生日格式（短6位）- 优先包含用户例子
                priority_birthdays_short = ['050319', '980520', '951225', '001008']
                for birthday in priority_birthdays_short:
                    passwords.add(f"{variant}{birthday}")

                for birthday in birthday_short[:15]:
                    passwords.add(f"{variant}{birthday}")

                # 4. 缩写 + 倒序生日格式 - 优先包含用户例子
                priority_reverse_full = ['19032005', '20051998', '25121995', '08102000']
                priority_reverse_short = ['190305', '200598', '251295', '081000']

                for birthday in priority_reverse_full:
                    passwords.add(f"{variant}{birthday}")

                for birthday in priority_reverse_short:
                    passwords.add(f"{variant}{birthday}")

                for birthday in birthday_reverse_full[:8]:
                    passwords.add(f"{variant}{birthday}")

                for birthday in birthday_reverse_short[:12]:
                    passwords.add(f"{variant}{birthday}")

                # 5. 缩写 + 符号 + 数字（包括生日）
                for symbol in symbols:
                    # 常见数字
                    for num in common_numbers[:8]:
                        passwords.add(f"{variant}{symbol}{num}")
                    # 生日数字
                    for birthday in birthday_short[:5]:
                        passwords.add(f"{variant}{symbol}{birthday}")

                # 6. 符号 + 缩写 + 数字
                for symbol in ['@', '#', '!']:
                    for num in common_numbers[:5]:
                        passwords.add(f"{symbol}{variant}{num}")
                    # 生日格式
                    for birthday in birthday_short[:3]:
                        passwords.add(f"{symbol}{variant}{birthday}")

                # 7. 缩写 + 常见单词
                for word in ['admin', 'test', 'user', 'pass', 'login']:
                    passwords.add(f"{variant}{word}")
                    passwords.add(f"{variant}@{word}")

        return passwords
    
    def _generate_advanced_passwords(self, keywords):
        """
        使用高级规则生成密码
        
        Args:
            keywords: 关键词列表
            
        Returns:
            密码集合
        """
        passwords = set()
        
        # Leet语变体
        for keyword in keywords[:5]:
            leet_variants = self.variant_generator.generate_leet_variants(keyword, 3)
            for variant in leet_variants:
                passwords.add(variant)
                passwords.add(f"{variant}123")
                passwords.add(f"{variant}!")

        # 生日格式数字（用于高级规则）
        birthday_numbers = [
            '19900101', '19950319', '20000101', '20050616', '19870925', '19921225',
            '900101', '950319', '000101', '050616', '870925', '921225',
            '01011990', '19031995', '01012000', '16062005', '25091987', '25121992',
            '010190', '190395', '010100', '160605', '250987', '251292'
        ]

        # 日期组合（包括生日格式）
        years = ['2024', '2025', '2023', '24', '25']
        months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']

        for keyword in keywords[:5]:
            # 传统年份组合
            for year in years:
                for rule in self.date_rules[:4]:  # 限制规则数量
                    password = rule.format(keyword=keyword, year=year, month='01', day='01')
                    if 3 <= len(password) <= 20:
                        passwords.add(password)

            # 生日格式组合
            for birthday in birthday_numbers[:8]:  # 限制数量
                passwords.add(f"{keyword}{birthday}")
                passwords.add(f"{keyword}@{birthday}")
                passwords.add(f"{keyword}_{birthday}")
                if len(f"{birthday}{keyword}") <= 20:
                    passwords.add(f"{birthday}{keyword}")
        
        # 关键词组合
        if len(keywords) > 1:
            for i in range(min(3, len(keywords))):
                for j in range(i + 1, min(5, len(keywords))):
                    keyword1 = keywords[i]
                    keyword2 = keywords[j]
                    
                    for rule in self.separator_rules[:4]:  # 限制规则数量
                        password = rule.format(keyword1=keyword1, keyword2=keyword2)
                        if 3 <= len(password) <= 20:
                            passwords.add(password)
        
        return passwords
    
    def _write_passwords_to_file(self, passwords):
        """
        将密码写入文件
        
        Args:
            passwords: 密码集合
            
        Returns:
            写入的密码数量
        """
        mode = 'a' if self.append_mode else 'w'

        # 将密码转换为列表并随机打乱，避免固定顺序
        password_list = list(passwords)
        random.shuffle(password_list)
        print(f"网站特征密码列表已随机打乱，提高随机性")

        with open(self.output_file, mode, encoding='utf-8') as f:
            for password in password_list:  # 随机顺序输出
                f.write(f"{password}\n")
        
        return len(passwords)


def generate_site_targeted_dict(domain, output_file="site_targeted_dict.txt", 
                              company_name="", use_crawling=False, 
                              use_advanced=True, max_passwords=10000):
    """
    便捷函数：生成基于网站特征的密码字典
    
    Args:
        domain: 目标域名
        output_file: 输出文件路径
        company_name: 公司名称
        use_crawling: 是否使用网页爬虫
        use_advanced: 是否使用高级规则
        max_passwords: 最大密码数量
        
    Returns:
        生成的密码数量
    """
    generator = SiteTargetedDictBuilder(output_file)
    return generator.generate_from_domain(
        domain, company_name, use_crawling, use_advanced, max_passwords
    )


if __name__ == "__main__":
    # 测试代码
    test_domains = [
        "spaceship.com",
        "github.com",
        "auth.service.example.com"
    ]
    
    for domain in test_domains:
        print(f"\n{'='*50}")
        print(f"测试域名: {domain}")
        print('='*50)
        
        output_file = f"test_{domain.replace('.', '_')}_dict.txt"
        count = generate_site_targeted_dict(
            domain, 
            output_file, 
            company_name="TestCompany",
            use_crawling=False,  # 测试时不使用爬虫
            use_advanced=True,
            max_passwords=100
        )
        
        print(f"生成了 {count} 个密码")
        
        # 显示前几个密码
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                passwords = f.read().strip().split('\n')
                print(f"前10个密码: {passwords[:10]}")
        except Exception as e:
            print(f"读取文件错误: {e}")
