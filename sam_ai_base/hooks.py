# -*- coding: utf-8 -*-
"""
SAM AI Base - Module Hooks (Odoo 13)

Post-init and uninstall hooks to ensure environment insights
are properly refreshed when SAM AI Base is installed/upgraded.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

import logging

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """
    Called after module is installed and all data files are loaded.

    This ensures SAM AI's own menus, actions, and models are captured
    in the environment insights JSON data.
    """
    _logger.info("SAM AI: Running post-init hook to refresh environment insights...")

    try:
        from odoo import api, SUPERUSER_ID

        env = api.Environment(cr, SUPERUSER_ID, {})

        # Get or create the insight record
        AIInsight = env['ai.environment.insight']
        insight = AIInsight.search([('active', '=', True)], limit=1)

        if not insight:
            insight = AIInsight.create({})

        # Refresh insights - this will now include SAM AI's own menus/actions
        insight.action_refresh_insights()

        _logger.info("SAM AI: Post-init environment insights refresh completed successfully")

    except Exception as e:
        _logger.warning(
            "SAM AI: Post-init hook could not refresh insights: %s", str(e)
        )


def post_load_hook():
    """
    Called when module is loaded (every server start).
    Can be used for runtime initialization if needed.
    """
    _logger.debug("SAM AI: Module loaded")


def uninstall_hook(cr, registry):
    """
    Called before module is uninstalled.
    Clean up any SAM AI specific data if needed.
    """
    _logger.info("SAM AI: Running uninstall hook...")

    try:
        from odoo import api, SUPERUSER_ID

        env = api.Environment(cr, SUPERUSER_ID, {})

        # Clear the environment insights since SAM AI is being removed
        AIInsight = env['ai.environment.insight']
        insights = AIInsight.search([])
        if insights:
            insights.unlink()
            _logger.info("SAM AI: Cleared environment insights during uninstall")

    except Exception as e:
        _logger.warning(
            "SAM AI: Uninstall hook error: %s", str(e)
        )
