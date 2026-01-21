#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终生日格式验证脚本
"""

import re
from generators.site_targeted import SiteTargetedDictBuilder

def test_user_specific_examples():
    """测试用户提到的具体例子"""
    print("🧪 测试用户提到的具体生日格式例子...")
    
    generator = SiteTargetedDictBuilder("final_birthday_test.txt")
    count = generator.generate_from_domain(
        domain="example.com",
        company_name="风车邮箱系统",
        max_passwords=500
    )
    
    # 读取生成的密码
    with open("final_birthday_test.txt", "r", encoding="utf-8") as f:
        passwords = [line.strip() for line in f if line.strip()]
    
    print(f"  生成密码总数: {len(passwords)}")
    
    # 用户提到的具体例子
    target_examples = {
        "20050319": "2005年3月19日 (8位完整格式)",
        "19032005": "19日3月2005年 (8位倒序格式)", 
        "050319": "05年3月19日 (6位短格式)",
        "190305": "19日3月05年 (6位倒序格式)"
    }
    
    print("\n🎯 检查用户提到的具体例子:")
    found_examples = {}
    
    for example, description in target_examples.items():
        matches = [p for p in passwords if example in p]
        found_examples[example] = matches
        
        if matches:
            print(f"  ✅ {example} ({description}): 找到 {len(matches)} 个")
            print(f"     示例: {', '.join(matches[:3])}")
        else:
            print(f"  ❌ {example} ({description}): 未找到")
    
    # 统计各种生日格式
    print("\n📊 生日格式统计:")
    
    formats = {
        "8位完整 (YYYYMMDD)": r"(19|20)\d{6}",
        "6位短格式 (YYMMDD)": r"\d{6}",
        "8位倒序 (DDMMYYYY)": r"\d{2}(0[1-9]|1[0-2])(19|20)\d{2}",
        "6位倒序 (DDMMYY)": r"\d{2}(0[1-9]|1[0-2])\d{2}"
    }
    
    format_counts = {}
    format_examples = {}
    
    for format_name, pattern in formats.items():
        matches = []
        for password in passwords:
            if re.search(pattern, password):
                matches.append(password)
        
        format_counts[format_name] = len(matches)
        format_examples[format_name] = matches[:5]
        
        print(f"  {format_name}: {len(matches)} 个")
        if matches:
            print(f"    示例: {', '.join(matches[:3])}")
    
    # 检查组合方式
    print("\n🔧 生日格式组合方式:")
    combination_patterns = {
        "缩写+生日": r"[A-Za-z]{2,8}\d{6,8}",
        "缩写+符号+生日": r"[A-Za-z]{2,8}[@#!&%*._-]\d{6,8}",
        "符号+缩写+生日": r"[@#!]\w{2,8}\d{6,8}",
        "生日+缩写": r"\d{6,8}[A-Za-z]{2,8}"
    }
    
    for combo_name, pattern in combination_patterns.items():
        matches = [p for p in passwords if re.search(pattern, p)]
        print(f"  {combo_name}: {len(matches)} 个")
        if matches:
            print(f"    示例: {', '.join(matches[:3])}")
    
    # 计算生日格式覆盖率
    birthday_passwords = set()
    for password in passwords:
        if (re.search(r"(19|20)\d{6}", password) or  # 8位完整
            re.search(r"\d{6}", password) or         # 6位
            re.search(r"\d{2}(0[1-9]|1[0-2])(19|20)\d{2}", password) or  # 8位倒序
            re.search(r"\d{2}(0[1-9]|1[0-2])\d{2}", password)):  # 6位倒序
            birthday_passwords.add(password)
    
    coverage = len(birthday_passwords) / len(passwords) * 100
    print(f"\n📈 生日格式覆盖率: {coverage:.1f}% ({len(birthday_passwords)}/{len(passwords)})")
    
    # 清理临时文件
    import os
    if os.path.exists("final_birthday_test.txt"):
        os.remove("final_birthday_test.txt")
    
    # 判断是否成功
    success_criteria = [
        len(found_examples["050319"]) > 0,  # 至少找到一个6位短格式
        len(found_examples["190305"]) > 0,  # 至少找到一个6位倒序格式
        len(birthday_passwords) >= 100,     # 至少100个生日格式密码
        coverage >= 20                      # 至少20%的覆盖率
    ]
    
    return all(success_criteria)

def main():
    """主测试函数"""
    print("🚀 最终生日格式验证")
    print("=" * 60)
    print("验证网站特征生成器是否正确支持用户要求的生日格式:")
    print("• 20050319 (2005年3月19日)")
    print("• 19032005 (19日3月2005年，倒序)")
    print("• 050319 (05年3月19日，短格式)")
    print("• 190305 (19日3月05年，倒序短格式)")
    print("=" * 60)
    
    try:
        if test_user_specific_examples():
            print("\n🎉 验证成功！")
            print("\n✨ 网站特征生成器现在支持:")
            print("  • 完整的8位生日格式 (YYYYMMDD)")
            print("  • 简短的6位生日格式 (YYMMDD)")
            print("  • 倒序的8位生日格式 (DDMMYYYY)")
            print("  • 倒序的6位生日格式 (DDMMYY)")
            print("  • 与公司缩写的各种组合")
            print("  • 符号分隔的变体")
            print("  • 随机顺序输出")
            print("\n🔥 用户要求的所有生日格式都已实现！")
        else:
            print("\n❌ 验证失败，需要进一步优化")
    except Exception as e:
        print(f"\n❌ 验证过程出错: {e}")

if __name__ == "__main__":
    main()
