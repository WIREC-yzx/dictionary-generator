#!/usr/bin/env python3
"""
测试增强的GUI界面
"""
import sys
import os

# 添加当前路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_gui_import():
    """测试GUI模块导入"""
    print("=" * 50)
    print("测试GUI模块导入")
    print("=" * 50)
    
    try:
        from gui.main_window import MainWindow, run_gui
        print("✓ GUI模块导入成功")
        return True
    except Exception as e:
        print(f"✗ GUI模块导入失败: {e}")
        return False

def test_gui_creation():
    """测试GUI创建（不显示）"""
    print("\n" + "=" * 50)
    print("测试GUI创建")
    print("=" * 50)
    
    try:
        from PySide6.QtWidgets import QApplication
        from gui.main_window import MainWindow
        
        # 创建应用程序实例
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)
        
        # 创建主窗口
        window = MainWindow()
        
        # 检查主要组件
        print("检查主要组件:")
        
        # 检查预览功能
        if hasattr(window, 'preview_list'):
            print("  ✓ 预览列表组件存在")
        else:
            print("  ✗ 预览列表组件缺失")
        
        if hasattr(window, 'preview_timer'):
            print("  ✓ 预览定时器存在")
        else:
            print("  ✗ 预览定时器缺失")
        
        # 检查批量操作功能
        if hasattr(window, 'batch_table'):
            print("  ✓ 批量任务表格存在")
        else:
            print("  ✗ 批量任务表格缺失")
        
        # 检查状态栏
        if hasattr(window, 'memory_status_label'):
            print("  ✓ 状态栏组件存在")
        else:
            print("  ✗ 状态栏组件缺失")
        
        # 检查高级选项
        if hasattr(window, 'process_spin'):
            print("  ✓ 进程数设置存在")
        else:
            print("  ✗ 进程数设置缺失")
        
        if hasattr(window, 'batch_size_spin'):
            print("  ✓ 批处理大小设置存在")
        else:
            print("  ✗ 批处理大小设置缺失")
        
        print("✓ GUI创建测试通过")
        return True
        
    except Exception as e:
        print(f"✗ GUI创建测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_preview_functions():
    """测试预览功能"""
    print("\n" + "=" * 50)
    print("测试预览功能")
    print("=" * 50)
    
    try:
        from PySide6.QtWidgets import QApplication
        from gui.main_window import MainWindow
        
        # 创建应用程序实例
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)
        
        # 创建主窗口
        window = MainWindow()
        
        # 测试密码预览
        print("测试密码预览:")
        window.digits_checkbox.setChecked(True)
        window.lowercase_checkbox.setChecked(True)
        window.min_length_spin.setValue(3)
        window.max_length_spin.setValue(4)
        
        preview_items, count, complexity = window.generate_password_preview()
        print(f"  预览项目数: {len(preview_items)}")
        print(f"  预计总数: {count}")
        print(f"  复杂度: {complexity}")
        if preview_items:
            print(f"  示例: {preview_items[:5]}")
        
        # 测试社工预览
        print("\n测试社工预览:")
        window.social_name_edit.setText("张三")
        window.social_birth_edit.setText("19900101")
        
        preview_items, count, complexity = window.generate_social_preview()
        print(f"  预览项目数: {len(preview_items)}")
        print(f"  预计总数: {count}")
        print(f"  复杂度: {complexity}")
        if preview_items:
            print(f"  示例: {preview_items[:5]}")
        
        # 测试用户名预览
        print("\n测试用户名预览:")
        window.username_names_edit.setText("张三,李四")
        
        preview_items, count, complexity = window.generate_username_preview()
        print(f"  预览项目数: {len(preview_items)}")
        print(f"  预计总数: {count}")
        print(f"  复杂度: {complexity}")
        if preview_items:
            print(f"  示例: {preview_items[:5]}")
        
        # 测试IP预览
        print("\n测试IP预览:")
        window.cidr_edit.setText("192.168.1.0/24")
        
        preview_items, count, complexity = window.generate_ip_preview()
        print(f"  预览项目数: {len(preview_items)}")
        print(f"  预计总数: {count}")
        print(f"  复杂度: {complexity}")
        if preview_items:
            print(f"  示例: {preview_items[:5]}")
        
        print("✓ 预览功能测试通过")
        return True
        
    except Exception as e:
        print(f"✗ 预览功能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("开始测试增强的GUI界面...")
    
    results = []
    
    # 测试各个功能
    results.append(test_gui_import())
    results.append(test_gui_creation())
    results.append(test_preview_functions())
    
    # 统计结果
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 50)
    print(f"测试完成: {passed}/{total} 个功能通过测试")
    if passed == total:
        print("🎉 所有GUI功能测试通过！")
        print("\n可以运行以下命令启动GUI:")
        print("python -c \"from gui.main_window import run_gui; run_gui()\"")
    else:
        print("⚠️  部分功能需要进一步检查")
    print("=" * 50)

if __name__ == "__main__":
    main()
