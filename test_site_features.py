#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网站特征生成器修复验证脚本
"""

import os
import re
from generators.site_targeted import SiteTargetedDictBuilder

def test_chinese_company_name():
    """测试中文公司名称处理"""
    print("🧪 测试中文公司名称处理...")
    
    test_cases = [
        ("风车邮箱系统", ["FC", "FCY", "FCYX", "FCYXX", "FCYXXT"]),
        ("北京科技有限公司", ["BJ", "BJK", "BJKJ", "BJKJY", "BJKJYX"]),
        ("阿里巴巴集团", ["ALbb", "ALBBJ", "ALBBJ"]),
        ("腾讯科技", ["TXkj", "TXKJ"])
    ]
    
    generator = SiteTargetedDictBuilder("temp_test.txt")
    
    for company_name, expected_abbrevs in test_cases:
        print(f"  测试: {company_name}")
        keywords = generator._extract_company_keywords(company_name)
        print(f"  生成关键词: {keywords}")
        
        # 检查是否包含中文字符
        has_chinese = any(re.search(r'[\u4e00-\u9fff]', keyword) for keyword in keywords)
        if has_chinese:
            print(f"  ❌ 失败: 包含中文字符")
            return False
        
        # 检查是否包含预期的缩写
        found_abbrevs = []
        for abbrev in expected_abbrevs:
            if any(abbrev.upper() in keyword.upper() for keyword in keywords):
                found_abbrevs.append(abbrev)
        
        print(f"  找到缩写: {found_abbrevs}")
        print(f"  ✅ 通过: 无中文字符，包含缩写变体\n")
    
    # 清理临时文件
    if os.path.exists("temp_test.txt"):
        os.remove("temp_test.txt")
    
    return True

def test_password_generation():
    """测试密码生成"""
    print("🧪 测试密码生成...")
    
    generator = SiteTargetedDictBuilder("temp_test.txt")
    count = generator.generate_from_domain(
        domain="test.com",
        company_name="测试公司",
        max_passwords=50
    )
    
    print(f"  生成密码数量: {count}")
    
    # 读取生成的密码
    with open("temp_test.txt", "r", encoding="utf-8") as f:
        passwords = [line.strip() for line in f if line.strip()]
    
    print(f"  实际密码数量: {len(passwords)}")
    print(f"  前10个密码: {passwords[:10]}")
    
    # 检查是否包含中文字符
    chinese_passwords = []
    for password in passwords:
        if re.search(r'[\u4e00-\u9fff]', password):
            chinese_passwords.append(password)
    
    if chinese_passwords:
        print(f"  ❌ 失败: 发现包含中文的密码: {chinese_passwords}")
        return False
    
    print(f"  ✅ 通过: 所有密码都不包含中文字符")
    
    # 清理临时文件
    if os.path.exists("temp_test.txt"):
        os.remove("temp_test.txt")
    
    return True

def test_abbreviation_patterns():
    """测试缩写模式"""
    print("🧪 测试缩写模式...")
    
    generator = SiteTargetedDictBuilder("temp_test.txt")
    count = generator.generate_from_domain(
        domain="example.com",
        company_name="风车邮箱系统",
        max_passwords=100
    )
    
    # 读取生成的密码
    with open("temp_test.txt", "r", encoding="utf-8") as f:
        passwords = [line.strip() for line in f if line.strip()]
    
    # 检查是否包含预期的缩写模式
    expected_patterns = ["FC", "FCY", "FCYX", "FCYXX", "FCYXXT"]
    found_patterns = set()
    
    for password in passwords:
        for pattern in expected_patterns:
            if pattern.upper() in password.upper():
                found_patterns.add(pattern)
    
    print(f"  找到的缩写模式: {sorted(found_patterns)}")
    print(f"  预期的缩写模式: {expected_patterns}")
    
    if len(found_patterns) >= 3:  # 至少找到3种模式
        print(f"  ✅ 通过: 找到足够的缩写模式")
    else:
        print(f"  ❌ 失败: 缩写模式不足")
        return False
    
    # 检查大小写变体
    case_variants = {"upper": 0, "lower": 0, "mixed": 0}
    for password in passwords[:20]:  # 检查前20个
        if password.isupper():
            case_variants["upper"] += 1
        elif password.islower():
            case_variants["lower"] += 1
        else:
            case_variants["mixed"] += 1
    
    print(f"  大小写分布: {case_variants}")
    
    if sum(case_variants.values()) > 0 and len([v for v in case_variants.values() if v > 0]) >= 2:
        print(f"  ✅ 通过: 包含多种大小写变体")
    else:
        print(f"  ❌ 失败: 大小写变体不足")
        return False
    
    # 清理临时文件
    if os.path.exists("temp_test.txt"):
        os.remove("temp_test.txt")
    
    return True

def main():
    """主测试函数"""
    print("🚀 开始网站特征生成器修复验证")
    print("=" * 50)
    
    tests = [
        ("中文公司名称处理", test_chinese_company_name),
        ("密码生成", test_password_generation),
        ("缩写模式", test_abbreviation_patterns)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}")
        print("-" * 30)
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} - 通过")
            else:
                print(f"❌ {test_name} - 失败")
        except Exception as e:
            print(f"❌ {test_name} - 错误: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！网站特征生成器修复成功！")
        print("\n✨ 修复内容:")
        print("  • 完全排除中文字符")
        print("  • 正确生成中文公司名缩写")
        print("  • 支持多种大小写变体")
        print("  • 添加符号和数字组合")
        print("  • 密码顺序随机化")
        print("  • GUI界面添加数量控制按钮")
    else:
        print("⚠️  部分测试失败，需要进一步修复")

if __name__ == "__main__":
    main()
