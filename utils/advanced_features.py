#!/usr/bin/env python3
"""
高级功能模块
包含用户名密码交叉组合、高级IP生成、文件处理等功能
"""
import os
import itertools
import ipaddress
from typing import List, Tuple, Generator, Optional
from utils.file_utils import write_to_file, compress_file
from utils.performance import ProgressTracker, BatchWriter


class CrossCombinator:
    """用户名密码交叉组合器"""
    
    def __init__(self):
        self.separators = ['', ':', '@', '_', '-', '.', '|']
        self.formats = [
            '{username}{separator}{password}',
            '{password}{separator}{username}',
            '{username}{separator}{password}{separator}',
            '{separator}{username}{separator}{password}',
            '{username}{password}',
            '{password}{username}'
        ]
    
    def generate_combinations(self, usernames: List[str], passwords: List[str], 
                            output_file: str = None, use_separators: bool = True,
                            max_combinations: int = None) -> Generator[str, None, None]:
        """
        生成用户名密码交叉组合
        
        Args:
            usernames: 用户名列表
            passwords: 密码列表
            output_file: 输出文件路径
            use_separators: 是否使用分隔符
            max_combinations: 最大组合数量限制
            
        Yields:
            组合字符串
        """
        count = 0
        separators = self.separators if use_separators else ['']
        
        with ProgressTracker(f"生成用户名密码组合") as tracker:
            total_combinations = len(usernames) * len(passwords) * len(separators) * len(self.formats)
            if max_combinations:
                total_combinations = min(total_combinations, max_combinations)
            
            tracker.set_total(total_combinations)
            
            batch_writer = BatchWriter(output_file) if output_file else None
            
            try:
                for username in usernames:
                    for password in passwords:
                        for separator in separators:
                            for format_str in self.formats:
                                if max_combinations and count >= max_combinations:
                                    return
                                
                                combination = format_str.format(
                                    username=username,
                                    password=password,
                                    separator=separator
                                )
                                
                                if batch_writer:
                                    batch_writer.write(combination)
                                
                                yield combination
                                count += 1
                                tracker.update(1)
                                
            finally:
                if batch_writer:
                    batch_writer.close()
    
    def generate_smart_combinations(self, usernames: List[str], passwords: List[str],
                                  output_file: str = None) -> Generator[str, None, None]:
        """
        生成智能组合（基于常见模式）
        
        Args:
            usernames: 用户名列表
            passwords: 密码列表
            output_file: 输出文件路径
            
        Yields:
            组合字符串
        """
        # 常见的用户名密码组合模式
        smart_patterns = [
            '{username}:{password}',      # 最常见
            '{username}@{password}',      # 邮箱风格
            '{username}_{password}',      # 下划线分隔
            '{username}-{password}',      # 横线分隔
            '{username}.{password}',      # 点分隔
            '{username}|{password}',      # 管道分隔
            '{username}/{password}',      # 斜杠分隔
            '{password}@{username}',      # 反向邮箱
            '{password}_{username}',      # 反向下划线
        ]
        
        batch_writer = BatchWriter(output_file) if output_file else None
        
        try:
            with ProgressTracker("生成智能组合") as tracker:
                total = len(usernames) * len(passwords) * len(smart_patterns)
                tracker.set_total(total)
                
                for username in usernames:
                    for password in passwords:
                        for pattern in smart_patterns:
                            combination = pattern.format(
                                username=username,
                                password=password
                            )
                            
                            if batch_writer:
                                batch_writer.write(combination)
                            
                            yield combination
                            tracker.update(1)
                            
        finally:
            if batch_writer:
                batch_writer.close()


