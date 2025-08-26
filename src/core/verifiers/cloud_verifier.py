#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端验证模块
集成大模型API，对脱敏结果进行智能验证
"""

import json
import time
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

from src.utils.logger import get_logger
from src.utils.config import config_manager

logger = get_logger(__name__)

@dataclass
class VerificationResult:
    """验证结果数据类"""
    success: bool                    # 验证是否成功
    confidence: float               # 置信度(0-1)
    is_sensitive_detected: bool     # 是否检测到敏感信息
    detected_entities: List[Dict]   # 检测到的敏感实体
    suggestions: List[str]          # 改进建议
    processing_time: float          # 处理时间
    error_message: str = ""         # 错误信息

class BaseCloudProvider(ABC):
    """云端服务提供商基类"""
    
    @abstractmethod
    async def verify_text(self, text: str, context: Dict[str, Any] = None) -> VerificationResult:
        """验证文本是否还包含敏感信息"""
        pass
        
    @abstractmethod
    def is_available(self) -> bool:
        """检查服务是否可用"""
        pass

class OpenAIProvider(BaseCloudProvider):
    """OpenAI API 提供商"""
    
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo"):
        self.api_key = api_key
        self.model = model
        self.api_url = "https://api.openai.com/v1/chat/completions"
        self.available = bool(api_key)
        
    async def verify_text(self, text: str, context: Dict[str, Any] = None) -> VerificationResult:
        """使用OpenAI API验证文本"""
        logger.info(f"⭐ 开始OpenAI验证，模型: {self.model}")
        logger.debug(f"验证文本长度: {len(text)} 字符")
        logger.debug(f"验证文本预览: {text[:100]}..." if len(text) > 100 else f"验证文本: {text}")
        if context:
            logger.debug(f"上下文信息: {json.dumps(context, ensure_ascii=False)}")
        
        start_time = time.time()
        
        if not self.available:
            logger.warning("❌ OpenAI API key未配置，无法进行云端验证")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message="OpenAI API key未配置"
            )
            
        try:
            # 构建提示词
            prompt = self._build_verification_prompt(text, context)
            logger.debug(f"构建提示词长度: {len(prompt)} 字符")
            logger.debug(f"提示词预览: {prompt[:200]}..." if len(prompt) > 200 else f"提示词: {prompt}")
            
            logger.info(f"🚀 发起OpenAI API请求...")
            
            # 调用OpenAI API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "你是一个专业的敏感信息检测助手。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 500
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, headers=headers, json=payload) as response:
                    logger.debug(f"📡 API响应状态: {response.status}")
                    
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"✅ OpenAI API调用成功")
                        logger.debug(f"响应数据: {json.dumps(result, ensure_ascii=False, indent=2)}")
                        return self._parse_openai_response(result, time.time() - start_time)
                    else:
                        error_text = await response.text()
                        logger.error(f"❌ OpenAI API调用失败: {response.status}, {error_text}")
                        
                        return VerificationResult(
                            success=False,
                            confidence=0.0,
                            is_sensitive_detected=False,
                            detected_entities=[],
                            suggestions=[],
                            processing_time=time.time() - start_time,
                            error_message=f"API调用失败: {response.status}"
                        )
                        
        except Exception as e:
            logger.error(f"OpenAI验证失败: {e}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=time.time() - start_time,
                error_message=str(e)
            )
            
    def _build_verification_prompt(self, text: str, context: Dict[str, Any] = None) -> str:
        """构建验证提示词"""
        prompt = f"""请分析以下文本是否还包含敏感信息：

文本内容：
{text}

请检查是否还包含以下类型的敏感信息：
1. 真实姓名（中文姓名）
2. 电话号码（手机号、固话）
3. 身份证号码
4. 银行卡号
5. 邮箱地址
6. 详细地址
7. 公司名称
8. IP地址
9. 车牌号码

