"""
Password dictionary generator module
"""
import itertools
import re
import multiprocessing as mp
import random
import string
from tqdm import tqdm
from utils.charset import get_charset, RULE_MAPPING, parse_advanced_pattern
from utils.performance import (
    MemoryManager, OptimizedProcessPool, BatchWriter,
    ProgressTracker, estimate_task_complexity, get_optimal_process_count
)

class PasswordGenerator:
    """密码字典生成器类"""

    def __init__(self, output_file="passwords.txt", append_mode=False, batch_size=None):
        """
        初始化密码生成器

        Args:
            output_file: 输出文件路径
            append_mode: 是否使用追加模式
            batch_size: 批处理大小，None表示自动计算
        """
        self.output_file = output_file
        self.append_mode = append_mode
        self.total_generated = 0

        # 初始化性能管理组件
        self.memory_manager = MemoryManager()

        # 动态计算批处理大小
        if batch_size is None:
            self.batch_size = self.memory_manager.get_optimal_batch_size()
        else:
            self.batch_size = batch_size

        # 初始化批量写入器
        self.batch_writer = BatchWriter(
            output_file,
            self.batch_size,
            append_mode
        )
        self.max_count = None  # 数量限制，在生成时设置

    def _write_batch(self, passwords):
        """
        将一批密码写入文件（保持向后兼容）

        Args:
            passwords: 密码列表
        """
        # 逐个添加以确保数量限制正确应用
        for password in passwords:
            if not self.batch_writer.add(password):
                # 如果BatchWriter返回False，说明已达到数量限制
                break

    def _finalize_output(self):
        """完成输出，刷新缓冲区"""
        written_count = self.batch_writer.close()
        self.total_generated = written_count
        return written_count

    def _generate_random_password(self, charset, length):
        """生成随机密码"""
        return ''.join(random.choice(charset) for _ in range(length))

    def _generate_random_passwords_batch(self, charset, length, count, max_repeat=None):
        """生成一批随机密码"""
        passwords = set()  # 使用集合避免重复
        attempts = 0
        max_attempts = count * 10  # 最大尝试次数，避免无限循环

        while len(passwords) < count and attempts < max_attempts:
            password = self._generate_random_password(charset, length)

            # 应用重复限制
            if max_repeat and self._has_excessive_repetition(password, max_repeat):
                attempts += 1
                continue

            passwords.add(password)
            attempts += 1

        return list(passwords)

    def _generate_mixed_length_passwords(self, charset, min_length, max_length, max_count, max_repeat=None):
        """生成混合长度的随机密码"""
        print(f"生成混合长度密码，长度范围: {min_length}-{max_length}")

        passwords = set()
        attempts = 0
        max_attempts = max_count * 20  # 增加最大尝试次数

        # 创建长度权重列表（可以调整不同长度的概率）
        length_range = list(range(min_length, max_length + 1))

        while len(passwords) < max_count and attempts < max_attempts:
            # 随机选择长度
            length = random.choice(length_range)
            password = self._generate_random_password(charset, length)

            # 应用重复限制
            if max_repeat and self._has_excessive_repetition(password, max_repeat):
                attempts += 1
                continue

            passwords.add(password)
            attempts += 1

        # 统计各长度的数量
        length_stats = {}
        for password in passwords:
            length = len(password)
            length_stats[length] = length_stats.get(length, 0) + 1

        print(f"生成完成，各长度分布: {dict(sorted(length_stats.items()))}")

        # 写入文件
        password_list = list(passwords)
        random.shuffle(password_list)  # 再次打乱确保随机性

        written_count = 0
        for password in password_list:
            if self.batch_writer.add(password):
                written_count += 1
            else:
                break

        final_count = self.batch_writer.close()
        self.total_generated = final_count
        return final_count
    
    def generate_by_charset(self, charset, min_length, max_length,
                           max_repeat=None, processes=None, max_count=None):
        """
        使用字符集生成密码

        Args:
            charset: 字符集字符串
            min_length: 最小长度
            max_length: 最大长度
            max_repeat: 最大重复次数限制
            processes: 进程数，默认为CPU核心数-1
            max_count: 最大生成数量限制

        Returns:
            生成的密码数量
        """
        if not processes:
            processes = max(1, mp.cpu_count() - 1)

        # 设置数量限制
        if max_count:
            self.batch_writer = BatchWriter(
                self.output_file,
                self.batch_size,
                self.append_mode,
                max_count=max_count
            )

        total_count = 0

        # 如果有数量限制，使用随机长度混合生成
        if max_count:
            print(f"使用随机长度混合生成，长度范围 {min_length}-{max_length}，目标数量 {max_count}")
            return self._generate_mixed_length_passwords(charset, min_length, max_length, max_count, max_repeat)

        # 无数量限制时，按长度顺序生成（保持原有逻辑）
        for length in range(min_length, max_length + 1):
            # 检查数量限制
            if max_count and total_count >= max_count:
                print(f"已达到数量限制 {max_count}，停止生成")
                break
            # 估算当前长度的组合数
            estimated_count = len(charset) ** length

            # 智能数量限制检查
            if max_count and estimated_count > max_count * 1000:
                print(f"⚠️  长度 {length} 的组合数 ({estimated_count}) 远大于需要数量 ({max_count})")
                print(f"建议：减少字符集或长度范围以提高生成效率")

            print(f"生成长度为 {length} 的密码，预计 {estimated_count} 种组合")
            
            # 构建任务分片
            batch_count = 0
            passwords_batch = []
            
            # 对于大型任务且无数量限制时使用多进程，否则使用随机生成
            if estimated_count > 100000 and not max_count:
                print("⚠️  大型任务且无数量限制，建议设置数量限制以获得更好的随机性")
                # 保留原有的多进程逻辑用于无限制的大型任务
                with mp.Pool(processes) as pool:
                    # 将任务分割给多个进程
                    chunk_size = len(charset) // processes
                    tasks = []

                    # 最后一个进程处理剩余字符
                    for i in range(processes):
                        start_idx = i * chunk_size
                        end_idx = None if i == processes - 1 else (i + 1) * chunk_size
                        subset = charset[start_idx:end_idx]
                        tasks.append((subset, charset, length, max_repeat))

                    with tqdm(total=estimated_count, desc=f"长度 {length}") as pbar:
                        for result in pool.imap_unordered(self._generate_subset, tasks):
                            passwords_batch.extend(result)
                            batch_count += len(result)
                            pbar.update(len(result))

                            # 达到批处理大小时写入文件
                            if batch_count >= self.batch_size:
                                written_count = 0
                                for password in passwords_batch:
                                    if self.batch_writer.add(password):
                                        written_count += 1
                                    else:
                                        break

                                total_count += written_count
                                passwords_batch = []
                                batch_count = 0
            else:
                # 使用随机生成方式，避免字典序排列
                remaining_count = max_count - total_count if max_count else estimated_count
                remaining_count = min(remaining_count, estimated_count)

                print(f"使用随机生成方式，目标生成 {remaining_count} 个长度为 {length} 的密码")

                # 分批随机生成
                while remaining_count > 0 and (not max_count or total_count < max_count):
                    batch_size = min(self.batch_size, remaining_count)
                    random_passwords = self._generate_random_passwords_batch(
                        charset, length, batch_size, max_repeat
                    )

                    if not random_passwords:
                        print(f"无法生成更多符合条件的密码，已生成 {total_count} 个")
                        break

                    # 写入这批密码
                    written_count = 0
                    for password in random_passwords:
                        if self.batch_writer.add(password):
                            written_count += 1
                        else:
                            # BatchWriter已达到数量限制
                            print(f"已达到数量限制，停止生成")
                            return self._finalize_output()

                    total_count += written_count
                    remaining_count -= len(random_passwords)

                    # 检查数量限制
                    if max_count and total_count >= max_count:
                        print(f"已达到数量限制 {max_count}，停止生成")
                        break
            
            # 处理剩余的密码
            if passwords_batch:
                written_count = 0
                for password in passwords_batch:
                    if self.batch_writer.add(password):
                        written_count += 1
                    else:
                        # BatchWriter已达到数量限制
                        break
                total_count += written_count
        
        # 完成输出
        final_count = self._finalize_output()
        return final_count
    
    @staticmethod
    def _generate_subset(args):
        """
        生成字符集子集的密码组合（用于多进程）
        
        Args:
            args: (首字符子集, 完整字符集, 长度, 最大重复次数)
            
        Returns:
            生成的密码列表
        """
        first_chars, full_charset, length, max_repeat = args
        passwords = []
        
        # 首字符从子集中选择，其余位置从完整字符集选择
        if length == 1:
            for c in first_chars:
                passwords.append(c)
        else:
            for first_char in first_chars:
                for combo in itertools.product(full_charset, repeat=length-1):
                    password = first_char + ''.join(combo)
                    
                    # 应用重复限制
                    if max_repeat and PasswordGenerator._has_excessive_repetition(password, max_repeat):
                        continue
                        
                    passwords.append(password)
        
        return passwords

    @staticmethod
    def _generate_subset_optimized(args):
        """
        优化的子集生成方法，带内存管理

        Args:
            args: (首字符子集, 完整字符集, 长度, 最大重复次数)

        Returns:
            生成的密码列表
        """
        first_chars, full_charset, length, max_repeat = args
        passwords = []
        batch_size = 1000  # 子进程内部批处理大小

        try:
            # 首字符从子集中选择，其余位置从完整字符集选择
            if length == 1:
                for c in first_chars:
                    if not max_repeat or not PasswordGenerator._has_excessive_repetition(c, max_repeat):
                        passwords.append(c)
            else:
                for first_char in first_chars:
                    for combo in itertools.product(full_charset, repeat=length-1):
                        password = first_char + ''.join(combo)

                        # 应用重复限制
                        if max_repeat and PasswordGenerator._has_excessive_repetition(password, max_repeat):
                            continue

                        passwords.append(password)

                        # 控制内存使用
                        if len(passwords) >= batch_size:
                            # 在子进程中不直接写文件，而是返回批次
                            yield passwords
                            passwords = []

            # 返回剩余的密码
            if passwords:
                yield passwords

        except Exception as e:
            print(f"子进程生成错误: {e}")
            return []
    
    @staticmethod
    def _has_excessive_repetition(password, max_repeat):
        """
        检查密码是否有超过限制的重复字符
        
        Args:
            password: 密码字符串
            max_repeat: 最大重复次数
            
        Returns:
            是否超过重复限制
        """
        pattern = r'(.)\1{' + str(max_repeat) + ',}'
        return bool(re.search(pattern, password))
    
    def generate_by_pattern(self, pattern, max_repeat=None, use_advanced=True):
        """
        使用模式规则生成密码

        Args:
            pattern: 模式字符串，如 "p@ss,%^" 或高级模式 "p@ss{2}[0-9]{2}"
            max_repeat: 最大重复次数限制
            use_advanced: 是否使用高级规则解析

        Returns:
            生成的密码数量
        """
        try:
            if use_advanced:
                # 使用高级规则解析
                positions = parse_advanced_pattern(pattern)
            else:
                # 使用简单规则解析（向后兼容）
                positions = []
                for char in pattern:
                    if char in RULE_MAPPING:
                        positions.append(RULE_MAPPING[char])
                    else:
                        positions.append([char])  # 固定字符
        except Exception as e:
            print(f"模式解析错误: {e}")
            print("尝试使用简单规则解析...")
            # 回退到简单规则解析
            positions = []
            for char in pattern:
                if char in RULE_MAPPING:
                    positions.append(RULE_MAPPING[char])
                else:
                    positions.append([char])  # 固定字符

        # 估算组合数量
        estimated_count = 1
        for pos in positions:
            estimated_count *= len(pos)

        print(f"根据模式 '{pattern}' 生成密码，预计 {estimated_count} 种组合")

        # 生成组合
        total_count = 0
        batch_count = 0
        passwords_batch = []

        # 使用进度条显示
        with tqdm(total=estimated_count, desc="生成密码") as pbar:
            for combo in itertools.product(*positions):
                password = ''.join(combo)

                # 应用重复限制
                if max_repeat and self._has_excessive_repetition(password, max_repeat):
                    pbar.update(1)
                    continue

                passwords_batch.append(password)
                batch_count += 1
                pbar.update(1)

                if batch_count >= self.batch_size:
                    self._write_batch(passwords_batch)
                    total_count += batch_count
                    passwords_batch = []
                    batch_count = 0

        # 处理剩余的密码
        if passwords_batch:
            self._write_batch(passwords_batch)
            total_count += batch_count

        # 完成输出
        final_count = self._finalize_output()
        return final_count

    def generate_by_rules(self, rules_config):
        """
        使用复杂规则配置生成密码

        Args:
            rules_config: 规则配置字典，包含以下选项:
                - patterns: 模式列表
                - min_length: 最小长度
                - max_length: 最大长度
                - must_contain: 必须包含的字符类型列表 ['digit', 'lower', 'upper', 'special']
                - exclude_chars: 排除的字符
                - max_repeat: 最大重复次数
                - custom_rules: 自定义规则函数列表

        Returns:
            生成的密码数量
        """
        total_count = 0

        # 处理模式列表
        patterns = rules_config.get('patterns', [])
        for pattern in patterns:
            count = self.generate_by_pattern(
                pattern,
                rules_config.get('max_repeat'),
                use_advanced=True
            )
            total_count += count

        # 处理长度范围生成
        if rules_config.get('min_length') and rules_config.get('max_length'):
            charset = self._build_charset_from_rules(rules_config)
            if charset:
                count = self.generate_by_charset(
                    charset,
                    rules_config['min_length'],
                    rules_config['max_length'],
                    rules_config.get('max_repeat')
                )
                total_count += count

        return total_count

    def _build_charset_from_rules(self, rules_config):
        """
        根据规则配置构建字符集

        Args:
            rules_config: 规则配置字典

        Returns:
            字符集字符串
        """
        from utils.charset import DIGITS, LOWERCASE, UPPERCASE, COMMON_SPECIAL

        charset = ""
        must_contain = rules_config.get('must_contain', [])
        exclude_chars = set(rules_config.get('exclude_chars', ''))

        # 根据必须包含的字符类型构建字符集
        if 'digit' in must_contain:
            charset += DIGITS
        if 'lower' in must_contain:
            charset += LOWERCASE
        if 'upper' in must_contain:
            charset += UPPERCASE
        if 'special' in must_contain:
            charset += COMMON_SPECIAL

        # 如果没有指定必须包含的类型，使用默认字符集
        if not must_contain:
            charset = LOWERCASE + DIGITS

        # 排除指定字符
        if exclude_chars:
            charset = ''.join(c for c in charset if c not in exclude_chars)

        return charset

    def validate_password_rules(self, password, rules_config):
        """
        验证密码是否符合规则要求

        Args:
            password: 密码字符串
            rules_config: 规则配置字典

        Returns:
            是否符合规则
        """
        # 检查长度
        min_len = rules_config.get('min_length', 0)
        max_len = rules_config.get('max_length', float('inf'))
        if not (min_len <= len(password) <= max_len):
            return False

        # 检查必须包含的字符类型
        must_contain = rules_config.get('must_contain', [])
        if 'digit' in must_contain and not any(c.isdigit() for c in password):
            return False
        if 'lower' in must_contain and not any(c.islower() for c in password):
            return False
        if 'upper' in must_contain and not any(c.isupper() for c in password):
            return False
        if 'special' in must_contain and not any(not c.isalnum() for c in password):
            return False

        # 检查排除字符
        exclude_chars = set(rules_config.get('exclude_chars', ''))
        if any(c in exclude_chars for c in password):
            return False

        # 检查重复限制
        max_repeat = rules_config.get('max_repeat')
        if max_repeat and self._has_excessive_repetition(password, max_repeat):
            return False

        # 执行自定义规则
        custom_rules = rules_config.get('custom_rules', [])
        for rule_func in custom_rules:
            if not rule_func(password):
                return False

        return True