class AdvancedIPGenerator:
    """高级IP地址生成器"""
    
    def __init__(self):
        self.common_ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 993, 995, 3389, 5432, 3306]
        self.service_ports = {
            'web': [80, 443, 8080, 8443, 8000, 8888],
            'ssh': [22, 2222],
            'ftp': [21, 2121],
            'database': [3306, 5432, 1433, 1521, 27017],
            'mail': [25, 110, 143, 993, 995, 587],
            'dns': [53],
            'rdp': [3389],
            'vnc': [5900, 5901, 5902]
        }
    
    def generate_ip_with_ports(self, cidr: str, ports: List[int] = None,
                              output_file: str = None) -> Generator[str, None, None]:
        """
        生成IP地址和端口组合
        
        Args:
            cidr: CIDR表示法的网络
            ports: 端口列表，默认使用常见端口
            output_file: 输出文件路径
            
        Yields:
            IP:端口组合
        """
        if ports is None:
            ports = self.common_ports
        
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            hosts = list(network.hosts())
            
            batch_writer = BatchWriter(output_file) if output_file else None
            
            try:
                with ProgressTracker(f"生成IP端口组合") as tracker:
                    total = len(hosts) * len(ports)
                    tracker.set_total(total)
                    
                    for ip in hosts:
                        for port in ports:
                            combination = f"{ip}:{port}"
                            
                            if batch_writer:
                                batch_writer.write(combination)
                            
                            yield combination
                            tracker.update(1)
                            
            finally:
                if batch_writer:
                    batch_writer.close()
                    
        except ValueError as e:
            print(f"无效的CIDR表示法: {e}")
    
    def generate_service_targets(self, cidr: str, service: str,
                               output_file: str = None) -> Generator[str, None, None]:
        """
        生成特定服务的目标地址
        
        Args:
            cidr: CIDR表示法的网络
            service: 服务类型
            output_file: 输出文件路径
            
        Yields:
            服务目标地址
        """
        if service not in self.service_ports:
            raise ValueError(f"不支持的服务类型: {service}")
        
        ports = self.service_ports[service]
        yield from self.generate_ip_with_ports(cidr, ports, output_file)
    
    def generate_subnet_scan_list(self, base_network: str, subnet_bits: int = 24,
                                output_file: str = None) -> Generator[str, None, None]:
        """
        生成子网扫描列表
        
        Args:
            base_network: 基础网络（如 "192.168.0.0/16"）
            subnet_bits: 子网位数
            output_file: 输出文件路径
            
        Yields:
            子网地址
        """
        try:
            network = ipaddress.ip_network(base_network, strict=False)
            subnets = list(network.subnets(new_prefix=subnet_bits))
            
            batch_writer = BatchWriter(output_file) if output_file else None
            
            try:
                with ProgressTracker("生成子网列表") as tracker:
                    tracker.set_total(len(subnets))
                    
                    for subnet in subnets:
                        subnet_str = str(subnet)
                        
                        if batch_writer:
                            batch_writer.write(subnet_str)
                        
                        yield subnet_str
                        tracker.update(1)
                        
            finally:
                if batch_writer:
                    batch_writer.close()
                    
        except ValueError as e:
            print(f"无效的网络地址: {e}")


class FileProcessor:
    """文件处理器"""
    
    @staticmethod
    def batch_compress_files(file_list: List[str], remove_originals: bool = False) -> List[str]:
        """
        批量压缩文件
        
        Args:
            file_list: 文件路径列表
            remove_originals: 是否删除原文件
            
        Returns:
            压缩后的文件路径列表
        """
        compressed_files = []
        
        with ProgressTracker("批量压缩文件") as tracker:
            tracker.set_total(len(file_list))
            
            for file_path in file_list:
                if os.path.exists(file_path):
                    compressed_file = compress_file(file_path, remove_original=remove_originals)
                    if compressed_file:
                        compressed_files.append(compressed_file)
                
                tracker.update(1)
        
        return compressed_files
    
    @staticmethod
    def deduplicate_file(input_file: str, output_file: str = None) -> int:
        """
        去重文件内容
        
        Args:
            input_file: 输入文件路径
            output_file: 输出文件路径，默认覆盖原文件
            
        Returns:
            去重后的行数
        """
        if output_file is None:
            output_file = input_file
        
        unique_lines = set()
        
        # 读取所有行并去重
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    unique_lines.add(line)
        
        # 写入去重后的内容
        with open(output_file, 'w', encoding='utf-8') as f:
            for line in sorted(unique_lines):
                f.write(f"{line}\n")
        
        return len(unique_lines)
    
    @staticmethod
    def filter_by_length(input_file: str, min_length: int = 1, max_length: int = 100,
                        output_file: str = None) -> int:
        """
        按长度过滤文件内容
        
        Args:
            input_file: 输入文件路径
            min_length: 最小长度
            max_length: 最大长度
            output_file: 输出文件路径，默认覆盖原文件
            
        Returns:
            过滤后的行数
        """
        if output_file is None:
            output_file = input_file
        
        filtered_lines = []
        
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if min_length <= len(line) <= max_length:
                    filtered_lines.append(line)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            for line in filtered_lines:
                f.write(f"{line}\n")
        
        return len(filtered_lines)


def demo_advanced_features():
    """演示高级功能"""
    print("=" * 50)
    print("高级功能演示")
    print("=" * 50)
    
    # 演示用户名密码组合
    print("\n1. 用户名密码交叉组合:")
    combinator = CrossCombinator()
    usernames = ['admin', 'root', 'user']
    passwords = ['123456', 'password', 'admin']
    
    combinations = list(combinator.generate_smart_combinations(usernames, passwords))
    print(f"生成了 {len(combinations)} 个组合")
    print("示例组合:", combinations[:5])
    
    # 演示IP端口组合
    print("\n2. IP端口组合:")
    ip_gen = AdvancedIPGenerator()
    ip_combinations = list(ip_gen.generate_ip_with_ports("192.168.1.0/29", [80, 443]))
    print(f"生成了 {len(ip_combinations)} 个IP端口组合")
    print("示例组合:", ip_combinations[:5])


if __name__ == "__main__":
    demo_advanced_features()
