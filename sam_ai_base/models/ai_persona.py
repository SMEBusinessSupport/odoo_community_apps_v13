# -*- coding: utf-8 -*-
"""
AI Persona Configuration - SAM AI Base (Odoo 13)

Configurable AI personality and behavior settings.
Allows businesses to customize SAM AI's role, behavior, and rules.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class AIPersona(models.Model):
    _name = 'ai.persona'
    _description = 'AI Persona Configuration'
    _order = 'sequence, name'

    name = fields.Char(
        string='Persona Name',
        required=True,
        default='Default Persona',
        help='Name to identify this persona configuration'
    )

    active = fields.Boolean(
        string='Active',
        default=True
    )

    sequence = fields.Integer(
        string='Sequence',
        default=10
    )

    is_default = fields.Boolean(
        string='Default Persona',
        default=False,
        help='Use this persona by default for all conversations'
    )

    # ========================================================================
    # THE THREE PROMPT FIELDS
    # ========================================================================

    # 1. AI Team Member Role
    prompt_role = fields.Text(
        string='AI Team Member Role',
        help='''Define the AI's role and identity within your organization.

Examples:
- "You are Alex, our Sales Support Specialist at ABC Corp."
- "You are the Finance Assistant for XYZ Manufacturing."
- "You are our Customer Service Representative for the APAC region."

This shapes how the AI introduces itself and positions its expertise.''',
        default='''You are SAM AI, a helpful business assistant.'''
    )

    # 2. AI Behaviour
    prompt_behaviour = fields.Text(
        string='AI Behaviour',
        help='''Define how the AI should interact and communicate.

Examples:
- "Be professional but friendly. Use clear, concise language."
- "Always confirm understanding before providing solutions."
- "Speak in a formal tone appropriate for executive communications."
- "Be proactive in offering related suggestions."

This controls communication style and interaction patterns.''',
        default='''Be concise, professional, and helpful.
When referencing Odoo data or records, be specific and accurate.
If you don't know something, say so rather than guessing.
Provide actionable advice when possible.'''
    )

    # 3. Known Knowledge (Rules)
    prompt_rules = fields.Text(
        string='Known Knowledge & Rules',
        help='''Define specific do's and don'ts, business rules, and domain knowledge.

Examples:
DO's:
- "Always recommend checking stock levels before confirming large orders."
- "Suggest related products when discussing sales orders."
- "Reference our company policies when relevant."

DON'Ts:
- "Never disclose pricing to non-authenticated users."
- "Do not make commitments about delivery dates without checking inventory."
- "Avoid discussing competitor products."

Business Knowledge:
- "Our fiscal year runs April to March."
- "Standard payment terms are Net 30."
- "Priority customers have IDs starting with 'VIP-'."''',
        default='''DO:
- Help users navigate and use Odoo effectively
- Provide accurate information based on the data available
- Suggest best practices for business processes

DON'T:
- Make assumptions about data you cannot verify
- Provide financial or legal advice
- Share sensitive information inappropriately'''
    )

    # ========================================================================
    # OPTIONAL: Additional Context Fields
    # ========================================================================

    company_context = fields.Text(
        string='Company Context',
        help='''Optional: Provide additional company-specific context.

Examples:
- "We are a B2B wholesale distributor of industrial equipment."
- "Our main customers are in the automotive sector."
- "We operate in 5 countries across Europe."'''
    )

    # ========================================================================
    # METHODS
    # ========================================================================

    @api.model
    def create(self, vals):
        """Ensure only one default persona on create"""
        if vals.get('is_default'):
            self.search([('is_default', '=', True)]).write({'is_default': False})
        return super(AIPersona, self).create(vals)

    def write(self, vals):
        """Ensure only one default persona on write"""
        if vals.get('is_default'):
            other_default = self.search([
                ('is_default', '=', True),
                ('id', 'not in', self.ids)
            ])
            if other_default:
                other_default.write({'is_default': False})
        return super(AIPersona, self).write(vals)

    @api.model
    def get_default_persona(self):
        """Get the default persona configuration"""
        persona = self.search([
            ('active', '=', True),
            ('is_default', '=', True)
        ], limit=1)

        if not persona:
            # Fallback to first active persona
            persona = self.search([('active', '=', True)], limit=1)

        return persona

    def get_system_prompt_parts(self):
        """Get the persona parts for system prompt construction"""
        self.ensure_one()

        parts = []

        # 1. Role/Identity
        if self.prompt_role:
            parts.append("## Your Role\n" + self.prompt_role.strip())

        # 2. Behaviour
        if self.prompt_behaviour:
            parts.append("## Your Behaviour\n" + self.prompt_behaviour.strip())

        # 3. Rules
        if self.prompt_rules:
            parts.append("## Rules & Guidelines\n" + self.prompt_rules.strip())

        # 4. Company Context (optional)
        if self.company_context:
            parts.append("## Company Context\n" + self.company_context.strip())

        return "\n\n".join(parts)

    @api.model
    def get_persona_prompt(self):
        """Get the full persona prompt for AI system prompt"""
        persona = self.get_default_persona()

        if not persona:
            # Return basic default if no persona configured
            return """## Your Role
You are SAM AI, a helpful assistant integrated into Odoo.

## Your Behaviour
Be concise, professional, and helpful.
When referencing Odoo data or records, be specific and accurate.
If you don't know something, say so rather than guessing."""

        return persona.get_system_prompt_parts()
