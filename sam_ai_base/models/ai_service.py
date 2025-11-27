# -*- coding: utf-8 -*-
"""
AI Service - SAM AI Base (Odoo 13)

Claude/OpenAI API integration service.
Simplified version for basic chat functionality.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import requests
import json
import time
import logging

_logger = logging.getLogger(__name__)


class AIService(models.AbstractModel):
    _name = 'ai.service'
    _description = 'AI Service - Claude/OpenAI API Integration'

    # ========================================================================
    # CORE API METHODS
    # ========================================================================

    @api.model
    def send_message(self, conversation_id, user_message, context_data=None):
        """
        Send a message to AI and get response
        """
        start_time = time.time()

        try:
            # Get provider configuration
            provider = self.env['ai.service.provider'].get_primary_provider()
            if not provider or not provider.api_key:
                raise ValidationError(_('No active AI provider configured with API key'))

            # Get effective model name (from selected_model or manual)
            api_config = provider.get_api_config()
            model_name = api_config['model_name']
            if not model_name:
                raise ValidationError(_('No model configured for provider %s') % provider.name)

            # Get conversation
            conversation = self.env['ai.conversation'].browse(conversation_id)
            if not conversation.exists():
                raise ValidationError(_('Conversation not found'))

            # Build context if provided
            context_text = ""
            if context_data:
                context_text = self._build_context_prompt(context_data)

            # Get conversation history
            history = conversation.get_conversation_history(limit=20)

            # Add user message to conversation
            conversation.add_message('user', user_message)

            # Prepare API request
            messages = []

            # Add context as first user message if available
            if context_text:
                messages.append({
                    'role': 'user',
                    'content': context_text
                })

            # Add conversation history
            messages.extend(history)

            # Add current user message
            messages.append({
                'role': 'user',
                'content': user_message
            })

            # Build system prompt
            system_prompt = self._build_system_prompt()

            # Call API based on provider type
            if provider.provider_type == 'claude':
                api_response = self._call_claude_api(provider, messages, system_prompt, model_name)
            elif provider.provider_type == 'openai':
                api_response = self._call_openai_api(provider, messages, system_prompt, model_name)
            else:
                raise ValidationError(_('Unsupported provider type: %s') % provider.provider_type)

            # Extract response
            assistant_message = api_response['message']
            input_tokens = api_response.get('input_tokens', 0)
            output_tokens = api_response.get('output_tokens', 0)

            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)

            # Add assistant message to conversation
            assistant_msg = conversation.add_message(
                'assistant',
                assistant_message,
                ai_model=model_name,
                ai_provider=provider.provider_type
            )
            assistant_msg.write({
                'response_time_ms': response_time_ms,
                'token_count': output_tokens,
            })

            # Log token usage
            token_usage = self.env['ai.token.usage'].log_usage(
                provider=provider.provider_type,
                model_name=model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                conversation_id=conversation_id,
                context_model=conversation.context_model,
                context_id=conversation.context_id,
                response_time_ms=response_time_ms,
            )

            return {
                'success': True,
                'message': assistant_message,
                'input_tokens': input_tokens,
                'output_tokens': output_tokens,
                'total_tokens': input_tokens + output_tokens,
                'cost': token_usage.cost_usd,
                'response_time_ms': response_time_ms,
                'conversation_id': conversation_id,
            }

        except Exception as e:
            _logger.error("SAM AI service error: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'message': _('I encountered an error. Please try again.'),
            }

    def _call_claude_api(self, provider, messages, system_prompt=None, model_name=None):
        """Call Claude API"""
        if not provider.api_key:
            raise ValidationError(_('Claude API key not configured'))

        # Use provided model_name or get from provider
        if not model_name:
            model_name = provider.get_api_config()['model_name']

        headers = {
            'x-api-key': provider.api_key,
            'anthropic-version': '2023-06-01',
            'content-type': 'application/json',
        }

        endpoint = provider.api_endpoint or 'https://api.anthropic.com/v1/messages'

        payload = {
            'model': model_name,
            'max_tokens': provider.max_tokens or 4096,
            'messages': messages,
        }

        if system_prompt:
            payload['system'] = system_prompt

        _logger.info("Calling Claude API: %s" % model_name)

        response = requests.post(
            endpoint,
            headers=headers,
            json=payload,
            timeout=120
        )

        if response.status_code != 200:
            error_detail = response.text
            _logger.error("Claude API error %s: %s" % (response.status_code, error_detail))
            raise UserError(_(
                'Claude API request failed (HTTP %s):\n%s'
            ) % (response.status_code, error_detail))

        api_response = response.json()

        return {
            'message': api_response['content'][0]['text'],
            'input_tokens': api_response['usage']['input_tokens'],
            'output_tokens': api_response['usage']['output_tokens'],
        }

    def _call_openai_api(self, provider, messages, system_prompt=None, model_name=None):
        """Call OpenAI API"""
        if not provider.api_key:
            raise ValidationError(_('OpenAI API key not configured'))

        # Use provided model_name or get from provider
        if not model_name:
            model_name = provider.get_api_config()['model_name']

        headers = {
            'Authorization': 'Bearer %s' % provider.api_key,
            'content-type': 'application/json',
        }

        endpoint = provider.api_endpoint or 'https://api.openai.com/v1/chat/completions'

        # Build messages list with system prompt
        api_messages = []
        if system_prompt:
            api_messages.append({
                'role': 'system',
                'content': system_prompt
            })
        api_messages.extend(messages)

        payload = {
            'model': model_name,
            'max_tokens': provider.max_tokens or 4096,
            'messages': api_messages,
        }

        _logger.info("Calling OpenAI API: %s" % model_name)

        response = requests.post(
            endpoint,
            headers=headers,
            json=payload,
            timeout=120
        )

        if response.status_code != 200:
            error_detail = response.text
            _logger.error("OpenAI API error %s: %s" % (response.status_code, error_detail))
            raise UserError(_(
                'OpenAI API request failed (HTTP %s):\n%s'
            ) % (response.status_code, error_detail))

        api_response = response.json()

        return {
            'message': api_response['choices'][0]['message']['content'],
            'input_tokens': api_response['usage'].get('prompt_tokens', 0),
            'output_tokens': api_response['usage'].get('completion_tokens', 0),
        }

    def _build_system_prompt(self):
        """Build system prompt for AI with persona and environment awareness"""
        prompt_parts = []

        # 1. Get persona configuration (Role, Behaviour, Rules)
        try:
            persona_prompt = self.env['ai.persona'].get_persona_prompt()
            if persona_prompt:
                prompt_parts.append(persona_prompt)
        except Exception as e:
            _logger.warning("Could not get persona prompt: %s" % e)
            # Fallback to basic prompt
            prompt_parts.append("""## Your Role
