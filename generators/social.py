"""
Social engineering dictionary generator module
"""
import itertools
import re
import datetime
import random
from pypinyin import pinyin, Style, lazy_pinyin
from utils.performance import BatchWriter, ProgressTracker

class SocialEngGenerator:
    """社会工程学字典生成器"""

    def __init__(self, output_file="social_dict.txt", append_mode=False, batch_size=10000):
        """
        初始化社工字典生成器

        Args:
            output_file: 输出文件路径
            append_mode: 是否使用追加模式
            batch_size: 批处理大小
        """
        self.output_file = output_file
        self.total_generated = 0

        # 使用批量写入器
        self.batch_writer = BatchWriter(output_file, batch_size, append_mode)

        # 常用组合模式
        self.common_patterns = [
            "{name}{birth}",
            "{name}@{birth}",
            "{name}_{birth}",
            "{name}.{birth}",
            "{name}-{birth}",
            "{name}{birth}!",
            "{birth}{name}",
            "{name}{phone}",
            "{company}{birth}",
            "{domain}{birth}",
        ]

        # 常用后缀
        self.common_suffixes = [
            "123", "666", "888", "000", "111", "123456", "admin", "root",
            "2023", "2024", "2025", "!@#", "abc", "xyz", "qwe"
        ]

        # 特殊符号
        self.special_chars = ["!", "@", "#", "$", "%", "&", "*", "_", ".", "-"]
    
    def generate_from_profile(self, name="", birthday="", phone="", company="", domain="", max_count=None):
        """
        根据个人信息生成社工字典

        Args:
            name: 姓名
            birthday: 生日 (格式: YYYYMMDD 或 MMDD)
            phone: 手机号
            company: 公司名称
            domain: 域名
            max_count: 最大生成数量限制

        Returns:
            生成的密码数量
        """
        passwords = set()
        
        # 处理姓名（中文或英文）
        name_variations = self._get_name_variations(name)
        
        # 处理生日
        birth_variations = self._get_birth_variations(birthday)
        
        # 处理手机号
        phone_variations = self._get_phone_variations(phone)
        
        # 处理公司名
        company_variations = self._get_company_variations(company)
        
        # 处理域名
        domain_variations = self._get_domain_variations(domain)
        
        # 通用特殊符号
        special_chars = ["!", "@", "#", "$", "%", "&", "*"]
        common_suffixes = ["123", "666", "888", "000", "111", "123456", "admin", "root"]
        
        # 组合生成
        # 1. 名称 + 生日
        for name_var in name_variations:
            if name_var:  # 跳过空名称
                passwords.add(name_var)
                
                for birth_var in birth_variations:
                    if birth_var:  # 跳过空生日
                        passwords.add(f"{name_var}{birth_var}")
        
        # 2. 域名 + 特殊字符
        for domain_var in domain_variations:
            if domain_var:  # 跳过空域名
                passwords.add(domain_var)
                
                for char in special_chars:
                    passwords.add(f"{domain_var}{char}")
        
        # 3. 手机号组合
        for phone_var in phone_variations:
            if phone_var:  # 跳过空手机号
                passwords.add(phone_var)
        
        # 4. 公司名 + 数字
        for comp_var in company_variations:
            if comp_var:  # 跳过空公司名
                passwords.add(comp_var)
                for suffix in common_suffixes:
                    passwords.add(f"{comp_var}{suffix}")
        
        # 5. 常见组合模式
        all_variations = [v for v in name_variations if v] + \
                         [v for v in company_variations if v] + \
                         [v for v in domain_variations if v]
                         
        for base in all_variations:
            passwords.add(f"{base}123")
            passwords.add(f"{base}123456")
            passwords.add(f"{base}@123")
            
            # 添加年份 (近10年)
            import datetime
            current_year = datetime.datetime.now().year
            for year in range(current_year - 5, current_year + 3):
                passwords.add(f"{base}{year}")
                passwords.add(f"{base}@{year}")
                
            # 添加常见后缀组合
            for suffix in common_suffixes:
                for char in special_chars:
                    passwords.add(f"{base}{char}{suffix}")
        
        # 写入文件
        password_list = list(passwords)
        print(f"总共生成 {len(password_list)} 个候选密码")

        # 过滤掉包含中文字符的密码
        filtered_passwords = []
        for password in password_list:
            if not any('\u4e00' <= char <= '\u9fff' for char in password):
                filtered_passwords.append(password)
            else:
                print(f"[!] 过滤掉包含中文的密码: {password}")

        # 随机打乱密码列表，避免固定顺序
        random.shuffle(filtered_passwords)
        print(f"密码列表已随机打乱，提高随机性")

        # 应用数量限制
        if max_count and len(filtered_passwords) > max_count:
            filtered_passwords = filtered_passwords[:max_count]
            print(f"应用数量限制，从 {len(passwords)} 个密码中随机选择 {len(filtered_passwords)} 个")
        else:
            if max_count:
                print(f"过滤后剩余 {len(filtered_passwords)} 个密码（少于限制数量 {max_count}）")
            else:
                print(f"过滤后剩余 {len(filtered_passwords)} 个密码")

        # 重新创建BatchWriter以确保状态正确
        self.batch_writer = BatchWriter(
            self.batch_writer.filename,
            self.batch_writer.batch_size,
            self.batch_writer.mode == "a",
            max_count=max_count
        )

        with ProgressTracker(len(filtered_passwords), "写入密码") as tracker:
            for password in filtered_passwords:
                self.batch_writer.add(password)
                tracker.update(1)

        # 完成写入
        final_count = self.batch_writer.close()
        self.total_generated = final_count

        return final_count

    def _generate_advanced_combinations(self, name_vars, birth_vars, phone_vars,
                                      company_vars, domain_vars, max_combinations):
        """
        生成高级组合模式

        Args:
            name_vars: 姓名变形列表
            birth_vars: 生日变形列表
            phone_vars: 手机号变形列表
            company_vars: 公司名变形列表
            domain_vars: 域名变形列表
            max_combinations: 最大组合数

        Returns:
            密码集合
        """
        passwords = set()
        combination_count = 0

        # 高级组合模式
        advanced_patterns = [
            "{name}{birth}", "{name}@{birth}", "{name}_{birth}", "{name}.{birth}",
            "{name}-{birth}", "{birth}{name}", "{name}{birth}!", "{name}{birth}@",
            "{name}{phone}", "{name}@{phone}", "{name}_{phone}",
            "{company}{birth}", "{company}@{birth}", "{company}_{birth}",
            "{domain}{birth}", "{domain}@{birth}", "{domain}_{birth}",
            "{name}{company}", "{name}@{company}", "{name}_{company}",
            "{company}{name}", "{company}@{name}", "{company}_{name}",
            "{name}{domain}", "{domain}{name}",
            "{birth}{company}", "{birth}{domain}",
            "{phone}{birth}", "{birth}{phone}",
        ]

        # 生成所有可能的组合
        for pattern in advanced_patterns:
            if combination_count >= max_combinations:
                break

            for name in name_vars:
                if not name:
                    continue
                for birth in birth_vars:
                    if not birth:
                        continue
                    for phone in phone_vars:
                        if not phone:
                            continue
                        for company in company_vars:
                            if not company:
                                continue
                            for domain in domain_vars:
                                if not domain:
                                    continue

                                # 根据模式生成密码
                                try:
                                    password = pattern.format(
                                        name=name, birth=birth, phone=phone,
                                        company=company, domain=domain
                                    )
                                    if len(password) >= 4:  # 最小长度限制
                                        passwords.add(password)
                                        combination_count += 1

                                        if combination_count >= max_combinations:
                                            return passwords
                                except (KeyError, ValueError):
                                    continue

        return passwords

    def _generate_basic_combinations(self, name_vars, birth_vars, phone_vars,
                                   company_vars, domain_vars):
        """
        生成基础组合模式

        Args:
            name_vars: 姓名变形列表
            birth_vars: 生日变形列表
            phone_vars: 手机号变形列表
            company_vars: 公司名变形列表
            domain_vars: 域名变形列表

        Returns:
            密码集合
        """
        passwords = set()

        # 基础两两组合
        all_vars = [
            (name_vars, "name"),
            (birth_vars, "birth"),
            (phone_vars, "phone"),
            (company_vars, "company"),
            (domain_vars, "domain")
        ]

        for i, (vars1, type1) in enumerate(all_vars):
            for j, (vars2, type2) in enumerate(all_vars):
                if i >= j:  # 避免重复组合
                    continue

                for var1 in vars1:
                    if not var1:
                        continue
                    for var2 in vars2:
                        if not var2:
                            continue

                        # 生成基础组合
                        passwords.add(f"{var1}{var2}")
                        passwords.add(f"{var1}@{var2}")
                        passwords.add(f"{var1}_{var2}")
                        passwords.add(f"{var2}{var1}")

        return passwords

    def _add_common_suffixes(self, base_variations):
        """
        添加常见后缀组合

        Args:
            base_variations: 基础变形列表

        Returns:
            密码集合
        """
        passwords = set()

        for base in base_variations:
            if not base:
                continue

            # 添加数字后缀
            for suffix in self.common_suffixes:
                passwords.add(f"{base}{suffix}")
                passwords.add(f"{base}@{suffix}")
                passwords.add(f"{base}_{suffix}")
                passwords.add(f"{base}.{suffix}")

            # 添加特殊符号后缀
            for char in self.special_chars:
                passwords.add(f"{base}{char}")

                # 符号+数字组合
                for suffix in ["123", "666", "888"]:
                    passwords.add(f"{base}{char}{suffix}")

        return passwords

    def _add_year_combinations(self, base_variations):
        """
        添加年份组合

        Args:
            base_variations: 基础变形列表

        Returns:
            密码集合
        """
        passwords = set()
        current_year = datetime.datetime.now().year

        # 常用年份范围
        years = list(range(current_year - 10, current_year + 3))  # 过去10年到未来2年
        years.extend([1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999])  # 90年代
        years.extend([2000, 2001, 2002, 2003, 2004, 2005])  # 2000年代初

        for base in base_variations:
            if not base:
                continue

            for year in years:
                passwords.add(f"{base}{year}")
                passwords.add(f"{base}@{year}")
                passwords.add(f"{base}_{year}")
                passwords.add(f"{year}{base}")

                # 两位年份
                year_2d = str(year)[2:]
                passwords.add(f"{base}{year_2d}")
                passwords.add(f"{year_2d}{base}")

        return passwords

    def _add_special_combinations(self, base_variations):
        """
        添加特殊符号组合

        Args:
            base_variations: 基础变形列表

        Returns:
            密码集合
        """
        passwords = set()

        # 常见特殊组合
        special_combinations = [
            "!", "@", "#", "$", "%", "&", "*",
            "!@#", "@#$", "#$%", "$%^", "%^&", "^&*",
            "123!", "666!", "888!", "000!",
            "@123", "@666", "@888", "@000"
        ]

        for base in base_variations:
            if not base:
                continue

            for special in special_combinations:
                passwords.add(f"{base}{special}")

                # 反向组合
                if len(special) <= 3:
                    passwords.add(f"{special}{base}")

        return passwords

    def _write_passwords(self, passwords):
        """
        将密码写入文件并处理重复项
        
        Args:
            passwords: 密码列表
        """
        with open(self.output_file, self.mode, encoding="utf-8") as f:
            for password in passwords:
                if password and password not in self.duplicates:  # 跳过空密码
                    f.write(f"{password}\n")
                    self.duplicates.add(password)
        # 切换为追加模式
        self.mode = "a"
    
    def _get_name_variations(self, name):
        """
        获取姓名的各种变形
        
        Args:
            name: 姓名字符串
            
        Returns:
            姓名变形列表
        """
        if not name:
            return [""]
            
        variations = []
        
        # 检查是否为中文
        is_chinese = any('\u4e00' <= char <= '\u9fff' for char in name)
        
        if is_chinese:
            # 获取全拼、首字母和缩写
            full_pinyin = ''.join(lazy_pinyin(name))
            variations.extend([
                full_pinyin,  # 全拼小写
                full_pinyin.capitalize(),  # 首字母大写
                full_pinyin.upper(),  # 全大写
            ])

            # 首字母缩写
            initials = ''.join([p[0] for p in lazy_pinyin(name)])
            variations.extend([
                initials.lower(),
                initials.upper(),
                initials.capitalize()
            ])

            # 获取姓和名的详细变形（支持14种格式）
            if len(name) >= 2:
                surname = name[0]
                firstname = name[1:]

                surname_py = ''.join(lazy_pinyin(surname))
                firstname_py = ''.join(lazy_pinyin(firstname))

                # 14种中文姓名格式
                variations.extend([
                    # 1. 全拼组合
                    f"{surname_py}{firstname_py}",  # 张三 -> zhangsan
                    f"{surname_py.capitalize()}{firstname_py}",  # 张三 -> Zhangsan
                    f"{surname_py}{firstname_py.capitalize()}",  # 张三 -> zhangSan
                    f"{surname_py.capitalize()}{firstname_py.capitalize()}",  # 张三 -> ZhangSan

                    # 2. 姓首字母+名全拼
                    f"{surname_py[0]}{firstname_py}",  # 张三 -> zsan
                    f"{surname_py[0].upper()}{firstname_py}",  # 张三 -> Zsan
                    f"{surname_py[0]}{firstname_py.capitalize()}",  # 张三 -> zSan

                    # 3. 姓全拼+名首字母
                    f"{surname_py}{firstname_py[0]}",  # 张三 -> zhangs
                    f"{surname_py.capitalize()}{firstname_py[0]}",  # 张三 -> Zhangs
                    f"{surname_py}{firstname_py[0].upper()}",  # 张三 -> zhangS

                    # 4. 分隔符组合
                    f"{surname_py}_{firstname_py}",  # 张三 -> zhang_san
                    f"{surname_py}.{firstname_py}",  # 张三 -> zhang.san
                    f"{surname_py}-{firstname_py}",  # 张三 -> zhang-san

                    # 5. 反向组合
                    f"{firstname_py}{surname_py}",  # 张三 -> sanzhang
                ])

                # 处理多字名的情况
                if len(firstname) > 1:
                    for i in range(len(firstname)):
                        char_py = ''.join(lazy_pinyin(firstname[i]))
                        variations.append(f"{surname_py}{char_py}")  # 姓+名中单字
                        variations.append(f"{surname_py[0]}{char_py}")  # 姓首字母+名中单字
        else:
            # 英文名处理
            variations.append(name.lower())
            variations.append(name.upper())
            variations.append(name.capitalize())
            
            # 如果有空格，可能是名和姓
            if ' ' in name:
                parts = name.split()
                # 首字母
                initials = ''.join([p[0] for p in parts])
                variations.append(initials.lower())
                variations.append(initials.upper())
                
                # 常见组合
                if len(parts) >= 2:
                    first, last = parts[0], parts[-1]
                    variations.append(f"{first.lower()}{last.lower()}")
                    variations.append(f"{first[0].lower()}{last.lower()}")
                    variations.append(f"{first.lower()}{last[0].lower()}")
        
        return variations
    
    def _get_birth_variations(self, birthday):
        """
        获取生日的各种变形
        
        Args:
            birthday: 生日字符串 (YYYYMMDD 或 MMDD)
            
        Returns:
            生日变形列表
        """
        if not birthday:
            return [""]
            
        variations = []
        
        # 标准化输入
        birthday = birthday.strip().replace("-", "").replace("/", "").replace(".", "")
        
        if len(birthday) == 8:  # YYYYMMDD
            year = birthday[0:4]
            month = birthday[4:6]
            day = birthday[6:8]
            
            # 完整日期
            variations.append(birthday)
            variations.append(f"{year}{month}{day}")
            
            # 年份变形
            variations.append(year)
            variations.append(year[2:])  # 如 "1990" -> "90"
            
            # 月日变形
            variations.append(f"{month}{day}")
            
            # 常见组合
            variations.append(f"{year[2:]}{month}{day}")  # 如 "900101"
            variations.append(f"{month}{day}{year}")  # 如 "01011990"
            variations.append(f"{month}{day}{year[2:]}")  # 如 "010190"
        
        elif len(birthday) == 4:  # MMDD
            variations.append(birthday)
        
        return variations
    
    def _get_phone_variations(self, phone):
        """
        获取手机号的各种变形
        
        Args:
            phone: 手机号字符串
            
        Returns:
            手机号变形列表
        """
        if not phone:
            return [""]
            
        variations = []
        
        # 标准化输入
        phone = phone.strip().replace("-", "").replace(" ", "")
        
        variations.append(phone)
        
        # 截取部分号码
        if len(phone) >= 8:
            variations.append(phone[-8:])  # 后8位
            variations.append(phone[-6:])  # 后6位
            variations.append(phone[-4:])  # 后4位
        
        return variations
    
    def _get_company_variations(self, company):
        """
        获取公司名称的各种变形
        
        Args:
            company: 公司名称字符串
            
        Returns:
            公司名变形列表
        """
        if not company:
            return [""]
            
        variations = []
        
        # 检查是否为中文
        is_chinese = any('\u4e00' <= char <= '\u9fff' for char in company)
        
        if is_chinese:
            # 获取全拼和首字母
            full_pinyin = ''.join(lazy_pinyin(company))
            variations.append(full_pinyin)  # 全拼小写
            
            # 首字母缩写
            initials = ''.join([p[0] for p in lazy_pinyin(company)])
            variations.append(initials.lower())
            variations.append(initials.upper())
        else:
            # 处理英文公司名
            # 去除常见后缀
            company_lower = company.lower()
            for suffix in [" inc", " corporation", " corp", " co", " company", " ltd"]:
                company_lower = company_lower.replace(suffix, "")
            
            variations.append(company_lower.replace(" ", ""))
            
            # 提取单词首字母
            if " " in company:
                initials = ''.join([word[0] for word in company.split() if word])
                variations.append(initials.lower())
                variations.append(initials.upper())
        
        return variations
    
    def _get_domain_variations(self, domain):
        """
        获取域名的各种变形
        
        Args:
            domain: 域名字符串
            
        Returns:
            域名变形列表
        """
        if not domain:
            return [""]
            
        variations = []
        
        # 标准化输入
        domain = domain.strip().lower()
        
        # 去除协议和www
        for prefix in ["http://", "https://", "www."]:
            domain = domain.replace(prefix, "")
        
        # 处理域名
        variations.append(domain)
        
        # 提取主域名（去除后缀）
        if "." in domain:
            main_domain = domain.split(".")[0]
            variations.append(main_domain)
            
            # 常见域名用户
            for prefix in ["admin", "root", "user", "support"]:
                variations.append(f"{prefix}@{domain}")
                variations.append(f"{prefix}.{domain}")
        
        return variations 