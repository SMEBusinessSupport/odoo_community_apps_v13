# -*- coding: utf-8 -*-
"""
IR Module Extension - SAM AI Base (Odoo 13)

Hooks into Odoo's module install/uninstall/upgrade process to automatically
refresh AI environment insights when modules change.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, api
import logging

_logger = logging.getLogger(__name__)


class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    def _refresh_ai_insights(self, action='installed'):
        """
        Trigger AI environment insights refresh after module changes.
        Called after install, uninstall, or upgrade operations.
        """
        try:
            # Get the module names for logging
            module_names = ', '.join(self.mapped('name'))
            _logger.info(
                "SAM AI: Module %s detected (%s) - triggering insight refresh",
                action, module_names
            )

            # Get or create the insight record and refresh
            AIInsight = self.env['ai.environment.insight']
            insight = AIInsight.get_or_create_insight()

            # Use sudo to ensure we have permissions during module operations
            insight.sudo().action_refresh_insights()

            _logger.info("SAM AI: Environment insights refreshed successfully")

        except Exception as e:
            # Don't let insight refresh failure break module installation
            _logger.warning(
                "SAM AI: Could not refresh insights after module %s: %s",
                action, str(e)
            )

    # =========================================================================
    # HOOK: Module Installation
    # =========================================================================

    def button_immediate_install(self):
        """Override to refresh insights after module installation"""
        result = super(IrModuleModule, self).button_immediate_install()
        self._refresh_ai_insights('installed')
        return result

    def button_install(self):
        """Override to refresh insights after scheduled installation"""
        result = super(IrModuleModule, self).button_install()
        # Note: This schedules installation, actual refresh happens after
        # button_immediate_install or when scheduler runs
        return result

    @api.model
    def _button_immediate_function(self, modules):
        """Override the batch install function to refresh insights after"""
        result = super(IrModuleModule, self)._button_immediate_function(modules)
        if modules:
            modules._refresh_ai_insights('batch installed')
        return result

    # =========================================================================
    # HOOK: Module Uninstallation
    # =========================================================================

    def button_immediate_uninstall(self):
        """Override to refresh insights after module uninstallation"""
        # Capture module names before uninstall
        module_names = ', '.join(self.mapped('name'))

        result = super(IrModuleModule, self).button_immediate_uninstall()

        # Refresh after uninstall
        try:
            _logger.info(
                "SAM AI: Module uninstalled (%s) - triggering insight refresh",
                module_names
            )
            AIInsight = self.env['ai.environment.insight']
            insight = AIInsight.get_or_create_insight()
            insight.sudo().action_refresh_insights()
        except Exception as e:
            _logger.warning(
                "SAM AI: Could not refresh insights after uninstall: %s", str(e)
            )

        return result

    def button_uninstall(self):
        """Override to handle scheduled uninstallation"""
        result = super(IrModuleModule, self).button_uninstall()
        return result

    # =========================================================================
    # HOOK: Module Upgrade
    # =========================================================================

    def button_immediate_upgrade(self):
        """Override to refresh insights after module upgrade"""
        result = super(IrModuleModule, self).button_immediate_upgrade()
        self._refresh_ai_insights('upgraded')
        return result

    def button_upgrade(self):
        """Override to handle scheduled upgrade"""
        result = super(IrModuleModule, self).button_upgrade()
        return result

    # =========================================================================
    # HOOK: Post-install hook (called after module data is loaded)
    # =========================================================================

    @api.model
    def _run_post_install(self, module):
        """
        Called after a module's data files are loaded.
        This is a good place to refresh insights as all new menus/models exist.
        """
        result = super(IrModuleModule, self)._run_post_install(module)

        # Refresh insights after each module's data is fully loaded
        # Note: sam_ai_base uses post_init_hook in __manifest__.py for its own install
        # to ensure all its menus/actions are captured. We skip here to avoid duplicate refresh.
        try:
            if module and module.name != 'sam_ai_base':
                _logger.info(
                    "SAM AI: Post-install hook for '%s' - refreshing insights",
                    module.name
                )
                AIInsight = self.env['ai.environment.insight']
                insight = AIInsight.sudo().search([('active', '=', True)], limit=1)
                if insight:
                    insight.sudo().action_refresh_insights()
        except Exception as e:
            _logger.warning(
                "SAM AI: Post-install insight refresh failed: %s", str(e)
            )

        return result
