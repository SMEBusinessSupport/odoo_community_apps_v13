# -*- coding: utf-8 -*-
{
    'name': 'SAM AI Base',
    'version': '13.0.1.0.0',
    'category': 'Productivity',
    'license': 'LGPL-3',
    'summary': 'SAM AI Base Module - Simplified chat interface with Claude/OpenAI integration',
    'description': """
SAM AI Base - Simplified AI Chat Interface
==========================================

A streamlined AI chat module for Odoo 13 featuring:

Core Features:
--------------
* Claude/OpenAI API integration
* Floating chat bubble with overlay interface
* Conversation and message persistence
* Token usage tracking and cost monitoring
* Context-aware chat (knows where you are in Odoo)
* Multi-provider support (Claude, OpenAI)

Architecture:
-------------
This is a standalone module - no memory system, no workflows.
Perfect for businesses wanting simple AI chat without complexity.

Based on the SAM AI V3 architecture, ported to Odoo 13.
    """,
    'author': 'Anthony Gardiner - Odoo Consulting & Claude AI',
    'maintainer': 'Anthony Gardiner <anthony@sme.ec>',
    'website': 'https://sme.ec',
    'depends': [
        'base',
        'web',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/ai_service_provider_data.xml',
        'data/ai_environment_insight_data.xml',
        'views/assets.xml',
        'views/ai_conversation_views.xml',
        'views/ai_service_provider_views.xml',
        'views/ai_environment_insight_views.xml',
        'views/ai_persona_views.xml',
        'views/sam_ai_menus.xml',
    ],
    'qweb': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'sequence': 100,
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
}
