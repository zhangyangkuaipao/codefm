#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志管理模块
基于loguru实现的日志功能
"""

import os
import sys
from pathlib import Path
from loguru import logger
from typing import Optional

class LoggerManager:
    """日志管理器"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LoggerManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.setup_logger()
            self._initialized = True
    
    def setup_logger(self, 
                    log_file: str = "logs/app.log",
                    level: str = "INFO",
                    max_size: str = "10MB",
                    backup_count: int = 5):
        """设置日志配置"""
        
        # 移除默认处理器
        logger.remove()
        
        # 添加控制台处理器
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                   "<level>{message}</level>",
            level=level,
            colorize=True
        )
        
        # 创建日志目录
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 添加文件处理器
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            level=level,
            rotation=max_size,
            retention=backup_count,
            compression="zip",
            encoding="utf-8"
        )
        
        logger.info("日志系统初始化完成")
    
    def get_logger(self, name: Optional[str] = None):
        """获取logger实例"""
        if name:
            return logger.bind(name=name)
        return logger

# 全局logger管理器
_logger_manager = LoggerManager()

def get_logger(name: Optional[str] = None):
    """获取logger实例的便捷函数"""
    return _logger_manager.get_logger(name)

def setup_logger(**kwargs):
    """设置日志配置的便捷函数"""
    return _logger_manager.setup_logger(**kwargs)