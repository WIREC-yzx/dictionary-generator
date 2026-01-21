#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户名类型和数量控制测试脚本
"""

import os
from generators.username import UsernameGenerator

def test_pure_letter_usernames():
    """测试纯字母用户名生成"""
    print("🧪 测试纯字母用户名生成...")
    
    generator = UsernameGenerator("test_pure_usernames.txt")
    
    # 测试从姓名生成纯字母用户名
    names = ["张三", "李四", "王五"]
    count = generator.generate_from_names(names, generate_all_formats=True, max_count=50, username_type="pure")
    
    print(f"  生成数量: {count}")
    
    # 读取生成的用户名
    with open("test_pure_usernames.txt", "r", encoding="utf-8") as f:
        usernames = [line.strip() for line in f if line.strip()]
    
    print(f"  实际数量: {len(usernames)}")
    print(f"  前10个用户名: {usernames[:10]}")
    
    # 检查是否都是纯字母
    non_alpha_count = 0
    for username in usernames:
        clean_username = username.replace('_', '').replace('-', '').replace('.', '').replace('@', '')
        if not clean_username.isalpha():
            non_alpha_count += 1
            print(f"    非纯字母用户名: {username}")
    
    if non_alpha_count == 0:
        print(f"  ✅ 所有用户名都是纯字母格式")
    else:
        print(f"  ❌ 发现 {non_alpha_count} 个非纯字母用户名")
    
    # 清理文件
    if os.path.exists("test_pure_usernames.txt"):
        os.remove("test_pure_usernames.txt")
    
    return non_alpha_count == 0

def test_mixed_letter_number_usernames():
    """测试字母加数字用户名生成"""
    print("🧪 测试字母加数字用户名生成...")
    
    generator = UsernameGenerator("test_mixed_usernames.txt")
    
    # 测试从姓名生成字母加数字用户名
    names = ["张三", "李四"]
    count = generator.generate_from_names(names, generate_all_formats=True, max_count=100, username_type="mixed")
    
    print(f"  生成数量: {count}")
    
    # 读取生成的用户名
    with open("test_mixed_usernames.txt", "r", encoding="utf-8") as f:
        usernames = [line.strip() for line in f if line.strip()]
    
    print(f"  实际数量: {len(usernames)}")
    print(f"  前10个用户名: {usernames[:10]}")
    
    # 检查是否包含数字后缀的用户名
    with_numbers_count = 0
    pure_alpha_count = 0
    
    for username in usernames:
        clean_username = username.replace('_', '').replace('-', '').replace('.', '').replace('@', '')
        if clean_username.isalpha():
            pure_alpha_count += 1
        elif any(char.isdigit() for char in username):
            with_numbers_count += 1
    
    print(f"  纯字母用户名: {pure_alpha_count} 个")
    print(f"  包含数字的用户名: {with_numbers_count} 个")
    
    # 显示一些包含数字的例子
    number_examples = [u for u in usernames if any(char.isdigit() for char in u)][:10]
    print(f"  数字后缀示例: {number_examples}")
    
    # 清理文件
    if os.path.exists("test_mixed_usernames.txt"):
        os.remove("test_mixed_usernames.txt")
    
    return with_numbers_count > 0

def test_common_usernames_types():
    """测试常见用户名的类型选择"""
    print("🧪 测试常见用户名的类型选择...")
    
    # 测试纯字母常见用户名
    generator_pure = UsernameGenerator("test_common_pure.txt")
    count_pure = generator_pure.generate_common_usernames(max_count=50, username_type="pure")
    
    with open("test_common_pure.txt", "r", encoding="utf-8") as f:
        pure_usernames = [line.strip() for line in f if line.strip()]
    
    print(f"  纯字母常见用户名: {len(pure_usernames)} 个")
    print(f"  示例: {pure_usernames[:5]}")
    
    # 测试字母加数字常见用户名
    generator_mixed = UsernameGenerator("test_common_mixed.txt")
    count_mixed = generator_mixed.generate_common_usernames(max_count=100, username_type="mixed")
    
    with open("test_common_mixed.txt", "r", encoding="utf-8") as f:
        mixed_usernames = [line.strip() for line in f if line.strip()]
    
    print(f"  字母加数字常见用户名: {len(mixed_usernames)} 个")
    
    # 找出包含数字的例子
    number_examples = [u for u in mixed_usernames if any(char.isdigit() for char in u)][:10]
    print(f"  数字后缀示例: {number_examples}")
    
    # 清理文件
    for file in ["test_common_pure.txt", "test_common_mixed.txt"]:
        if os.path.exists(file):
            os.remove(file)
    
    return len(number_examples) > 0

def test_exact_count_control():
    """测试精确数量控制"""
    print("🧪 测试精确数量控制...")
    
    test_cases = [
        (50, "纯字母"),
        (1093, "字母加数字"),
        (25, "纯字母"),
        (500, "字母加数字")
    ]
    
    success_count = 0
    
    for target_count, username_type in test_cases:
        print(f"  测试生成 {target_count} 个{username_type}用户名...")
        
        generator = UsernameGenerator(f"test_count_{target_count}.txt")
        actual_count = generator.generate_common_usernames(
            max_count=target_count, 
            username_type="pure" if username_type == "纯字母" else "mixed"
        )
        
        # 读取文件验证实际数量
        with open(f"test_count_{target_count}.txt", "r", encoding="utf-8") as f:
            usernames = [line.strip() for line in f if line.strip()]
        
        file_count = len(usernames)
        
        print(f"    目标数量: {target_count}")
        print(f"    返回数量: {actual_count}")
        print(f"    文件数量: {file_count}")
        
        if file_count == target_count:
            print(f"    ✅ 数量控制准确")
            success_count += 1
        else:
            print(f"    ❌ 数量控制不准确")
        
        # 清理文件
        if os.path.exists(f"test_count_{target_count}.txt"):
            os.remove(f"test_count_{target_count}.txt")
    
    return success_count == len(test_cases)

def main():
    """主测试函数"""
    print("🚀 用户名类型和数量控制功能测试")
    print("=" * 60)
    
    tests = [
        ("纯字母用户名生成", test_pure_letter_usernames),
        ("字母加数字用户名生成", test_mixed_letter_number_usernames),
        ("常见用户名类型选择", test_common_usernames_types),
        ("精确数量控制", test_exact_count_control)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}")
        print("-" * 40)
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} - 通过")
            else:
                print(f"❌ {test_name} - 失败")
        except Exception as e:
            print(f"❌ {test_name} - 错误: {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！用户名类型和数量控制功能完善！")
        print("\n✨ 新增功能:")
        print("  • 纯字母用户名生成（只包含字母）")
        print("  • 字母加数字用户名生成（包含数字后缀）")
        print("  • 精确数量控制（输入多少生成多少）")
        print("  • 支持所有用户名生成模式")
        print("  • GUI界面类型选择和数量输入")
    else:
        print("⚠️  部分测试失败，需要进一步优化")

if __name__ == "__main__":
    main()