请以JSON格式返回结果：
{{
    "is_sensitive_detected": true/false,
    "confidence": 0.0-1.0,
    "detected_entities": [
        {{
            "type": "敏感信息类型",
            "text": "检测到的文本",
            "start": 开始位置,
            "end": 结束位置,
            "confidence": 置信度
        }}
    ],
    "suggestions": ["改进建议1", "改进建议2"]
}}"""
        
        if context:
            prompt += f"\n\n上下文信息：{json.dumps(context, ensure_ascii=False, indent=2)}"
            
        return prompt
        
    def _parse_openai_response(self, response: Dict, processing_time: float) -> VerificationResult:
        """解析OpenAI响应"""
        logger.debug(f"⚙️  开始解析OpenAI响应...")
        
        try:
            content = response['choices'][0]['message']['content']
            logger.debug(f"响应内容长度: {len(content)} 字符")
            logger.debug(f"响应内容: {content[:200]}..." if len(content) > 200 else f"响应内容: {content}")
            
            # 尝试解析JSON响应
            if content.strip().startswith('{'):
                logger.debug(f"检测到JSON格式响应，尝试解析...")
                result_data = json.loads(content)
                logger.debug(f"解析JSON成功: {json.dumps(result_data, ensure_ascii=False)}")
            else:
                # 如果不是JSON格式，尝试提取信息
                logger.warning(f"响应不是JSON格式，使用文本解析")
                result_data = self._extract_from_text(content)
                
            logger.info(f"✅ OpenAI响应解析成功")
            logger.info(f"检测结果: {'\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f' if result_data.get('is_sensitive_detected', False) else '\u672a\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f'}")
            logger.info(f"置信度: {result_data.get('confidence', 0.8):.2f}")
            
            if result_data.get('detected_entities'):
                logger.info(f"检测到实体: {len(result_data['detected_entities'])} 个")
                for i, entity in enumerate(result_data['detected_entities']):
                    logger.debug(f"  实体 {i+1}: {entity}")
            
            if result_data.get('suggestions'):
                logger.info(f"改进建议: {result_data['suggestions']}")
                
            return VerificationResult(
                success=True,
                confidence=result_data.get('confidence', 0.8),
                is_sensitive_detected=result_data.get('is_sensitive_detected', False),
                detected_entities=result_data.get('detected_entities', []),
                suggestions=result_data.get('suggestions', []),
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.warning(f"解析OpenAI响应失败: {e}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=processing_time,
                error_message=f"响应解析失败: {e}"
            )
            
    def _extract_from_text(self, text: str) -> Dict:
        """从文本中提取验证信息（备用方法）"""
        # 简单的文本分析逻辑
        is_sensitive = any(keyword in text.lower() for keyword in 
                          ['敏感', 'sensitive', '检测到', '发现', '包含'])
        
        return {
            'is_sensitive_detected': is_sensitive,
            'confidence': 0.6,
            'detected_entities': [],
            'suggestions': ['建议进行人工复查'] if is_sensitive else []
        }
        
    def is_available(self) -> bool:
        """检查服务是否可用"""
        return self.available

class QianWenProvider(BaseCloudProvider):
    """阿里千问 API 提供商"""
    
    def __init__(self, api_key: str, model: str = "qwen-turbo"):
        self.api_key = api_key
        self.model = model
        self.api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
        self.available = bool(api_key)
        
    async def verify_text(self, text: str, context: Dict[str, Any] = None) -> VerificationResult:
        """使用千问API验证文本"""
        logger.info(f"⭐ 开始千问验证，模型: {self.model}")
        logger.debug(f"验证文本长度: {len(text)} 字符")
        logger.debug(f"验证文本预览: {text[:100]}..." if len(text) > 100 else f"验证文本: {text}")
        if context:
            logger.debug(f"上下文信息: {json.dumps(context, ensure_ascii=False)}")
        
        start_time = time.time()
        
        if not self.available:
            logger.warning("❌ 千问API key未配置，无法进行云端验证")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message="千问API key未配置"
            )
            
        try:
            prompt = self._build_verification_prompt(text, context)
            logger.debug(f"构建提示词长度: {len(prompt)} 字符")
            logger.debug(f"提示词预览: {prompt[:200]}..." if len(prompt) > 200 else f"提示词: {prompt}")
            
            logger.info(f"🚀 发起千问API请求...")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "input": {
                    "messages": [
                        {"role": "user", "content": prompt}
                    ]
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.api_url, headers=headers, json=payload) as response:
                    logger.debug(f"📡 API响应状态: {response.status}")
                    
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"✅ 千问API调用成功")
                        logger.debug(f"响应数据: {json.dumps(result, ensure_ascii=False, indent=2)}")
                        return self._parse_qianwen_response(result, time.time() - start_time)
                    else:
                        error_text = await response.text()
                        logger.error(f"❌ 千问API调用失败: {response.status}, {error_text}")
                        
                        return VerificationResult(
                            success=False,
                            confidence=0.0,
                            is_sensitive_detected=False,
                            detected_entities=[],
                            suggestions=[],
                            processing_time=time.time() - start_time,
                            error_message=f"API调用失败: {response.status}"
                        )
                        
        except Exception as e:
            logger.error(f"千问验证失败: {e}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=time.time() - start_time,
                error_message=str(e)
            )
            
    def _build_verification_prompt(self, text: str, context: Dict[str, Any] = None) -> str:
        """构建验证提示词"""
        return f"""分析以下文本是否还包含真实的敏感信息：

