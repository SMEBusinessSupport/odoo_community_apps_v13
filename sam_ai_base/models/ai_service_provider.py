# -*- coding: utf-8 -*-
"""
AI Service Provider Model - SAM AI Base (Odoo 13)
Stores AI provider configurations (Claude, OpenAI, etc.)

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging
import requests
import json

_logger = logging.getLogger(__name__)


class AIProviderModel(models.Model):
    """Available models from AI providers"""
    _name = 'ai.provider.model'
    _description = 'AI Provider Model'
    _order = 'provider_id, name'

    name = fields.Char(
        string='Model Name',
        required=True,
        help='Display name for this model'
    )

    model_id = fields.Char(
        string='Model ID',
        required=True,
        help='Technical model identifier used in API calls'
    )

    provider_id = fields.Many2one(
        'ai.service.provider',
        string='Provider',
        required=True,
        ondelete='cascade'
    )

    provider_type = fields.Selection(
        related='provider_id.provider_type',
        store=True
    )

    description = fields.Text(
        string='Description',
        help='Model description and capabilities'
    )

    context_window = fields.Integer(
        string='Context Window',
        help='Maximum context size in tokens'
    )

    max_output_tokens = fields.Integer(
        string='Max Output Tokens',
        help='Maximum output tokens supported'
    )

    is_available = fields.Boolean(
        string='Available',
        default=True,
        help='Whether this model is currently available'
    )

    input_cost_per_million = fields.Float(
        string='Input Cost (per million tokens)',
        digits=(12, 6),
        help='Cost in USD per million input tokens'
    )

    output_cost_per_million = fields.Float(
        string='Output Cost (per million tokens)',
        digits=(12, 6),
        help='Cost in USD per million output tokens'
    )

    _sql_constraints = [
        ('unique_model_provider', 'unique(model_id, provider_id)',
         'Model ID must be unique per provider!')
    ]


class AIServiceProvider(models.Model):
    _name = 'ai.service.provider'
    _description = 'AI Service Provider Configuration'
    _order = 'sequence, name'

    name = fields.Char(
        string='Provider Name',
        required=True,
        help='Display name for this provider (e.g., "Claude Sonnet 4")'
    )

    active = fields.Boolean(
        string='Active',
        default=True
    )

    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Display order'
    )

    provider_type = fields.Selection([
        ('claude', 'Claude (Anthropic)'),
        ('openai', 'OpenAI'),
        ('local', 'Local Model'),
    ], string='Provider Type', required=True, default='claude',
       help='Which AI provider API to use')

    api_key = fields.Char(
        string='API Key',
        help='API key for the provider'
    )

    api_endpoint = fields.Char(
        string='API Endpoint',
        help='Custom API endpoint (leave blank for default)'
    )

    model_name = fields.Char(
        string='Model Name (Manual)',
        help='Manually entered model identifier (used if no model selected)'
    )

    selected_model_id = fields.Many2one(
        'ai.provider.model',
        string='Selected Model',
        domain="[('provider_id', '=', id)]",
        help='Select from fetched available models'
    )

    available_model_ids = fields.One2many(
        'ai.provider.model',
        'provider_id',
        string='Available Models',
        help='Models fetched from the provider API'
    )

    models_last_fetched = fields.Datetime(
        string='Models Last Fetched',
        readonly=True,
        help='When the model list was last updated from the API'
    )

    is_primary = fields.Boolean(
        string='Primary Provider',
        default=False,
        help='Use this provider by default for new conversations'
    )

    @api.onchange('is_primary')
    def _onchange_is_primary(self):
        """Warn user that setting this as primary will unset others"""
        if self.is_primary and self._origin.id:
            other_primary = self.search([
                ('is_primary', '=', True),
                ('id', '!=', self._origin.id)
            ], limit=1)
            if other_primary:
                return {
                    'warning': {
                        'title': _('Primary Provider'),
                        'message': _('Setting this as primary will unset "%s" as primary provider.') % other_primary.name
                    }
                }

    @api.model
    def create(self, vals):
        """Ensure only one primary provider on create"""
        if vals.get('is_primary'):
            self.search([('is_primary', '=', True)]).write({'is_primary': False})
        return super(AIServiceProvider, self).create(vals)

    def write(self, vals):
        """Ensure only one primary provider on write"""
        if vals.get('is_primary'):
            # Unset all other primary providers
            other_primary = self.search([
                ('is_primary', '=', True),
                ('id', 'not in', self.ids)
            ])
            if other_primary:
                other_primary.write({'is_primary': False})
        return super(AIServiceProvider, self).write(vals)

    max_tokens = fields.Integer(
        string='Max Output Tokens',
        default=4096,
        help='Maximum tokens in response'
    )

    temperature = fields.Float(
        string='Temperature',
        default=0.7,
        help='Creativity level (0.0 = deterministic, 1.0 = creative)'
    )

    # Cost tracking
    input_cost_per_million = fields.Float(
        string='Input Cost (per million tokens)',
        digits=(12, 4),
        help='Cost in USD per million input tokens'
    )

    output_cost_per_million = fields.Float(
        string='Output Cost (per million tokens)',
        digits=(12, 4),
        help='Cost in USD per million output tokens'
    )

    @api.model
    def get_primary_provider(self):
        """Get the primary (default) provider"""
        provider = self.search([
            ('active', '=', True),
            ('is_primary', '=', True)
        ], limit=1)

        if not provider:
            # Fallback to first active provider
            provider = self.search([('active', '=', True)], limit=1)

        return provider

    def get_api_config(self):
        """Get API configuration for this provider"""
        self.ensure_one()
        # Use selected model if available, otherwise fall back to manual model_name
        model = self.selected_model_id.model_id if self.selected_model_id else self.model_name
        return {
            'provider_type': self.provider_type,
            'api_key': self.api_key,
            'api_endpoint': self.api_endpoint,
            'model_name': model,
            'max_tokens': self.max_tokens,
            'temperature': self.temperature,
        }

    def action_fetch_models(self):
        """Fetch available models from the provider API"""
        self.ensure_one()

        if not self.api_key:
            raise UserError(_('Please enter an API key first.'))

        if self.provider_type == 'claude':
            self._fetch_anthropic_models()
        elif self.provider_type == 'openai':
            self._fetch_openai_models()
        elif self.provider_type == 'local':
            raise UserError(_('Local models must be configured manually.'))
        else:
            raise UserError(_('Unknown provider type: %s') % self.provider_type)

        self.models_last_fetched = fields.Datetime.now()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Models Fetched'),
                'message': _('Successfully fetched %d models from %s') % (
                    len(self.available_model_ids), self.name
                ),
                'type': 'success',
                'sticky': False,
            }
        }

    def _fetch_anthropic_models(self):
        """Fetch models from Anthropic API"""
        endpoint = self.api_endpoint or 'https://api.anthropic.com'
        url = f'{endpoint}/v1/models'

        headers = {
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01',
            'Content-Type': 'application/json',
        }

        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()

            self._process_anthropic_models(data)

        except requests.exceptions.RequestException as e:
            _logger.error('Error fetching Anthropic models: %s', str(e))
            raise UserError(_('Error fetching models from Anthropic: %s') % str(e))

    def _process_anthropic_models(self, data):
        """Process Anthropic API response and create/update model records"""
        AIModel = self.env['ai.provider.model']

        # Get existing models for this provider
        existing_models = {m.model_id: m for m in self.available_model_ids}
        fetched_model_ids = set()

        models = data.get('data', [])

        # Known Anthropic model pricing (per million tokens)
        pricing = {
            'claude-sonnet-4': {'input': 3.0, 'output': 15.0},
            'claude-opus-4': {'input': 15.0, 'output': 75.0},
            'claude-3-5-sonnet': {'input': 3.0, 'output': 15.0},
            'claude-3-5-haiku': {'input': 0.80, 'output': 4.0},
            'claude-3-opus': {'input': 15.0, 'output': 75.0},
            'claude-3-sonnet': {'input': 3.0, 'output': 15.0},
            'claude-3-haiku': {'input': 0.25, 'output': 1.25},
        }

        for model_data in models:
            model_id = model_data.get('id', '')
            fetched_model_ids.add(model_id)

            # Find pricing by matching model family
            input_cost = 0.0
            output_cost = 0.0
            for key, costs in pricing.items():
                if key in model_id:
                    input_cost = costs['input']
                    output_cost = costs['output']
                    break

            values = {
                'name': model_data.get('display_name', model_id),
                'model_id': model_id,
                'provider_id': self.id,
                'description': model_data.get('description', ''),
                'is_available': True,
                'input_cost_per_million': input_cost,
                'output_cost_per_million': output_cost,
            }

            if model_id in existing_models:
                existing_models[model_id].write(values)
            else:
                AIModel.create(values)

        # Mark models that weren't returned as unavailable
        for model_id, model in existing_models.items():
            if model_id not in fetched_model_ids:
                model.write({'is_available': False})

    def _fetch_openai_models(self):
        """Fetch models from OpenAI API"""
        endpoint = self.api_endpoint or 'https://api.openai.com'
        url = f'{endpoint}/v1/models'

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
        }

        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()

            self._process_openai_models(data)

        except requests.exceptions.RequestException as e:
            _logger.error('Error fetching OpenAI models: %s', str(e))
            raise UserError(_('Error fetching models from OpenAI: %s') % str(e))

    def _process_openai_models(self, data):
        """Process OpenAI API response and create/update model records"""
        AIModel = self.env['ai.provider.model']

        # Get existing models for this provider
        existing_models = {m.model_id: m for m in self.available_model_ids}
        fetched_model_ids = set()

        models = data.get('data', [])

        # Filter to only include chat models (GPT series)
        chat_prefixes = ('gpt-4', 'gpt-3.5', 'o1', 'o3')

        # Known OpenAI model pricing (per million tokens)
        pricing = {
            'gpt-4o': {'input': 2.50, 'output': 10.0},
            'gpt-4o-mini': {'input': 0.15, 'output': 0.60},
            'gpt-4-turbo': {'input': 10.0, 'output': 30.0},
            'gpt-4': {'input': 30.0, 'output': 60.0},
            'gpt-3.5-turbo': {'input': 0.50, 'output': 1.50},
            'o1-preview': {'input': 15.0, 'output': 60.0},
            'o1-mini': {'input': 3.0, 'output': 12.0},
        }

        for model_data in models:
            model_id = model_data.get('id', '')

            # Only include relevant chat/completion models
            if not any(model_id.startswith(prefix) for prefix in chat_prefixes):
                continue

            # Skip fine-tuned models
            if ':ft-' in model_id or model_id.startswith('ft:'):
                continue

            fetched_model_ids.add(model_id)

            # Find pricing by matching model family
            input_cost = 0.0
            output_cost = 0.0
            for key, costs in pricing.items():
                if model_id.startswith(key) or key in model_id:
                    input_cost = costs['input']
                    output_cost = costs['output']
                    break

            values = {
                'name': model_id,
                'model_id': model_id,
                'provider_id': self.id,
                'description': f'OpenAI {model_id}',
                'is_available': True,
                'input_cost_per_million': input_cost,
                'output_cost_per_million': output_cost,
            }

            if model_id in existing_models:
                existing_models[model_id].write(values)
            else:
                AIModel.create(values)

        # Mark models that weren't returned as unavailable
        for model_id, model in existing_models.items():
            if model_id not in fetched_model_ids:
                model.write({'is_available': False})
