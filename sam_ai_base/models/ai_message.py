# -*- coding: utf-8 -*-
"""
AI Message Model - SAM AI Base (Odoo 13)

Individual messages within conversations.
Stores user and assistant messages with token tracking.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class AIMessage(models.Model):
    _name = 'ai.message'
    _description = 'AI Message'
    _order = 'create_date asc, id asc'

    # ========================================================================
    # FIELDS
    # ========================================================================

    # Conversation Reference
    conversation_id = fields.Many2one(
        'ai.conversation',
        string='Conversation',
        required=True,
        ondelete='cascade',
        index=True,
        help='Conversation this message belongs to'
    )

    # Message Content
    role = fields.Selection([
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ], string='Role', required=True, index=True,
       help='Who sent this message?')

    content = fields.Text(
        string='Content',
        required=True,
        help='The actual message content'
    )

    # Token Tracking
    token_count = fields.Integer(
        string='Token Count',
        help='Approximate token count for this message'
    )

    cost = fields.Float(
        string='Cost (USD)',
        digits=(12, 6),
        help='Cost for this specific message (if tracked)'
    )

    is_system = fields.Boolean(
        string='System Message',
        default=False,
        help='True if this is a system-generated message'
    )

    # Metadata
    create_date = fields.Datetime(
        string='Sent',
        readonly=True,
        index=True
    )

    # User Context (denormalized for easy filtering)
    user_id = fields.Many2one(
        'res.users',
        string='User',
        related='conversation_id.user_id',
        store=True,
        readonly=True,
        help='User who owns this conversation'
    )

    # AI Model Info (for assistant messages)
    ai_model = fields.Char(
        string='AI Model',
        help='Which AI model generated this response (e.g., claude-sonnet-4-20250514)'
    )

    ai_provider = fields.Selection([
        ('claude', 'Claude (Anthropic)'),
        ('openai', 'OpenAI'),
        ('local', 'Local Model'),
    ], string='AI Provider',
       help='Which AI provider was used')

    # Response Metadata
    response_time_ms = fields.Integer(
        string='Response Time (ms)',
        help='How long did the AI take to respond?'
    )

    # ========================================================================
    # BUSINESS METHODS
    # ========================================================================

    @api.model
    def create(self, vals):
        """Override create to estimate tokens if not provided"""
        if not vals.get('token_count') and vals.get('content'):
            # Simple token estimation: ~4 characters per token
            vals['token_count'] = len(vals['content']) // 4
        return super(AIMessage, self).create(vals)

    def get_formatted_message(self):
        """Get message formatted for display"""
        self.ensure_one()
        return {
            'role': self.role,
            'content': self.content,
            'timestamp': self.create_date.isoformat() if self.create_date else None,
            'tokens': self.token_count,
        }

    def to_dict(self):
        """Convert message to dictionary"""
        self.ensure_one()
        return {
            'id': self.id,
            'role': self.role,
            'content': self.content,
            'tokens': self.token_count,
            'cost': self.cost,
            'is_system': self.is_system,
            'create_date': self.create_date.isoformat() if self.create_date else None,
        }

    # ========================================================================
    # CONSTRAINTS
    # ========================================================================

    @api.constrains('role', 'ai_model')
    def _check_ai_model(self):
        """Assistant messages should have ai_model set"""
        for record in self:
            if record.role == 'assistant' and not record.ai_model:
                _logger.warning("Assistant message %s created without ai_model" % record.id)
