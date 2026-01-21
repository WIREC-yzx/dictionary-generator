"""
Username dictionary generator module
"""
try:
    from pypinyin import pinyin, Style, lazy_pinyin
    HAS_PYPINYIN = True
except ImportError:
    HAS_PYPINYIN = False
    print("警告: pypinyin 未安装，中文姓名处理功能将受限")

import random
from utils.performance import BatchWriter, ProgressTracker

class UsernameGenerator:
    """用户名字典生成器"""

    def __init__(self, output_file="usernames.txt", append_mode=False, batch_size=10000):
        """
        初始化用户名生成器

        Args:
            output_file: 输出文件路径
            append_mode: 是否使用追加模式
            batch_size: 批处理大小
        """
        self.output_file = output_file
        self.total_generated = 0

        # 使用批量写入器
        self.batch_writer = BatchWriter(output_file, batch_size, append_mode)
    
    def generate_from_names(self, names, generate_all_formats=True, max_count=None, username_type="pure"):
        """
        根据中文姓名列表生成用户名

        Args:
            names: 中文姓名列表或单个姓名
            generate_all_formats: 是否生成所有14种格式
            max_count: 最大生成数量限制
            username_type: 用户名类型，"pure"(纯字母) 或 "mixed"(字母加数字)

        Returns:
            生成的用户名数量
        """
        if isinstance(names, str):
            names = [names]
            
        usernames = set()

        for name in names:
            name_formats = self._generate_name_formats(name, generate_all_formats)
            usernames.update(name_formats)

        # 根据类型选择处理用户名
        if username_type == "mixed":
            # 添加数字后缀变体
            usernames_with_numbers = set()
            for username in usernames:
                usernames_with_numbers.add(username)  # 保留原始版本
                # 添加数字后缀
                for suffix in ['123', '2024', '2025', '01', '02', '03', '88', '99', '666', '888', '2022', '2023']:
                    usernames_with_numbers.add(f"{username}{suffix}")
                # 添加年份后缀
                for year in ['1990', '1995', '2000', '2005']:
                    usernames_with_numbers.add(f"{username}{year}")
            usernames = usernames_with_numbers
        
        # 写入文件并应用数量限制
        username_list = list(usernames)
        # 随机打乱用户名列表，避免固定顺序
        random.shuffle(username_list)
        print(f"用户名列表已随机打乱，提高随机性")

        # 如果需要更多用户名，通过添加变体来扩展
        if max_count and len(username_list) < max_count:
            print(f"基础用户名数量 {len(username_list)} 少于要求的 {max_count} 个，正在扩展...")

            # 获取原始姓名格式（不含数字后缀的）
            original_formats = set()
            for name in names:
                original_formats.update(self._generate_name_formats(name, generate_all_formats))

            original_list = list(original_formats)

            # 扩展策略
            while len(username_list) < max_count and original_list:
                for base in original_list:
                    if len(username_list) >= max_count:
                        break

                    if username_type == "pure":
                        # 纯字母模式：添加简单数字
                        for suffix in ['1', '2', '3', '01', '02', '03', '11', '22', '33']:
                            if len(username_list) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in username_list:
                                username_list.append(new_username)
                    else:
                        # 混合模式：添加更多数字后缀
                        for suffix in ['123', '456', '789', '2026', '2027', '2028', '111', '222', '333']:
                            if len(username_list) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in username_list:
                                username_list.append(new_username)
                break  # 避免无限循环

            # 再次随机打乱扩展后的列表
            random.shuffle(username_list)
            print(f"扩展完成，最终生成 {len(username_list)} 个用户名")

        if max_count and len(username_list) > max_count:
            username_list = username_list[:max_count]
            print(f"应用数量限制，最终生成 {len(username_list)} 个用户名")
        else:
            print(f"总共生成 {len(username_list)} 个用户名")

        # 重新创建BatchWriter以确保状态正确
        self.batch_writer = BatchWriter(
            self.batch_writer.filename,
            self.batch_writer.batch_size,
            self.batch_writer.mode == "a",
            max_count=max_count
        )

        with ProgressTracker(len(username_list), "写入用户名") as tracker:
            for username in username_list:
                self.batch_writer.add(username)
                tracker.update(1)

        # 完成写入
        final_count = self.batch_writer.close()
        self.total_generated = final_count

        return final_count
    
    def generate_with_prefixes_suffixes(self, bases, prefixes=None, suffixes=None):
        """
        使用前缀和后缀生成用户名
        
        Args:
            bases: 基本用户名列表或单个用户名
            prefixes: 前缀列表
            suffixes: 后缀列表
            
        Returns:
            生成的用户名数量
        """
        if isinstance(bases, str):
            bases = [bases]
            
        if prefixes is None:
            prefixes = [""]
        elif isinstance(prefixes, str):
            prefixes = [prefixes]
            
        if suffixes is None:
            suffixes = [""]
        elif isinstance(suffixes, str):
            suffixes = [suffixes]
        
        usernames = set()
        
        # 生成所有组合
        for base in bases:
            if not base:  # 跳过空基础名
                continue
                
            for prefix in prefixes:
                for suffix in suffixes:
                    if prefix or suffix:  # 至少有前缀或后缀
                        username = f"{prefix}{base}{suffix}"
                        usernames.add(username)
        
        # 写入文件
        username_list = list(usernames)
        # 随机打乱用户名列表，避免固定顺序
        random.shuffle(username_list)
        print(f"前缀后缀用户名列表已随机打乱，提高随机性")

        with ProgressTracker(len(username_list), "写入前缀后缀用户名") as tracker:
            for username in username_list:
                self.batch_writer.add(username)
                tracker.update(1)

        # 完成写入
        final_count = self.batch_writer.close()
        self.total_generated += final_count

        return final_count
    
    def generate_common_usernames(self, max_count=None, username_type="pure"):
        """
        生成常见的网站登录用户名（无需输入姓名）

        Args:
            max_count: 最大生成数量限制
            username_type: 用户名类型，"pure"(纯字母) 或 "mixed"(字母加数字)

        Returns:
            生成的用户名数量
        """
        usernames = set()

        # 1. 管理员类用户名
        admin_users = [
            "admin", "administrator", "root", "superadmin", "supervisor",
            "manager", "owner", "master", "boss", "chief", "director",
            "webmaster", "siteadmin", "dbadmin", "sysadmin", "netadmin"
        ]
        usernames.update(admin_users)

        # 2. 系统服务类用户名
        service_users = [
            "system", "service", "daemon", "www", "apache", "nginx",
            "mysql", "postgres", "redis", "mongodb", "oracle",
            "ftp", "mail", "email", "smtp", "pop3", "imap"
        ]
        usernames.update(service_users)

        # 3. 通用用户名
        common_users = [
            "user", "guest", "test", "demo", "sample", "example",
            "public", "anonymous", "visitor", "member", "client",
            "customer", "support", "helpdesk", "info", "contact"
        ]
        usernames.update(common_users)

        # 4. 常见英文名字
        english_names = [
            "john", "jane", "mike", "mary", "david", "sarah", "chris", "lisa",
            "tom", "anna", "bob", "emma", "alex", "kate", "jack", "lucy",
            "peter", "helen", "paul", "susan", "mark", "nancy", "steve", "amy"
        ]
        usernames.update(english_names)

        # 5. 常见中文拼音名字
        chinese_names = [
            "zhang", "wang", "li", "zhao", "chen", "liu", "yang", "huang",
            "wu", "zhou", "xu", "sun", "ma", "zhu", "hu", "guo", "he", "lin",
            "zhangsan", "lisi", "wangwu", "zhaoliu", "chenqi", "yangba",
            "xiaoming", "xiaohong", "xiaogang", "xiaoli", "xiaofang", "xiaoyu"
        ]
        usernames.update(chinese_names)

        # 6. 职位相关用户名
        job_titles = [
            "ceo", "cto", "cfo", "hr", "sales", "marketing", "finance",
            "developer", "programmer", "designer", "analyst", "engineer",
            "secretary", "assistant", "clerk", "operator", "technician"
        ]
        usernames.update(job_titles)

        # 7. 部门相关用户名
        departments = [
            "it", "tech", "dev", "ops", "qa", "pm", "ui", "ux",
            "accounting", "legal", "research", "production", "logistics"
        ]
        usernames.update(departments)

        # 8. 数字组合用户名
        number_users = []
        for base in ["user", "admin", "test", "guest", "demo", "temp", "new"]:
            for i in range(1, 101):  # 1-100
                number_users.append(f"{base}{i}")
                if i <= 20:  # 只为前20个添加零填充格式
                    number_users.append(f"{base}{i:02d}")  # 01-20
        usernames.update(number_users)

        # 9. 年份组合用户名
        years = ["2020", "2021", "2022", "2023", "2024", "2025"]
        for base in ["admin", "user", "test", "guest", "demo", "temp"]:
            for year in years:
                usernames.add(f"{base}{year}")

        # 10. 更多英文名变体
        more_names = [
          "james", "robert", "william", "richard", "charles", "joseph", "thomas", "daniel",
          "matthew", "anthony", "donald", "steven", "andrew", "joshua", "kenneth", "kevin",
          "brian", "george", "edward", "ronald", "timothy", "jason", "jeffrey", "ryan",
          "jacob", "gary", "nicholas", "eric", "jonathan", "stephen", "larry", "justin",
          "scott", "brandon", "benjamin", "samuel", "gregory", "frank", "raymond", "alexander",
          "patrick", "jack", "dennis", "jerry", "tyler", "aaron", "jose", "henry",
          "adam", "douglas", "nathan", "peter", "zachary", "kyle", "noah", "alan",
          "ethan", "jeremy", "lionel", "angel", "mason", "evan", "sean", "hunter"
        ]
        usernames.update(more_names)

        # 11. 更多中文拼音变体
        more_chinese = [
            "zhangwei", "wangfang", "liming", "zhaojun", "chenhao", "liuyang", "yangmei", "huanglin",
            "wujun", "zhouxin", "xufei", "sunhao", "majun", "zhulei", "huxin", "guowei",
            "heping", "linmei", "wangbin", "ligang", "zhanghui", "chenjie", "yangfei", "liubin",
            "zhaoming", "wangxin", "lihui", "chenfei", "yangbin", "liujun", "zhaohui", "wangfei"
        ]
        usernames.update(more_chinese)

        # 12. 常见缩写和更多变体
        abbreviations = [
            "adm", "usr", "sys", "dev", "ops", "mgr", "sup", "tech",
            "sa", "dba", "pm", "qa", "ui", "ux", "hr", "ceo", "cto",
            "cfo", "coo", "vp", "dir", "lead", "head", "chief", "senior",
            "junior", "intern", "temp", "part", "full", "staff", "team"
        ]
        usernames.update(abbreviations)

        # 13. 特殊字符组合
        special_combos = []
        for base in ["admin", "user", "test"]:
            special_combos.extend([
                f"{base}_", f"_{base}", f"{base}-", f"-{base}",
                f"{base}.", f".{base}", f"{base}@", f"@{base}"
            ])
        usernames.update(special_combos)

        # 14. 更多服务和应用名
        services = [
            "jenkins", "gitlab", "github", "docker", "kubernetes", "ansible",
            "terraform", "vagrant", "puppet", "chef", "nagios", "zabbix",
            "grafana", "prometheus", "elasticsearch", "kibana", "logstash",
            "splunk", "jira", "confluence", "bamboo", "bitbucket", "sonar"
        ]
        usernames.update(services)

        # 根据类型选择处理用户名
        if username_type == "mixed":
            # 为纯字母用户名添加数字后缀
            usernames_with_numbers = set()

            # 保留原始纯字母版本
            usernames_with_numbers.update(usernames)

            # 为基础用户名添加数字后缀
            base_usernames = ["admin", "user", "test", "guest", "demo", "root", "manager", "support"]
            for base in base_usernames:
                if base in usernames:
                    # 添加常见数字后缀
                    for suffix in ['123', '2024', '2025', '01', '02', '03', '88', '99', '666', '888', '2022', '2023']:
                        usernames_with_numbers.add(f"{base}{suffix}")
                    # 添加年份后缀
                    for year in ['1990', '1995', '2000', '2005', '2010', '2015', '2020']:
                        usernames_with_numbers.add(f"{base}{year}")

            # 为英文名添加数字后缀
            english_bases = ["john", "jane", "mike", "mary", "david", "sarah", "chris", "lisa", "tom", "anna"]
            for base in english_bases:
                if base in usernames:
                    for suffix in ['123', '2024', '01', '88', '99']:
                        usernames_with_numbers.add(f"{base}{suffix}")

            usernames = usernames_with_numbers
        elif username_type == "pure":
            # 纯字母模式：移除已有的数字组合
            pure_usernames = set()
            for username in usernames:
                # 只保留纯字母的用户名
                if username.replace('_', '').replace('-', '').replace('.', '').replace('@', '').isalpha():
                    pure_usernames.add(username)
            usernames = pure_usernames

        # 转换为列表并随机打乱，避免固定顺序
        username_list = list(usernames)
        random.shuffle(username_list)
        print(f"用户名列表已随机打乱，提高随机性")

        # 如果需要更多用户名，通过添加变体来扩展
        if max_count and len(username_list) < max_count:
            print(f"基础用户名数量 {len(username_list)} 少于要求的 {max_count} 个，正在扩展...")

            # 保存原始用户名
            original_usernames = username_list.copy()

            # 扩展策略
            if username_type == "pure":
                # 纯字母模式：添加数字后缀但保持字母为主
                base_usernames = original_usernames.copy()
                while len(username_list) < max_count and base_usernames:
                    for base in base_usernames:
                        if len(username_list) >= max_count:
                            break
                        # 添加简单数字后缀
                        for suffix in ['1', '2', '3', '01', '02', '03']:
                            if len(username_list) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in username_list:
                                username_list.append(new_username)

                    # 如果还不够，添加年份后缀
                    if len(username_list) < max_count:
                        for base in base_usernames:
                            if len(username_list) >= max_count:
                                break
                            for year in ['2024', '2025', '2023', '2022']:
                                if len(username_list) >= max_count:
                                    break
                                new_username = f"{base}{year}"
                                if new_username not in username_list:
                                    username_list.append(new_username)
                    break  # 避免无限循环
            else:
                # 混合模式：已经包含数字后缀，可以添加更多变体
                base_usernames = original_usernames.copy()
                while len(username_list) < max_count and base_usernames:
                    for base in base_usernames:
                        if len(username_list) >= max_count:
                            break
                        # 添加更多数字后缀
                        for suffix in ['123', '456', '789', '000', '111', '222']:
                            if len(username_list) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in username_list:
                                username_list.append(new_username)
                    break  # 避免无限循环

            # 再次随机打乱扩展后的列表
            random.shuffle(username_list)
            print(f"扩展完成，最终生成 {len(username_list)} 个用户名")

        if max_count and len(username_list) > max_count:
            username_list = username_list[:max_count]
            print(f"应用数量限制，从扩展后的用户名中随机选择 {len(username_list)} 个")
        else:
            print(f"总共生成 {len(username_list)} 个常见用户名")

        # 重新创建BatchWriter以确保状态正确
        self.batch_writer = BatchWriter(
            self.batch_writer.filename,
            self.batch_writer.batch_size,
            self.batch_writer.mode == "a",
            max_count=max_count
        )

        with ProgressTracker(len(username_list), "写入用户名") as tracker:
            for username in username_list:
                self.batch_writer.add(username)
                tracker.update(1)

        # 完成写入
        final_count = self.batch_writer.close()
        self.total_generated = final_count

        return final_count

    def generate_network_device_users(self, max_count=None, username_type="pure"):
        """
        生成网络设备常见用户名

        Args:
            max_count: 最大生成数量限制
            username_type: 用户名类型，"pure"(纯字母) 或 "mixed"(字母加数字)

        Returns:
            生成的用户名数量
        """
        usernames = [
            # 通用管理员
            "admin", "administrator", "root", "superadmin", "supervisor",
            # 网络设备厂商默认
            "cisco", "huawei", "juniper", "fortinet", "netgear",
            "netadmin", "sysadmin", "system", "guest", "user",
            # 服务用户
            "service", "support", "helpdesk", "tech",
            # 常见缩写
            "adm", "usr", "su", "sys",
            # 其他
            "ubnt", "nagios", "monitor", "backup", "test",
            "default", "master", "router", "switch", "firewall",
            # 大写变体
            "ADMIN", "ROOT", "ADMINISTRATOR"
        ]

        # 根据类型选择处理用户名
        if username_type == "mixed":
            # 为网络设备用户名添加数字后缀
            usernames_with_numbers = []

            # 保留原始纯字母版本
            usernames_with_numbers.extend(usernames)

            # 为基础用户名添加数字后缀
            base_usernames = ["admin", "root", "user", "guest", "cisco", "huawei", "test"]
            for base in base_usernames:
                if base in usernames:
                    # 添加常见数字后缀
                    for suffix in ['123', '2024', '01', '02', '88', '99', '666']:
                        usernames_with_numbers.append(f"{base}{suffix}")

            usernames = usernames_with_numbers
        elif username_type == "pure":
            # 纯字母模式：确保只有字母
            pure_usernames = []
            for username in usernames:
                if username.isalpha():
                    pure_usernames.append(username)
            usernames = pure_usernames

        # 随机打乱用户名列表，避免固定顺序
        random.shuffle(usernames)
        print(f"网络设备用户名列表已随机打乱，提高随机性")

        # 如果需要更多用户名，通过添加变体来扩展
        if max_count and len(usernames) < max_count:
            print(f"基础用户名数量 {len(usernames)} 少于要求的 {max_count} 个，正在扩展...")

            # 获取基础用户名
            base_usernames = [
                "admin", "root", "user", "guest", "cisco", "huawei", "test", "manager",
                "operator", "support", "service", "monitor", "backup", "config"
            ]

            original_usernames = usernames.copy()

            # 扩展策略
            expansion_round = 0
            max_rounds = 5  # 最多扩展5轮

            while len(usernames) < max_count and expansion_round < max_rounds:
                expansion_round += 1
                added_this_round = 0

                for base in base_usernames:
                    if len(usernames) >= max_count:
                        break

                    if username_type == "pure":
                        # 纯字母模式：添加简单数字
                        suffixes = ['1', '2', '3', '01', '02', '03', '11', '22', '33', '4', '5', '6', '04', '05', '06']
                        for suffix in suffixes:
                            if len(usernames) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in usernames:
                                usernames.append(new_username)
                                added_this_round += 1
                    else:
                        # 混合模式：添加更多数字后缀
                        suffixes = ['123', '456', '789', '2026', '2027', '111', '222', '333', '444', '555', '666']
                        for suffix in suffixes:
                            if len(usernames) >= max_count:
                                break
                            new_username = f"{base}{suffix}"
                            if new_username not in usernames:
                                usernames.append(new_username)
                                added_this_round += 1

                # 如果这轮没有添加任何新用户名，说明已经穷尽了，退出循环
                if added_this_round == 0:
                    break

            # 再次随机打乱扩展后的列表
            random.shuffle(usernames)
            print(f"扩展完成，最终生成 {len(usernames)} 个网络设备用户名")

        # 应用数量限制
        original_count = len(usernames)
        if max_count and len(usernames) > max_count:
            usernames = usernames[:max_count]
            print(f"应用数量限制，从 {original_count} 个网络设备用户名中随机选择 {max_count} 个")
        else:
            print(f"总共生成 {len(usernames)} 个网络设备用户名")

        # 重新创建BatchWriter以确保状态正确
        self.batch_writer = BatchWriter(
            self.batch_writer.filename,
            self.batch_writer.batch_size,
            self.batch_writer.mode == "a",
            max_count=max_count
        )

        with ProgressTracker(len(usernames), "写入网络设备用户名") as tracker:
            for username in usernames:
                self.batch_writer.add(username)
                tracker.update(1)

        # 完成写入
        final_count = self.batch_writer.close()
        self.total_generated = final_count

        return final_count
    
    def generate_cross_product(self, usernames_file, passwords_file, output_file):
        """
        生成用户名和密码的交叉产物（格式：username:password）
        
        Args:
            usernames_file: 用户名文件路径
            passwords_file: 密码文件路径
            output_file: 输出文件路径
            
        Returns:
            生成的组合数量
        """
        # 读取用户名和密码
        usernames = []
        passwords = []
        
        try:
            with open(usernames_file, "r", encoding="utf-8") as f:
                usernames = [line.strip() for line in f if line.strip()]
        except Exception as e:
            print(f"读取用户名文件时出错: {e}")
            return 0
            
        try:
            with open(passwords_file, "r", encoding="utf-8") as f:
                passwords = [line.strip() for line in f if line.strip()]
        except Exception as e:
            print(f"读取密码文件时出错: {e}")
            return 0
        
        # 生成组合并写入文件
        count = 0
        with open(output_file, "w", encoding="utf-8") as f:
            for username in usernames:
                for password in passwords:
                    f.write(f"{username}:{password}\n")
                    count += 1
        
        return count
    
    def _write_usernames(self, usernames):
        """
        将用户名写入文件并处理重复项
        
        Args:
            usernames: 用户名列表
        """
        with open(self.output_file, self.mode, encoding="utf-8") as f:
            for username in usernames:
                if username and username not in self.duplicates:  # 跳过空用户名
                    f.write(f"{username}\n")
                    self.duplicates.add(username)
        # 切换为追加模式
        self.mode = "a"
    
    def _generate_name_formats(self, name, all_formats=True):
        """
        生成中文姓名的14种格式变形（与社工字典生成器保持一致）

        Args:
            name: 中文姓名
            all_formats: 是否生成所有格式

        Returns:
            用户名格式列表
        """
        formats = set()

        # 检查是否为中文
        is_chinese = any('\u4e00' <= char <= '\u9fff' for char in name)
        if not is_chinese:
            # 非中文名直接返回基础变形
            formats.add(name.lower())
            formats.add(name.upper())
            formats.add(name.capitalize())
            return formats

        # 如果没有pypinyin，无法处理中文，返回空集合
        if not HAS_PYPINYIN:
            print(f"[!] 警告: 无法处理中文姓名 '{name}'，需要安装pypinyin库")
            return set()  # 返回空集合，避免生成中文用户名

        # 获取拼音
        py_list = lazy_pinyin(name)
        full_pinyin = ''.join(py_list)

        # 基础格式（总是生成）
        formats.add(full_pinyin)  # 1. 全拼小写

        if all_formats:
            # 2-4. 全拼变形
            formats.add(full_pinyin.capitalize())  # 首字母大写
            formats.add(full_pinyin.upper())  # 全大写
            formats.add(''.join([p.capitalize() for p in py_list]))  # 每个字首字母大写

            # 5-6. 首字母缩写
            abbr = ''.join([p[0] for p in py_list])
            formats.add(abbr.lower())  # 小写缩写
            formats.add(abbr.upper())  # 大写缩写

            # 处理姓和名的详细组合（假设第一个字是姓）
            if len(name) >= 2:
                surname = name[0]
                firstname = name[1:]

                surname_py = ''.join(lazy_pinyin(surname))
                firstname_py = ''.join(lazy_pinyin(firstname))

                # 7-14. 详细的14种格式
                formats.update([
                    # 姓名全拼组合
                    f"{surname_py}{firstname_py}",  # 7. 姓全拼+名全拼
                    f"{surname_py.capitalize()}{firstname_py}",  # 8. 姓首字母大写+名全拼
                    f"{surname_py}{firstname_py.capitalize()}",  # 9. 姓全拼+名首字母大写
                    f"{surname_py.capitalize()}{firstname_py.capitalize()}",  # 10. 姓名都首字母大写

                    # 姓首字母+名全拼
                    f"{surname_py[0]}{firstname_py}",  # 11. 姓首字母+名全拼
                    f"{surname_py[0].upper()}{firstname_py}",  # 12. 姓首字母大写+名全拼

                    # 姓全拼+名首字母
                    f"{surname_py}{firstname_py[0]}",  # 13. 姓全拼+名首字母
                    f"{surname_py.capitalize()}{firstname_py[0]}",  # 14. 姓首字母大写+名首字母
                ])

                # 额外的分隔符组合
                formats.update([
                    f"{surname_py}_{firstname_py}",  # 下划线分隔
                    f"{surname_py}.{firstname_py}",  # 点分隔
                    f"{surname_py}-{firstname_py}",  # 横线分隔
                    f"{firstname_py}{surname_py}",  # 反向组合
                ])

                # 处理多字名的情况
                if len(firstname) > 1:
                    for i, char in enumerate(firstname):
                        char_py = ''.join(lazy_pinyin(char))
                        formats.add(f"{surname_py}{char_py}")  # 姓+名中单字
                        formats.add(f"{surname_py[0]}{char_py}")  # 姓首字母+名中单字

        # 最终安全检查：过滤掉包含中文字符的用户名
        safe_formats = set()
        for fmt in formats:
            # 检查是否包含中文字符
            if not any('\u4e00' <= char <= '\u9fff' for char in fmt):
                safe_formats.add(fmt)
            else:
                print(f"[!] 过滤掉包含中文的用户名: {fmt}")

        return safe_formats