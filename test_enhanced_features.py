#!/usr/bin/env python3
"""
测试增强功能的脚本
"""
import os
import sys
import time
import tempfile

# 添加当前路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from generators.password import PasswordGenerator
from generators.social import SocialEngGenerator
from generators.username import UsernameGenerator
from utils.performance import MemoryManager, get_optimal_process_count

def test_performance_optimization():
    """测试性能优化功能"""
    print("=" * 50)
    print("测试性能优化功能")
    print("=" * 50)
    
    # 测试内存管理器
    memory_manager = MemoryManager()
    usage = memory_manager.get_memory_usage()
    print(f"当前内存使用: {usage['percent']:.1f}%")
    
    ok, msg = memory_manager.check_memory_limit()
    print(f"内存状态: {msg}")
    
    # 测试最优进程数计算
    optimal_processes = get_optimal_process_count()
    print(f"推荐进程数: {optimal_processes}")
    
    # 测试批处理大小计算
    batch_size = memory_manager.get_optimal_batch_size()
    print(f"推荐批处理大小: {batch_size}")

def test_enhanced_password_generator():
    """测试增强的密码生成器"""
    print("\n" + "=" * 50)
    print("测试增强的密码生成器")
    print("=" * 50)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_file = f.name
    
    try:
        generator = PasswordGenerator(temp_file)
        
        # 测试小规模生成
        print("生成小规模密码字典...")
        start_time = time.time()
        count = generator.generate_by_charset("abc", 2, 3, max_repeat=2)
        end_time = time.time()
        
        print(f"生成了 {count} 个密码，耗时 {end_time - start_time:.2f} 秒")
        
        # 读取并显示前几个密码
        with open(temp_file, 'r', encoding='utf-8') as f:
            passwords = f.read().strip().split('\n')
            print(f"前10个密码: {passwords[:10]}")
            
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_enhanced_social_generator():
    """测试增强的社工字典生成器"""
    print("\n" + "=" * 50)
    print("测试增强的社工字典生成器")
    print("=" * 50)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_file = f.name
    
    try:
        generator = SocialEngGenerator(temp_file)
        
        # 测试社工字典生成
        print("生成社工字典...")
        start_time = time.time()
        count = generator.generate_from_profile(
            name="张三",
            birthday="19900101",
            phone="13812345678",
            company="阿里巴巴",
            domain="example.com"
        )
        end_time = time.time()
        
        print(f"生成了 {count} 个社工密码，耗时 {end_time - start_time:.2f} 秒")
        
        # 读取并显示前几个密码
        with open(temp_file, 'r', encoding='utf-8') as f:
            passwords = f.read().strip().split('\n')
            print(f"前20个社工密码:")
            for i, pwd in enumerate(passwords[:20]):
                print(f"  {i+1:2d}. {pwd}")
            
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_enhanced_username_generator():
    """测试增强的用户名生成器"""
    print("\n" + "=" * 50)
    print("测试增强的用户名生成器（14种格式）")
    print("=" * 50)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_file = f.name
    
    try:
        generator = UsernameGenerator(temp_file)
        
        # 测试中文姓名转换
        test_names = ["张三", "李小明", "王建国"]
        
        print("生成用户名字典...")
        start_time = time.time()
        count = generator.generate_from_names(test_names, generate_all_formats=True)
        end_time = time.time()
        
        print(f"生成了 {count} 个用户名，耗时 {end_time - start_time:.2f} 秒")
        
        # 读取并按姓名分组显示
        with open(temp_file, 'r', encoding='utf-8') as f:
            usernames = f.read().strip().split('\n')
            
        print(f"总共生成 {len(usernames)} 个用户名")
        print("前30个用户名:")
        for i, username in enumerate(usernames[:30]):
            print(f"  {i+1:2d}. {username}")
            
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)

def test_chinese_name_formats():
    """专门测试中文姓名的14种格式"""
    print("\n" + "=" * 50)
    print("测试中文姓名14种格式详细输出")
    print("=" * 50)
    
    generator = UsernameGenerator()
    test_name = "张小明"
    
    formats = generator._generate_name_formats(test_name, all_formats=True)
    formats_list = sorted(list(formats))
    
    print(f"姓名 '{test_name}' 的所有格式变形:")
    for i, fmt in enumerate(formats_list, 1):
        print(f"  {i:2d}. {fmt}")
    
    print(f"\n总共生成 {len(formats_list)} 种格式")

def main():
    """主测试函数"""
    print("开始测试增强功能...")
    
    # 测试性能优化
    test_performance_optimization()
    
    # 测试增强的密码生成器
    test_enhanced_password_generator()
    
    # 测试增强的社工字典生成器
    test_enhanced_social_generator()
    
    # 测试增强的用户名生成器
    test_enhanced_username_generator()
    
    # 测试中文姓名格式
    test_chinese_name_formats()
    
    print("\n" + "=" * 50)
    print("所有测试完成！")
    print("=" * 50)

if __name__ == "__main__":
    main()