You are SAM AI, a helpful assistant integrated into Odoo.

## Your Behaviour
Be concise, professional, and helpful.
When referencing Odoo data or records, be specific and accurate.
If you don't know something, say so rather than guessing.""")

        # 2. Add Odoo integration context
        prompt_parts.append("""## Odoo Integration
You are integrated into an Odoo ERP system.
You can help users with business tasks, answer questions about their data, and provide insights.
Always be accurate when referencing Odoo records and data.""")

        # 3. Get environment context (installed modules, menus, models)
        try:
            env_context = self.env['ai.environment.insight'].get_environment_context()
            if env_context:
                prompt_parts.append("## Your Odoo Environment Knowledge\n\n" + env_context)
        except Exception as e:
            _logger.warning("Could not get environment context: %s" % e)

        return "\n\n".join(prompt_parts)

    def _build_context_prompt(self, context_data):
        """Build context prompt from context data"""
        if not context_data:
            return ""

        parts = ["## Current Context"]

        if context_data.get('model'):
            parts.append("**Model:** %s" % context_data['model'])

        if context_data.get('record_id'):
            parts.append("**Record ID:** %s" % context_data['record_id'])

        if context_data.get('view'):
            parts.append("**View:** %s" % context_data['view'])

        if context_data.get('menu_name'):
            parts.append("**Menu:** %s" % context_data['menu_name'])

        return "\n".join(parts)

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================

    @api.model
    def create_conversation(self, user_message, context_model=None, context_id=None):
        """Create a new conversation and send first message"""
        conversation = self.env['ai.conversation'].create_conversation(
            context_model=context_model,
            context_id=context_id,
        )

        context_data = None
        if context_model and context_id:
            context_data = {
                'model': context_model,
                'record_id': context_id,
            }

        result = self.send_message(conversation.id, user_message, context_data)
        result['conversation_id'] = conversation.id

        return result

    @api.model
    def test_connection(self):
        """Test API connection"""
        provider = self.env['ai.service.provider'].get_primary_provider()
        if not provider:
            return {
                'success': False,
                'error': 'No provider configured'
            }

        messages = [{
            'role': 'user',
            'content': 'Say "Connection successful" to confirm API is working.'
        }]

        try:
            if provider.provider_type == 'claude':
                response = self._call_claude_api(provider, messages)
            elif provider.provider_type == 'openai':
                response = self._call_openai_api(provider, messages)
            else:
                return {'success': False, 'error': 'Unsupported provider'}

            return {
                'success': True,
                'message': response['message'],
                'tokens_used': response['input_tokens'] + response['output_tokens']
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    @api.model
    def get_system_health(self):
        """Check system health"""
        provider = self.env['ai.service.provider'].get_primary_provider()

        if not provider:
            return {
                'status': 'not_configured',
                'message': 'No provider configured',
                'healthy': False
            }

        if not provider.api_key:
            return {
                'status': 'no_api_key',
                'message': 'API key not configured',
                'healthy': False
            }

        return {
            'status': 'healthy',
            'healthy': True,
            'provider': provider.provider_type,
            'model': provider.get_api_config()['model_name'],
        }
