#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块
使用PyQt5创建文件脱敏工具的主界面
"""

import sys
import os
from pathlib import Path
from typing import List, Optional

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QFileDialog, QTextEdit,
                             QProgressBar, QMenuBar, QStatusBar, QMessageBox,
                             QTabWidget, QGroupBox, QCheckBox, QComboBox,
                             QSpinBox, QLineEdit, QApplication)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QIcon, QFont

from src.utils.logger import get_logger
from src.utils.config import config_manager
from src.core.pipeline import ProcessingPipeline

logger = get_logger(__name__)

class ProcessingThread(QThread):
    """文件处理线程"""
    
    # 信号定义
    progress_updated = pyqtSignal(int)  # 进度更新
    status_updated = pyqtSignal(str)    # 状态更新
    file_completed = pyqtSignal(str, dict)  # 文件处理完成
    processing_finished = pyqtSignal(dict)  # 处理完成
    error_occurred = pyqtSignal(str)    # 错误发生
    
    def __init__(self, files: List[str], options: dict):
        super().__init__()
        self.files = files
        self.options = options
        self.pipeline = ProcessingPipeline()
        self.is_running = True
        self.is_paused = False
        
    def run(self):
        """运行处理线程"""
        try:
            total_files = len(self.files)
            processed_files = 0
            results = []
            
            self.status_updated.emit("开始处理文件...")
            
            for i, file_path in enumerate(self.files):
                if not self.is_running:
                    break
                    
                # 检查暂停状态
                while self.is_paused and self.is_running:
                    self.msleep(100)
                    
                if not self.is_running:
                    break
                    
                try:
                    # 更新状态
                    file_name = Path(file_path).name
                    self.status_updated.emit(f"正在处理: {file_name}")
                    
                    # 处理文件
                    result = self.pipeline.process_file(
                        file_path, 
                        self.options
                    )
                    
                    # 更新进度
                    processed_files += 1
                    progress = int(processed_files * 100 / total_files)
                    self.progress_updated.emit(progress)
                    
                    # 发送文件完成信号
                    self.file_completed.emit(file_path, result)
                    results.append(result)
                    
                except Exception as e:
                    error_msg = f"处理文件 {file_name} 时出错: {str(e)}"
                    logger.error(error_msg)
                    self.error_occurred.emit(error_msg)
            
            # 处理完成
            if self.is_running:
                summary = self._generate_summary(results)
                self.processing_finished.emit(summary)
                self.status_updated.emit("处理完成")
            else:
                self.status_updated.emit("处理已停止")
                
        except Exception as e:
            error_msg = f"处理过程中出现错误: {str(e)}"
            logger.error(error_msg)
            self.error_occurred.emit(error_msg)
    
    def pause(self):
        """暂停处理"""
        self.is_paused = True
        
    def resume(self):
        """恢复处理"""
        self.is_paused = False
        
    def stop(self):
        """停止处理"""
        self.is_running = False
        self.is_paused = False
        
    def _generate_summary(self, results: List[dict]) -> dict:
        """生成处理总结"""
        summary = {
            'total_files': len(results),
            'successful_files': len([r for r in results if r.get('success', False)]),
            'failed_files': len([r for r in results if not r.get('success', False)]),
            'total_entities': sum(r.get('total_entities', 0) for r in results),
            'masked_entities': sum(r.get('masked_entities', 0) for r in results),
        }
        return summary


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.title = "文件脱敏工具 v1.0.0"
        self.setWindowTitle(self.title)
        self.setGeometry(100, 100, 1200, 800)
        
        # 初始化变量
        self.selected_files = []
        self.processing_thread = None
        self.is_processing = False
        
        # 初始化UI
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建选项卡
        tab_widget = QTabWidget()
        main_layout.addWidget(tab_widget)
        
        # 文件处理选项卡
        file_tab = self.create_file_tab()
        tab_widget.addTab(file_tab, "文件处理")
        
        # 配置选项卡  
        config_tab = self.create_config_tab()
        tab_widget.addTab(config_tab, "配置设置")
        
        # 日志选项卡
        log_tab = self.create_log_tab()
        tab_widget.addTab(log_tab, "处理日志")
        
        # 创建状态栏
        self.create_status_bar()
        
        # 创建菜单栏
        self.create_menu_bar()
        
    def create_file_tab(self):
        """创建文件处理选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 文件选择区域
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout(file_group)
        
        # 文件选择按钮
        file_btn_layout = QHBoxLayout()
        self.select_files_btn = QPushButton("选择文件")
        self.select_folder_btn = QPushButton("选择文件夹")
        self.clear_files_btn = QPushButton("清空列表")
        
        file_btn_layout.addWidget(self.select_files_btn)
        file_btn_layout.addWidget(self.select_folder_btn)
        file_btn_layout.addWidget(self.clear_files_btn)
        file_btn_layout.addStretch()
        
        file_layout.addLayout(file_btn_layout)
        
        # 文件列表
        self.file_list = QTextEdit()
        self.file_list.setMaximumHeight(150)
        self.file_list.setReadOnly(True)
        file_layout.addWidget(self.file_list)
        
        layout.addWidget(file_group)
        
        # 处理选项区域
        options_group = QGroupBox("处理选项")
        options_layout = QVBoxLayout(options_group)
        
        # 敏感信息类型选择
        sensitive_layout = QHBoxLayout()
        sensitive_layout.addWidget(QLabel("检测类型:"))
        
        self.phone_cb = QCheckBox("电话号码")
        self.email_cb = QCheckBox("邮箱地址")
        self.name_cb = QCheckBox("姓名")
        self.address_cb = QCheckBox("地址")
        self.company_cb = QCheckBox("公司名称")
        self.id_card_cb = QCheckBox("身份证号")
        
        for cb in [self.phone_cb, self.email_cb, self.name_cb, 
                  self.address_cb, self.company_cb, self.id_card_cb]:
            cb.setChecked(True)
            sensitive_layout.addWidget(cb)
            
        sensitive_layout.addStretch()
        options_layout.addLayout(sensitive_layout)
        
        # 云端验证选项
        cloud_layout = QHBoxLayout()
        self.cloud_verify_cb = QCheckBox("启用云端验证")
        self.cloud_verify_cb.setChecked(True)
        cloud_layout.addWidget(self.cloud_verify_cb)
        cloud_layout.addStretch()
        options_layout.addLayout(cloud_layout)
        
        layout.addWidget(options_group)
        
        # 处理控制区域
        control_group = QGroupBox("处理控制")
        control_layout = QVBoxLayout(control_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始处理")
        self.pause_btn = QPushButton("暂停")
        self.stop_btn = QPushButton("停止")
        
        self.start_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; }")
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.pause_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addStretch()
        
        control_layout.addLayout(btn_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        control_layout.addWidget(self.progress_bar)
        
        layout.addWidget(control_group)
        
        # 结果预览区域
        result_group = QGroupBox("处理结果")
        result_layout = QVBoxLayout(result_group)
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        result_layout.addWidget(self.result_text)
        
        layout.addWidget(result_group)
        
        # 连接信号
        self.connect_signals()
        
        return widget
        
    def create_config_tab(self):
        """创建配置选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # OCR配置
        ocr_group = QGroupBox("OCR配置")
        ocr_layout = QVBoxLayout(ocr_group)
        
        ocr_engine_layout = QHBoxLayout()
        ocr_engine_layout.addWidget(QLabel("OCR引擎:"))
        self.ocr_engine_combo = QComboBox()
        self.ocr_engine_combo.addItems(["PaddleOCR", "Tesseract"])
        ocr_engine_layout.addWidget(self.ocr_engine_combo)
        ocr_engine_layout.addStretch()
        ocr_layout.addLayout(ocr_engine_layout)
        
        layout.addWidget(ocr_group)
        
        # 脱敏策略配置
        mask_group = QGroupBox("脱敏策略")
        mask_layout = QVBoxLayout(mask_group)
        
        # 电话号码脱敏
        phone_layout = QHBoxLayout()
        phone_layout.addWidget(QLabel("电话号码:"))
        self.phone_mask_combo = QComboBox()
        self.phone_mask_combo.addItems(["部分遮蔽", "完全替换", "标记替换"])
        phone_layout.addWidget(self.phone_mask_combo)
        phone_layout.addStretch()
        mask_layout.addLayout(phone_layout)
        
        # 姓名脱敏
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("姓名:"))
        self.name_mask_combo = QComboBox()
        self.name_mask_combo.addItems(["假名替换", "标记替换", "部分遮蔽"])
        name_layout.addWidget(self.name_mask_combo)
        name_layout.addStretch()
        mask_layout.addLayout(name_layout)
        
        layout.addWidget(mask_group)
        
        # 云端验证配置
        cloud_group = QGroupBox("云端验证")
        cloud_layout = QVBoxLayout(cloud_group)
        
        provider_layout = QHBoxLayout()
        provider_layout.addWidget(QLabel("服务商:"))
        self.cloud_provider_combo = QComboBox()
        self.cloud_provider_combo.addItems(["OpenAI", "千问", "文心一言"])
        provider_layout.addWidget(self.cloud_provider_combo)
        provider_layout.addStretch()
        cloud_layout.addLayout(provider_layout)
        
        api_layout = QHBoxLayout()
        api_layout.addWidget(QLabel("API Key:"))
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        api_layout.addWidget(self.api_key_edit)
        cloud_layout.addLayout(api_layout)
        
        layout.addWidget(cloud_group)
        
        layout.addStretch()
        
        return widget
        
    def create_log_tab(self):
        """创建日志选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 日志控制
        control_layout = QHBoxLayout()
        self.clear_log_btn = QPushButton("清空日志")
        self.export_log_btn = QPushButton("导出日志")
        control_layout.addWidget(self.clear_log_btn)
        control_layout.addWidget(self.export_log_btn)
        control_layout.addStretch()
        layout.addLayout(control_layout)
        
        # 日志显示
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)
        
        return widget
        
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("准备就绪")
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        file_menu.addAction('打开文件', self.select_files)
        file_menu.addAction('打开文件夹', self.select_folder)
        file_menu.addSeparator()
        file_menu.addAction('退出', self.close)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具')
        tools_menu.addAction('配置设置', self.show_settings)
        tools_menu.addAction('查看日志', self.show_logs)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        help_menu.addAction('关于', self.show_about)
        
    def connect_signals(self):
        """连接信号和槽"""
        self.select_files_btn.clicked.connect(self.select_files)
        self.select_folder_btn.clicked.connect(self.select_folder)
        self.clear_files_btn.clicked.connect(self.clear_files)
        self.start_btn.clicked.connect(self.start_processing)
        self.pause_btn.clicked.connect(self.pause_processing)
        self.stop_btn.clicked.connect(self.stop_processing)
        
    def select_files(self):
        """选择文件"""
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择要处理的文件", "", 
            "支持的文件 (*.pdf *.docx *.xlsx *.txt *.png *.jpg *.jpeg);;所有文件 (*)")
        
        if files:
            self.selected_files.extend(files)
            self.update_file_list()
            
    def select_folder(self):
        """选择文件夹"""
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder:
            # 扫描文件夹中的支持文件
            supported_formats = ['.pdf', '.docx', '.xlsx', '.txt', '.png', '.jpg', '.jpeg']
            folder_path = Path(folder)
            
            for ext in supported_formats:
                files = list(folder_path.rglob(f"*{ext}"))
                self.selected_files.extend([str(f) for f in files])
                
            self.update_file_list()
            
    def clear_files(self):
        """清空文件列表"""
        self.selected_files.clear()
        self.update_file_list()
        
    def update_file_list(self):
        """更新文件列表显示"""
        if self.selected_files:
            file_text = "\\n".join([f"{i+1}. {Path(f).name}" for i, f in enumerate(self.selected_files)])
            self.file_list.setText(f"已选择 {len(self.selected_files)} 个文件:\\n{file_text}")
        else:
            self.file_list.setText("未选择文件")
            
    def start_processing(self):
        """开始处理"""
        if not self.selected_files:
            QMessageBox.warning(self, "警告", "请先选择要处理的文件")
            return
            
        if self.is_processing:
            QMessageBox.information(self, "提示", "正在处理中，请等待处理完成")
            return
        
        try:
            # 获取处理选项
            options = self._get_processing_options()
            
            # 更新UI状态
            self._set_processing_ui_state(True)
            
            # 创建并启动处理线程
            self.processing_thread = ProcessingThread(self.selected_files.copy(), options)
            
            # 连接信号
            self.processing_thread.progress_updated.connect(self.progress_bar.setValue)
            self.processing_thread.status_updated.connect(self.status_bar.showMessage)
            self.processing_thread.file_completed.connect(self._on_file_completed)
            self.processing_thread.processing_finished.connect(self._on_processing_finished)
            self.processing_thread.error_occurred.connect(self._on_error_occurred)
            
            # 启动线程
            self.processing_thread.start()
            self.is_processing = True
            
            logger.info(f"开始处理 {len(self.selected_files)} 个文件")
            self.status_bar.showMessage("正在初始化处理...")
            
        except Exception as e:
            error_msg = f"启动处理时出错: {str(e)}"
            logger.error(error_msg)
            QMessageBox.critical(self, "错误", error_msg)
            self._set_processing_ui_state(False)
    
    def _get_processing_options(self) -> dict:
        """获取处理选项"""
        options = {
            'detection_types': {
                'phone': self.phone_cb.isChecked(),
                'email': self.email_cb.isChecked(),
                'name': self.name_cb.isChecked(),
                'address': self.address_cb.isChecked(),
                'company': self.company_cb.isChecked(),
                'id_card': self.id_card_cb.isChecked(),
            },
            'cloud_verification': self.cloud_verify_cb.isChecked(),
            'masking_strategies': {
                'phone': self._get_masking_strategy(self.phone_mask_combo.currentText()),
                'name': self._get_masking_strategy(self.name_mask_combo.currentText()),
            },
            'ocr_engine': self.ocr_engine_combo.currentText(),
            'cloud_provider': self.cloud_provider_combo.currentText(),
            'api_key': self.api_key_edit.text() if hasattr(self, 'api_key_edit') else '',
        }
        return options
    
    def _get_masking_strategy(self, strategy_text: str) -> str:
        """将中文策略名称转换为英文键"""
        strategy_map = {
            '部分遮蔽': 'partial',
            '完全替换': 'full',
            '假名替换': 'fake',
            '标记替换': 'tag',
            '类型标记': 'tag'
        }
        return strategy_map.get(strategy_text, 'partial')
    
    def _set_processing_ui_state(self, processing: bool):
        """设置处理时的UI状态"""
        self.start_btn.setEnabled(not processing)
        self.pause_btn.setEnabled(processing)
        self.stop_btn.setEnabled(processing)
        self.progress_bar.setVisible(processing)
        
        # 禁用文件选择相关按钮
        self.select_files_btn.setEnabled(not processing)
        self.select_folder_btn.setEnabled(not processing)
        self.clear_files_btn.setEnabled(not processing)
        
        if processing:
            self.progress_bar.setValue(0)
    
    def _on_file_completed(self, file_path: str, result: dict):
        """文件处理完成回调"""
        file_name = Path(file_path).name
        
        if result.get('success', False):
            entities = result.get('total_entities', 0)
            masked = result.get('masked_entities', 0)
            output_path = result.get('output_path', None)
            
            if output_path:
                status = f"✓ {file_name}: 检测到{entities}个敏感信息，脱敏{masked}个，已保存到: {Path(output_path).name}"
            else:
                status = f"✓ {file_name}: 检测到{entities}个敏感信息，脱敏{masked}个"
        else:
            error = result.get('error', '未知错误')
            status = f"✗ {file_name}: 处理失败 - {error}"
        
        # 添加到结果显示
        current_text = self.result_text.toPlainText()
        new_text = f"{current_text}\n{status}" if current_text else status
        self.result_text.setText(new_text)
        
        # 滚动到底部
        cursor = self.result_text.textCursor()
        cursor.movePosition(cursor.End)
        self.result_text.setTextCursor(cursor)
        
        logger.info(status)
    
    def _on_processing_finished(self, summary: dict):
        """处理完成回调"""
        total = summary['total_files']
        success = summary['successful_files']
        failed = summary['failed_files']
        total_entities = summary['total_entities']
        masked_entities = summary['masked_entities']
        
        # 获取输出目录信息
        output_dir = self.processing_thread.pipeline.get_output_directory() if hasattr(self.processing_thread, 'pipeline') else None
        
        summary_text = f"\n{'='*50}\n" \
                      f"处理完成！\n" \
                      f"总文件数: {total}\n" \
                      f"成功: {success}, 失败: {failed}\n" \
                      f"检测敏感信息: {total_entities}个\n" \
                      f"脱敏处理: {masked_entities}个\n"
        
        if output_dir:
            summary_text += f"脱敏文件保存在: {output_dir}\n"
        
        summary_text += f"{'='*50}"
        
        # 添加到结果显示
        current_text = self.result_text.toPlainText()
        self.result_text.setText(f"{current_text}\n{summary_text}")
        
        # 滚动到底部
        cursor = self.result_text.textCursor()
        cursor.movePosition(cursor.End)
        self.result_text.setTextCursor(cursor)
        
        # 更新UI状态
        self._set_processing_ui_state(False)
        self.is_processing = False
        
        # 显示完成消息
        message = f"文件处理完成！\n\n" \
                 f"成功处理: {success}/{total} 个文件\n" \
                 f"检测并脱敏了 {masked_entities} 个敏感信息\n\n"
        
        if output_dir:
            message += f"脱敏文件已保存在:\n{output_dir}"
        
        QMessageBox.information(self, "处理完成", message)
        
        logger.info(f"处理完成: {success}/{total} 个文件成功")
    
    def _on_error_occurred(self, error_message: str):
        """错误发生回调"""
        # 添加到结果显示
        current_text = self.result_text.toPlainText()
        error_text = f"❌ 错误: {error_message}"
        new_text = f"{current_text}\n{error_text}" if current_text else error_text
        self.result_text.setText(new_text)
        
        # 滚动到底部
        cursor = self.result_text.textCursor()
        cursor.movePosition(cursor.End)
        self.result_text.setTextCursor(cursor)
        
        logger.error(error_message)
        
    def pause_processing(self):
        """暂停处理"""
        if self.processing_thread and self.processing_thread.isRunning():
            if self.processing_thread.is_paused:
                # 恢复处理
                self.processing_thread.resume()
                self.pause_btn.setText("暂停")
                self.status_bar.showMessage("已恢复处理")
                logger.info("恢复处理")
            else:
                # 暂停处理
                self.processing_thread.pause()
                self.pause_btn.setText("恢复")
                self.status_bar.showMessage("处理已暂停")
                logger.info("暂停处理")
        
    def stop_processing(self):
        """停止处理"""
        if self.processing_thread and self.processing_thread.isRunning():
            # 停止线程
            self.processing_thread.stop()
            self.processing_thread.wait(3000)  # 等待最多3秒
            
            if self.processing_thread.isRunning():
                # 强制终止
                self.processing_thread.terminate()
                self.processing_thread.wait()
            
            logger.info("处理已停止")
        
        # 重置UI状态
        self._set_processing_ui_state(False)
        self.is_processing = False
        self.pause_btn.setText("暂停")
        self.status_bar.showMessage("处理已停止")
        
        # 添加停止信息到结果显示
        current_text = self.result_text.toPlainText()
        stop_text = "\n⏹ 处理被用户停止"
        self.result_text.setText(f"{current_text}{stop_text}")
        
    def show_settings(self):
        """显示设置"""
        logger.info("显示设置")
        
    def show_logs(self):
        """显示日志"""
        logger.info("显示日志")
        
    def show_about(self):
        """显示关于"""
        QMessageBox.about(self, "关于", "文件脱敏工具 v1.0.0\n\n本地文件敏感信息识别和脱敏工具")
        
    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.is_processing and self.processing_thread and self.processing_thread.isRunning():
            reply = QMessageBox.question(
                self, "确认退出", 
                "正在处理文件，确定要退出吗？", 
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # 停止处理线程
                self.processing_thread.stop()
                self.processing_thread.wait(2000)
                if self.processing_thread.isRunning():
                    self.processing_thread.terminate()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
