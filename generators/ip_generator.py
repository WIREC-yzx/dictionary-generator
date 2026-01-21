#!/usr/bin/env python3
"""
IP地址生成器
支持多种IP地址生成模式和高级功能
"""
import ipaddress
import random
from typing import List, Generator, Optional, Tuple
from utils.performance import ProgressTracker, BatchWriter
from utils.advanced_features import AdvancedIPGenerator


class IPGenerator:
    """IP地址生成器"""
    
    def __init__(self):
        self.advanced_gen = AdvancedIPGenerator()
        
        # 常见的私有网络段
        self.private_networks = [
            "10.0.0.0/8",
            "172.16.0.0/12", 
            "192.168.0.0/16"
        ]
        
        # 常见的公网段（用于测试，实际使用需谨慎）
        self.public_test_networks = [
            "8.8.8.0/24",      # Google DNS
            "1.1.1.0/24",      # Cloudflare DNS
            "208.67.222.0/24", # OpenDNS
        ]
        
        # 特殊用途网络
        self.special_networks = {
            "loopback": "127.0.0.0/8",
            "link_local": "169.254.0.0/16",
            "multicast": "224.0.0.0/4",
            "broadcast": "255.255.255.255/32"
        }
    
    def generate_from_cidr(self, cidr: str, include_network: bool = False,
                          include_broadcast: bool = False, output_file: str = None, max_count: int = None) -> Generator[str, None, None]:
        """
        从CIDR生成IP地址

        Args:
            cidr: CIDR表示法
            include_network: 是否包含网络地址
            include_broadcast: 是否包含广播地址
            output_file: 输出文件路径
            max_count: 最大生成数量

        Yields:
            IP地址字符串
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            
            # 确定要生成的IP列表
            if include_network and include_broadcast:
                ip_list = [str(ip) for ip in network]
            elif include_network:
                ip_list = [str(network.network_address)] + [str(ip) for ip in network.hosts()]
            elif include_broadcast:
                ip_list = [str(ip) for ip in network.hosts()] + [str(network.broadcast_address)]
            else:
                ip_list = [str(ip) for ip in network.hosts()]

            # 应用数量限制
            if max_count and len(ip_list) > max_count:
                import random
                ip_list = random.sample(ip_list, max_count)
                print(f"应用数量限制，从 {len([str(ip) for ip in network.hosts()])} 个IP中随机选择 {max_count} 个")

            batch_writer = BatchWriter(output_file) if output_file else None
            
            try:
                with ProgressTracker(f"生成CIDR {cidr} 的IP地址") as tracker:
                    tracker.set_total(len(ip_list))
                    
                    for ip in ip_list:
                        if batch_writer:
                            batch_writer.write(ip)
                        
                        yield ip
                        tracker.update(1)
                        
            finally:
                if batch_writer:
                    batch_writer.close()
                    
        except ValueError as e:
            print(f"无效的CIDR表示法 {cidr}: {e}")
    
    def generate_random_ips(self, count: int, network_type: str = "private",
                           output_file: str = None) -> Generator[str, None, None]:
        """
        生成随机IP地址
        
        Args:
            count: 生成数量
            network_type: 网络类型 ("private", "public", "any")
            output_file: 输出文件路径
            
        Yields:
            随机IP地址
        """
        batch_writer = BatchWriter(output_file) if output_file else None
        
        try:
            with ProgressTracker(f"生成 {count} 个随机IP地址") as tracker:
                tracker.set_total(count)
                
                for _ in range(count):
                    if network_type == "private":
                        ip = self._generate_random_private_ip()
                    elif network_type == "public":
                        ip = self._generate_random_public_ip()
                    else:  # any
                        ip = self._generate_random_any_ip()
                    
                    if batch_writer:
                        batch_writer.write(ip)
                    
                    yield ip
                    tracker.update(1)
                    
        finally:
            if batch_writer:
                batch_writer.close()
    
    def _generate_random_private_ip(self) -> str:
        """生成随机私有IP地址"""
        network_choice = random.choice(self.private_networks)
        network = ipaddress.ip_network(network_choice)
        hosts = list(network.hosts())
        return str(random.choice(hosts))
    
    def _generate_random_public_ip(self) -> str:
        """生成随机公网IP地址（测试用）"""
        # 避免私有地址段
        while True:
            ip = f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
            try:
                ip_obj = ipaddress.ip_address(ip)
                if not ip_obj.is_private and not ip_obj.is_reserved:
                    return ip
            except ValueError:
                continue
    
    def _generate_random_any_ip(self) -> str:
        """生成任意随机IP地址"""
        return f"{random.randint(1, 254)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
    
    def generate_ip_ranges(self, start_ip: str, end_ip: str,
                          output_file: str = None) -> Generator[str, None, None]:
        """
        生成IP地址范围
        
        Args:
            start_ip: 起始IP地址
            end_ip: 结束IP地址
            output_file: 输出文件路径
            
        Yields:
            范围内的IP地址
        """
        try:
            start = ipaddress.ip_address(start_ip)
            end = ipaddress.ip_address(end_ip)
            
            if start > end:
                start, end = end, start
            
            batch_writer = BatchWriter(output_file) if output_file else None
            
            try:
                # 计算总数
                total = int(end) - int(start) + 1
                
                with ProgressTracker(f"生成IP范围 {start_ip} - {end_ip}") as tracker:
                    tracker.set_total(total)
                    
                    current = start
                    while current <= end:
                        ip_str = str(current)
                        
                        if batch_writer:
                            batch_writer.write(ip_str)
                        
                        yield ip_str
                        current += 1
                        tracker.update(1)
                        
            finally:
                if batch_writer:
                    batch_writer.close()
                    
        except ValueError as e:
            print(f"无效的IP地址: {e}")
    
    def generate_subnet_list(self, base_network: str, subnet_size: int = 24,
                           output_file: str = None) -> Generator[str, None, None]:
        """
        生成子网列表
        
        Args:
            base_network: 基础网络
            subnet_size: 子网大小
            output_file: 输出文件路径
            
        Yields:
            子网地址
        """
        yield from self.advanced_gen.generate_subnet_scan_list(
            base_network, subnet_size, output_file
        )
    
    def generate_with_ports(self, cidr: str, ports: List[int] = None,
                           output_file: str = None) -> Generator[str, None, None]:
        """
        生成IP地址和端口组合
        
        Args:
            cidr: CIDR表示法
            ports: 端口列表
            output_file: 输出文件路径
            
        Yields:
            IP:端口组合
        """
        yield from self.advanced_gen.generate_ip_with_ports(cidr, ports, output_file)
    
    def generate_service_targets(self, cidr: str, service: str,
                               output_file: str = None) -> Generator[str, None, None]:
        """
        生成服务目标地址
        
        Args:
            cidr: CIDR表示法
            service: 服务类型
            output_file: 输出文件路径
            
        Yields:
            服务目标地址
        """
        yield from self.advanced_gen.generate_service_targets(cidr, service, output_file)
    
    def get_network_info(self, cidr: str) -> dict:
        """
        获取网络信息
        
        Args:
            cidr: CIDR表示法
            
        Returns:
            网络信息字典
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            
            return {
                "network": str(network.network_address),
                "broadcast": str(network.broadcast_address),
                "netmask": str(network.netmask),
                "hostmask": str(network.hostmask),
                "num_addresses": network.num_addresses,
                "num_hosts": len(list(network.hosts())),
                "prefix_length": network.prefixlen,
                "is_private": network.is_private,
                "is_multicast": network.is_multicast,
                "is_reserved": network.is_reserved
            }
        except ValueError as e:
            return {"error": str(e)}
    
    def validate_ip(self, ip: str) -> Tuple[bool, str]:
        """
        验证IP地址
        
        Args:
            ip: IP地址字符串
            
        Returns:
            (是否有效, 错误信息)
        """
        try:
            ipaddress.ip_address(ip)
            return True, "有效的IP地址"
        except ValueError as e:
            return False, str(e)
    
    def validate_cidr(self, cidr: str) -> Tuple[bool, str]:
        """
        验证CIDR表示法
        
        Args:
            cidr: CIDR字符串
            
        Returns:
            (是否有效, 错误信息)
        """
        try:
            ipaddress.ip_network(cidr, strict=False)
            return True, "有效的CIDR表示法"
        except ValueError as e:
            return False, str(e)


def demo_ip_generator():
    """演示IP生成器功能"""
    print("=" * 50)
    print("IP生成器演示")
    print("=" * 50)
    
    generator = IPGenerator()
    
    # 演示CIDR生成
    print("\n1. CIDR生成:")
    cidr = "192.168.1.0/29"
    ips = list(generator.generate_from_cidr(cidr))
    print(f"CIDR {cidr} 生成了 {len(ips)} 个IP地址")
    print("IP地址:", ips)
    
    # 演示网络信息
    print(f"\n2. 网络信息:")
    info = generator.get_network_info(cidr)
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    # 演示随机IP生成
    print(f"\n3. 随机私有IP:")
    random_ips = list(generator.generate_random_ips(5, "private"))
    print("随机IP:", random_ips)
    
    # 演示IP端口组合
    print(f"\n4. IP端口组合:")
    ip_ports = list(generator.generate_with_ports("192.168.1.0/30", [80, 443]))
    print(f"生成了 {len(ip_ports)} 个IP端口组合")
    print("示例:", ip_ports[:5])


if __name__ == "__main__":
    demo_ip_generator()
