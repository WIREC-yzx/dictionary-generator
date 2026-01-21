"""
字典生成器 - 主程序入口
支持密码字典和用户名字典生成，适用于渗透测试、安全审计等场景
"""
import os
import sys
import argparse
import time
import multiprocessing as mp
from colorama import init, Fore, Style

# 添加当前路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.charset import get_charset
from generators.password import PasswordGenerator
from generators.social import SocialEngGenerator
from generators.username import UsernameGenerator
from generators.site_targeted import SiteTargetedDictBuilder
from utils.ip_utils import generate_ip_range, generate_b_class_ips, generate_c_class_ips
from utils.file_utils import compress_file, merge_files
from config.weak_passwords import get_weak_passwords

# 初始化colorama
init()

# 设置全局变量
VERSION = "1.0.0"
BANNER = f"""
{Fore.CYAN}
 ____  _      _   _                             
|  _ \(_) ___| |_(_) ___  _ __   __ _ _ __ _   _ 
| | | | |/ __| __| |/ _ \| '_ \ / _` | '__| | | |
| |_| | | (__| |_| | (_) | | | | (_| | |  | |_| |
|____/|_|\___|\__|_|\___/|_| |_|\__,_|_|   \__, |
                                          |___/ 
  ___                           _             
 / _ \\\\ ___ _ __   ___ _ __ __ _| |_ ___  _ __
| | | / _ \\\\ '_ \\\\ / _ \\\\ '__/ _` | __/ _ \\\\| '__|
| |_| |  __/ | | |  __/ | | (_| | || (_) | |
 \\\\___/ \\\\___|_| |_|\\\\___|_|  \\\\__,_|\\\\__\\\\___/|_|
                                             
{Fore.WHITE}字典生成器 v{VERSION}
作者: 渗透测试工具箱
{Fore.YELLOW}仅限授权使用，禁止用于非法活动{Style.RESET_ALL}
"""

def print_colored(text, color=Fore.WHITE, bold=False):
    """
    打印彩色文本
    """
    if bold:
        print(f"{color}{Style.BRIGHT}{text}{Style.RESET_ALL}")
    else:
        print(f"{color}{text}{Style.RESET_ALL}")

def parse_arguments():
    """
    解析命令行参数
    """
    parser = argparse.ArgumentParser(description="字典生成器 - 生成密码字典和用户名字典")
    
    # 通用参数
    parser.add_argument("-v", "--version", action="version", version=f"字典生成器 v{VERSION}")
    parser.add_argument("-o", "--output", default="output.txt", help="输出文件路径")
    parser.add_argument("-a", "--append", action="store_true", help="使用追加模式写入文件")
    parser.add_argument("-z", "--gzip", action="store_true", help="压缩输出文件")
    
    # 创建子命令
    subparsers = parser.add_subparsers(dest="command", help="命令")
    
    # 密码字典生成器
    password_parser = subparsers.add_parser("password", help="生成密码字典")
    password_parser.add_argument("-c", "--charset", help="自定义字符集")
    password_parser.add_argument("-d", "--digits", action="store_true", help="包含数字")
    password_parser.add_argument("-l", "--lowercase", action="store_true", help="包含小写字母")
    password_parser.add_argument("-u", "--uppercase", action="store_true", help="包含大写字母")
    password_parser.add_argument("-s", "--special", action="store_true", help="包含特殊字符")
    password_parser.add_argument("-m", "--min", type=int, default=6, help="最小长度")
    password_parser.add_argument("-M", "--max", type=int, default=8, help="最大长度")
    password_parser.add_argument("-r", "--repeat", type=int, help="最大重复次数限制")
    password_parser.add_argument("-p", "--processes", type=int, help="进程数，默认为CPU核心数-1")
    password_parser.add_argument("-t", "--pattern", help="使用模式生成密码，如'p@ss,%^'或高级模式'p@ss{2}[0-9]{2}'")
    password_parser.add_argument("-w", "--weak", action="store_true", help="使用内置弱密码库")
    password_parser.add_argument("--service", help="特定服务的弱密码（mysql, ssh, web, ftp）")
    password_parser.add_argument("--advanced", action="store_true", help="启用高级规则解析")
    password_parser.add_argument("--must-contain", nargs="+", choices=["digit", "lower", "upper", "special"],
                               help="必须包含的字符类型")
    password_parser.add_argument("--exclude", help="排除的字符")
    
    # 社工字典生成器
    social_parser = subparsers.add_parser("social", help="生成社工字典")
    social_parser.add_argument("-n", "--name", help="姓名")
    social_parser.add_argument("-b", "--birthday", help="生日 (格式: YYYYMMDD 或 MMDD)")
    social_parser.add_argument("-p", "--phone", help="手机号")
    social_parser.add_argument("-c", "--company", help="公司名称")
    social_parser.add_argument("-d", "--domain", help="域名")
    
    # 用户名字典生成器
    username_parser = subparsers.add_parser("username", help="生成用户名字典")
    username_parser.add_argument("-n", "--names", help="中文姓名列表，逗号分隔")
    username_parser.add_argument("-f", "--name-file", help="中文姓名文件，一行一个")
    username_parser.add_argument("-s", "--simple", action="store_true", help="仅生成简单格式（不使用所有14种变形）")
    username_parser.add_argument("--network", action="store_true", help="生成网络设备常见用户名")
    username_parser.add_argument("--common", action="store_true", help="生成常见网站用户名（无需输入姓名）")
    username_parser.add_argument("--prefix", help="添加前缀，逗号分隔")
    username_parser.add_argument("--suffix", help="添加后缀，逗号分隔")
    username_parser.add_argument("--type", choices=["pure", "mixed"], default="pure",
                                help="用户名类型：pure(纯字母) 或 mixed(字母加数字)")
    username_parser.add_argument("--count", type=int, help="生成用户名数量（精确控制）")
    
    # 交叉生成
    cross_parser = subparsers.add_parser("cross", help="交叉生成用户名:密码对")
    cross_parser.add_argument("-u", "--usernames", required=True, help="用户名文件路径")
    cross_parser.add_argument("-p", "--passwords", required=True, help="密码文件路径")
    
    # IP生成
    ip_parser = subparsers.add_parser("ip", help="生成IP地址列表")
    ip_parser.add_argument("-c", "--cidr", help="CIDR表示法，如'192.168.1.0/24'")
    ip_parser.add_argument("-b", "--b-class", help="B类网段前缀，如'192.168'")
    ip_parser.add_argument("-C", "--c-class", help="C类网段前缀，如'192.168.1'")

    # 网站特征密码生成器
    site_parser = subparsers.add_parser("site", help="基于网站特征生成密码字典")
    site_parser.add_argument("-d", "--domain", required=True, help="目标域名")
    site_parser.add_argument("-c", "--company", help="公司名称")
    site_parser.add_argument("-k", "--keywords", help="手动输入关键词，逗号分隔")
    site_parser.add_argument("-f", "--keyword-file", help="关键词文件路径")
    site_parser.add_argument("--crawl", action="store_true", help="启用网页爬虫提取关键词")
    site_parser.add_argument("--crawl-depth", type=int, default=1, help="爬虫深度，默认1")
    site_parser.add_argument("--rockyou", help="rockyou.txt文件路径")
    site_parser.add_argument("--advanced", action="store_true", help="启用高级规则（Leet语、翻转等）")
    site_parser.add_argument("--max-passwords", type=int, default=10000, help="最大密码数量")
    site_parser.add_argument("--basic-only", action="store_true", help="仅使用基础规则")

    return parser.parse_args()

