"""
IP address utilities module
"""
import ipaddress

def generate_ip_range(cidr_notation, output_file=None, max_count=None):
    """
    生成指定CIDR范围内的所有IP地址

    Args:
        cidr_notation: CIDR表示法的IP范围（如 "192.168.1.0/24"）
        output_file: 可选的输出文件路径
        max_count: 最大生成数量

    Returns:
        生成的IP地址列表
    """
    try:
        # 解析CIDR表示法
        network = ipaddress.ip_network(cidr_notation, strict=False)
        
        # 生成所有IP地址
        ip_list = [str(ip) for ip in network.hosts()]

        # 应用数量限制
        if max_count and len(ip_list) > max_count:
            import random
            ip_list = random.sample(ip_list, max_count)
            print(f"应用数量限制，从 {len([str(ip) for ip in network.hosts()])} 个IP中随机选择 {max_count} 个")

        # 写入文件（如果指定）
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                for ip in ip_list:
                    f.write(f"{ip}\n")

        return ip_list
    except ValueError as e:
        print(f"无效的CIDR表示法: {e}")
        return []

def generate_b_class_ips(network_prefix, output_file=None, max_count=None):
    """
    生成B类网络（如 "192.168.0.0/16"）的所有IP地址

    Args:
        network_prefix: 网络前缀（如 "192.168"）
        output_file: 可选的输出文件路径
        max_count: 最大生成数量

    Returns:
        生成的IP地址列表
    """
    return generate_ip_range(f"{network_prefix}.0.0/16", output_file, max_count)

def generate_c_class_ips(network_prefix, output_file=None, max_count=None):
    """
    生成C类网络（如 "192.168.1.0/24"）的所有IP地址

    Args:
        network_prefix: 网络前缀（如 "192.168.1"）
        output_file: 可选的输出文件路径
        max_count: 最大生成数量

    Returns:
        生成的IP地址列表
    """
    return generate_ip_range(f"{network_prefix}.0/24", output_file, max_count)

def generate_ip_port_combinations(ip_list, ports, output_file=None):
    """
    生成IP地址和端口的组合
    
    Args:
        ip_list: IP地址列表或单个IP地址
        ports: 端口列表或单个端口
        output_file: 可选的输出文件路径
        
    Returns:
        生成的IP:端口组合列表
    """
    if isinstance(ip_list, str):
        ip_list = [ip_list]
        
    if isinstance(ports, int):
        ports = [ports]
    
    combinations = []
    
    for ip in ip_list:
        for port in ports:
            combinations.append(f"{ip}:{port}")
    
    # 写入文件（如果指定）
    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            for combo in combinations:
                f.write(f"{combo}\n")
    
    return combinations 