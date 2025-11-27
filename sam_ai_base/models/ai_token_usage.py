# -*- coding: utf-8 -*-
"""
AI Token Usage Model - SAM AI Base (Odoo 13)

Tracks token consumption for billing and monitoring.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class AITokenUsage(models.Model):
    _name = 'ai.token.usage'
    _description = 'AI Token Usage Tracking'
    _order = 'timestamp desc, id desc'

    # ========================================================================
    # FIELDS
    # ========================================================================

    # Who used it
    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        index=True,
        default=lambda self: self.env.user,
        help='User who consumed these tokens'
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        index=True,
        help='Company context'
    )

    # What conversation
    conversation_id = fields.Many2one(
        'ai.conversation',
        string='Conversation',
        ondelete='cascade',
        index=True,
        help='Conversation these tokens were used in'
    )

    # AI Provider Details
    provider = fields.Selection([
        ('claude', 'Claude (Anthropic)'),
        ('openai', 'OpenAI'),
        ('local', 'Local Model'),
    ], string='Provider Type', required=True, index=True,
       help='Which AI provider was used')

    model_name = fields.Char(
        string='Model',
        required=True,
        index=True,
        help='Specific model used (e.g., claude-sonnet-4-20250514, gpt-4-turbo)'
    )

    # Token Counts
    input_tokens = fields.Integer(
        string='Input Tokens',
        required=True,
        help='Tokens in the prompt/input'
    )

    output_tokens = fields.Integer(
        string='Output Tokens',
        required=True,
        help='Tokens in the response/output'
    )

    total_tokens = fields.Integer(
        string='Total Tokens',
        compute='_compute_total_tokens',
        store=True,
        help='Total tokens used (input + output)'
    )

    # Cost Calculation
    input_cost_per_token = fields.Float(
        string='Input Cost per Token',
        digits=(12, 10),
        help='Cost per input token in USD'
    )

    output_cost_per_token = fields.Float(
        string='Output Cost per Token',
        digits=(12, 10),
        help='Cost per output token in USD'
    )

    cost_usd = fields.Float(
        string='Cost (USD)',
        compute='_compute_cost',
        store=True,
        digits=(12, 6),
        help='Total cost in USD'
    )

    # Context - Where was this used?
    context_model = fields.Char(
        string='Context Model',
        help='Model being worked on'
    )

    context_id = fields.Integer(
        string='Context Record ID',
        help='ID of the record being worked on'
    )

    context_description = fields.Char(
        string='Context',
        help='Human-readable description of context'
    )

    # Timestamp
    timestamp = fields.Datetime(
        string='Timestamp',
        default=fields.Datetime.now,
        required=True,
        index=True
    )

    # Response Performance
    response_time_ms = fields.Integer(
        string='Response Time (ms)',
        help='How long the API call took'
    )

    # ========================================================================
    # COMPUTED FIELDS
    # ========================================================================

    @api.depends('input_tokens', 'output_tokens')
    def _compute_total_tokens(self):
        """Calculate total tokens"""
        for record in self:
            record.total_tokens = record.input_tokens + record.output_tokens

    @api.depends('input_tokens', 'output_tokens', 'input_cost_per_token', 'output_cost_per_token')
    def _compute_cost(self):
        """Calculate cost in USD"""
        for record in self:
            input_cost = record.input_tokens * record.input_cost_per_token
            output_cost = record.output_tokens * record.output_cost_per_token
            record.cost_usd = input_cost + output_cost

    # ========================================================================
    # BUSINESS METHODS
    # ========================================================================

    @api.model
    def log_usage(self, provider, model_name, input_tokens, output_tokens,
                  conversation_id=None, context_model=None, context_id=None,
                  response_time_ms=None):
        """
        Log token usage
        """
        # Get cost per token based on provider and model
        costs = self._get_token_costs(provider, model_name)

        vals = {
            'provider': provider,
            'model_name': model_name,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'input_cost_per_token': costs['input'],
            'output_cost_per_token': costs['output'],
            'conversation_id': conversation_id,
            'context_model': context_model,
            'context_id': context_id,
            'response_time_ms': response_time_ms,
        }

        if context_model and context_id:
            try:
                record = self.env[context_model].browse(context_id)
                if record.exists():
                    vals['context_description'] = "%s: %s" % (record._description, record.display_name)
            except:
                pass

        return self.create(vals)

    @api.model
    def _get_token_costs(self, provider, model_name):
        """
        Get cost per token for a given provider and model
        """
        pricing = {
            'claude': {
                'claude-sonnet-4-20250514': {'input': 0.000003, 'output': 0.000015},
                'claude-3-5-sonnet-20241022': {'input': 0.000003, 'output': 0.000015},
                'claude-3-opus-20240229': {'input': 0.000015, 'output': 0.000075},
                'claude-3-haiku-20240307': {'input': 0.00000025, 'output': 0.00000125},
            },
            'openai': {
                'gpt-4-turbo': {'input': 0.00001, 'output': 0.00003},
                'gpt-4': {'input': 0.00003, 'output': 0.00006},
                'gpt-3.5-turbo': {'input': 0.0000005, 'output': 0.0000015},
            },
            'local': {
                'default': {'input': 0.0, 'output': 0.0},
            }
        }

        provider_pricing = pricing.get(provider, {})
        model_pricing = provider_pricing.get(model_name, provider_pricing.get('default', {'input': 0.0, 'output': 0.0}))

        return model_pricing

    @api.model
    def get_usage_stats(self, user_id=None, company_id=None, date_from=None, date_to=None):
        """
        Get usage statistics
        """
        domain = []
        if user_id:
            domain.append(('user_id', '=', user_id))
        if company_id:
            domain.append(('company_id', '=', company_id))
        if date_from:
            domain.append(('timestamp', '>=', date_from))
        if date_to:
            domain.append(('timestamp', '<=', date_to))

        records = self.search(domain)

        return {
            'total_tokens': sum(records.mapped('total_tokens')),
            'total_cost': sum(records.mapped('cost_usd')),
            'total_calls': len(records),
        }

    # ========================================================================
    # CONSTRAINTS
    # ========================================================================

    _sql_constraints = [
        ('tokens_positive', 'CHECK(input_tokens >= 0 AND output_tokens >= 0)',
         'Token counts must be positive!'),
    ]
