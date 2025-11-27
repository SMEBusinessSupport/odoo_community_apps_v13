# -*- coding: utf-8 -*-
"""
AI Conversation Model - SAM AI Base (Odoo 13)

Stores conversation threads between users and SAM AI.
Context-aware: can be linked to any model/record in Odoo.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class AIConversation(models.Model):
    _name = 'ai.conversation'
    _description = 'AI Conversation Thread'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    # ========================================================================
    # BASIC FIELDS
    # ========================================================================

    name = fields.Char(
        string='Conversation Title',
        required=True,
        default='New Conversation',
        track_visibility='onchange',
        help='Auto-generated or user-defined conversation title'
    )

    active = fields.Boolean(
        string='Active',
        default=True,
        help='Inactive conversations are archived'
    )

    # User & Ownership
    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        default=lambda self: self.env.user,
        track_visibility='onchange',
        index=True,
        help='User who initiated this conversation'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        help='Company context for this conversation'
    )

    # ========================================================================
    # CONTEXT - Polymorphic relationship to ANY Odoo model
    # ========================================================================

    context_model = fields.Char(
        string='Context Model',
        index=True,
        help='Technical name of the model this conversation is about (e.g., "res.partner", "sale.order")'
    )

    context_id = fields.Integer(
        string='Context Record ID',
        help='ID of the specific record this conversation is about'
    )

    context_description = fields.Char(
        string='Context Description',
        compute='_compute_context_description',
        store=True,
        help='Human-readable description of what this conversation is about'
    )

    # ========================================================================
    # CONVERSATION TYPE & STATUS
    # ========================================================================

    conversation_type = fields.Selection([
        ('general', 'General Query'),
        ('help', 'Help Request'),
        ('debug', 'Debug/Troubleshooting'),
        ('build', 'Building/Creating'),
        ('analysis', 'Data Analysis'),
        ('explain', 'Explain Something'),
    ], string='Type', default='general', track_visibility='onchange',
       help='What kind of conversation is this?')

    status = fields.Selection([
        ('active', 'Active'),
        ('waiting', 'Waiting for Response'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ], string='Status', default='active', track_visibility='onchange')

    # ========================================================================
    # AI MESSAGES
    # ========================================================================

    ai_message_ids = fields.One2many(
        'ai.message',
        'conversation_id',
        string='AI Messages',
        help='All AI conversation messages'
    )

    message_count = fields.Integer(
        string='Message Count',
        compute='_compute_message_stats',
        store=True,
        help='Total number of AI messages'
    )

    last_message_date = fields.Datetime(
        string='Last Message',
        compute='_compute_message_stats',
        store=True,
        help='When was the last message sent?'
    )

    # ========================================================================
    # TOKEN STATISTICS
    # ========================================================================

    total_tokens = fields.Integer(
        string='Total Tokens Used',
        compute='_compute_token_stats',
        store=True,
        help='Total tokens consumed in this conversation'
    )

    total_cost = fields.Float(
        string='Total Cost (USD)',
        compute='_compute_token_stats',
        store=True,
        digits=(12, 6),
        help='Estimated cost of this conversation'
    )

    # ========================================================================
    # MODEL SELECTION
    # ========================================================================

    use_custom_model = fields.Boolean(
        string='Use Custom Model',
        default=False,
        track_visibility='onchange',
        help='Override global config with conversation-specific model'
    )

    ai_provider_id = fields.Many2one(
        'ai.service.provider',
        string='AI Provider',
        track_visibility='onchange',
        help='Which provider to use for this conversation'
    )

    ai_model_name = fields.Char(
        string='Model Name',
        track_visibility='onchange',
        help='Specific model to use (e.g., claude-sonnet-4-20250514)'
    )

    # Metadata
    create_date = fields.Datetime(
        string='Created',
        readonly=True
    )

    # ========================================================================
    # COMPUTED FIELDS
    # ========================================================================

    @api.depends('context_model', 'context_id')
    def _compute_context_description(self):
        """Generate human-readable context description"""
        for record in self:
            if record.context_model and record.context_id:
                try:
                    model = self.env[record.context_model]
                    context_record = model.browse(record.context_id)
                    if context_record.exists():
                        record.context_description = "%s: %s" % (model._description, context_record.display_name)
                    else:
                        record.context_description = "%s (deleted)" % record.context_model
                except Exception as e:
                    _logger.warning("Could not fetch context: %s" % e)
                    record.context_description = "%s #%s" % (record.context_model, record.context_id)
            else:
                record.context_description = "General Conversation"

    @api.depends('ai_message_ids', 'ai_message_ids.create_date')
    def _compute_message_stats(self):
        """Compute message statistics"""
        for record in self:
            record.message_count = len(record.ai_message_ids)
            if record.ai_message_ids:
                record.last_message_date = max(record.ai_message_ids.mapped('create_date'))
            else:
                record.last_message_date = False

    @api.depends('ai_message_ids', 'ai_message_ids.token_count')
    def _compute_token_stats(self):
        """Compute token usage statistics"""
        for record in self:
            token_usage = self.env['ai.token.usage'].search([
                ('conversation_id', '=', record.id)
            ])
            record.total_tokens = sum(token_usage.mapped('total_tokens'))
            record.total_cost = sum(token_usage.mapped('cost_usd'))

    # ========================================================================
    # BUSINESS METHODS
    # ========================================================================

    def add_message(self, role, content, ai_model=None, ai_provider=None):
        """
        Add a message to this conversation
        """
        self.ensure_one()
        vals = {
            'conversation_id': self.id,
            'role': role,
            'content': content,
        }
        if ai_model:
            vals['ai_model'] = ai_model
        if ai_provider:
            vals['ai_provider'] = ai_provider

        return self.env['ai.message'].create(vals)

    def get_conversation_history(self, limit=None, max_tokens=None):
        """
        Get formatted conversation history for sending to AI API
        """
        self.ensure_one()
        messages = self.ai_message_ids.sorted('create_date')

        if not messages:
            return []

        # Token-based pruning if max_tokens specified
        if max_tokens:
            return self._get_history_token_based(messages, max_tokens)

        # Simple limit-based return
        if limit:
            messages = messages[-limit:]

        return [{
            'role': msg.role,
            'content': msg.content,
        } for msg in messages]

    def _get_history_token_based(self, messages, max_tokens):
        """Get conversation history using token-based pruning"""
        if not messages:
            return []

        msg_list = list(messages)
        history = []
        total_tokens = 0

        # Start from the end (most recent) and work backwards
        for msg in reversed(msg_list):
            msg_tokens = len(msg.content) // 4 if msg.content else 0

            if total_tokens + msg_tokens > max_tokens:
                break

            history.insert(0, {
                'role': msg.role,
                'content': msg.content,
            })
            total_tokens += msg_tokens

        # Ensure at least one message
        if len(history) == 0 and len(msg_list) > 0:
            history.append({
                'role': msg_list[-1].role,
                'content': msg_list[-1].content,
            })

        return history

    def set_context(self, model_name, record_id):
        """Set the context for this conversation"""
        self.ensure_one()
        self.write({
            'context_model': model_name,
            'context_id': record_id,
        })

    def archive_conversation(self):
        """Archive this conversation"""
        self.write({
            'status': 'archived',
            'active': False,
        })

    @api.model
    def create_conversation(self, user_id=None, context_model=None, context_id=None, conversation_type='general'):
        """
        Create a new conversation
        """
        vals = {
            'name': 'New Conversation',
            'conversation_type': conversation_type,
            'status': 'active',
        }

        if user_id:
            vals['user_id'] = user_id
        if context_model:
            vals['context_model'] = context_model
        if context_id:
            vals['context_id'] = context_id

        return self.create(vals)

    # ========================================================================
    # CONSTRAINTS
    # ========================================================================

    @api.constrains('context_model', 'context_id')
    def _check_context(self):
        """
        Validate context consistency.

        Allowed combinations:
        - Both empty (general conversation)
        - Model only (viewing a list/kanban without specific record)
        - Both set (viewing a specific record)

        NOT allowed:
        - Record ID without model (makes no sense)
        """
        for record in self:
            # Only invalid case: context_id is set but context_model is not
            if record.context_id and not record.context_model:
                raise ValidationError(
                    'Context record ID cannot be set without a context model'
                )
