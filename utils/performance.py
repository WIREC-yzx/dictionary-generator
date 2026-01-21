"""
Performance optimization utilities for dictionary generation
"""
import os
import sys
import psutil
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
import gc
import time
from typing import List, Callable, Any, Iterator, Tuple

class MemoryManager:
    """内存管理器，监控和控制内存使用"""
    
    def __init__(self, max_memory_percent=80, warning_percent=70):
        """
        初始化内存管理器
        
        Args:
            max_memory_percent: 最大内存使用百分比
            warning_percent: 警告内存使用百分比
        """
        self.max_memory_percent = max_memory_percent
        self.warning_percent = warning_percent
        self.process = psutil.Process()
        
    def get_memory_usage(self):
        """获取当前内存使用情况"""
        memory_info = self.process.memory_info()
        system_memory = psutil.virtual_memory()
        
        return {
            'rss': memory_info.rss,  # 物理内存
            'vms': memory_info.vms,  # 虚拟内存
            'percent': self.process.memory_percent(),  # 进程内存占系统内存百分比
            'system_percent': system_memory.percent,  # 系统内存使用百分比
            'available': system_memory.available
        }
    
    def check_memory_limit(self):
        """检查是否超过内存限制"""
        usage = self.get_memory_usage()
        
        if usage['system_percent'] > self.max_memory_percent:
            return False, f"系统内存使用率 {usage['system_percent']:.1f}% 超过限制 {self.max_memory_percent}%"
        
        if usage['system_percent'] > self.warning_percent:
            return True, f"警告：系统内存使用率 {usage['system_percent']:.1f}% 接近限制"
        
        return True, "内存使用正常"
    
    def force_gc(self):
        """强制垃圾回收"""
        gc.collect()
        
    def get_optimal_batch_size(self, base_batch_size=10000):
        """根据内存情况计算最优批处理大小"""
        usage = self.get_memory_usage()
        available_mb = usage['available'] / (1024 * 1024)
        
        if available_mb > 1000:  # 大于1GB可用内存
            return base_batch_size * 2
        elif available_mb > 500:  # 大于500MB可用内存
            return base_batch_size
        else:  # 内存紧张
            return base_batch_size // 2

