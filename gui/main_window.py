"""
GUI main window implementation
"""
import sys
import os
import threading
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QLineEdit, QPushButton, QTextEdit,
    QRadioButton, QCheckBox, QSpinBox, QFileDialog, QMessageBox,
    QGroupBox, QComboBox, QProgressBar, QSplitter, QListWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QSlider,
    QFrame, QScrollArea, QToolButton, QMenu, QStatusBar
)
from PySide6.QtGui import QFont, QIcon, QPixmap, QColor, QPalette, QAction
from PySide6.QtCore import Qt, Signal, Slot, QThread, QTimer, QSize

from generators.password import PasswordGenerator
from generators.social import SocialEngGenerator
from generators.username import UsernameGenerator
from generators.site_targeted import SiteTargetedDictBuilder
from utils.charset import get_charset
from utils.ip_utils import generate_ip_range, generate_b_class_ips, generate_c_class_ips
from utils.file_utils import compress_file
from utils.keyword_sources import KeywordSourceManager
from config.weak_passwords import get_weak_passwords

class WorkerThread(QThread):
    """工作线程，避免UI阻塞"""
    progress_updated = Signal(int, int)  # 当前值，总值
    task_completed = Signal(int)  # 总生成数量
    task_message = Signal(str)  # 任务消息
    task_error = Signal(str)  # 错误消息
    
    def __init__(self, task_type, params):
        """
        初始化线程
        
        Args:
            task_type: 任务类型（'password', 'social', 'username', 'ip', 'site'）
            params: 任务参数字典
        """
        super().__init__()
        self.task_type = task_type
        self.params = params
        self.is_running = True
    
    def run(self):
        """执行任务"""
        try:
            total_generated = 0
            
            if self.task_type == "password":
                if self.params.get("use_weak", False):
                    # 弱密码模式
                    weak_passwords = get_weak_passwords(self.params.get("service"))
                    with open(self.params["output_file"], "w", encoding="utf-8") as f:
                        for password in weak_passwords:
                            if not self.is_running:
                                break
                            f.write(f"{password}\n")
                    total_generated = len(weak_passwords)
                    
                elif self.params.get("pattern"):
                    # 模式生成
                    generator = PasswordGenerator(self.params["output_file"])
                    total_generated = generator.generate_by_pattern(self.params["pattern"])
                    
                else:
                    # 字符集生成
                    charset = get_charset(
                        self.params.get("digits", False),
                        self.params.get("lowercase", False),
                        self.params.get("uppercase", False),
                        self.params.get("special", False),
                        self.params.get("custom_charset", "")
                    )
                    
                    generator = PasswordGenerator(self.params["output_file"])
                    total_generated = generator.generate_by_charset(
                        charset,
                        self.params.get("min_length", 6),
                        self.params.get("max_length", 8),
                        self.params.get("max_repeat"),
                        self.params.get("processes"),
                        self.params.get("max_count")
                    )
                    
            elif self.task_type == "social":
                generator = SocialEngGenerator(self.params["output_file"])
                total_generated = generator.generate_from_profile(
                    self.params.get("name", ""),
                    self.params.get("birthday", ""),
                    self.params.get("phone", ""),
                    self.params.get("company", ""),
                    self.params.get("domain", ""),
                    self.params.get("max_count")
                )
                
            elif self.task_type == "username":
                generator = UsernameGenerator(self.params["output_file"])
                
                if self.params.get("common_users", False):
                    total_generated = generator.generate_common_usernames(
                        self.params.get("max_count"),
                        self.params.get("username_type", "pure")
                    )
                elif self.params.get("network_users", False):
                    total_generated = generator.generate_network_device_users(
                        self.params.get("max_count"),
                        self.params.get("username_type", "pure")
                    )
                else:
                    # 从姓名生成
                    names = []
                    if self.params.get("names"):
                        names.extend(self.params["names"].split(","))
                        
                    if self.params.get("name_file"):
                        try:
                            with open(self.params["name_file"], "r", encoding="utf-8") as f:
                                names.extend([line.strip() for line in f if line.strip()])
                        except Exception as e:
                            self.task_error.emit(f"读取姓名文件时出错: {e}")
                    
                    if names:
                        total_generated = generator.generate_from_names(
                            names,
                            not self.params.get("simple_format", False),
                            self.params.get("max_count"),
                            self.params.get("username_type", "pure")
                        )
                        
                        # 处理前缀后缀
                        if self.params.get("prefix") or self.params.get("suffix"):
                            prefixes = self.params["prefix"].split(",") if self.params.get("prefix") else None
                            suffixes = self.params["suffix"].split(",") if self.params.get("suffix") else None
                            
                            with open(self.params["output_file"], "r", encoding="utf-8") as f:
                                bases = [line.strip() for line in f if line.strip()]
                            
                            open(self.params["output_file"], "w").close()
                            
                            additional = generator.generate_with_prefixes_suffixes(bases, prefixes, suffixes)
                            total_generated += additional
            
            elif self.task_type == "ip":
                if self.params.get("cidr"):
                    ip_list = generate_ip_range(
                        self.params["cidr"],
                        self.params["output_file"],
                        self.params.get("max_count")
                    )
                    total_generated = len(ip_list)

                elif self.params.get("b_class"):
                    ip_list = generate_b_class_ips(
                        self.params["b_class"],
                        self.params["output_file"],
                        self.params.get("max_count")
                    )
                    total_generated = len(ip_list)

                elif self.params.get("c_class"):
                    ip_list = generate_c_class_ips(
                        self.params["c_class"],
                        self.params["output_file"],
                        self.params.get("max_count")
                    )
                    total_generated = len(ip_list)

            elif self.task_type == "site":
                # 网站特征密码生成
                generator = SiteTargetedDictBuilder(self.params["output_file"])

                # 准备关键词来源
                keyword_manager = KeywordSourceManager()
                sources = {}

                if self.params.get("keywords"):
                    sources['manual'] = self.params["keywords"]
                if self.params.get("keyword_file"):
                    sources['file'] = self.params["keyword_file"]
                if self.params.get("crawl"):
                    sources['url'] = self.params["domain"]
                if self.params.get("rockyou"):
                    sources['rockyou'] = self.params["rockyou"]

                # 获取额外关键词
                if sources:
                    extra_keywords = keyword_manager.combine_keywords_from_sources(sources)

                # 生成密码字典
                total_generated = generator.generate_from_domain(
                    domain=self.params["domain"],
                    company_name=self.params.get("company", ""),
                    use_crawling=self.params.get("crawl", False),
                    use_advanced=self.params.get("advanced", True),
                    max_passwords=self.params.get("max_passwords", 10000)
                )
                    
            # 压缩文件
            if self.params.get("compress", False) and os.path.exists(self.params["output_file"]):
                compressed_file = compress_file(self.params["output_file"], remove_original=True)
                if compressed_file:
                    self.task_message.emit(f"文件已压缩为: {compressed_file}")
                
            self.task_completed.emit(total_generated)
                
        except Exception as e:
            self.task_error.emit(f"执行任务时出错: {str(e)}")
    
    def stop(self):
        """停止线程"""
        self.is_running = False
        self.wait()


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()

        self.worker_thread = None
        self.preview_timer = QTimer()
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.update_preview)

        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("字典生成器 v2.0 - 增强版")
        self.setMinimumSize(1200, 800)

        # 创建中央部件和主布局
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # 创建水平分割器
        main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(main_splitter)

        # 左侧：配置区域
        config_widget = QWidget()
        config_layout = QVBoxLayout(config_widget)

        # 创建选项卡部件
        tab_widget = QTabWidget()
        config_layout.addWidget(tab_widget)
        
        # 创建各个选项卡
        password_tab = self.create_password_tab()
        social_tab = self.create_social_tab()
        username_tab = self.create_username_tab()
        ip_tab = self.create_ip_tab()
        site_tab = self.create_site_tab()  # 新增网站特征选项卡
        batch_tab = self.create_batch_tab()  # 新增批量操作选项卡

        tab_widget.addTab(password_tab, "密码字典")
        tab_widget.addTab(social_tab, "社工字典")
        tab_widget.addTab(username_tab, "用户名字典")
        tab_widget.addTab(ip_tab, "IP地址")
        tab_widget.addTab(site_tab, "网站特征")
        tab_widget.addTab(batch_tab, "批量操作")

        # 创建输出区域
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)
        
        output_file_layout = QHBoxLayout()
        output_file_layout.addWidget(QLabel("输出文件:"))
        
        self.output_file_edit = QLineEdit("output.txt")
        output_file_layout.addWidget(self.output_file_edit)
        
        output_file_btn = QPushButton("浏览...")
        output_file_btn.clicked.connect(self.browse_output_file)
        output_file_layout.addWidget(output_file_btn)
        
        self.compress_checkbox = QCheckBox("生成后压缩为.gz格式")

        # 高级选项
        advanced_layout = QHBoxLayout()
        advanced_layout.addWidget(QLabel("进程数:"))

        self.process_spin = QSpinBox()
        self.process_spin.setMinimum(1)
        self.process_spin.setMaximum(32)
        self.process_spin.setValue(4)
        advanced_layout.addWidget(self.process_spin)

        advanced_layout.addWidget(QLabel("批处理大小:"))

        self.batch_size_spin = QSpinBox()
        self.batch_size_spin.setMinimum(1000)
        self.batch_size_spin.setMaximum(100000)
        self.batch_size_spin.setValue(10000)
        self.batch_size_spin.setSingleStep(1000)
        advanced_layout.addWidget(self.batch_size_spin)

        output_layout.addLayout(output_file_layout)
        output_layout.addWidget(self.compress_checkbox)
        output_layout.addLayout(advanced_layout)

        config_layout.addWidget(output_group)

        # 创建进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        config_layout.addWidget(self.progress_bar)
        
        # 创建状态和操作按钮
        status_layout = QHBoxLayout()

        self.status_label = QLabel("就绪")
        status_layout.addWidget(self.status_label)

        status_layout.addStretch()

        self.generate_btn = QPushButton("开始生成")
        self.generate_btn.clicked.connect(self.start_generation)
        status_layout.addWidget(self.generate_btn)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.cancel_generation)
        self.cancel_btn.setEnabled(False)
        status_layout.addWidget(self.cancel_btn)

        config_layout.addLayout(status_layout)

        # 将配置区域添加到分割器
        main_splitter.addWidget(config_widget)

        # 右侧：预览和统计区域
        preview_widget = self.create_preview_widget()
        main_splitter.addWidget(preview_widget)

        # 设置分割器比例 (配置区域:预览区域 = 2:1)
        main_splitter.setSizes([800, 400])

        # 创建状态栏
        self.create_status_bar()

        # 连接选项卡切换事件以更新预览
        tab_widget.currentChanged.connect(self.on_tab_changed)

    def create_preview_widget(self):
        """创建预览区域"""
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)

        # 预览标题
        preview_title = QLabel("实时预览")
        preview_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #2c3e50;")
        preview_layout.addWidget(preview_title)

        # 预览控制
        preview_control_layout = QHBoxLayout()

        self.preview_enabled_checkbox = QCheckBox("启用实时预览")
        self.preview_enabled_checkbox.setChecked(True)
        self.preview_enabled_checkbox.toggled.connect(self.toggle_preview)
        preview_control_layout.addWidget(self.preview_enabled_checkbox)

        preview_control_layout.addStretch()

        self.preview_count_label = QLabel("预览条数: 0")
        preview_control_layout.addWidget(self.preview_count_label)

        preview_layout.addLayout(preview_control_layout)

        # 预览列表
        self.preview_list = QListWidget()
        self.preview_list.setMaximumHeight(200)
        self.preview_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #f8f9fa;
                font-family: 'Consolas', 'Monaco', monospace;
            }
            QListWidget::item {
                padding: 2px;
                border-bottom: 1px solid #ecf0f1;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        preview_layout.addWidget(self.preview_list)

        # 统计信息
        stats_group = QGroupBox("生成统计")
        stats_layout = QVBoxLayout(stats_group)

        self.estimated_count_label = QLabel("预计生成数量: 0")
        self.complexity_label = QLabel("复杂度: 未知")
        self.memory_usage_label = QLabel("预计内存使用: 0 MB")
        self.time_estimate_label = QLabel("预计耗时: 未知")

        stats_layout.addWidget(self.estimated_count_label)
        stats_layout.addWidget(self.complexity_label)
        stats_layout.addWidget(self.memory_usage_label)
        stats_layout.addWidget(self.time_estimate_label)

        preview_layout.addWidget(stats_group)

        # 历史记录
        history_group = QGroupBox("生成历史")
        history_layout = QVBoxLayout(history_group)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels(["时间", "类型", "数量", "文件"])
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.history_table.setMaximumHeight(150)

        history_layout.addWidget(self.history_table)

        preview_layout.addWidget(history_group)

        preview_layout.addStretch()

        return preview_widget

    def create_status_bar(self):
        """创建状态栏"""
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)

        # 添加永久部件
        self.memory_status_label = QLabel("内存: 0%")
        self.cpu_status_label = QLabel("CPU: 0%")
        self.time_status_label = QLabel("运行时间: 00:00:00")

        status_bar.addPermanentWidget(self.memory_status_label)
        status_bar.addPermanentWidget(self.cpu_status_label)
        status_bar.addPermanentWidget(self.time_status_label)

        # 创建定时器更新状态
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status_bar)
        self.status_timer.start(1000)  # 每秒更新一次

    def create_batch_tab(self):
        """创建批量操作选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 批量任务列表
        batch_group = QGroupBox("批量任务管理")
        batch_layout = QVBoxLayout(batch_group)

        # 任务列表
        self.batch_table = QTableWidget()
        self.batch_table.setColumnCount(5)
        self.batch_table.setHorizontalHeaderLabels(["任务名", "类型", "状态", "进度", "操作"])
        self.batch_table.horizontalHeader().setStretchLastSection(True)

        batch_layout.addWidget(self.batch_table)

        # 批量操作按钮
        batch_btn_layout = QHBoxLayout()

        add_batch_btn = QPushButton("添加任务")
        add_batch_btn.clicked.connect(self.add_batch_task)
        batch_btn_layout.addWidget(add_batch_btn)

        start_all_btn = QPushButton("开始全部")
        start_all_btn.clicked.connect(self.start_all_batch_tasks)
        batch_btn_layout.addWidget(start_all_btn)

        pause_all_btn = QPushButton("暂停全部")
        pause_all_btn.clicked.connect(self.pause_all_batch_tasks)
        batch_btn_layout.addWidget(pause_all_btn)

        clear_completed_btn = QPushButton("清除已完成")
        clear_completed_btn.clicked.connect(self.clear_completed_tasks)
        batch_btn_layout.addWidget(clear_completed_btn)

        batch_btn_layout.addStretch()

        batch_layout.addLayout(batch_btn_layout)

        layout.addWidget(batch_group)

        # 模板管理
        template_group = QGroupBox("配置模板")
        template_layout = QVBoxLayout(template_group)

        template_btn_layout = QHBoxLayout()

        save_template_btn = QPushButton("保存当前配置为模板")
        save_template_btn.clicked.connect(self.save_template)
        template_btn_layout.addWidget(save_template_btn)

        load_template_btn = QPushButton("加载模板")
        load_template_btn.clicked.connect(self.load_template)
        template_btn_layout.addWidget(load_template_btn)

        template_btn_layout.addStretch()

        template_layout.addLayout(template_btn_layout)

        # 模板列表
        self.template_list = QListWidget()
        self.template_list.setMaximumHeight(100)
        template_layout.addWidget(self.template_list)

        layout.addWidget(template_group)

        layout.addStretch()

        return tab

    def create_password_tab(self):
        """创建密码字典选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 密码生成模式
        mode_group = QGroupBox("生成模式")
        mode_layout = QVBoxLayout(mode_group)
        
        # 字符集模式
        self.charset_radio = QRadioButton("字符集模式")
        self.charset_radio.setChecked(True)
        mode_layout.addWidget(self.charset_radio)
        
        charset_group = QGroupBox("字符集选项")
        charset_layout = QVBoxLayout(charset_group)
        
        # 字符集选择
        self.digits_checkbox = QCheckBox("数字 (0-9)")
        self.lowercase_checkbox = QCheckBox("小写字母 (a-z)")
        self.uppercase_checkbox = QCheckBox("大写字母 (A-Z)")
        self.special_checkbox = QCheckBox("特殊字符 (!@#$%^&*...)")
        
        self.digits_checkbox.setChecked(True)
        self.lowercase_checkbox.setChecked(True)
        
        charset_layout.addWidget(self.digits_checkbox)
        charset_layout.addWidget(self.lowercase_checkbox)
        charset_layout.addWidget(self.uppercase_checkbox)
        charset_layout.addWidget(self.special_checkbox)
        
        # 自定义字符集
        custom_charset_layout = QHBoxLayout()
        custom_charset_layout.addWidget(QLabel("自定义字符集:"))
        self.custom_charset_edit = QLineEdit()
        custom_charset_layout.addWidget(self.custom_charset_edit)
        charset_layout.addLayout(custom_charset_layout)
        
        # 长度设置
        length_layout = QHBoxLayout()
        length_layout.addWidget(QLabel("长度范围:"))
        
        self.min_length_spin = QSpinBox()
        self.min_length_spin.setMinimum(1)
        self.min_length_spin.setMaximum(16)
        self.min_length_spin.setValue(6)
        length_layout.addWidget(self.min_length_spin)
        
        length_layout.addWidget(QLabel("到"))
        
        self.max_length_spin = QSpinBox()
        self.max_length_spin.setMinimum(1)
        self.max_length_spin.setMaximum(16)
        self.max_length_spin.setValue(8)
        length_layout.addWidget(self.max_length_spin)
        
        charset_layout.addLayout(length_layout)
        
        # 重复限制
        repeat_layout = QHBoxLayout()
        repeat_layout.addWidget(QLabel("最大重复次数:"))
        
        self.repeat_spin = QSpinBox()
        self.repeat_spin.setSpecialValueText("无限制")
        self.repeat_spin.setMinimum(0)
        self.repeat_spin.setMaximum(10)
        self.repeat_spin.setValue(0)
        repeat_layout.addWidget(self.repeat_spin)
        
        charset_layout.addLayout(repeat_layout)
        
        mode_layout.addWidget(charset_group)
        
        # 模式规则
        self.pattern_radio = QRadioButton("模式规则")
        mode_layout.addWidget(self.pattern_radio)
        
        pattern_layout = QHBoxLayout()
        pattern_layout.addWidget(QLabel("模式:"))
        
        self.pattern_edit = QLineEdit()
        self.pattern_edit.setPlaceholderText("例如: p@ss,%^")
        pattern_layout.addWidget(self.pattern_edit)
        
        pattern_layout.addWidget(QLabel("(@=小写字母, ,=大写字母, %=数字, ^=特殊字符)"))
        mode_layout.addLayout(pattern_layout)
        
        # 弱密码模式
        self.weak_radio = QRadioButton("内置弱密码")
        mode_layout.addWidget(self.weak_radio)
        
        weak_layout = QHBoxLayout()
        weak_layout.addWidget(QLabel("服务类型:"))
        
        self.service_combo = QComboBox()
        self.service_combo.addItem("通用", "")
        self.service_combo.addItem("MySQL", "mysql")
        self.service_combo.addItem("SSH", "ssh")
        self.service_combo.addItem("Web服务", "web")
        self.service_combo.addItem("FTP服务", "ftp")
        weak_layout.addWidget(self.service_combo)
        
        mode_layout.addLayout(weak_layout)
        
        layout.addWidget(mode_group)
        
        # 处理选项卡的切换
        self.charset_radio.toggled.connect(self.update_password_ui)
        self.pattern_radio.toggled.connect(self.update_password_ui)
        self.weak_radio.toggled.connect(self.update_password_ui)

        # 连接预览更新
        self.charset_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.pattern_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.weak_radio.toggled.connect(lambda: self.preview_timer.start(300))

        self.digits_checkbox.toggled.connect(lambda: self.preview_timer.start(300))
        self.lowercase_checkbox.toggled.connect(lambda: self.preview_timer.start(300))
        self.uppercase_checkbox.toggled.connect(lambda: self.preview_timer.start(300))
        self.special_checkbox.toggled.connect(lambda: self.preview_timer.start(300))

        self.custom_charset_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.pattern_edit.textChanged.connect(lambda: self.preview_timer.start(500))

        self.min_length_spin.valueChanged.connect(lambda: self.preview_timer.start(300))
        self.max_length_spin.valueChanged.connect(lambda: self.preview_timer.start(300))
        self.service_combo.currentTextChanged.connect(lambda: self.preview_timer.start(300))

        # 数量控制组
        password_count_group = QGroupBox("生成数量控制")
        password_count_layout = QVBoxLayout(password_count_group)

        # 第一行：精确数量输入
        password_exact_row = QHBoxLayout()
        password_exact_row.addWidget(QLabel("生成数量:"))

        self.password_exact_count_spin = QSpinBox()
        self.password_exact_count_spin.setRange(1, 10000000)
        self.password_exact_count_spin.setValue(10000)
        self.password_exact_count_spin.setToolTip("输入要生成的密码数量")
        password_exact_row.addWidget(self.password_exact_count_spin)

        password_exact_row.addWidget(QLabel("个"))
        password_exact_row.addStretch()
        password_count_layout.addLayout(password_exact_row)

        # 第二行：快速数量选择按钮
        password_quick_buttons_layout = QHBoxLayout()
        password_quick_buttons_layout.addWidget(QLabel("快速选择:"))

        # 创建快速数量按钮
        password_quick_amounts = [1000, 5000, 10000, 50000, 100000, 500000]
        for amount in password_quick_amounts:
            btn = QPushButton(f"{amount}")
            btn.setMaximumWidth(60)
            btn.clicked.connect(lambda checked, amt=amount: self.password_exact_count_spin.setValue(amt))
            password_quick_buttons_layout.addWidget(btn)

        password_quick_buttons_layout.addStretch()
        password_count_layout.addLayout(password_quick_buttons_layout)

        layout.addWidget(password_count_group)

        # 连接数量控件
        self.password_exact_count_spin.valueChanged.connect(lambda: self.preview_timer.start(300))

        return tab
    
    def create_social_tab(self):
        """创建社工字典选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        form_layout = QVBoxLayout()
        
        # 姓名
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("姓名:"))
        self.social_name_edit = QLineEdit()
        name_layout.addWidget(self.social_name_edit)
        form_layout.addLayout(name_layout)
        
        # 生日
        birth_layout = QHBoxLayout()
        birth_layout.addWidget(QLabel("生日:"))
        self.social_birth_edit = QLineEdit()
        self.social_birth_edit.setPlaceholderText("格式: YYYYMMDD 或 MMDD")
        birth_layout.addWidget(self.social_birth_edit)
        form_layout.addLayout(birth_layout)
        
        # 手机号
        phone_layout = QHBoxLayout()
        phone_layout.addWidget(QLabel("手机号:"))
        self.social_phone_edit = QLineEdit()
        phone_layout.addWidget(self.social_phone_edit)
        form_layout.addLayout(phone_layout)
        
        # 公司名
        company_layout = QHBoxLayout()
        company_layout.addWidget(QLabel("公司名:"))
        self.social_company_edit = QLineEdit()
        company_layout.addWidget(self.social_company_edit)
        form_layout.addLayout(company_layout)
        
        # 域名
        domain_layout = QHBoxLayout()
        domain_layout.addWidget(QLabel("域名:"))
        self.social_domain_edit = QLineEdit()
        domain_layout.addWidget(self.social_domain_edit)
        form_layout.addLayout(domain_layout)
        
        # 提示信息
        note_label = QLabel("注意: 至少提供一项信息")
        note_label.setStyleSheet("color: blue")
        form_layout.addWidget(note_label)
        
        layout.addLayout(form_layout)

        # 数量控制组
        social_count_group = QGroupBox("生成数量控制")
        social_count_layout = QVBoxLayout(social_count_group)

        # 第一行：精确数量输入
        social_exact_row = QHBoxLayout()
        social_exact_row.addWidget(QLabel("生成数量:"))

        self.social_exact_count_spin = QSpinBox()
        self.social_exact_count_spin.setRange(1, 100000)
        self.social_exact_count_spin.setValue(5000)
        self.social_exact_count_spin.setToolTip("输入要生成的社工密码数量")
        social_exact_row.addWidget(self.social_exact_count_spin)

        social_exact_row.addWidget(QLabel("个"))
        social_exact_row.addStretch()
        social_count_layout.addLayout(social_exact_row)

        # 第二行：快速数量选择按钮
        social_quick_buttons_layout = QHBoxLayout()
        social_quick_buttons_layout.addWidget(QLabel("快速选择:"))

        # 创建快速数量按钮
        social_quick_amounts = [100, 500, 1000, 5000, 10000, 20000]
        for amount in social_quick_amounts:
            btn = QPushButton(f"{amount}")
            btn.setMaximumWidth(60)
            btn.clicked.connect(lambda checked, amt=amount: self.social_exact_count_spin.setValue(amt))
            social_quick_buttons_layout.addWidget(btn)

        social_quick_buttons_layout.addStretch()
        social_count_layout.addLayout(social_quick_buttons_layout)

        layout.addWidget(social_count_group)

        layout.addStretch()

        # 连接预览更新
        self.social_name_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.social_birth_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.social_phone_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.social_company_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.social_domain_edit.textChanged.connect(lambda: self.preview_timer.start(500))

        # 连接数量控件
        self.social_exact_count_spin.valueChanged.connect(lambda: self.preview_timer.start(300))

        return tab
    
    def create_username_tab(self):
        """创建用户名字典选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 用户名生成模式
        mode_group = QGroupBox("生成模式")
        mode_layout = QVBoxLayout(mode_group)
        
        # 中文姓名转拼音
        self.username_names_radio = QRadioButton("从姓名生成")
        self.username_names_radio.setChecked(True)
        mode_layout.addWidget(self.username_names_radio)
        
        names_group = QGroupBox("姓名设置")
        names_layout = QVBoxLayout(names_group)
        
        # 姓名输入
        names_input_layout = QHBoxLayout()
        names_input_layout.addWidget(QLabel("姓名列表:"))
        
        self.username_names_edit = QLineEdit()
        self.username_names_edit.setPlaceholderText("多个姓名用逗号分隔，如 张三,李四")
        names_input_layout.addWidget(self.username_names_edit)
        
        names_layout.addLayout(names_input_layout)
        
        # 姓名文件
        names_file_layout = QHBoxLayout()
        names_file_layout.addWidget(QLabel("姓名文件:"))
        
        self.username_file_edit = QLineEdit()
        names_file_layout.addWidget(self.username_file_edit)
        
        names_file_btn = QPushButton("浏览...")
        names_file_btn.clicked.connect(self.browse_names_file)
        names_file_layout.addWidget(names_file_btn)
        
        names_layout.addLayout(names_file_layout)
        
        # 格式选项
        self.simple_format_checkbox = QCheckBox("仅生成简单格式（不使用所有14种变形）")
        names_layout.addWidget(self.simple_format_checkbox)
        
        # 前缀后缀
        prefix_suffix_layout = QHBoxLayout()
        prefix_suffix_layout.addWidget(QLabel("前缀:"))
        
        self.username_prefix_edit = QLineEdit()
        self.username_prefix_edit.setPlaceholderText("多个前缀用逗号分隔")
        prefix_suffix_layout.addWidget(self.username_prefix_edit)
        
        prefix_suffix_layout.addWidget(QLabel("后缀:"))
        
        self.username_suffix_edit = QLineEdit()
        self.username_suffix_edit.setPlaceholderText("多个后缀用逗号分隔")
        prefix_suffix_layout.addWidget(self.username_suffix_edit)
        
        names_layout.addLayout(prefix_suffix_layout)
        
        mode_layout.addWidget(names_group)
        
        # 常见网站用户名
        self.username_common_radio = QRadioButton("生成常见网站用户名（无需输入姓名）")
        mode_layout.addWidget(self.username_common_radio)

        # 网络设备用户名
        self.username_network_radio = QRadioButton("生成网络设备常见用户名")
        mode_layout.addWidget(self.username_network_radio)

        layout.addWidget(mode_group)

        # 生成类型选择组
        type_group = QGroupBox("生成类型")
        type_layout = QVBoxLayout(type_group)

        # 类型选择
        type_selection_layout = QHBoxLayout()
        type_selection_layout.addWidget(QLabel("用户名类型:"))

        self.username_type_pure_radio = QRadioButton("纯字母")
        self.username_type_pure_radio.setChecked(True)
        self.username_type_pure_radio.setToolTip("只包含字母的用户名，如：zhangsan, admin, user")
        type_selection_layout.addWidget(self.username_type_pure_radio)

        self.username_type_mixed_radio = QRadioButton("字母加数字")
        self.username_type_mixed_radio.setToolTip("包含字母和数字的用户名，如：zhangsan123, admin2024, user001")
        type_selection_layout.addWidget(self.username_type_mixed_radio)

        type_selection_layout.addStretch()
        type_layout.addLayout(type_selection_layout)

        layout.addWidget(type_group)

        # 处理选项卡的切换
        self.username_names_radio.toggled.connect(self.update_username_ui)
        self.username_common_radio.toggled.connect(self.update_username_ui)
        self.username_network_radio.toggled.connect(self.update_username_ui)

        # 数量控制组
        username_count_group = QGroupBox("生成数量控制")
        username_count_layout = QVBoxLayout(username_count_group)

        # 第一行：精确数量输入
        username_exact_row = QHBoxLayout()
        username_exact_row.addWidget(QLabel("生成数量:"))

        self.username_exact_count_spin = QSpinBox()
        self.username_exact_count_spin.setRange(1, 100000)
        self.username_exact_count_spin.setValue(1000)
        self.username_exact_count_spin.setToolTip("输入要生成的用户名数量，如1093")
        username_exact_row.addWidget(self.username_exact_count_spin)

        username_exact_row.addWidget(QLabel("个"))
        username_exact_row.addStretch()
        username_count_layout.addLayout(username_exact_row)

        # 第二行：快速数量选择按钮
        username_quick_buttons_layout = QHBoxLayout()
        username_quick_buttons_layout.addWidget(QLabel("快速选择:"))

        # 创建快速数量按钮
        username_quick_amounts = [100, 500, 1000, 2000, 5000, 10000]
        for amount in username_quick_amounts:
            btn = QPushButton(f"{amount}")
            btn.setMaximumWidth(60)
            btn.clicked.connect(lambda checked, amt=amount: self.username_exact_count_spin.setValue(amt))
            username_quick_buttons_layout.addWidget(btn)

        username_quick_buttons_layout.addStretch()
        username_count_layout.addLayout(username_quick_buttons_layout)

        layout.addWidget(username_count_group)

        # 连接预览更新
        self.username_names_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.username_common_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.username_network_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.username_names_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.simple_format_checkbox.toggled.connect(lambda: self.preview_timer.start(300))

        # 连接类型选择
        self.username_type_pure_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.username_type_mixed_radio.toggled.connect(lambda: self.preview_timer.start(300))

        # 连接数量控件
        self.username_exact_count_spin.valueChanged.connect(lambda: self.preview_timer.start(300))

        return tab
    
    def create_ip_tab(self):
        """创建IP地址选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # IP生成模式
        mode_group = QGroupBox("生成模式")
        mode_layout = QVBoxLayout(mode_group)
        
        # CIDR模式
        self.cidr_radio = QRadioButton("CIDR表示法")
        self.cidr_radio.setChecked(True)
        mode_layout.addWidget(self.cidr_radio)
        
        cidr_layout = QHBoxLayout()
        cidr_layout.addWidget(QLabel("CIDR:"))
        
        self.cidr_edit = QLineEdit()
        self.cidr_edit.setPlaceholderText("例如: 192.168.1.0/24")
        cidr_layout.addWidget(self.cidr_edit)
        
        mode_layout.addLayout(cidr_layout)
        
        # B类网段
        self.b_class_radio = QRadioButton("B类网段")
        mode_layout.addWidget(self.b_class_radio)
        
        b_class_layout = QHBoxLayout()
        b_class_layout.addWidget(QLabel("B类网段前缀:"))
        
        self.b_class_edit = QLineEdit()
        self.b_class_edit.setPlaceholderText("例如: 192.168")
        b_class_layout.addWidget(self.b_class_edit)
        
        mode_layout.addLayout(b_class_layout)
        
        # C类网段
        self.c_class_radio = QRadioButton("C类网段")
        mode_layout.addWidget(self.c_class_radio)
        
        c_class_layout = QHBoxLayout()
        c_class_layout.addWidget(QLabel("C类网段前缀:"))
        
        self.c_class_edit = QLineEdit()
        self.c_class_edit.setPlaceholderText("例如: 192.168.1")
        c_class_layout.addWidget(self.c_class_edit)
        
        mode_layout.addLayout(c_class_layout)
        
        layout.addWidget(mode_group)

        # 数量控制组
        ip_count_group = QGroupBox("生成数量控制")
        ip_count_layout = QVBoxLayout(ip_count_group)

        # 第一行：精确数量输入
        ip_exact_row = QHBoxLayout()
        ip_exact_row.addWidget(QLabel("生成数量:"))

        self.ip_exact_count_spin = QSpinBox()
        self.ip_exact_count_spin.setRange(1, 1000000)
        self.ip_exact_count_spin.setValue(1000)
        self.ip_exact_count_spin.setToolTip("输入要生成的IP地址数量")
        ip_exact_row.addWidget(self.ip_exact_count_spin)

        ip_exact_row.addWidget(QLabel("个"))
        ip_exact_row.addStretch()
        ip_count_layout.addLayout(ip_exact_row)

        # 第二行：快速数量选择按钮
        ip_quick_buttons_layout = QHBoxLayout()
        ip_quick_buttons_layout.addWidget(QLabel("快速选择:"))

        # 创建快速数量按钮
        ip_quick_amounts = [100, 500, 1000, 5000, 10000, 50000]
        for amount in ip_quick_amounts:
            btn = QPushButton(f"{amount}")
            btn.setMaximumWidth(60)
            btn.clicked.connect(lambda checked, amt=amount: self.ip_exact_count_spin.setValue(amt))
            ip_quick_buttons_layout.addWidget(btn)

        ip_quick_buttons_layout.addStretch()
        ip_count_layout.addLayout(ip_quick_buttons_layout)

        layout.addWidget(ip_count_group)

        # 处理选项卡的切换
        self.cidr_radio.toggled.connect(self.update_ip_ui)
        self.b_class_radio.toggled.connect(self.update_ip_ui)
        self.c_class_radio.toggled.connect(self.update_ip_ui)

        # 连接预览更新
        self.cidr_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.b_class_radio.toggled.connect(lambda: self.preview_timer.start(300))
        self.c_class_radio.toggled.connect(lambda: self.preview_timer.start(300))

        self.cidr_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.b_class_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.c_class_edit.textChanged.connect(lambda: self.preview_timer.start(500))

        # 连接数量控件
        self.ip_exact_count_spin.valueChanged.connect(lambda: self.preview_timer.start(300))

        return tab

    def create_site_tab(self):
        """创建网站特征选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 基本信息组
        basic_group = QGroupBox("基本信息")
        basic_layout = QVBoxLayout(basic_group)

        # 目标域名
        domain_layout = QHBoxLayout()
        domain_layout.addWidget(QLabel("目标域名:"))
        self.site_domain_edit = QLineEdit()
        self.site_domain_edit.setPlaceholderText("例如: example.com 或 https://example.com")
        domain_layout.addWidget(self.site_domain_edit)
        basic_layout.addLayout(domain_layout)

        # 公司名称
        company_layout = QHBoxLayout()
        company_layout.addWidget(QLabel("公司名称:"))
        self.site_company_edit = QLineEdit()
        self.site_company_edit.setPlaceholderText("可选，用于生成更多关键词变体")
        company_layout.addWidget(self.site_company_edit)
        basic_layout.addLayout(company_layout)

        layout.addWidget(basic_group)

        # 关键词来源组
        sources_group = QGroupBox("关键词来源")
        sources_layout = QVBoxLayout(sources_group)

        # 手动输入关键词
        keywords_layout = QHBoxLayout()
        keywords_layout.addWidget(QLabel("手动关键词:"))
        self.site_keywords_edit = QLineEdit()
        self.site_keywords_edit.setPlaceholderText("用逗号分隔，例如: admin,user,test,login")
        keywords_layout.addWidget(self.site_keywords_edit)
        sources_layout.addLayout(keywords_layout)

        # 关键词文件
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("关键词文件:"))
        self.site_keyword_file_edit = QLineEdit()
        self.site_keyword_file_edit.setPlaceholderText("选择包含关键词的文件")
        file_layout.addWidget(self.site_keyword_file_edit)

        keyword_file_btn = QPushButton("浏览")
        keyword_file_btn.clicked.connect(self.browse_keyword_file)
        file_layout.addWidget(keyword_file_btn)
        sources_layout.addLayout(file_layout)

        # 网页爬虫选项
        crawl_layout = QHBoxLayout()
        self.site_crawl_checkbox = QCheckBox("启用网页爬虫")
        self.site_crawl_checkbox.setToolTip("从目标网站爬取内容提取关键词")
        crawl_layout.addWidget(self.site_crawl_checkbox)

        crawl_layout.addWidget(QLabel("爬取深度:"))
        self.site_crawl_depth_spin = QSpinBox()
        self.site_crawl_depth_spin.setRange(1, 3)
        self.site_crawl_depth_spin.setValue(1)
        self.site_crawl_depth_spin.setToolTip("爬取网页的深度，建议1-2层")
        crawl_layout.addWidget(self.site_crawl_depth_spin)
        crawl_layout.addStretch()
        sources_layout.addLayout(crawl_layout)

        # rockyou字典
        rockyou_layout = QHBoxLayout()
        rockyou_layout.addWidget(QLabel("rockyou字典:"))
        self.site_rockyou_edit = QLineEdit()
        self.site_rockyou_edit.setPlaceholderText("可选，rockyou.txt文件路径")
        rockyou_layout.addWidget(self.site_rockyou_edit)

        rockyou_btn = QPushButton("浏览")
        rockyou_btn.clicked.connect(self.browse_rockyou_file)
        rockyou_layout.addWidget(rockyou_btn)
        sources_layout.addLayout(rockyou_layout)

        layout.addWidget(sources_group)

        # 生成选项组
        options_group = QGroupBox("生成选项")
        options_layout = QVBoxLayout(options_group)

        # 高级规则
        advanced_layout = QHBoxLayout()
        self.site_advanced_checkbox = QCheckBox("启用高级规则")
        self.site_advanced_checkbox.setChecked(True)
        self.site_advanced_checkbox.setToolTip("包括Leet语转换、关键词翻转、复杂组合等")
        advanced_layout.addWidget(self.site_advanced_checkbox)

        self.site_basic_only_checkbox = QCheckBox("仅基础规则")
        self.site_basic_only_checkbox.setToolTip("只使用基本的关键词+数字/符号组合")
        advanced_layout.addWidget(self.site_basic_only_checkbox)
        advanced_layout.addStretch()
        options_layout.addLayout(advanced_layout)

        layout.addWidget(options_group)

        # 数量控制组
        site_count_group = QGroupBox("生成数量控制")
        site_count_layout = QVBoxLayout(site_count_group)

        # 第一行：精确数量输入
        site_exact_row = QHBoxLayout()
        site_exact_row.addWidget(QLabel("生成数量:"))

        self.site_exact_count_spin = QSpinBox()
        self.site_exact_count_spin.setRange(100, 1000000)
        self.site_exact_count_spin.setValue(10000)
        self.site_exact_count_spin.setToolTip("输入要生成的网站特征密码数量")
        site_exact_row.addWidget(self.site_exact_count_spin)

        site_exact_row.addWidget(QLabel("个"))
        site_exact_row.addStretch()
        site_count_layout.addLayout(site_exact_row)

        # 第二行：快速数量选择按钮
        site_quick_buttons_layout = QHBoxLayout()
        site_quick_buttons_layout.addWidget(QLabel("快速选择:"))

        # 创建快速数量按钮
        site_quick_amounts = [1000, 5000, 10000, 20000, 50000, 100000]
        for amount in site_quick_amounts:
            btn = QPushButton(f"{amount}")
            btn.setMaximumWidth(60)
            btn.clicked.connect(lambda checked, amt=amount: self.site_exact_count_spin.setValue(amt))
            site_quick_buttons_layout.addWidget(btn)

        site_quick_buttons_layout.addStretch()
        site_count_layout.addLayout(site_quick_buttons_layout)

        layout.addWidget(site_count_group)

        # 连接信号
        self.site_domain_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.site_company_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.site_keywords_edit.textChanged.connect(lambda: self.preview_timer.start(500))
        self.site_advanced_checkbox.toggled.connect(lambda: self.preview_timer.start(300))
        self.site_basic_only_checkbox.toggled.connect(lambda: self.preview_timer.start(300))

        # 连接数量控件
        self.site_exact_count_spin.valueChanged.connect(lambda: self.preview_timer.start(300))

        # 互斥选项
        self.site_advanced_checkbox.toggled.connect(
            lambda checked: self.site_basic_only_checkbox.setChecked(False) if checked else None
        )
        self.site_basic_only_checkbox.toggled.connect(
            lambda checked: self.site_advanced_checkbox.setChecked(False) if checked else None
        )

        return tab

    def browse_keyword_file(self):
        """浏览关键词文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择关键词文件", "", "文本文件 (*.txt);;CSV文件 (*.csv);;所有文件 (*)"
        )
        if file_path:
            self.site_keyword_file_edit.setText(file_path)

    def browse_rockyou_file(self):
        """浏览rockyou文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择rockyou.txt文件", "", "文本文件 (*.txt);;所有文件 (*)"
        )
        if file_path:
            self.site_rockyou_edit.setText(file_path)

    def update_password_ui(self):
        """更新密码字典UI状态"""
        charset_enabled = self.charset_radio.isChecked()
        pattern_enabled = self.pattern_radio.isChecked()
        weak_enabled = self.weak_radio.isChecked()
        
        # 启用/禁用相应控件
        self.digits_checkbox.setEnabled(charset_enabled)
        self.lowercase_checkbox.setEnabled(charset_enabled)
        self.uppercase_checkbox.setEnabled(charset_enabled)
        self.special_checkbox.setEnabled(charset_enabled)
        self.custom_charset_edit.setEnabled(charset_enabled)
        self.min_length_spin.setEnabled(charset_enabled)
        self.max_length_spin.setEnabled(charset_enabled)
        self.repeat_spin.setEnabled(charset_enabled)
        
        self.pattern_edit.setEnabled(pattern_enabled)
        
        self.service_combo.setEnabled(weak_enabled)
    
    def update_username_ui(self):
        """更新用户名字典UI状态"""
        names_enabled = self.username_names_radio.isChecked()

        # 启用/禁用相应控件
        self.username_names_edit.setEnabled(names_enabled)
        self.username_file_edit.setEnabled(names_enabled)
        self.simple_format_checkbox.setEnabled(names_enabled)
        self.username_prefix_edit.setEnabled(names_enabled)
        self.username_suffix_edit.setEnabled(names_enabled)
    
    def update_ip_ui(self):
        """更新IP地址UI状态"""
        cidr_enabled = self.cidr_radio.isChecked()
        b_class_enabled = self.b_class_radio.isChecked()
        c_class_enabled = self.c_class_radio.isChecked()
        
        # 启用/禁用相应控件
        self.cidr_edit.setEnabled(cidr_enabled)
        self.b_class_edit.setEnabled(b_class_enabled)
        self.c_class_edit.setEnabled(c_class_enabled)
    
    def browse_output_file(self):
        """浏览输出文件"""
        file_path, _ = QFileDialog.getSaveFileName(self, "选择输出文件", "", "文本文件 (*.txt);;所有文件 (*.*)")
        if file_path:
            self.output_file_edit.setText(file_path)
    
    def browse_names_file(self):
        """浏览姓名文件"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择姓名文件", "", "文本文件 (*.txt);;所有文件 (*.*)")
        if file_path:
            self.username_file_edit.setText(file_path)
    
    def start_generation(self):
        """开始生成字典"""
        # 获取当前选项卡索引
        current_tab = self.centralWidget().findChild(QTabWidget).currentIndex()
        task_type = ["password", "social", "username", "ip", "site", "batch"][current_tab]
        
        # 获取输出文件
        output_file = self.output_file_edit.text()
        if not output_file:
            QMessageBox.warning(self, "警告", "请指定输出文件路径")
            return
        
        # 准备参数
        params = {"output_file": output_file, "compress": self.compress_checkbox.isChecked()}
        
        try:
            # 根据不同的任务类型准备参数
            if task_type == "password":
                if self.charset_radio.isChecked():
                    # 检查是否选择了字符集
                    if not any([
                        self.digits_checkbox.isChecked(),
                        self.lowercase_checkbox.isChecked(),
                        self.uppercase_checkbox.isChecked(),
                        self.special_checkbox.isChecked(),
                        self.custom_charset_edit.text()
                    ]):
                        QMessageBox.warning(self, "警告", "请至少选择一种字符集")
                        return
                    
                    params.update({
                        "digits": self.digits_checkbox.isChecked(),
                        "lowercase": self.lowercase_checkbox.isChecked(),
                        "uppercase": self.uppercase_checkbox.isChecked(),
                        "special": self.special_checkbox.isChecked(),
                        "custom_charset": self.custom_charset_edit.text(),
                        "min_length": self.min_length_spin.value(),
                        "max_length": self.max_length_spin.value(),
                        "max_repeat": self.repeat_spin.value() if self.repeat_spin.value() > 0 else None
                    })
                    
                elif self.pattern_radio.isChecked():
                    pattern = self.pattern_edit.text()
                    if not pattern:
                        QMessageBox.warning(self, "警告", "请输入模式")
                        return
                    params["pattern"] = pattern
                    
                else:  # 弱密码模式
                    params["use_weak"] = True
                    params["service"] = self.service_combo.currentData()

                # 添加精确数量参数
                params["max_count"] = self.password_exact_count_spin.value()
            
            elif task_type == "social":
                # 检查是否提供了至少一项信息
                if not any([
                    self.social_name_edit.text(),
                    self.social_birth_edit.text(),
                    self.social_phone_edit.text(),
                    self.social_company_edit.text(),
                    self.social_domain_edit.text()
                ]):
                    QMessageBox.warning(self, "警告", "请至少提供一项社工信息")
                    return
                
                params.update({
                    "name": self.social_name_edit.text(),
                    "birthday": self.social_birth_edit.text(),
                    "phone": self.social_phone_edit.text(),
                    "company": self.social_company_edit.text(),
                    "domain": self.social_domain_edit.text()
                })

                # 添加精确数量参数
                params["max_count"] = self.social_exact_count_spin.value()
            
            elif task_type == "username":
                if self.username_names_radio.isChecked():
                    # 检查是否提供了姓名
                    if not self.username_names_edit.text() and not self.username_file_edit.text():
                        QMessageBox.warning(self, "警告", "请提供姓名或姓名文件")
                        return

                    params.update({
                        "names": self.username_names_edit.text(),
                        "name_file": self.username_file_edit.text(),
                        "simple_format": self.simple_format_checkbox.isChecked(),
                        "prefix": self.username_prefix_edit.text(),
                        "suffix": self.username_suffix_edit.text()
                    })
                elif self.username_common_radio.isChecked():
                    params["common_users"] = True
                else:
                    params["network_users"] = True

                # 添加类型选择参数
                if self.username_type_pure_radio.isChecked():
                    params["username_type"] = "pure"
                else:
                    params["username_type"] = "mixed"

                # 添加精确数量参数
                params["max_count"] = self.username_exact_count_spin.value()
            
            elif task_type == "ip":
                if self.cidr_radio.isChecked():
                    cidr = self.cidr_edit.text()
                    if not cidr:
                        QMessageBox.warning(self, "警告", "请输入CIDR表示法")
                        return
                    params["cidr"] = cidr
                    
                elif self.b_class_radio.isChecked():
                    b_class = self.b_class_edit.text()
                    if not b_class:
                        QMessageBox.warning(self, "警告", "请输入B类网段前缀")
                        return
                    params["b_class"] = b_class
                    
                else:
                    c_class = self.c_class_edit.text()
                    if not c_class:
                        QMessageBox.warning(self, "警告", "请输入C类网段前缀")
                        return
                    params["c_class"] = c_class

                # 添加精确数量参数
                params["max_count"] = self.ip_exact_count_spin.value()

            elif task_type == "site":
                # 检查是否提供了域名
                domain = self.site_domain_edit.text()
                if not domain:
                    QMessageBox.warning(self, "警告", "请输入目标域名")
                    return

                params.update({
                    "domain": domain,
                    "company": self.site_company_edit.text(),
                    "keywords": self.site_keywords_edit.text(),
                    "keyword_file": self.site_keyword_file_edit.text(),
                    "crawl": self.site_crawl_checkbox.isChecked(),
                    "crawl_depth": self.site_crawl_depth_spin.value(),
                    "rockyou": self.site_rockyou_edit.text(),
                    "advanced": self.site_advanced_checkbox.isChecked() and not self.site_basic_only_checkbox.isChecked(),
                    "max_passwords": self.site_exact_count_spin.value()
                })

            elif task_type == "batch":
                QMessageBox.information(self, "提示", "批量任务功能正在开发中...")
                return

            # 创建并启动工作线程
            self.worker_thread = WorkerThread(task_type, params)
            self.worker_thread.progress_updated.connect(self.update_progress)
            self.worker_thread.task_completed.connect(self.on_task_completed)
            self.worker_thread.task_message.connect(self.show_message)
            self.worker_thread.task_error.connect(self.show_error)
            self.worker_thread.start()
            
            # 更新UI状态
            self.generate_btn.setEnabled(False)
            self.cancel_btn.setEnabled(True)
            self.status_label.setText("正在生成...")
        
        except Exception as e:
            QMessageBox.critical(self, "错误", f"启动生成任务失败: {str(e)}")
    
    def cancel_generation(self):
        """取消生成"""
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
            self.status_label.setText("已取消")
            self.generate_btn.setEnabled(True)
            self.cancel_btn.setEnabled(False)
    
    @Slot(int, int)
    def update_progress(self, current, total):
        """更新进度条"""
        if total > 0:
            percent = int((current / total) * 100)
            self.progress_bar.setValue(percent)
    
    @Slot(int)
    def on_task_completed(self, total):
        """任务完成回调"""
        self.status_label.setText(f"已完成，生成 {total} 条记录")
        self.progress_bar.setValue(100)
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
    
    @Slot(str)
    def show_message(self, message):
        """显示任务消息"""
        self.status_label.setText(message)
    
    @Slot(str)
    def show_error(self, error):
        """显示错误消息"""
        QMessageBox.critical(self, "错误", error)
        self.status_label.setText("发生错误")
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)

    def on_tab_changed(self, index):
        """选项卡切换时更新预览"""
        if self.preview_enabled_checkbox.isChecked():
            self.preview_timer.start(500)  # 延迟500ms更新预览

    def toggle_preview(self, enabled):
        """切换预览功能"""
        if enabled:
            self.update_preview()
        else:
            self.preview_list.clear()
            self.preview_count_label.setText("预览条数: 0")

    def update_preview(self):
        """更新预览内容"""
        if not self.preview_enabled_checkbox.isChecked():
            return

        try:
            # 获取当前选项卡
            tab_widget = self.centralWidget().findChild(QTabWidget)
            current_tab = tab_widget.currentIndex()

            preview_items = []
            estimated_count = 0
            complexity = "未知"

            if current_tab == 0:  # 密码字典
                preview_items, estimated_count, complexity = self.generate_password_preview()
            elif current_tab == 1:  # 社工字典
                preview_items, estimated_count, complexity = self.generate_social_preview()
            elif current_tab == 2:  # 用户名字典
                preview_items, estimated_count, complexity = self.generate_username_preview()
            elif current_tab == 3:  # IP地址
                preview_items, estimated_count, complexity = self.generate_ip_preview()
            elif current_tab == 4:  # 网站特征
                preview_items, estimated_count, complexity = self.generate_site_preview()

            # 更新预览列表
            self.preview_list.clear()
            for item in preview_items[:20]:  # 只显示前20个
                self.preview_list.addItem(str(item))

            # 更新统计信息
            self.preview_count_label.setText(f"预览条数: {len(preview_items)}")
            self.estimated_count_label.setText(f"预计生成数量: {estimated_count:,}")
            self.complexity_label.setText(f"复杂度: {complexity}")

            # 估算内存使用
            memory_mb = estimated_count * 20 / (1024 * 1024)  # 假设每条记录20字节
            self.memory_usage_label.setText(f"预计内存使用: {memory_mb:.1f} MB")

            # 估算时间
            if estimated_count > 0:
                time_seconds = estimated_count / 10000  # 假设每秒生成10000条
                if time_seconds < 60:
                    time_str = f"{time_seconds:.1f} 秒"
                elif time_seconds < 3600:
                    time_str = f"{time_seconds/60:.1f} 分钟"
                else:
                    time_str = f"{time_seconds/3600:.1f} 小时"
                self.time_estimate_label.setText(f"预计耗时: {time_str}")
            else:
                self.time_estimate_label.setText("预计耗时: 未知")

        except Exception as e:
            print(f"预览更新错误: {e}")

    def generate_password_preview(self):
        """生成密码预览"""
        try:
            if self.charset_radio.isChecked():
                from utils.charset import get_charset
                charset = get_charset(
                    self.digits_checkbox.isChecked(),
                    self.lowercase_checkbox.isChecked(),
                    self.uppercase_checkbox.isChecked(),
                    self.special_checkbox.isChecked(),
                    self.custom_charset_edit.text()
                )

                if not charset:
                    return [], 0, "无效"

                min_len = self.min_length_spin.value()
                max_len = self.max_length_spin.value()

                # 生成少量预览
                preview_items = []
                for length in range(min_len, min(min_len + 2, max_len + 1)):
                    count = 0
                    for i in range(min(10, len(charset) ** length)):
                        if count >= 5:  # 每个长度最多5个预览
                            break

                        # 简单生成预览项
                        item = ""
                        temp_i = i
                        for _ in range(length):
                            item = charset[temp_i % len(charset)] + item
                            temp_i //= len(charset)
                        preview_items.append(item)
                        count += 1

                # 计算总数
                total_count = sum(len(charset) ** length for length in range(min_len, max_len + 1))

                # 判断复杂度
                if total_count < 1000:
                    complexity = "简单"
                elif total_count < 100000:
                    complexity = "中等"
                elif total_count < 10000000:
                    complexity = "复杂"
                else:
                    complexity = "极复杂"

                return preview_items, total_count, complexity

            elif self.pattern_radio.isChecked():
                pattern = self.pattern_edit.text()
                if not pattern:
                    return [], 0, "无效"

                # 简单模式预览
                from utils.charset import RULE_MAPPING
                preview_items = []
                estimated_count = 1

                for char in pattern:
                    if char in RULE_MAPPING:
                        estimated_count *= len(RULE_MAPPING[char])

                # 生成几个示例
                for i in range(min(10, estimated_count)):
                    item = ""
                    temp_i = i
                    for char in pattern:
                        if char in RULE_MAPPING:
                            charset = RULE_MAPPING[char]
                            item += charset[temp_i % len(charset)]
                            temp_i //= len(charset)
                        else:
                            item += char
                    preview_items.append(item)

                complexity = "中等" if estimated_count < 100000 else "复杂"
                return preview_items, estimated_count, complexity

            else:  # 弱密码模式
                from config.weak_passwords import get_weak_passwords
                service = self.service_combo.currentData()
                weak_passwords = get_weak_passwords(service)
                return weak_passwords[:10], len(weak_passwords), "简单"

        except Exception as e:
            print(f"密码预览生成错误: {e}")
            return [], 0, "错误"

    def generate_social_preview(self):
        """生成社工字典预览"""
        try:
            name = self.social_name_edit.text()
            birthday = self.social_birth_edit.text()
            phone = self.social_phone_edit.text()
            company = self.social_company_edit.text()
            domain = self.social_domain_edit.text()

            if not any([name, birthday, phone, company, domain]):
                return [], 0, "无效"

            preview_items = []

            # 基础组合预览
            if name:
                preview_items.extend([name, name.lower(), name.upper()])
            if birthday:
                preview_items.extend([birthday, birthday[-4:], birthday[-2:]])
            if phone:
                preview_items.extend([phone[-4:], phone[-6:]])

            # 组合预览
            if name and birthday:
                preview_items.extend([f"{name}{birthday[-4:]}", f"{name.lower()}{birthday[-2:]}"])

            estimated_count = len(preview_items) * 10  # 粗略估算
            return preview_items[:15], estimated_count, "中等"

        except Exception as e:
            print(f"社工预览生成错误: {e}")
            return [], 0, "错误"

    def generate_username_preview(self):
        """生成用户名预览"""
        try:
            if self.username_names_radio.isChecked():
                names_text = self.username_names_edit.text()
                if not names_text:
                    return [], 0, "无效"

                names = [name.strip() for name in names_text.split(",") if name.strip()]
                preview_items = []

                for name in names[:3]:  # 只预览前3个名字
                    preview_items.extend([
                        name.lower(),
                        name.upper(),
                        name.capitalize()
                    ])

                estimated_count = len(names) * 14  # 每个名字14种格式
                return preview_items, estimated_count, "简单"

            elif self.username_common_radio.isChecked():  # 常见网站用户名
                common_users = [
                    "admin", "administrator", "root", "user", "guest", "test",
                    "john", "jane", "mike", "mary", "zhang", "wang", "li",
                    "ceo", "manager", "support", "admin1", "user1", "test1"
                ]
                return common_users, 274, "简单"  # 实际生成274个

            else:  # 网络设备用户名
                network_users = ["admin", "root", "user", "guest", "administrator"]
                return network_users, len(network_users), "简单"

        except Exception as e:
            print(f"用户名预览生成错误: {e}")
            return [], 0, "错误"

    def generate_ip_preview(self):
        """生成IP地址预览"""
        try:
            if self.cidr_radio.isChecked():
                cidr = self.cidr_edit.text()
                if not cidr:
                    return [], 0, "无效"

                # 简单解析CIDR
                if "/" in cidr:
                    network, prefix = cidr.split("/")
                    prefix_len = int(prefix)
                    host_bits = 32 - prefix_len
                    estimated_count = 2 ** host_bits - 2  # 减去网络地址和广播地址

                    # 生成几个示例IP
                    base_parts = network.split(".")
                    preview_items = []
                    for i in range(1, min(11, estimated_count + 1)):
                        ip_parts = base_parts[:]
                        ip_parts[-1] = str(int(ip_parts[-1]) + i)
                        preview_items.append(".".join(ip_parts))

                    complexity = "简单" if estimated_count < 256 else "中等"
                    return preview_items, estimated_count, complexity

            elif self.b_class_radio.isChecked():
                b_class = self.b_class_edit.text()
                if not b_class:
                    return [], 0, "无效"

                estimated_count = 65536  # 256 * 256
                preview_items = [f"{b_class}.0.1", f"{b_class}.0.2", f"{b_class}.1.1"]
                return preview_items, estimated_count, "复杂"

            else:  # C类网段
                c_class = self.c_class_edit.text()
                if not c_class:
                    return [], 0, "无效"

                estimated_count = 254
                preview_items = [f"{c_class}.{i}" for i in range(1, 11)]
                return preview_items, estimated_count, "简单"

        except Exception as e:
            print(f"IP预览生成错误: {e}")
            return [], 0, "错误"

    def generate_site_preview(self):
        """生成网站特征密码预览"""
        try:
            domain = self.site_domain_edit.text()
            if not domain:
                return [], 0, "无效"

            # 简单的域名解析预览
            from utils.domain_parser import DomainParser
            from utils.keyword_variants import KeywordVariantGenerator

            parser = DomainParser()
            variant_gen = KeywordVariantGenerator()

            # 提取域名关键词
            domain_keywords = parser.extract_keywords(domain)
            if not domain_keywords:
                return [], 0, "无关键词"

            # 生成一些预览密码
            preview_items = []
            main_keyword = domain_keywords[0] if domain_keywords else "example"

            # 基础组合
            preview_items.extend([
                f"{main_keyword}123",
                f"{main_keyword}2024",
                f"{main_keyword}!",
                f"{main_keyword.capitalize()}123"
            ])

            # 如果启用高级规则，添加更多变体
            if self.site_advanced_checkbox.isChecked():
                leet_variants = variant_gen.generate_leet_variants([main_keyword])
                if leet_variants:
                    preview_items.extend([
                        f"{leet_variants[0]}123",
                        f"{leet_variants[0]}!"
                    ])

            # 估算总数量
            estimated_count = len(domain_keywords) * 50  # 每个关键词大约50个变体
            if self.site_advanced_checkbox.isChecked():
                estimated_count *= 3  # 高级规则增加更多变体

            # 限制最大数量
            max_passwords = self.site_max_passwords_spin.value()
            estimated_count = min(estimated_count, max_passwords)

            complexity = "简单" if estimated_count < 1000 else "中等" if estimated_count < 5000 else "复杂"

            return preview_items[:10], estimated_count, complexity

        except Exception as e:
            print(f"网站特征预览生成错误: {e}")
            return [], 0, "错误"

    def update_status_bar(self):
        """更新状态栏"""
        try:
            import psutil

            # 更新内存使用
            memory_percent = psutil.virtual_memory().percent
            self.memory_status_label.setText(f"内存: {memory_percent:.1f}%")

            # 更新CPU使用
            cpu_percent = psutil.cpu_percent()
            self.cpu_status_label.setText(f"CPU: {cpu_percent:.1f}%")

            # 更新运行时间（如果有任务在运行）
            if self.worker_thread and self.worker_thread.isRunning():
                # 这里可以添加运行时间计算逻辑
                pass

        except ImportError:
            # 如果没有psutil，显示静态信息
            self.memory_status_label.setText("内存: N/A")
            self.cpu_status_label.setText("CPU: N/A")

    # 批量操作相关方法
    def add_batch_task(self):
        """添加批量任务"""
        QMessageBox.information(self, "提示", "批量任务功能正在开发中...")

    def start_all_batch_tasks(self):
        """开始所有批量任务"""
        QMessageBox.information(self, "提示", "批量任务功能正在开发中...")

    def pause_all_batch_tasks(self):
        """暂停所有批量任务"""
        QMessageBox.information(self, "提示", "批量任务功能正在开发中...")

    def clear_completed_tasks(self):
        """清除已完成的任务"""
        QMessageBox.information(self, "提示", "批量任务功能正在开发中...")

    def save_template(self):
        """保存配置模板"""
        QMessageBox.information(self, "提示", "模板功能正在开发中...")

    def load_template(self):
        """加载配置模板"""
        QMessageBox.information(self, "提示", "模板功能正在开发中...")









def run_gui():
    """运行GUI界面"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())