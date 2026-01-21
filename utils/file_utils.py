"""
File operation utilities
"""
import os
import gzip
import shutil
from tqdm import tqdm

def ensure_directory_exists(directory_path):
    """
    确保目录存在，如果不存在则创建

    Args:
        directory_path: 目录路径
    """
    if not os.path.exists(directory_path):
        os.makedirs(directory_path, exist_ok=True)

def write_to_file(data, output_file, mode="w", batch_size=10000):
    """
    将数据写入文件
    
    Args:
        data: 要写入的数据（字符串列表）
        output_file: 输出文件路径
        mode: 写入模式（'w'=覆盖, 'a'=追加）
        batch_size: 批处理大小
        
    Returns:
        写入的数据量
    """
    count = 0
    with open(output_file, mode, encoding="utf-8") as f:
        for i, line in enumerate(data):
            f.write(f"{line}\n")
            count += 1
            
            # 批量刷新缓冲区，减少内存使用
            if (i + 1) % batch_size == 0:
                f.flush()
    
    return count

def compress_file(input_file, output_file=None, remove_original=False):
    """
    压缩文件为gzip格式
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径（默认为原文件+.gz后缀）
        remove_original: 是否删除原文件
        
    Returns:
        压缩后的文件路径
    """
    if not output_file:
        output_file = f"{input_file}.gz"
    
    try:
        file_size = os.path.getsize(input_file)
        with open(input_file, 'rb') as f_in:
            with gzip.open(output_file, 'wb') as f_out:
                # 使用tqdm显示进度
                with tqdm(total=file_size, desc=f"压缩 {os.path.basename(input_file)}") as pbar:
                    shutil.copyfileobj(f_in, f_out, length=1024*1024)  # 1MB块大小
                    pbar.update(1024*1024)
        
        # 删除原文件（如果需要）
        if remove_original:
            os.remove(input_file)
            
        return output_file
    except Exception as e:
        print(f"压缩文件时出错: {e}")
        return None

def merge_files(file_list, output_file, remove_duplicates=True):
    """
    合并多个文件到一个文件
    
    Args:
        file_list: 要合并的文件路径列表
        output_file: 输出文件路径
        remove_duplicates: 是否移除重复行
        
    Returns:
        合并后的行数
    """
    unique_lines = set() if remove_duplicates else None
    line_count = 0
    
    with open(output_file, "w", encoding="utf-8") as f_out:
        for file_path in file_list:
            try:
                with open(file_path, "r", encoding="utf-8") as f_in:
                    for line in f_in:
                        line = line.strip()
                        if not line:
                            continue
                            
                        if remove_duplicates:
                            if line not in unique_lines:
                                unique_lines.add(line)
                                f_out.write(f"{line}\n")
                                line_count += 1
                        else:
                            f_out.write(f"{line}\n")
                            line_count += 1
            except Exception as e:
                print(f"读取文件 {file_path} 时出错: {e}")
    
    return line_count

def split_file(input_file, output_prefix, lines_per_file=100000):
    """
    将大文件分割为多个小文件
    
    Args:
        input_file: 输入文件路径
        output_prefix: 输出文件前缀
        lines_per_file: 每个文件的行数
        
    Returns:
        生成的文件列表
    """
    file_list = []
    file_number = 1
    line_count = 0
    
    try:
        # 计算总行数
        total_lines = sum(1 for _ in open(input_file, 'r', encoding="utf-8"))
        
        with open(input_file, 'r', encoding="utf-8") as f_in:
            # 使用tqdm显示进度
            with tqdm(total=total_lines, desc="分割文件") as pbar:
                output_file = f"{output_prefix}_{file_number}.txt"
                f_out = open(output_file, 'w', encoding="utf-8")
                file_list.append(output_file)
                
                for line in f_in:
                    f_out.write(line)
                    line_count += 1
                    pbar.update(1)
                    
                    # 达到指定行数后创建新文件
                    if line_count >= lines_per_file:
                        f_out.close()
                        file_number += 1
                        output_file = f"{output_prefix}_{file_number}.txt"
                        f_out = open(output_file, 'w', encoding="utf-8")
                        file_list.append(output_file)
                        line_count = 0
                
                # 关闭最后一个文件
                f_out.close()
        
        return file_list
    except Exception as e:
        print(f"分割文件时出错: {e}")
        return []

def read_password_list(file_path):
    """
    从文件读取密码列表
    
    Args:
        file_path: 文件路径
        
    Returns:
        密码列表
    """
    passwords = []
    try:
        with open(file_path, 'r', encoding="utf-8") as f:
            for line in f:
                password = line.strip()
                if password:  # 跳过空行
                    passwords.append(password)
        return passwords
    except Exception as e:
        print(f"读取密码文件时出错: {e}")
        return [] 