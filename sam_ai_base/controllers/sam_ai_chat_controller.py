# -*- coding: utf-8 -*-
"""
SAM AI Chat Controller - HTTP Endpoints (Odoo 13)

Simplified version for sam_ai_base module.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import http
from odoo.http import request
import json
import logging

_logger = logging.getLogger(__name__)


class SamAIChatController(http.Controller):

    # ========================================================================
    # CHAT ENDPOINTS
    # ========================================================================

    @http.route('/sam_ai/chat/send', type='json', auth='user', methods=['POST'])
    def send_message(self, message, conversation_id=None, context_data=None):
        """
        Send a message to SAM AI
        """
        try:
            # Ensure conversation_id is an integer
            if conversation_id:
                conversation_id = int(conversation_id)

            ai_service = request.env['ai.service']

            # Parse context from context_data
            parsed_context = None
            if context_data:
                context_model = context_data.get('model')
                context_id = context_data.get('record_id')
                if context_model and context_id:
                    parsed_context = {
                        'model': context_model,
                        'record_id': context_id,
                    }

            # New conversation or existing?
            if conversation_id:
                result = ai_service.send_message(
                    conversation_id=conversation_id,
                    user_message=message,
                    context_data=parsed_context
                )
            else:
                result = ai_service.create_conversation(
                    user_message=message,
                    context_model=context_data.get('model') if context_data else None,
                    context_id=context_data.get('record_id') if context_data else None,
                )

            return result

        except Exception as e:
            _logger.error("SAM AI chat error: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'message': 'I encountered an error. Please try again.'
            }

    @http.route('/sam_ai/chat/history', type='json', auth='user', methods=['POST'])
    def get_conversation_history(self, conversation_id):
        """Get conversation history"""
        try:
            conversation = request.env['ai.conversation'].browse(conversation_id)

            if not conversation.exists():
                return {
                    'success': False,
                    'error': 'Conversation not found'
                }

            messages = [{
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'created_at': msg.create_date.isoformat() if msg.create_date else None,
                'token_count': msg.token_count,
            } for msg in conversation.ai_message_ids.sorted('create_date')]

            return {
                'success': True,
                'conversation': {
                    'id': conversation.id,
                    'name': conversation.name,
                    'context_model': conversation.context_model,
                    'context_id': conversation.context_id,
                    'context_description': conversation.context_description,
                    'message_count': conversation.message_count,
                    'total_tokens': conversation.total_tokens,
                    'total_cost': conversation.total_cost,
                },
                'messages': messages
            }

        except Exception as e:
            _logger.error("Error fetching conversation history: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/sam_ai/chat/conversations', type='json', auth='user', methods=['POST'])
    def get_user_conversations(self, limit=20):
        """Get user's recent conversations"""
        try:
            user = request.env.user
            conversations = request.env['ai.conversation'].search([
                ('user_id', '=', user.id),
                ('active', '=', True)
            ], limit=limit, order='create_date desc')

            result = [{
                'id': conv.id,
                'name': conv.name,
                'context_description': conv.context_description,
                'message_count': conv.message_count,
                'last_message_date': conv.last_message_date.isoformat() if conv.last_message_date else None,
                'created_at': conv.create_date.isoformat() if conv.create_date else None,
                'status': conv.status,
            } for conv in conversations]

            return {
                'success': True,
                'conversations': result
            }

        except Exception as e:
            _logger.error("Error fetching conversations: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/sam_ai/chat/new', type='json', auth='user', methods=['POST'])
    def new_conversation(self, context_data=None):
        """Create a new conversation"""
        try:
            conversation = request.env['ai.conversation'].create_conversation(
                context_model=context_data.get('model') if context_data else None,
                context_id=context_data.get('record_id') if context_data else None,
            )

            return {
                'success': True,
                'conversation_id': conversation.id,
                'conversation': {
                    'id': conversation.id,
                    'name': conversation.name,
                    'context_description': conversation.context_description,
                }
            }

        except Exception as e:
            _logger.error("Error creating conversation: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/sam_ai/chat/health', type='json', auth='user', methods=['POST'])
    def check_health(self):
        """Check SAM AI system health"""
        try:
            ai_service = request.env['ai.service']
            health = ai_service.get_system_health()
            return health
        except Exception as e:
            _logger.error("Health check failed: %s" % e, exc_info=True)
            return {
                'status': 'error',
                'healthy': False,
                'error': str(e)
            }

    # ========================================================================
    # CONTEXT DETECTION
    # ========================================================================

    @http.route('/sam_ai/context/parse', type='json', auth='user', methods=['POST'])
    def parse_context(self, url):
        """Parse Odoo URL to extract context (Odoo 13 hash-based URLs)"""
        try:
            context = {
                'model': None,
                'record_id': None,
                'action_id': None,
                'action_name': None,
                'view_type': None,
                'menu_name': None,
                'menu_id': None,
                'menu_path': None,
            }

            # Parse Odoo 13 hash-based URLs
            if '#' in url:
                hash_part = url.split('#')[1]
                params = {}
                for param in hash_part.split('&'):
                    if '=' in param:
                        key, value = param.split('=', 1)
                        params[key] = value

                if 'model' in params:
                    context['model'] = params['model']

                if 'id' in params:
                    try:
                        context['record_id'] = int(params['id'])
                    except ValueError:
                        pass

                if 'action' in params:
                    try:
                        action_id = int(params['action'])
                        context['action_id'] = action_id

                        # Look up the action to get its name and related info
                        action = request.env['ir.actions.act_window'].browse(action_id)
                        if action.exists():
                            context['action_name'] = action.name
                            # If no model in URL, get it from the action
                            if not context['model'] and action.res_model:
                                context['model'] = action.res_model
                    except ValueError:
                        context['action_id'] = params['action']
                    except Exception as e:
                        _logger.warning("Could not look up action: %s" % e)

                if 'view_type' in params:
                    context['view_type'] = params['view_type']

                if 'menu_id' in params:
                    try:
                        menu_id = int(params['menu_id'])
                        menu = request.env['ir.ui.menu'].browse(menu_id)
                        if menu.exists():
                            context['menu_name'] = menu.name
                            context['menu_id'] = menu_id

                            # Build full menu path (e.g., "Apps / App Store")
                            menu_path = [menu.name]
                            parent = menu.parent_id
                            while parent:
                                menu_path.insert(0, parent.name)
                                parent = parent.parent_id
                            context['menu_path'] = ' / '.join(menu_path)

                            # Store root menu name
                            context['root_menu'] = menu_path[0] if menu_path else None
                    except Exception as e:
                        _logger.warning("Could not look up menu: %s" % e)

            # Build a human-readable location description
            context['location_description'] = self._build_location_description(context)

            return {
                'success': True,
                'context': context
            }

        except Exception as e:
            _logger.error("Error parsing context: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'context': context
            }

    def _build_location_description(self, context):
        """Build a human-readable description of where the user is"""
        parts = []

        # Menu path is most informative
        if context.get('menu_path'):
            parts.append("Menu: %s" % context['menu_path'])
        elif context.get('menu_name'):
            parts.append("Menu: %s" % context['menu_name'])

        # Action name
        if context.get('action_name'):
            parts.append("View: %s" % context['action_name'])

        # Model and record
        if context.get('model'):
            model_desc = context['model']
            # Try to get human-readable model name
            try:
                ir_model = request.env['ir.model'].search([('model', '=', context['model'])], limit=1)
                if ir_model:
                    model_desc = ir_model.name
            except:
                pass

            if context.get('record_id'):
                parts.append("Record: %s #%s" % (model_desc, context['record_id']))
            else:
                parts.append("Model: %s" % model_desc)

        # View type
        if context.get('view_type'):
            parts.append("View Type: %s" % context['view_type'])

        return ' | '.join(parts) if parts else "General view"

    @http.route('/sam_ai/menu/get_modules', type='json', auth='user', methods=['POST'])
    def get_menu_modules(self):
        """Get Odoo main menu items"""
        try:
            IrUiMenu = request.env['ir.ui.menu']

            # Get root menus (main modules)
            menus = IrUiMenu.search([
                ('parent_id', '=', False),
            ], order='sequence')

            modules = [{
                'id': menu.id,
                'menu_id': menu.id,
                'name': menu.name,
                'sequence': menu.sequence,
            } for menu in menus]

            return {
                'success': True,
                'modules': modules
            }

        except Exception as e:
            _logger.error("Error getting menu modules: %s" % e, exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'modules': []
            }
