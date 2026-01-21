"""
域名智能解析模块
用于从域名中提取核心关键词，支持多级域名处理
"""
import re
from urllib.parse import urlparse

class DomainParser:
    """域名解析器类"""
    
    def __init__(self):
        """初始化域名解析器"""
        # 常见的子域名前缀，通常不作为关键词
        self.common_subdomains = {
            'www', 'mail', 'ftp', 'admin', 'test', 'dev', 'staging', 'api',
            'cdn', 'static', 'img', 'images', 'js', 'css', 'assets',
            'blog', 'news', 'shop', 'store', 'support', 'help', 'docs',
            'login', 'auth', 'secure', 'ssl', 'vpn', 'proxy', 'gateway',
            'db', 'database', 'cache', 'redis', 'mysql', 'postgres',
            'app', 'mobile', 'web', 'service', 'services', 'micro'
        }
        
        # 常见的无意义词汇
        self.stop_words = {
            'com', 'net', 'org', 'edu', 'gov', 'mil', 'int', 'co', 'uk',
            'cn', 'jp', 'de', 'fr', 'it', 'es', 'ru', 'br', 'in', 'au',
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through'
        }
        
        # 常见TLD列表
        self.common_tlds = {
            'com', 'net', 'org', 'edu', 'gov', 'mil', 'int', 'info', 'biz',
            'co', 'uk', 'cn', 'jp', 'de', 'fr', 'it', 'es', 'ru', 'br', 'in', 'au'
        }
    
    def extract_keywords(self, domain_or_url):
        """
        从域名或URL中提取关键词
        
        Args:
            domain_or_url: 域名或完整URL
            
        Returns:
            关键词列表，按重要性排序
        """
        # 清理输入
        domain = self._clean_domain(domain_or_url)
        if not domain:
            return []
        
        # 简单解析域名
        return self._parse_domain(domain)
    
    def _clean_domain(self, domain_or_url):
        """
        清理域名或URL，提取纯域名
        
        Args:
            domain_or_url: 输入的域名或URL
            
        Returns:
            清理后的域名
        """
        if not domain_or_url:
            return ""
        
        # 移除协议前缀
        if '://' in domain_or_url:
            parsed = urlparse(domain_or_url)
            domain = parsed.netloc or parsed.path
        else:
            domain = domain_or_url
        
        # 移除端口号
        if ':' in domain:
            domain = domain.split(':')[0]
        
        # 移除路径
        if '/' in domain:
            domain = domain.split('/')[0]
        
        # 移除空格和特殊字符
        domain = re.sub(r'[^\w\.-]', '', domain)
        
        return domain.strip().lower()
    
    def _parse_domain(self, domain):
        """
        解析域名提取关键词
        
        Args:
            domain: 清理后的域名
            
        Returns:
            关键词列表
        """
        # 按点分割域名
        parts = domain.split('.')
        
        # 移除TLD
        filtered_parts = []
        for i, part in enumerate(parts):
            # 如果是最后一个或倒数第二个部分，检查是否为TLD
            if i >= len(parts) - 2:
                if part in self.common_tlds:
                    continue
            filtered_parts.append(part)
        
        keywords = []
        
        # 处理每个部分
        for i, part in enumerate(filtered_parts):
            if len(part) <= 2:
                continue
                
            # 主域名（通常是最后一个非TLD部分）权重最高
            is_main_domain = (i == len(filtered_parts) - 1)
            
            # 跳过常见子域名（除非是主域名）
            if not is_main_domain and part in self.common_subdomains:
                continue
                
            # 跳过停用词
            if part in self.stop_words:
                continue
            
            # 分割复合词
            part_keywords = self._split_compound_word(part)
            
            # 主域名的关键词放在前面
            if is_main_domain:
                keywords = part_keywords + keywords
            else:
                keywords.extend(part_keywords)
        
        # 去重并保持顺序
        unique_keywords = []
        seen = set()
        for keyword in keywords:
            if keyword.lower() not in seen and len(keyword) > 1:
                unique_keywords.append(keyword)
                seen.add(keyword.lower())
        
        return unique_keywords
    
    def _split_compound_word(self, word):
        """
        分割复合词
        
        Args:
            word: 单词
            
        Returns:
            分割后的词汇列表
        """
        if not word:
            return []
        
        # 保留原词
        keywords = [word]
        
        # 按常见分隔符分割
        separators = ['-', '_', '.']
        for sep in separators:
            if sep in word:
                parts = word.split(sep)
                for part in parts:
                    if len(part) > 2:
                        keywords.append(part)
        
        # 按驼峰命名分割
        camel_parts = re.findall(r'[A-Z][a-z]*|[a-z]+', word)
        if len(camel_parts) > 1:
            keywords.extend(camel_parts)
        
        # 按数字分割
        alpha_parts = re.findall(r'[a-zA-Z]+', word)
        if len(alpha_parts) > 1:
            keywords.extend(alpha_parts)
        
        # 去重
        unique_keywords = []
        seen = set()
        for keyword in keywords:
            if keyword.lower() not in seen and len(keyword) > 1:
                unique_keywords.append(keyword)
                seen.add(keyword.lower())
        
        return unique_keywords
    
    def get_keyword_variations(self, keyword):
        """
        获取关键词的各种变体
        
        Args:
            keyword: 原始关键词
            
        Returns:
            变体列表
        """
        if not keyword:
            return []
        
        variations = set()
        
        # 原始形式
        variations.add(keyword)
        
        # 大小写变体
        variations.add(keyword.lower())
        variations.add(keyword.upper())
        variations.add(keyword.capitalize())
        
        # 如果是复合词，尝试分割
        if len(keyword) > 4:
            # 驼峰分割
            camel_parts = re.findall(r'[A-Z][a-z]*|[a-z]+', keyword)
            if len(camel_parts) > 1:
                variations.add(''.join(part.lower() for part in camel_parts))
                variations.add(''.join(part.capitalize() for part in camel_parts))
        
        return list(variations)


def extract_domain_keywords(domain_or_url):
    """
    便捷函数：从域名或URL中提取关键词
    
    Args:
        domain_or_url: 域名或URL
        
    Returns:
        关键词列表
    """
    parser = DomainParser()
    return parser.extract_keywords(domain_or_url)


def get_domain_keyword_variations(domain_or_url):
    """
    便捷函数：获取域名关键词的所有变体
    
    Args:
        domain_or_url: 域名或URL
        
    Returns:
        所有关键词变体的列表
    """
    parser = DomainParser()
    keywords = parser.extract_keywords(domain_or_url)
    
    all_variations = []
    for keyword in keywords:
        variations = parser.get_keyword_variations(keyword)
        all_variations.extend(variations)
    
    # 去重
    unique_variations = []
    seen = set()
    for variation in all_variations:
        if variation.lower() not in seen:
            unique_variations.append(variation)
            seen.add(variation.lower())
    
    return unique_variations


if __name__ == "__main__":
    # 测试代码
    test_domains = [
        "spaceship.com",
        "auth.service.spaceship.com",
        "www.github.com",
        "api.example-site.co.uk",
        "admin.testSite123.org",
        "https://secure.payment-gateway.example.com/login"
    ]
    
    parser = DomainParser()
    
    for domain in test_domains:
        print(f"\n域名: {domain}")
        keywords = parser.extract_keywords(domain)
        print(f"关键词: {keywords}")
        
        if keywords:
            print("关键词变体:")
            for keyword in keywords[:2]:  # 只显示前两个关键词的变体
                variations = parser.get_keyword_variations(keyword)
                print(f"  {keyword}: {variations}")