{text}

注意：
1. 被方括号的标记如“[姓名]”、“[电话号码]”、“[公司名称]”等是脱敏标记，不是真实敏感信息
2. 只有真实的姓名、电话、身份证、邮箱、地址等才算敏感信息
3. 部分遮蔽的信息如“138****1234”仍然算敏感信息

请以JSON格式返回：
{{
    "is_sensitive_detected": true/false,
    "confidence": 0.0-1.0,
    "detected_entities": [
        {{
            "type": "敏感信息类型",
            "value": "检测到的文本"
        }}
    ],
    "suggestions": ["改进建议1", "改进建议2"]
}}"""
        
    def _parse_qianwen_response(self, response: Dict, processing_time: float) -> VerificationResult:
        """解析千问响应"""
        logger.debug(f"⚙️  开始解析千问响应...")
        
        try:
            content = response['output']['text']
            logger.debug(f"响应内容长度: {len(content)} 字符")
            logger.debug(f"响应内容: {content[:200]}..." if len(content) > 200 else f"响应内容: {content}")
            
            # 解析JSON响应
            if content.strip().startswith('{'):
                logger.debug(f"检测到JSON格式响应，尝试解析...")
                result_data = json.loads(content)
                logger.debug(f"解析JSON成功: {json.dumps(result_data, ensure_ascii=False)}")
            else:
                logger.warning(f"响应不是JSON格式，使用文本解析")
                result_data = self._extract_from_text(content)
                
            logger.info(f"✅ 千问响应解析成功")
            logger.info(f"检测结果: {'\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f' if result_data.get('is_sensitive_detected', False) else '\u672a\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f'}")
            logger.info(f"置信度: {result_data.get('confidence', 0.8):.2f}")
            
            if result_data.get('detected_entities'):
                logger.info(f"检测到实体: {len(result_data['detected_entities'])} 个")
                for i, entity in enumerate(result_data['detected_entities']):
                    logger.debug(f"  实体 {i+1}: {entity}")
            
            if result_data.get('suggestions'):
                logger.info(f"改进建议: {result_data['suggestions']}")
                
            return VerificationResult(
                success=True,
                confidence=result_data.get('confidence', 0.8),
                is_sensitive_detected=result_data.get('is_sensitive_detected', False),
                detected_entities=result_data.get('detected_entities', []),
                suggestions=result_data.get('suggestions', []),
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.warning(f"解析千问响应失败: {e}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=processing_time,
                error_message=f"响应解析失败: {e}"
            )
            
    def _extract_from_text(self, text: str) -> Dict:
        """从文本中提取验证信息"""
        is_sensitive = any(keyword in text for keyword in ['敏感', '检测', '发现'])
        return {
            'is_sensitive_detected': is_sensitive,
            'confidence': 0.6,
            'detected_entities': [],
            'suggestions': ['建议人工复查'] if is_sensitive else []
        }
        
    def is_available(self) -> bool:
        """检查服务是否可用"""
        return self.available

class CloudVerifier:
    """云端验证管理器"""
    
    def __init__(self):
        self.providers = {}
        self.current_provider = None
        
        # 初始化可用的提供商
        self._initialize_providers()
        
        logger.info("云端验证器初始化完成")
        
    def _initialize_providers(self):
        """初始化云端服务提供商"""
        try:
            # 从配置获取API密钥
            cloud_config = config_manager.get_cloud_verification_config()
            providers_config = cloud_config.providers
            
            # OpenAI
            openai_config = providers_config.get('openai', {})
            openai_key = openai_config.get('api_key', '')
            if openai_key:
                model = openai_config.get('model', 'gpt-3.5-turbo')
                self.providers['openai'] = OpenAIProvider(openai_key, model)
                logger.info("OpenAI提供商已配置")
                
            # 千问
            qianwen_config = providers_config.get('qianwen', {})
            qianwen_key = qianwen_config.get('api_key', '')
            if qianwen_key:
                model = qianwen_config.get('model', 'qwen-turbo')
                self.providers['qianwen'] = QianWenProvider(qianwen_key, model)
                logger.info("QianWen提供商已配置")
                
            # 设置默认提供商
            if self.providers:
                self.current_provider = list(self.providers.keys())[0]
                logger.info(f"默认云端提供商: {self.current_provider}")
            else:
                logger.warning("未配置任何云端API密钥，云端验证功能不可用")
                
        except Exception as e:
            logger.error(f"初始化云端提供商失败: {e}")
            
    def set_provider(self, provider_name: str, api_key: str) -> bool:
        """设置云端服务提供商"""
        try:
            if provider_name == 'openai':
                self.providers['openai'] = OpenAIProvider(api_key)
            elif provider_name == 'qianwen':
                self.providers['qianwen'] = QianWenProvider(api_key)
            else:
                logger.error(f"不支持的云端提供商: {provider_name}")
                return False
                
            self.current_provider = provider_name
            logger.info(f"云端提供商已设置为: {provider_name}")
            return True
            
        except Exception as e:
            logger.error(f"设置云端提供商失败: {e}")
            return False
            
    async def verify_text(self, text: str, context: Dict[str, Any] = None) -> VerificationResult:
        """验证文本是否包含敏感信息"""
        if not self.current_provider or self.current_provider not in self.providers:
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message="未配置可用的云端验证服务"
            )
            
        provider = self.providers[self.current_provider]
        
        try:
            result = await provider.verify_text(text, context)
            logger.info(f"云端验证完成: 检测敏感信息={result.is_sensitive_detected}, 置信度={result.confidence:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"云端验证失败: {e}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message=str(e)
            )
            
    def verify_text_sync(self, text: str, context: Dict[str, Any] = None) -> VerificationResult:
        """同步版本的文本验证"""
        logger.info(f"⭐ 开始云端验证 (同步模式)")
        logger.info(f"当前提供商: {self.current_provider}")
        logger.debug(f"待验证文本长度: {len(text)} 字符")
        
        if not self.is_available():
            logger.warning("❌ 云端验证服务不可用")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message="云端验证服务不可用"
            )
        
        try:
            logger.debug(f"创建异步事件循环...")
            # 创建新的事件循环
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                logger.info(f"🚀 开始异步验证...")
                result = loop.run_until_complete(self.verify_text(text, context))
                
                logger.info(f"✅ 云端验证完成")
                logger.info(f"验证结果: {'\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f' if result.is_sensitive_detected else '\u672a\u68c0\u6d4b\u5230\u654f\u611f\u4fe1\u606f'}")
                logger.info(f"置信度: {result.confidence:.2f}")
                logger.info(f"处理时间: {result.processing_time:.2f}秒")
                
                if result.detected_entities:
                    logger.info(f"检测到的实体: {len(result.detected_entities)} 个")
                    for i, entity in enumerate(result.detected_entities):
                        logger.debug(f"  {i+1}. {entity}")
                
                if result.suggestions:
                    logger.info(f"改进建议: {result.suggestions}")
                
                return result
            finally:
                logger.debug(f"关闭异步事件循环")
                loop.close()
                
        except Exception as e:
            logger.error(f"❌ 同步云端验证失败: {e}")
            logger.error(f"异常类型: {type(e).__name__}")
            return VerificationResult(
                success=False,
                confidence=0.0,
                is_sensitive_detected=False,
                detected_entities=[],
                suggestions=[],
                processing_time=0,
                error_message=str(e)
            )
            
    async def batch_verify(self, texts: List[str], context: Dict[str, Any] = None) -> List[VerificationResult]:
        """批量验证多个文本"""
        results = []
        
        for i, text in enumerate(texts):
            try:
                logger.info(f"批量验证进度: {i+1}/{len(texts)}")
                result = await self.verify_text(text, context)
                results.append(result)
                
                # 避免API限流，添加短暂延迟
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"批量验证第{i+1}项失败: {e}")
                results.append(VerificationResult(
                    success=False,
                    confidence=0.0,
                    is_sensitive_detected=False,
                    detected_entities=[],
                    suggestions=[],
                    processing_time=0,
                    error_message=str(e)
                ))
                
        return results
        
    def get_available_providers(self) -> List[str]:
        """获取可用的云端提供商列表"""
        return [name for name, provider in self.providers.items() if provider.is_available()]
        
    def is_available(self) -> bool:
        """检查云端验证服务是否可用"""
        return bool(self.get_available_providers())
        
    def get_current_provider(self) -> Optional[str]:
        """获取当前使用的提供商"""
        return self.current_provider
        
    def get_provider_info(self) -> Dict[str, Any]:
        """获取提供商信息"""
        return {
            'current_provider': self.current_provider,
            'available_providers': self.get_available_providers(),
            'total_providers': len(self.providers),
            'is_available': self.is_available()
        }