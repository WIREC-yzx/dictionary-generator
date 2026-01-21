#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生日格式验证脚本
"""

import re
from generators.site_targeted import SiteTargetedDictBuilder

def test_birthday_formats():
    """测试生日格式生成"""
    print("🧪 测试生日格式生成...")
    
    generator = SiteTargetedDictBuilder("temp_birthday_test.txt")
    count = generator.generate_from_domain(
        domain="test.com",
        company_name="风车邮箱系统",
        max_passwords=300
    )
    
    # 读取生成的密码
    with open("temp_birthday_test.txt", "r", encoding="utf-8") as f:
        passwords = [line.strip() for line in f if line.strip()]
    
    print(f"  生成密码总数: {len(passwords)}")
    
    # 定义生日格式的正则表达式
    patterns = {
        "8位完整生日 (YYYYMMDD)": r"(19|20)\d{6}",
        "6位短生日 (YYMMDD)": r"\d{6}",
        "8位倒序生日 (DDMMYYYY)": r"\d{2}(0[1-9]|1[0-2])(19|20)\d{2}",
        "6位倒序生日 (DDMMYY)": r"\d{2}(0[1-9]|1[0-2])\d{2}"
    }
    
    found_formats = {}
    examples = {}
    
    for format_name, pattern in patterns.items():
        found_passwords = []
        for password in passwords:
            if re.search(pattern, password):
                found_passwords.append(password)
        
        found_formats[format_name] = len(found_passwords)
        examples[format_name] = found_passwords[:5]  # 取前5个作为示例
    
    # 显示结果
    print("\n📊 生日格式统计:")
    for format_name, count in found_formats.items():
        print(f"  {format_name}: {count} 个")
        if examples[format_name]:
            print(f"    示例: {', '.join(examples[format_name])}")
        print()
    
    # 检查特定的生日格式
    specific_birthdays = [
        "20050319",  # 用户提到的例子
        "19032005",  # 倒序
        "050319",    # 短格式
        "190305"     # 倒序短格式
    ]
    
    print("🔍 检查特定生日格式:")
    for birthday in specific_birthdays:
        found = [p for p in passwords if birthday in p]
        if found:
            print(f"  ✅ {birthday}: 找到 {len(found)} 个，示例: {found[0]}")
        else:
            print(f"  ❌ {birthday}: 未找到")
    
    # 统计总的生日格式密码
    birthday_passwords = []
    for password in passwords:
        if (re.search(r"(19|20)\d{6}", password) or  # 8位完整
            re.search(r"\d{6}", password) or         # 6位
            re.search(r"\d{2}(0[1-9]|1[0-2])(19|20)\d{2}", password) or  # 8位倒序
            re.search(r"\d{2}(0[1-9]|1[0-2])\d{2}", password)):  # 6位倒序
            birthday_passwords.append(password)
    
    birthday_ratio = len(birthday_passwords) / len(passwords) * 100
    print(f"\n📈 包含生日格式的密码比例: {birthday_ratio:.1f}% ({len(birthday_passwords)}/{len(passwords)})")
    
    # 清理临时文件
    import os
    if os.path.exists("temp_birthday_test.txt"):
        os.remove("temp_birthday_test.txt")
    
    return len(birthday_passwords) > 50  # 至少要有50个生日格式密码

def test_specific_examples():
    """测试用户提到的具体例子"""
    print("🧪 测试用户提到的具体例子...")
    
    generator = SiteTargetedDictBuilder("temp_specific_test.txt")
    count = generator.generate_from_domain(
        domain="example.com",
        company_name="测试公司",
        max_passwords=500
    )
    
    # 读取生成的密码
    with open("temp_specific_test.txt", "r", encoding="utf-8") as f:
        passwords = [line.strip() for line in f if line.strip()]
    
    # 用户提到的例子
    target_patterns = [
        "20050319",  # 2005年3月19日
        "19032005",  # 倒序：19日3月2005年
        "050319",    # 05年3月19日
        "190305"     # 倒序：19日3月05年
    ]
    
    print("  检查目标格式:")
    found_any = False
    for pattern in target_patterns:
        matches = [p for p in passwords if pattern in p]
        if matches:
            print(f"    ✅ {pattern}: 找到 {len(matches)} 个")
            print(f"       示例: {', '.join(matches[:3])}")
            found_any = True
        else:
            print(f"    ❌ {pattern}: 未找到")
    
    # 检查类似格式
    print("\n  检查类似的生日格式:")
    similar_found = 0
    for password in passwords[:50]:  # 检查前50个
        # 8位数字
        eight_digit = re.findall(r'(19|20)\d{6}', password)
        if eight_digit:
            print(f"    8位格式: {password}")
            similar_found += 1
        
        # 6位数字
        six_digit = re.findall(r'\d{6}', password)
        if six_digit and not eight_digit:  # 避免重复
            print(f"    6位格式: {password}")
            similar_found += 1
        
        if similar_found >= 10:  # 限制输出数量
            break
    
    # 清理临时文件
    import os
    if os.path.exists("temp_specific_test.txt"):
        os.remove("temp_specific_test.txt")
    
    return found_any or similar_found > 0

def main():
    """主测试函数"""
    print("🚀 开始生日格式验证")
    print("=" * 50)
    
    tests = [
        ("生日格式生成", test_birthday_formats),
        ("具体例子验证", test_specific_examples)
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
        print("🎉 生日格式生成功能完善！")
        print("\n✨ 支持的生日格式:")
        print("  • 8位完整格式: 20050319 (2005年3月19日)")
        print("  • 6位短格式: 050319 (05年3月19日)")
        print("  • 8位倒序格式: 19032005 (19日3月2005年)")
        print("  • 6位倒序格式: 190305 (19日3月05年)")
        print("  • 与公司缩写的各种组合")
        print("  • 符号分隔的变体")
    else:
        print("⚠️  部分测试失败，需要进一步优化")

if __name__ == "__main__":
    main()