class OptimizedProcessPool:
    """优化的进程池管理器"""
    
    def __init__(self, max_workers=None, memory_manager=None):
        """
        初始化进程池
        
        Args:
            max_workers: 最大工作进程数
            memory_manager: 内存管理器实例
        """
        if max_workers is None:
            max_workers = max(1, mp.cpu_count() - 1)
        
        self.max_workers = max_workers
        self.memory_manager = memory_manager or MemoryManager()
        self.pool = None
        
    def __enter__(self):
        self.pool = ProcessPoolExecutor(max_workers=self.max_workers)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.pool:
            self.pool.shutdown(wait=True)
    
    def map_with_progress(self, func: Callable, tasks: List[Any], 
                         desc: str = "处理中", chunk_size: int = None) -> List[Any]:
        """
        带进度条的并行映射
        
        Args:
            func: 要执行的函数
            tasks: 任务列表
            desc: 进度条描述
            chunk_size: 分块大小
            
        Returns:
            结果列表
        """
        if not tasks:
            return []
        
        # 动态调整分块大小
        if chunk_size is None:
            chunk_size = max(1, len(tasks) // (self.max_workers * 4))
        
        results = []
        
        with tqdm(total=len(tasks), desc=desc) as pbar:
            # 提交所有任务
            future_to_task = {}
            for i in range(0, len(tasks), chunk_size):
                chunk = tasks[i:i + chunk_size]
                future = self.pool.submit(self._process_chunk, func, chunk)
                future_to_task[future] = len(chunk)
            
            # 收集结果
            for future in as_completed(future_to_task):
                try:
                    chunk_results = future.result()
                    results.extend(chunk_results)
                    pbar.update(future_to_task[future])
                    
                    # 检查内存使用
                    ok, msg = self.memory_manager.check_memory_limit()
                    if not ok:
                        pbar.write(f"内存警告: {msg}")
                        self.memory_manager.force_gc()
                        time.sleep(0.1)  # 短暂暂停
                        
                except Exception as e:
                    pbar.write(f"任务执行错误: {e}")
                    continue
        
        return results
    
    @staticmethod
    def _process_chunk(func: Callable, chunk: List[Any]) -> List[Any]:
        """处理单个数据块"""
        results = []
        for item in chunk:
            try:
                result = func(item)
                results.append(result)
            except Exception as e:
                # 记录错误但继续处理
                print(f"处理项目时出错: {e}")
                continue
        return results

class BatchWriter:
    """批量写入器，优化文件写入性能"""
    
    def __init__(self, filename: str, batch_size: int = 10000,
                 append_mode: bool = False, encoding: str = "utf-8", max_count: int = None):
        """
        初始化批量写入器

        Args:
            filename: 文件名
            batch_size: 批处理大小
            append_mode: 是否追加模式
            encoding: 文件编码
            max_count: 最大写入数量限制
        """
        self.filename = filename
        self.batch_size = batch_size
        self.mode = "a" if append_mode else "w"
        self.encoding = encoding
        self.buffer = []
        self.total_written = 0
        self.duplicates = set()
        self.max_count = max_count
        
    def add(self, item: str):
        """添加项目到缓冲区"""
        # 检查数量限制（包括缓冲区中的项目）
        current_total = self.total_written + len(self.buffer)
        if self.max_count and current_total >= self.max_count:
            return False  # 已达到最大数量限制

        if item and item not in self.duplicates:
            self.buffer.append(item)
            self.duplicates.add(item)

            if len(self.buffer) >= self.batch_size:
                self.flush()

        return True
    
    def add_batch(self, items: List[str]):
        """批量添加项目"""
        for item in items:
            if not self.add(item):  # 如果达到数量限制，停止添加
                break
    
    def flush(self):
        """刷新缓冲区到文件"""
        if not self.buffer:
            return

        try:
            # 应用数量限制
            items_to_write = self.buffer
            if self.max_count:
                remaining_count = self.max_count - self.total_written
                if remaining_count <= 0:
                    self.buffer.clear()
                    return
                items_to_write = self.buffer[:remaining_count]

            with open(self.filename, self.mode, encoding=self.encoding, buffering=8192) as f:
                for item in items_to_write:
                    f.write(f"{item}\n")

            self.total_written += len(items_to_write)
            self.buffer.clear()

            # 第一次写入后切换为追加模式
            if self.mode == "w":
                self.mode = "a"

        except IOError as e:
            print(f"写入文件错误: {e}")
            raise
    
    def close(self):
        """关闭写入器，刷新剩余数据"""
        self.flush()
        return self.total_written

class ProgressTracker:
    """进度跟踪器，提供详细的进度信息"""
    
    def __init__(self, total_tasks: int, desc: str = "处理中"):
        """
        初始化进度跟踪器
        
        Args:
            total_tasks: 总任务数
            desc: 描述
        """
        self.total_tasks = total_tasks
        self.desc = desc
        self.completed_tasks = 0
        self.start_time = time.time()
        self.pbar = tqdm(total=total_tasks, desc=desc)
        
    def update(self, count: int = 1):
        """更新进度"""
        self.completed_tasks += count
        self.pbar.update(count)
        
        # 更新速度和预计剩余时间
        elapsed = time.time() - self.start_time
        if elapsed > 0:
            rate = self.completed_tasks / elapsed
            if rate > 0:
                eta = (self.total_tasks - self.completed_tasks) / rate
                self.pbar.set_postfix({
                    'rate': f'{rate:.1f}/s',
                    'eta': f'{eta:.0f}s'
                })
    
    def set_description(self, desc: str):
        """设置描述"""
        self.pbar.set_description(desc)
    
    def write(self, msg: str):
        """写入消息"""
        self.pbar.write(msg)
    
    def close(self):
        """关闭进度条"""
        self.pbar.close()
        elapsed = time.time() - self.start_time
        return elapsed

    def __enter__(self):
        """进入上下文管理器"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文管理器"""
        self.close()
        return False

def estimate_task_complexity(charset_size: int, length: int) -> str:
    """
    估算任务复杂度
    
    Args:
        charset_size: 字符集大小
        length: 密码长度
        
    Returns:
        复杂度描述
    """
    combinations = charset_size ** length
    
    if combinations < 1000:
        return "简单"
    elif combinations < 100000:
        return "中等"
    elif combinations < 10000000:
        return "复杂"
    else:
        return "极复杂"

def get_optimal_process_count() -> int:
    """获取最优进程数"""
    cpu_count = mp.cpu_count()
    memory_gb = psutil.virtual_memory().total / (1024**3)
    
    # 根据CPU核心数和内存大小确定最优进程数
    if memory_gb >= 8:
        return max(1, cpu_count - 1)
    elif memory_gb >= 4:
        return max(1, cpu_count // 2)
    else:
        return max(1, cpu_count // 4)