def main():
    """
    主函数
    """
    print(BANNER)
    args = parse_arguments()
    
    if not args.command:
        print_colored("错误：请指定要使用的命令。使用 -h 查看帮助。", Fore.RED)
        return
    
    start_time = time.time()
    output_file = args.output
    total_generated = 0
    
    # 密码字典生成
    if args.command == "password":
        if args.weak or args.service:
            # 使用内置弱密码库
            weak_passwords = get_weak_passwords(args.service)
            with open(output_file, "w" if not args.append else "a", encoding="utf-8") as f:
                for password in weak_passwords:
                    f.write(f"{password}\n")
            total_generated = len(weak_passwords)
            print_colored(f"已生成 {total_generated} 个弱密码", Fore.GREEN)
        elif args.pattern:
            # 使用模式生成
            generator = PasswordGenerator(output_file, args.append)
            total_generated = generator.generate_by_pattern(
                args.pattern,
                args.repeat,
                getattr(args, 'advanced', False)
            )
            print_colored(f"已根据模式 '{args.pattern}' 生成 {total_generated} 个密码", Fore.GREEN)
        else:
            # 使用字符集生成
            if not any([args.digits, args.lowercase, args.uppercase, args.special, args.charset]):
                print_colored("警告：未指定任何字符集，将使用数字+小写字母", Fore.YELLOW)
                args.digits = True
                args.lowercase = True
            
            charset = get_charset(
                args.digits,
                args.lowercase,
                args.uppercase,
                args.special,
                args.charset
            )
            
            generator = PasswordGenerator(output_file, args.append)
            total_generated = generator.generate_by_charset(
                charset, 
                args.min, 
                args.max, 
                args.repeat,
                args.processes
            )
            
            print_colored(f"已生成 {total_generated} 个密码", Fore.GREEN)
    
    # 社工字典生成
    elif args.command == "social":
        if not any([args.name, args.birthday, args.phone, args.company, args.domain]):
            print_colored("错误：至少需要一项个人信息", Fore.RED)
            return
            
        generator = SocialEngGenerator(output_file, args.append)
        total_generated = generator.generate_from_profile(
            args.name,
            args.birthday,
            args.phone,
            args.company,
            args.domain
        )
        
        print_colored(f"已生成 {total_generated} 个社工密码", Fore.GREEN)
    
    # 用户名字典生成
    elif args.command == "username":
        generator = UsernameGenerator(output_file, args.append)
        
        if args.common:
            # 生成常见网站用户名
            total_generated = generator.generate_common_usernames(
                max_count=args.count,
                username_type=args.type
            )
            print_colored(f"已生成 {total_generated} 个常见用户名", Fore.GREEN)
        elif args.network:
            # 生成网络设备用户名
            total_generated = generator.generate_network_device_users(
                max_count=args.count,
                username_type=args.type
            )
            print_colored(f"已生成 {total_generated} 个网络设备用户名", Fore.GREEN)
        elif args.names or args.name_file:
            # 从姓名生成
            names = []
            if args.names:
                names.extend(args.names.split(","))
            
            if args.name_file:
                try:
                    with open(args.name_file, "r", encoding="utf-8") as f:
                        names.extend([line.strip() for line in f if line.strip()])
                except Exception as e:
                    print_colored(f"读取姓名文件时出错: {e}", Fore.RED)
            
            total_generated = generator.generate_from_names(
                names,
                not args.simple,
                max_count=args.count,
                username_type=args.type
            )
            
            # 处理前缀后缀
            if args.prefix or args.suffix:
                prefixes = args.prefix.split(",") if args.prefix else None
                suffixes = args.suffix.split(",") if args.suffix else None
                
                # 读取已生成的用户名作为基础
                with open(output_file, "r", encoding="utf-8") as f:
                    bases = [line.strip() for line in f if line.strip()]
                
                # 生成新的前缀后缀组合
                # 先清空文件以避免重复
                open(output_file, "w").close()
                
                additional = generator.generate_with_prefixes_suffixes(bases, prefixes, suffixes)
                total_generated += additional
            
            print_colored(f"已生成 {total_generated} 个用户名", Fore.GREEN)
        else:
            print_colored("错误：请提供姓名、使用 --common 生成常见用户名或使用 --network 参数", Fore.RED)
    
    # 交叉生成
    elif args.command == "cross":
        generator = UsernameGenerator()
        total_generated = generator.generate_cross_product(args.usernames, args.passwords, output_file)
        print_colored(f"已生成 {total_generated} 个用户名:密码对", Fore.GREEN)
    
    # IP生成
    elif args.command == "ip":
        if args.cidr:
            ip_list = generate_ip_range(args.cidr, output_file)
            total_generated = len(ip_list)
            print_colored(f"已生成 {total_generated} 个IP地址", Fore.GREEN)
        elif args.b_class:
            ip_list = generate_b_class_ips(args.b_class, output_file)
            total_generated = len(ip_list)
            print_colored(f"已为B类网段 {args.b_class}.0.0/16 生成 {total_generated} 个IP地址", Fore.GREEN)
        elif args.c_class:
            ip_list = generate_c_class_ips(args.c_class, output_file)
            total_generated = len(ip_list)
            print_colored(f"已为C类网段 {args.c_class}.0/24 生成 {total_generated} 个IP地址", Fore.GREEN)
        else:
            print_colored("错误：请指定CIDR、B类网段或C类网段", Fore.RED)

    # 网站特征密码生成
    elif args.command == "site":
        print_colored(f"开始为域名 {args.domain} 生成网站特征密码字典...", Fore.CYAN)

        generator = SiteTargetedDictBuilder(output_file, args.append)

        # 准备关键词来源
        from utils.keyword_sources import KeywordSourceManager
        keyword_manager = KeywordSourceManager()

        # 收集所有关键词来源
        sources = {}
        if args.keywords:
            sources['manual'] = args.keywords
        if args.keyword_file:
            sources['file'] = args.keyword_file
        if args.crawl:
            sources['url'] = args.domain
        if args.rockyou:
            sources['rockyou'] = args.rockyou

        # 获取额外关键词
        extra_keywords = []
        if sources:
            extra_keywords = keyword_manager.combine_keywords_from_sources(sources)

        # 生成密码字典
        total_generated = generator.generate_from_domain(
            domain=args.domain,
            company_name=args.company or "",
            use_crawling=args.crawl,
            use_advanced=args.advanced and not args.basic_only,
            max_passwords=args.max_passwords
        )

        print_colored(f"已生成 {total_generated} 个网站特征密码", Fore.GREEN)
    
    # 处理压缩
    if args.gzip and total_generated > 0:
        compressed_file = compress_file(output_file, remove_original=True)
        if compressed_file:
            print_colored(f"文件已压缩为: {compressed_file}", Fore.GREEN)
    
    end_time = time.time()
    elapsed = end_time - start_time
    
    print_colored(f"总计生成: {total_generated} 条记录", Fore.CYAN)
    print_colored(f"耗时: {elapsed:.2f} 秒", Fore.CYAN)

if __name__ == "__main__":
    try:
        mp.freeze_support()  # Windows多进程支持
        main()
    except KeyboardInterrupt:
        print_colored("\n用户中断，程序已停止", Fore.YELLOW)
    except Exception as e:
        print_colored(f"发生错误: {e}", Fore.RED) 