# -*- coding: utf-8 -*-
"""
AI Environment Insight Model - SAM AI Base (Odoo 13)

Gathers and stores information about the Odoo environment:
- Installed modules
- Available menus
- Model information
- Database metadata

This gives SAM AI awareness of the Odoo instance it's running in.

Author: Anthony Gardiner & Claude AI
Date: November 2025
"""

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging
import json

_logger = logging.getLogger(__name__)


class AIEnvironmentInsight(models.Model):
    _name = 'ai.environment.insight'
    _description = 'AI Environment Insight'
    _order = 'last_refresh desc'
    _rec_name = 'database_name'

    database_name = fields.Char(
        string='Database Name',
        readonly=True,
        help='Name of the Odoo database'
    )

    odoo_version = fields.Char(
        string='Odoo Version',
        readonly=True,
        help='Version of Odoo running'
    )

    # Module Information
    installed_modules_count = fields.Integer(
        string='Installed Modules',
        readonly=True,
        compute='_compute_module_stats',
        store=True
    )

    installed_modules_json = fields.Text(
        string='Installed Modules (JSON)',
        readonly=True,
        help='JSON list of installed module names and descriptions'
    )

    # Menu Information
    menu_count = fields.Integer(
        string='Menu Items',
        readonly=True,
        compute='_compute_menu_stats',
        store=True
    )

    root_menu_count = fields.Integer(
        string='Root Menus',
        readonly=True,
        compute='_compute_menu_stats',
        store=True
    )

    menus_json = fields.Text(
        string='Menu Structure (JSON)',
        readonly=True,
        help='JSON representation of menu hierarchy'
    )

    # Model Information
    model_count = fields.Integer(
        string='Models',
        readonly=True,
        compute='_compute_model_stats',
        store=True
    )

    models_json = fields.Text(
        string='Models (JSON)',
        readonly=True,
        help='JSON list of available models'
    )

    # Computed Summary
    environment_summary = fields.Text(
        string='Environment Summary',
        readonly=True,
        help='Human-readable summary of the environment'
    )

    # Timing
    last_refresh = fields.Datetime(
        string='Last Refresh',
        readonly=True,
        help='When insights were last refreshed'
    )

    active = fields.Boolean(
        string='Active',
        default=True
    )

    @api.depends('installed_modules_json')
    def _compute_module_stats(self):
        for record in self:
            if record.installed_modules_json:
                try:
                    modules = json.loads(record.installed_modules_json)
                    record.installed_modules_count = len(modules)
                except:
                    record.installed_modules_count = 0
            else:
                record.installed_modules_count = 0

    @api.depends('menus_json')
    def _compute_menu_stats(self):
        for record in self:
            if record.menus_json:
                try:
                    menus = json.loads(record.menus_json)
                    record.menu_count = len(menus.get('all_menus', []))
                    record.root_menu_count = len(menus.get('root_menus', []))
                except:
                    record.menu_count = 0
                    record.root_menu_count = 0
            else:
                record.menu_count = 0
                record.root_menu_count = 0

    @api.depends('models_json')
    def _compute_model_stats(self):
        for record in self:
            if record.models_json:
                try:
                    models_data = json.loads(record.models_json)
                    record.model_count = len(models_data)
                except:
                    record.model_count = 0
            else:
                record.model_count = 0

    # ========================================================================
    # INSIGHT GATHERING METHODS
    # ========================================================================

    @api.model
    def get_or_create_insight(self):
        """Get existing insight or create new one"""
        insight = self.search([('active', '=', True)], limit=1)
        if not insight:
            insight = self.create({})
            insight.action_refresh_insights()
        return insight

    def action_refresh_insights(self):
        """Refresh all environment insights"""
        self.ensure_one()

        _logger.info("Refreshing SAM AI environment insights...")

        try:
            # Get database info
            self._gather_database_info()

            # Get installed modules
            self._gather_module_info()

            # Get menu structure
            self._gather_menu_info()

            # Get model information
            self._gather_model_info()

            # Build summary
            self._build_environment_summary()

            self.last_refresh = fields.Datetime.now()

            _logger.info("SAM AI environment insights refreshed successfully")

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Insights Refreshed'),
                    'message': _('Environment insights have been updated.'),
                    'type': 'success',
                    'sticky': False,
                }
            }

        except Exception as e:
            _logger.error("Error refreshing insights: %s" % e, exc_info=True)
            raise UserError(_('Error refreshing insights: %s') % str(e))

    def _gather_database_info(self):
        """Gather database and Odoo version info"""
        self.database_name = self.env.cr.dbname
        # Odoo 13 version
        self.odoo_version = '13.0'

    def _gather_module_info(self):
        """Gather installed module information"""
        IrModule = self.env['ir.module.module']

        # Get installed modules
        installed = IrModule.search([
            ('state', '=', 'installed')
        ], order='name')

        modules = []
        for mod in installed:
            modules.append({
                'name': mod.name,
                'shortdesc': mod.shortdesc or mod.name,
                'summary': mod.summary or '',
                'category': mod.category_id.name if mod.category_id else 'Uncategorized',
                'author': mod.author or '',
            })

        self.installed_modules_json = json.dumps(modules, indent=2)

    def _gather_menu_info(self):
        """Gather menu structure information"""
        IrUiMenu = self.env['ir.ui.menu']

        # Get root menus (main application menus)
        root_menus = IrUiMenu.search([
            ('parent_id', '=', False)
        ], order='sequence')

        root_menu_list = []
        for menu in root_menus:
            root_menu_list.append({
                'id': menu.id,
                'name': menu.name,
                'sequence': menu.sequence,
                'web_icon': menu.web_icon or '',
            })

        # Get all accessible menus (limited depth for performance)
        all_menus = IrUiMenu.search([], order='parent_id, sequence', limit=500)

        menu_list = []
        for menu in all_menus:
            menu_list.append({
                'id': menu.id,
                'name': menu.name,
                'parent_id': menu.parent_id.id if menu.parent_id else None,
                'parent_name': menu.parent_id.name if menu.parent_id else None,
                'action': menu.action.type if menu.action else None,
                'sequence': menu.sequence,
            })

        self.menus_json = json.dumps({
            'root_menus': root_menu_list,
            'all_menus': menu_list,
        }, indent=2)

    def _gather_model_info(self):
        """Gather model information"""
        IrModel = self.env['ir.model']

        # Get transient and regular models (skip abstract)
        models = IrModel.search([
            ('transient', '=', False),
        ], order='model', limit=1000)

        model_list = []
        for m in models:
            # Get field count
            field_count = len(m.field_id)

            model_list.append({
                'model': m.model,
                'name': m.name,
                'info': m.info or '',
                'field_count': field_count,
                'state': m.state,  # 'base' or 'manual'
            })

        self.models_json = json.dumps(model_list, indent=2)

    def _build_environment_summary(self):
        """Build a human-readable environment summary"""
        parts = []

        parts.append("## Odoo Environment Summary")
        parts.append("")
        parts.append("**Database:** %s" % self.database_name)
        parts.append("**Odoo Version:** %s" % self.odoo_version)
        parts.append("")

        # Module summary
        parts.append("### Installed Modules (%d)" % self.installed_modules_count)
        if self.installed_modules_json:
            try:
                modules = json.loads(self.installed_modules_json)
                # Group by category
                by_category = {}
                for mod in modules:
                    cat = mod.get('category', 'Other')
                    if cat not in by_category:
                        by_category[cat] = []
                    by_category[cat].append(mod['shortdesc'])

                for cat, mods in sorted(by_category.items()):
                    parts.append("- **%s**: %s" % (cat, ', '.join(mods[:5])))
                    if len(mods) > 5:
                        parts.append("  _(and %d more)_" % (len(mods) - 5))
            except:
                pass

        parts.append("")

        # Menu summary
        parts.append("### Main Applications (%d root menus)" % self.root_menu_count)
        if self.menus_json:
            try:
                menus = json.loads(self.menus_json)
                root_menus = menus.get('root_menus', [])
                for menu in root_menus[:15]:
                    parts.append("- %s" % menu['name'])
                if len(root_menus) > 15:
                    parts.append("- _(and %d more)_" % (len(root_menus) - 15))
            except:
                pass

        parts.append("")
        parts.append("### Data Models (%d models)" % self.model_count)
        parts.append("")
        parts.append("_Last refreshed: %s_" % (self.last_refresh or 'Never'))

        self.environment_summary = "\n".join(parts)

    # ========================================================================
    # CONTEXT METHODS FOR AI
    # ========================================================================

    @api.model
    def get_environment_context(self):
        """Get environment context for AI system prompt"""
        insight = self.get_or_create_insight()

        # Check if insights are stale (older than 24 hours)
        if insight.last_refresh:
            from datetime import timedelta
            if fields.Datetime.now() - insight.last_refresh > timedelta(hours=24):
                insight.action_refresh_insights()

        return insight.environment_summary or "Environment insights not available."

    @api.model
    def get_installed_modules_list(self):
        """Get list of installed module names"""
        insight = self.get_or_create_insight()

        if insight.installed_modules_json:
            try:
                modules = json.loads(insight.installed_modules_json)
                return [m['name'] for m in modules]
            except:
                pass
        return []

    @api.model
    def get_root_menus(self):
        """Get root menu names"""
        insight = self.get_or_create_insight()

        if insight.menus_json:
            try:
                menus = json.loads(insight.menus_json)
                return [m['name'] for m in menus.get('root_menus', [])]
            except:
                pass
        return []

    @api.model
    def search_models(self, keyword):
        """Search for models by keyword"""
        insight = self.get_or_create_insight()

        if insight.models_json:
            try:
                models = json.loads(insight.models_json)
                keyword_lower = keyword.lower()
                matches = [
                    m for m in models
                    if keyword_lower in m['model'].lower() or
                       keyword_lower in m['name'].lower()
                ]
                return matches[:20]  # Limit results
            except:
                pass
        return []

    @api.model
    def get_module_info(self, module_name):
        """Get info about a specific module"""
        insight = self.get_or_create_insight()

        if insight.installed_modules_json:
            try:
                modules = json.loads(insight.installed_modules_json)
                for mod in modules:
                    if mod['name'] == module_name:
                        return mod
            except:
                pass
        return None


class AIEnvironmentInsightCron(models.Model):
    """Mixin for scheduled insight refresh"""
    _name = 'ai.environment.insight.cron'
    _description = 'AI Environment Insight Scheduled Actions'

    @api.model
    def _cron_refresh_insights(self):
        """Scheduled action to refresh environment insights"""
        _logger.info("Running scheduled AI environment insight refresh")
        insight = self.env['ai.environment.insight'].get_or_create_insight()
        insight.action_refresh_insights()
        return True
