"""
多来源关键词支持模块
支持从多种来源获取关键词：手动输入、文件读取、网站爬虫、公开字典等
"""
import os
import re
import requests
from bs4 import BeautifulSoup
from collections import Counter
from typing import List, Set, Dict
from urllib.parse import urljoin, urlparse
import time

class KeywordSourceManager:
    """关键词来源管理器"""
    
    def __init__(self):
        """初始化关键词来源管理器"""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # 常见的停用词
        self.stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 
            'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 
            'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 
            'did', 'man', 'way', 'use', 'say', 'she', 'may', 'say', 'her', 'use',
            'an', 'each', 'which', 'do', 'how', 'their', 'if', 'will', 'up', 'other',
            'about', 'out', 'many', 'then', 'them', 'these', 'so', 'some', 'her',
            'would', 'make', 'like', 'into', 'him', 'time', 'has', 'look', 'two',
            'more', 'write', 'go', 'see', 'no', 'way', 'could', 'my', 'than',
            'first', 'been', 'call', 'who', 'oil', 'sit', 'now', 'find', 'long',
            'down', 'day', 'did', 'get', 'come', 'made', 'may', 'part'
        }
    
    def get_keywords_from_manual_input(self, keywords_text: str) -> List[str]:
        """
        从手动输入的文本中提取关键词
        
        Args:
            keywords_text: 关键词文本，可以用逗号、空格、换行分隔
            
        Returns:
            关键词列表
        """
        if not keywords_text:
            return []
        
        # 多种分隔符分割
        keywords = re.split(r'[,，\s\n\r\t]+', keywords_text.strip())
        
        # 清理和过滤
        cleaned_keywords = []
        for keyword in keywords:
            keyword = keyword.strip()
            if (len(keyword) > 1 and 
                keyword.lower() not in self.stop_words and
                re.match(r'^[a-zA-Z0-9_-]+$', keyword)):  # 只允许字母数字下划线横线
                cleaned_keywords.append(keyword)
        
        return cleaned_keywords
    
    def get_keywords_from_file(self, file_path: str) -> List[str]:
        """
        从文件中读取关键词
        
        Args:
            file_path: 文件路径
            
        Returns:
            关键词列表
        """
        if not os.path.exists(file_path):
            return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 根据文件扩展名处理
            if file_path.lower().endswith('.txt'):
                return self.get_keywords_from_manual_input(content)
            elif file_path.lower().endswith(('.csv', '.tsv')):
                return self._parse_csv_keywords(content)
            else:
                # 默认按文本处理
                return self.get_keywords_from_manual_input(content)
                
        except Exception as e:
            print(f"[!] 读取文件失败 {file_path}: {e}")
            return []
    
    def _parse_csv_keywords(self, content: str) -> List[str]:
        """
        解析CSV格式的关键词
        
        Args:
            content: CSV内容
            
        Returns:
            关键词列表
        """
        keywords = []
        lines = content.strip().split('\n')
        
        for line in lines:
            # 简单的CSV解析（假设关键词在第一列）
            parts = line.split(',')
            if parts:
                keyword = parts[0].strip().strip('"\'')
                if len(keyword) > 1:
                    keywords.append(keyword)
        
        return keywords
    
    def crawl_website_keywords(self, url: str, max_keywords: int = 50, 
                             crawl_depth: int = 1) -> List[str]:
        """
        爬取网站内容提取关键词（类似CeWL工具）
        
        Args:
            url: 目标URL
            max_keywords: 最大关键词数量
            crawl_depth: 爬取深度
            
        Returns:
            关键词列表
        """
        keywords = set()
        visited_urls = set()
        urls_to_visit = [url]
        
        for depth in range(crawl_depth):
            if not urls_to_visit:
                break
                
            current_urls = urls_to_visit.copy()
            urls_to_visit.clear()
            
            for current_url in current_urls:
                if current_url in visited_urls:
                    continue
                    
                try:
                    print(f"[+] 爬取: {current_url}")
                    page_keywords, page_links = self._crawl_single_page(current_url)
                    keywords.update(page_keywords)
                    visited_urls.add(current_url)
                    
                    # 如果还有深度，添加新链接
                    if depth < crawl_depth - 1:
                        for link in page_links[:5]:  # 限制每页链接数
                            if link not in visited_urls:
                                urls_to_visit.append(link)
                    
                    # 延迟避免过于频繁的请求
                    time.sleep(1)
                    
                except Exception as e:
                    print(f"[!] 爬取失败 {current_url}: {e}")
                    continue
        
        # 统计词频并返回最常见的
        if keywords:
            # 简单的词频统计
            keyword_list = list(keywords)
            # 按长度和字母顺序排序，优先返回较长的关键词
            keyword_list.sort(key=lambda x: (-len(x), x.lower()))
            return keyword_list[:max_keywords]
        
        return []
    
    def _crawl_single_page(self, url: str) -> tuple:
        """
        爬取单个页面
        
        Args:
            url: 页面URL
            
        Returns:
            (关键词集合, 链接列表)
        """
        response = self.session.get(url, timeout=10, verify=False)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 提取关键词
        keywords = set()
        
        # 从标题提取
        title = soup.find('title')
        if title:
            keywords.update(self._extract_words_from_text(title.get_text()))
        
        # 从meta描述提取
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            keywords.update(self._extract_words_from_text(meta_desc['content']))
        
        # 从标题标签提取
        for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            elements = soup.find_all(tag)
            for element in elements:
                keywords.update(self._extract_words_from_text(element.get_text()))
        
        # 从段落提取（限制数量）
        paragraphs = soup.find_all('p')
        for p in paragraphs[:10]:  # 只处理前10个段落
            keywords.update(self._extract_words_from_text(p.get_text()))
        
        # 提取链接
        links = []
        base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            if href.startswith('/'):
                full_url = urljoin(base_url, href)
            elif href.startswith('http'):
                full_url = href
            else:
                continue
            
            # 只保留同域名的链接
            if urlparse(full_url).netloc == urlparse(url).netloc:
                links.append(full_url)
        
        return keywords, links
    
    def _extract_words_from_text(self, text: str) -> Set[str]:
        """
        从文本中提取有效单词
        
        Args:
            text: 文本内容
            
        Returns:
            单词集合
        """
        if not text:
            return set()
        
        # 清理文本，保留字母数字和基本符号
        text = re.sub(r'[^\w\s-]', ' ', text)
        words = text.split()
        
        valid_words = set()
        for word in words:
            word = word.strip().lower()
            # 过滤条件：长度3-20，包含字母，不是停用词
            if (3 <= len(word) <= 20 and 
                re.search(r'[a-zA-Z]', word) and 
                word not in self.stop_words):
                valid_words.add(word)
        
        return valid_words
    
    def get_keywords_from_rockyou(self, rockyou_path: str = None, 
                                max_keywords: int = 1000) -> List[str]:
        """
        从rockyou.txt等公开字典中提取关键词
        
        Args:
            rockyou_path: rockyou.txt文件路径
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        # 默认路径
        if not rockyou_path:
            possible_paths = [
                'rockyou.txt',
                'dict/rockyou.txt',
                'dictionaries/rockyou.txt',
                '/usr/share/wordlists/rockyou.txt'  # Kali Linux默认路径
            ]
            
            for path in possible_paths:
                if os.path.exists(path):
                    rockyou_path = path
                    break
        
        if not rockyou_path or not os.path.exists(rockyou_path):
            print("[!] 未找到rockyou.txt文件")
            return []
        
        try:
            keywords = []
            with open(rockyou_path, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f):
                    if i >= max_keywords:
                        break
                    
                    password = line.strip()
                    # 提取纯字母部分作为关键词
                    if len(password) >= 4:
                        # 提取字母部分
                        alpha_parts = re.findall(r'[a-zA-Z]{3,}', password)
                        for part in alpha_parts:
                            if (len(part) >= 3 and 
                                part.lower() not in self.stop_words):
                                keywords.append(part.lower())
            
            # 去重并返回
            unique_keywords = list(set(keywords))
            return unique_keywords[:max_keywords]
            
        except Exception as e:
            print(f"[!] 读取rockyou.txt失败: {e}")
            return []
    
    def combine_keywords_from_sources(self, sources: Dict) -> List[str]:
        """
        从多个来源组合关键词
        
        Args:
            sources: 关键词来源字典，格式如：
                {
                    'manual': '手动输入的关键词',
                    'file': '文件路径',
                    'url': '网站URL',
                    'rockyou': 'rockyou.txt路径'
                }
                
        Returns:
            组合后的关键词列表
        """
        all_keywords = set()
        
        # 手动输入
        if 'manual' in sources and sources['manual']:
            manual_keywords = self.get_keywords_from_manual_input(sources['manual'])
            all_keywords.update(manual_keywords)
            print(f"[+] 手动输入关键词: {len(manual_keywords)} 个")
        
        # 文件读取
        if 'file' in sources and sources['file']:
            file_keywords = self.get_keywords_from_file(sources['file'])
            all_keywords.update(file_keywords)
            print(f"[+] 文件关键词: {len(file_keywords)} 个")
        
        # 网站爬虫
        if 'url' in sources and sources['url']:
            crawl_keywords = self.crawl_website_keywords(sources['url'])
            all_keywords.update(crawl_keywords)
            print(f"[+] 爬虫关键词: {len(crawl_keywords)} 个")
        
        # rockyou字典
        if 'rockyou' in sources and sources['rockyou']:
            rockyou_keywords = self.get_keywords_from_rockyou(sources['rockyou'])
            all_keywords.update(rockyou_keywords)
            print(f"[+] rockyou关键词: {len(rockyou_keywords)} 个")
        
        # 转换为列表并去重
        unique_keywords = list(all_keywords)
        print(f"[+] 总关键词数量: {len(unique_keywords)} 个")
        
        return unique_keywords


def get_keywords_from_multiple_sources(sources: Dict) -> List[str]:
    """
    便捷函数：从多个来源获取关键词
    
    Args:
        sources: 关键词来源字典
        
    Returns:
        关键词列表
    """
    manager = KeywordSourceManager()
    return manager.combine_keywords_from_sources(sources)


if __name__ == "__main__":
    # 测试代码
    manager = KeywordSourceManager()
    
    # 测试手动输入
    manual_keywords = manager.get_keywords_from_manual_input("admin, user, password, login, test")
    print(f"手动输入关键词: {manual_keywords}")
    
    # 测试网站爬虫（小心使用，避免过于频繁的请求）
    # crawl_keywords = manager.crawl_website_keywords("https://example.com", max_keywords=10)
    # print(f"爬虫关键词: {crawl_keywords}")
    
    # 测试多来源组合
    sources = {
        'manual': 'github, admin, user, test, demo',
        # 'url': 'https://github.com',
        # 'file': 'keywords.txt',
        # 'rockyou': 'rockyou.txt'
    }
    
    combined_keywords = get_keywords_from_multiple_sources(sources)
    print(f"组合关键词: {combined_keywords}")
