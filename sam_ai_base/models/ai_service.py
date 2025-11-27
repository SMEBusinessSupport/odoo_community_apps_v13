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
        """
        Build system prompt for AI with persona and environment awareness.

        The system prompt is built from TWO KNOWLEDGE BASES:

        A. AI PERSONA (Configuration → AI Persona)
           1. AI Team Member Role - WHO is SAM
           2. AI Behaviour - HOW SAM communicates
           3. Rules & Guidelines - DO's/DON'Ts
           4. Company Context - Business background

        B. ENVIRONMENT INSIGHTS (Configuration → Environment Insights)
           1. Database/Odoo Version
           2. Installed Modules - Full categorized list
           3. Menu Structure - Complete navigation tree
           4. Data Models - Available models for reference
        """
        prompt_parts = []

        # =====================================================================
        # KNOWLEDGE BASE A: AI PERSONA
        # =====================================================================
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

        # =====================================================================
        # KNOWLEDGE BASE B: ENVIRONMENT INSIGHTS
        # =====================================================================
        try:
            env_knowledge = self._build_environment_knowledge()
            if env_knowledge:
                prompt_parts.append(env_knowledge)
        except Exception as e:
            _logger.warning("Could not get environment knowledge: %s" % e)

        # =====================================================================
        # ODOO INTEGRATION INSTRUCTIONS
        # =====================================================================
        prompt_parts.append("""## Odoo Integration Instructions
You are integrated into an Odoo ERP system. Key behaviors:
- When users ask "what am I looking at" or "where am I", use the Current User Context provided with their message to tell them exactly which screen/menu they are viewing
- Reference specific menu paths when giving navigation instructions
- Use the installed modules list to understand what features are available
- Be accurate when referencing Odoo records, menus, and data models
- If context shows you're in a specific app (like SAM AI, Sales, etc.), acknowledge that context""")

        return "\n\n".join(prompt_parts)

    def _build_environment_knowledge(self):
        """
        Build comprehensive environment knowledge from Environment Insights.

        Returns detailed information about:
        1. System info (database, version)
        2. Installed modules (full list, categorized)
        3. Menu structure (full navigation tree)
        4. Key data models
        """
        AIInsight = self.env['ai.environment.insight']
        insight = AIInsight.get_or_create_insight()

        if not insight:
            return None

        parts = []
        parts.append("## Your Odoo Environment Knowledge")
        parts.append("")

        # 1. System Info
        parts.append("### System Information")
        parts.append("- **Database:** %s" % (insight.database_name or 'Unknown'))
        parts.append("- **Odoo Version:** %s" % (insight.odoo_version or '13.0'))
        parts.append("")

        # 2. Installed Modules (FULL LIST - not truncated)
        parts.append("### Installed Modules (%d total)" % insight.installed_modules_count)
        if insight.installed_modules_json:
            try:
                modules = json.loads(insight.installed_modules_json)
                # Group by category for readability
                by_category = {}
                for mod in modules:
                    cat = mod.get('category', 'Other')
                    if cat not in by_category:
                        by_category[cat] = []
                    by_category[cat].append(mod['shortdesc'] or mod['name'])

                for cat, mods in sorted(by_category.items()):
                    parts.append("- **%s:** %s" % (cat, ', '.join(mods)))
            except Exception as e:
                _logger.warning("Could not parse modules JSON: %s" % e)
        parts.append("")

        # 3. Menu Structure (FULL TREE - this is critical for context awareness)
        parts.append("### Available Menus (Navigation)")
        if insight.menus_json:
            try:
                menus_data = json.loads(insight.menus_json)

                # Root menus (main apps)
                root_menus = menus_data.get('root_menus', [])
                parts.append("**Main Applications:**")
                for menu in root_menus:
                    parts.append("- %s (Menu ID: %s)" % (menu['name'], menu['id']))

                parts.append("")

                # Build menu paths for context matching
                all_menus = menus_data.get('all_menus', [])
                if all_menus:
                    parts.append("**Menu Paths (for navigation):**")
                    # Create a lookup for menu paths
                    menu_lookup = {m['id']: m for m in all_menus}

                    # Build paths for menus with actions (actual screens)
                    for menu in all_menus:
                        if menu.get('action'):  # Only menus that lead somewhere
                            path = self._build_menu_path(menu, menu_lookup)
                            if path:
                                parts.append("- %s" % path)
            except Exception as e:
                _logger.warning("Could not parse menus JSON: %s" % e)
        parts.append("")

        # 4. Key Data Models (selective - most commonly referenced)
        parts.append("### Key Data Models")
        if insight.models_json:
            try:
                models_data = json.loads(insight.models_json)
                # Filter to commonly used business models
                key_prefixes = ['sale.', 'purchase.', 'stock.', 'account.', 'hr.', 'crm.', 'project.', 'res.partner', 'product.', 'ai.']
                key_models = [m for m in models_data if any(m['model'].startswith(p) for p in key_prefixes)]

                for model in key_models[:50]:  # Limit to 50 most relevant
                    parts.append("- **%s** (%s) - %d fields" % (
                        model['name'],
                        model['model'],
                        model.get('field_count', 0)
                    ))
            except Exception as e:
                _logger.warning("Could not parse models JSON: %s" % e)

        return "\n".join(parts)

    def _build_menu_path(self, menu, menu_lookup, max_depth=5):
        """Build a full menu path string like 'Sales / Orders / Quotations'"""
        path_parts = [menu['name']]
        current = menu
        depth = 0

        while current.get('parent_id') and depth < max_depth:
            parent = menu_lookup.get(current['parent_id'])
            if parent:
                path_parts.insert(0, parent['name'])
                current = parent
                depth += 1
            else:
                break

        return ' / '.join(path_parts)

    def _build_context_prompt(self, context_data):
        """Build context prompt from context data"""
        if not context_data:
            return ""

        parts = ["## Current User Context"]
        parts.append("The user is currently viewing the following area in Odoo:")
        parts.append("")

        # Location description is the most human-readable
        if context_data.get('location_description'):
            parts.append("**Location:** %s" % context_data['location_description'])

        # Menu path shows navigation breadcrumb
        if context_data.get('menu_path'):
            parts.append("**Menu Path:** %s" % context_data['menu_path'])
        elif context_data.get('menu_name'):
            parts.append("**Menu:** %s" % context_data['menu_name'])

        # Action name tells what view/screen they're on
        if context_data.get('action_name'):
            parts.append("**Screen/Action:** %s" % context_data['action_name'])

        # Model info
        if context_data.get('model'):
            parts.append("**Data Model:** %s" % context_data['model'])

        if context_data.get('record_id'):
            parts.append("**Record ID:** %s" % context_data['record_id'])

        if context_data.get('view_type'):
            parts.append("**View Type:** %s" % context_data['view_type'])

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
