"""
Weak passwords configuration
"""

# 常见的弱密码列表
COMMON_WEAK_PASSWORDS = [
    # 顺序和重复类
    "123456", "12345678", "123456789", "111111", "000000", "666666", "888888",
    "abcdef", "abcdefg", "qwerty", "qwertyuiop", "asdfgh", "zxcvbn", 
    "password", "password123", "admin123", "admin888", "123abc",
    
    # 常见默认密码
    "admin", "administrator", "root", "guest", "user", "test", 
    "default", "123", "1234", "12345", "54321", "pass", "passwd",
    
    # 网络设备常见默认密码
    "cisco", "huawei", "router", "switch", "network", "firewall",
    "cisco123", "huawei123", "changeme", "toor", "setup",
    
    # 常见密码组合
    "admin123456", "admin@123", "Admin@123", "P@ssw0rd", "P@55w0rd",
    "welcome", "welcome123", "abc123", "Password1", "Password01",
    "passw0rd", "pa55word", "iloveyou", "sunshine",
    
    # 年份组合
    "123456789", "12345678", "password123", "admin2023", "admin2024",
    "2023", "2024", "qwerty123",
    
    # 特殊符号组合
    "admin@123", "admin#123", "admin_123", "admin.123", "admin-123",
    "admin!@#", "P@ssword", "P@ssw0rd", "P@55w0rd",
    "!QAZ@WSX", "Qwerty123!", "1qaz2wsx", "Aa123456", "Aa12345678",
    "admin@2023", "admin@2024", "Admin@2023", "Admin@2024"
]

# 生成年份相关密码
def generate_year_passwords(years=None):
    """
    生成基于年份的常见密码
    
    Args:
        years: 年份列表，默认为最近几年
        
    Returns:
        基于年份的密码列表
    """
    if years is None:
        import datetime
        current_year = datetime.datetime.now().year
        years = list(range(current_year - 5, current_year + 3))
    
    passwords = []
    bases = ["admin", "root", "password", "pass", "qwerty", "abc", "test", "user"]
    separators = ["", "@", "#", "_", ".", "-", "!"]
    
    for base in bases:
        for year in years:
            # 直接组合
            passwords.append(f"{base}{year}")
            
            # 带分隔符组合
            for sep in separators:
                if sep:  # 跳过空分隔符（已在直接组合中处理）
                    passwords.append(f"{base}{sep}{year}")
                    passwords.append(f"{base.capitalize()}{sep}{year}")
    
    return passwords

# 特定服务弱密码
SERVICE_WEAK_PASSWORDS = {
    # MySQL 数据库
    "mysql": [
        "root", "mysql", "admin", "", "password", "123456",
        "root123", "mysql123", "Admin123", "admin123", "root@123",
        "toor", "mysql@123", "db123", "qwerty", "password123"
    ],
    
    # SSH 服务
    "ssh": [
        "root", "admin", "user", "password", "123456", "admin123",
        "root123", "toor", "raspberry", "ubuntu", "kali", "alpine",
        "password123", "qwerty", "test", "user123", "admin@123"
    ],
    
    # Web 服务
    "web": [
        "admin", "admin123", "administrator", "webadmin", "root", 
        "user", "guest", "password", "123456", "Admin@123",
        "webmaster", "test", "demo", "manager", "weblogic",
        "tomcat", "jenkins", "Password1", "P@ssw0rd"
    ],
    
    # FTP 服务
    "ftp": [
        "anonymous", "", "admin", "ftp", "user", "ftpuser", 
        "admin123", "root", "pass", "password", "123456",
        "ftpadmin", "test", "upload", "download", "ftp@123"
    ]
}

def get_weak_passwords(service=None):
    """
    获取弱密码列表
    
    Args:
        service: 服务类型，None表示返回通用弱密码
        
    Returns:
        弱密码列表
    """
    if service and service.lower() in SERVICE_WEAK_PASSWORDS:
        return SERVICE_WEAK_PASSWORDS[service.lower()]
    
    # 返回通用弱密码列表和基于年份的密码
    all_passwords = COMMON_WEAK_PASSWORDS.copy()
    all_passwords.extend(generate_year_passwords())
    
    # 去重
    return list(set(all_passwords)) 