#!/usr/bin/env python3
"""
简化测试脚本 - 测试核心功能
"""
import os
import sys
import tempfile

# 添加当前路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_performance_module():
    """测试性能优化模块"""
    print("=" * 50)
    print("测试性能优化模块")
    print("=" * 50)
    
    try:
        from utils.performance import MemoryManager, get_optimal_process_count, BatchWriter
        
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
        
        # 测试批量写入器
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_file = f.name
        
        try:
            batch_writer = BatchWriter(temp_file, batch_size=5)
            test_data = ["test1", "test2", "test3", "test4", "test5", "test6"]
            
            for item in test_data:
                batch_writer.add(item)
            
            final_count = batch_writer.close()
            print(f"批量写入测试: 写入了 {final_count} 条记录")
            
            # 验证文件内容
            with open(temp_file, 'r', encoding='utf-8') as f:
                content = f.read().strip().split('\n')
                print(f"文件内容: {content}")
                
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
        
        print("✓ 性能优化模块测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 性能优化模块测试失败: {e}")
        return False

def test_charset_module():
    """测试字符集模块"""
    print("\n" + "=" * 50)
    print("测试字符集模块")
    print("=" * 50)
    
    try:
        from utils.charset import (
            CHARSET_MAPPING, ADVANCED_RULE_MAPPING,
            parse_advanced_pattern, parse_bracket_expression, parse_repeat_modifier
        )
        
        # 测试基础字符集
        print("基础字符集:")
        for key, value in list(CHARSET_MAPPING.items())[:3]:
            print(f"  {key}: {value[:10]}...")
        
        # 测试高级规则映射
        print("\n高级规则映射:")
        for key, value in list(ADVANCED_RULE_MAPPING.items())[:3]:
            print(f"  {key}: {value}")
        
        # 测试模式解析
        print("\n模式解析测试:")
        
        # 测试括号表达式
        result = parse_bracket_expression("[a-z]")
        print(f"[a-z] 解析结果: {result[:10]}...")
        
        result = parse_bracket_expression("[^abc]")
        print(f"[^abc] 解析结果: 排除模式，长度 {len(result)}")
        
        # 测试重复修饰符
        result = parse_repeat_modifier("a{3}", 1)
        print(f"a{{3}} 解析结果: {result}")

        result = parse_repeat_modifier("b{2,4}", 1)
        print(f"b{{2,4}} 解析结果: {result}")
        
        # 测试高级模式
        result = parse_advanced_pattern("@{2}%{1}")
        print(f"@{{2}}%{{1}} 解析结果: {result[:5]}...")
        
        print("✓ 字符集模块测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 字符集模块测试失败: {e}")
        return False

def test_password_generator():
    """测试密码生成器（不依赖pypinyin）"""
    print("\n" + "=" * 50)
    print("测试密码生成器")
    print("=" * 50)
    
    try:
        from generators.password import PasswordGenerator
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_file = f.name
        
        try:
            generator = PasswordGenerator(temp_file)
            
            # 测试小规模生成
            print("生成小规模密码字典...")
            count = generator.generate_by_charset("abc", 2, 3, max_repeat=2)
            print(f"生成了 {count} 个密码")
            
            # 读取并显示前几个密码
            with open(temp_file, 'r', encoding='utf-8') as f:
                passwords = f.read().strip().split('\n')
                print(f"前10个密码: {passwords[:10]}")
                
            print("✓ 密码生成器测试通过")
            return True
            
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
                
    except Exception as e:
        print(f"✗ 密码生成器测试失败: {e}")
        return False

def test_username_generator_basic():
    """测试用户名生成器基础功能（不依赖pypinyin）"""
    print("\n" + "=" * 50)
    print("测试用户名生成器基础功能")
    print("=" * 50)
    
    try:
        from generators.username import UsernameGenerator
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_file = f.name
        
        try:
            generator = UsernameGenerator(temp_file)
            
            # 测试英文名字生成
            test_names = ["john", "alice", "bob"]
            
            print("生成英文用户名字典...")
            count = generator.generate_from_names(test_names, generate_all_formats=False)
            print(f"生成了 {count} 个用户名")
            
            # 读取并显示
            with open(temp_file, 'r', encoding='utf-8') as f:
                usernames = f.read().strip().split('\n')
                print(f"生成的用户名: {usernames}")
                
            print("✓ 用户名生成器基础功能测试通过")
            return True
            
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
                
    except Exception as e:
        print(f"✗ 用户名生成器基础功能测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试核心功能...")
    
    results = []
    
    # 测试各个模块
    results.append(test_performance_module())
    results.append(test_charset_module())
    results.append(test_password_generator())
    results.append(test_username_generator_basic())
    
    # 统计结果
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 50)
    print(f"测试完成: {passed}/{total} 个模块通过测试")
    if passed == total:
        print("🎉 所有核心功能测试通过！")
    else:
        print("⚠️  部分功能需要进一步检查")
    print("=" * 50)

if __name__ == "__main__":
    main()
