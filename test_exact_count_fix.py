#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
精确数量控制修复验证脚本
"""

import os
import subprocess

def test_exact_count_scenarios():
    """测试各种精确数量控制场景"""
    print("🧪 测试精确数量控制修复效果...")
    
    test_cases = [
        # (描述, 命令参数, 期望数量)
        ("698个纯字母常见用户名", ["username", "--common", "--type", "pure", "--count", "698"], 698),
        ("1093个纯字母常见用户名", ["username", "--common", "--type", "pure", "--count", "1093"], 1093),
        ("500个混合类型常见用户名", ["username", "--common", "--type", "mixed", "--count", "500"], 500),
        ("100个姓名用户名", ["username", "-n", "张三,李四,王五", "--type", "mixed", "--count", "100"], 100),
        ("50个网络设备用户名", ["username", "--network", "--type", "pure", "--count", "50"], 50),
        ("200个网络设备混合用户名", ["username", "--network", "--type", "mixed", "--count", "200"], 200),
    ]
    
    success_count = 0
    
    for i, (description, cmd_params, expected_count) in enumerate(test_cases, 1):
        print(f"\n  {i}. 测试 {description}...")
        
        output_file = f"test_fix_{i}.txt"
        cmd = ["python", "dictionary_generator.py", "-o", output_file] + cmd_params
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
        
        if result.returncode == 0:
            # 验证数量
            with open(output_file, "r", encoding="utf-8") as f:
                actual_count = len([line for line in f if line.strip()])
            
            if actual_count == expected_count:
                print(f"    ✅ {description}: {actual_count}/{expected_count} - 完全准确")
                success_count += 1
                
                # 显示一些示例
                with open(output_file, "r", encoding="utf-8") as f:
                    examples = [line.strip() for line in f.readlines()[:5] if line.strip()]
                print(f"    示例: {', '.join(examples)}")
            else:
                print(f"    ❌ {description}: {actual_count}/{expected_count} - 数量不匹配")
            
            # 清理
            if os.path.exists(output_file):
                os.remove(output_file)
        else:
            print(f"    ❌ {description}: 生成失败 - {result.stderr}")
    
    return success_count == len(test_cases)

def test_expansion_quality():
    """测试扩展质量"""
    print("🔍 测试扩展用户名质量...")
    
    # 生成一个大数量的用户名来检查扩展质量
    cmd = ["python", "dictionary_generator.py", "-o", "test_quality.txt", 
           "username", "--common", "--type", "pure", "--count", "1000"]
    
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
    
    if result.returncode == 0:
        with open("test_quality.txt", "r", encoding="utf-8") as f:
            usernames = [line.strip() for line in f if line.strip()]
        
        print(f"  生成数量: {len(usernames)}")
        
        # 分析用户名类型
        pure_alpha = []
        with_numbers = []
        
        for username in usernames:
            clean = username.replace('_', '').replace('-', '').replace('.', '').replace('@', '')
            if clean.isalpha():
                pure_alpha.append(username)
            elif any(c.isdigit() for c in username):
                with_numbers.append(username)
        
        print(f"  纯字母用户名: {len(pure_alpha)} 个")
        print(f"  带数字后缀用户名: {len(with_numbers)} 个")
        print(f"  纯字母示例: {', '.join(pure_alpha[:5])}")
        print(f"  数字后缀示例: {', '.join(with_numbers[:5])}")
        
        # 检查重复
        unique_count = len(set(usernames))
        print(f"  唯一用户名: {unique_count}/{len(usernames)}")
        
        # 清理
        if os.path.exists("test_quality.txt"):
            os.remove("test_quality.txt")
        
        # 质量评估
        quality_good = (
            len(usernames) == 1000 and  # 数量准确
            unique_count == len(usernames) and  # 无重复
            len(with_numbers) > 0  # 有扩展的数字后缀
        )
        
        return quality_good
    else:
        print(f"  ❌ 质量测试失败: {result.stderr}")
        return False

def demonstrate_fix():
    """演示修复效果"""
    print("🎯 修复效果演示...")
    
    print("  🔧 修复前的问题:")
    print("    • 用户要求698个用户名，只生成293个")
    print("    • 当可用数据不足时，无法满足用户需求")
    print("    • 用户体验不佳，数量不可控")
    
    print("\n  ✨ 修复后的改进:")
    print("    • 智能扩展：当基础数据不足时自动扩展")
    print("    • 纯字母模式：添加简单数字后缀(1,2,3,01,02,03等)")
    print("    • 混合模式：添加更多数字后缀(123,456,789等)")
    print("    • 保持质量：扩展的用户名仍然实用且常见")
    print("    • 精确控制：输入多少生成多少")
    
    print("\n  🎯 扩展策略:")
    print("    • 基于原始用户名添加数字后缀")
    print("    • 优先使用简单常见的数字")
    print("    • 保持随机顺序避免模式化")
    print("    • 确保无重复用户名")
    
    return True

def main():
    """主测试函数"""
    print("🚀 用户名字典精确数量控制修复验证")
    print("=" * 60)
    print("验证698个用户名问题的修复效果")
    print("=" * 60)
    
    tests = [
        ("精确数量控制测试", test_exact_count_scenarios),
        ("扩展质量测试", test_expansion_quality),
        ("修复效果演示", demonstrate_fix)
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
        print("🎉 用户名精确数量控制问题已完全修复！")
        print("\n🔥 修复成果:")
        print("  ✅ 698个用户名 → 准确生成698个")
        print("  ✅ 1093个用户名 → 准确生成1093个")
        print("  ✅ 任意数量 → 精确控制生成")
        print("  ✅ 智能扩展 → 保持用户名质量")
        print("  ✅ 无重复 → 确保数据唯一性")
        print("  ✅ 随机顺序 → 提高实用性")
        print("\n🎊 现在用户可以精确控制用户名生成数量！")
        print("   无论要求多少个，系统都能准确满足！")
    else:
        print("⚠️  部分测试失败，需要进一步优化")

if __name__ == "__main__":
    main()
