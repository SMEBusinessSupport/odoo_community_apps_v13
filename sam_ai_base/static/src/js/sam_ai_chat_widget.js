odoo.define('sam_ai_base.ChatWidget', function (require) {
"use strict";

/**
 * SAM AI Chat Widget - Base Edition (Odoo 13)
 * Full-featured chat interface matching original SAM AI design
 * Includes: Split screen, multiple tabs, conversation management
 *
 * Author: Anthony Gardiner & Claude AI
 * Date: November 2025
 */

var core = require('web.core');
var ajax = require('web.ajax');
var Widget = require('web.Widget');
var SystrayMenu = require('web.SystrayMenu');

var _t = core._t;

// Global state
var samChatInstance = null;

// Storage key for persistence
var SAM_STORAGE_KEY = 'sam_ai_chat_state';

// ============================================================================
// SAM AI CHAT CORE - Vanilla JS Implementation
// ============================================================================

var SamAIChatCore = function(container, options) {
    this.container = container;
    this.options = options || {};

    // Default state
    var defaultState = {
        // Conversations - id is local UI id, dbId is backend database id (null until saved)
        conversations: [{
            id: 1,
            dbId: null,  // Set when conversation is created in backend
            name: 'New Chat',
            messages: [],
            activeMode: 'general'
        }],
        activeConversationId: 1,
        nextConversationId: 2,

        // Messages
        messages: [],

        // UI State
        isProcessing: false,
        inputText: '',
        splitScreenActive: false,
        editingTabId: null,

        // Model info
        currentModel: {
            name: 'Claude Sonnet 4',
            provider: 'Anthropic',
            shortName: 'SONNET 4',
            color: '#7c3aed'
        },

        // Context
        contextData: null
    };

    // Try to restore state from localStorage
    this.state = this._loadState() || defaultState;

    // Always reset transient state
    this.state.isProcessing = false;
    this.state.editingTabId = null;
    this.state.inputText = '';

    // Load messages for active conversation
    var activeConv = this.state.conversations.find(function(c) {
        return c.id === this.state.activeConversationId;
    }.bind(this));
    if (activeConv) {
        this.state.messages = activeConv.messages || [];
    }

    this.init();
};

SamAIChatCore.prototype = {
    init: function() {
        this._eventsBound = false;
        this.render();
        this._detectContext();
        console.log('[SAM AI] Chat Core initialized with', this.state.conversations.length, 'conversation(s)');
    },

    // ========================================================================
    // STATE PERSISTENCE
    // ========================================================================

    _loadState: function() {
        try {
            var saved = localStorage.getItem(SAM_STORAGE_KEY);
            if (saved) {
                var state = JSON.parse(saved);
                console.log('[SAM AI] Restored state from localStorage');
                return state;
            }
        } catch (e) {
            console.warn('[SAM AI] Could not load state from localStorage:', e);
        }
        return null;
    },

    _saveState: function() {
        try {
            // Create a copy of state without transient data
            var stateToSave = {
                conversations: this.state.conversations,
                activeConversationId: this.state.activeConversationId,
                nextConversationId: this.state.nextConversationId,
                splitScreenActive: this.state.splitScreenActive,
                currentModel: this.state.currentModel
                // Don't save: isProcessing, editingTabId, inputText, contextData, messages (stored in conversations)
            };
            localStorage.setItem(SAM_STORAGE_KEY, JSON.stringify(stateToSave));
        } catch (e) {
            console.warn('[SAM AI] Could not save state to localStorage:', e);
        }
    },

    _clearState: function() {
        try {
            localStorage.removeItem(SAM_STORAGE_KEY);
            console.log('[SAM AI] State cleared from localStorage');
        } catch (e) {
            console.warn('[SAM AI] Could not clear state:', e);
        }
    },

    // ========================================================================
    // RENDERING
    // ========================================================================

    render: function() {
        var html = this.state.splitScreenActive
            ? this.renderSplitScreen()
            : this.renderSingleScreen();

        this.container.innerHTML = html;
        this.setupEventListeners();
    },

    renderSingleScreen: function() {
        return this.renderChatInstance(1);
    },

    renderSplitScreen: function() {
        return '<div class="sam-split-container split-active">' +
            '<div class="sam-split-panel sam-split-left">' +
                this.renderChatInstance(1) +
            '</div>' +
            '<div class="sam-split-divider">' +
                '<div class="sam-split-handle"></div>' +
            '</div>' +
            '<div class="sam-split-panel sam-split-right">' +
                this.renderChatInstance(2) +
            '</div>' +
        '</div>';
    },

    renderChatInstance: function(instanceId) {
        var self = this;
        var showCloseBtn = this.options.showCloseButton !== false;
        var showSplitBtn = this.options.hideSplitScreen !== true;

        return '<div class="sam-ai-chat-app" data-instance="' + instanceId + '">' +
            // Left Sidebar
            '<div class="sam-sidebar">' +
                '<div class="sidebar-icon sidebar-sam-logo" title="SAM AI">' +
                    '<img src="/sam_ai_base/static/description/Sam.png" alt="SAM" class="sam-sidebar-logo-img">' +
                '</div>' +
                '<div class="sidebar-divider"></div>' +
                '<div class="sidebar-icon" data-action="newChat" title="New Chat">' +
                    '<i class="fa fa-plus"></i>' +
                '</div>' +
                '<div class="sidebar-icon" data-action="showHistory" title="Chat History">' +
                    '<i class="fa fa-history"></i>' +
                '</div>' +
                (showSplitBtn ?
                '<div class="sidebar-divider"></div>' +
                '<div class="sidebar-icon' + (this.state.splitScreenActive ? ' active' : '') + '" data-action="toggleSplitScreen" title="Split Screen">' +
                    '<i class="fa fa-columns"></i>' +
                '</div>' : '') +
                '<div class="sidebar-divider"></div>' +
                '<div class="sidebar-icon" data-action="showSettings" title="Settings">' +
                    '<i class="fa fa-cog"></i>' +
                '</div>' +
            '</div>' +
            // Main Content Area
            '<div class="sam-main-content">' +
                // Header with Tabs
                '<div class="sam-chat-header">' +
                    '<div class="conversation-tabs">' +
                        this.renderConversationTabs() +
                        '<button class="new-conversation-btn" data-action="createNewConversation" title="New Conversation">' +
                            '<i class="fa fa-plus"></i>' +
                        '</button>' +
                    '</div>' +
                    '<div class="header-actions">' +
                        (showSplitBtn ?
                        '<button class="header-btn split-screen-btn' + (this.state.splitScreenActive ? ' active' : '') + '" data-action="toggleSplitScreen" title="Split Screen">' +
                            '<i class="fa fa-columns"></i>' +
                        '</button>' : '') +
                        (showCloseBtn ?
                        '<button class="header-btn sam-chat-close-btn" data-action="closeChat" title="Close (Esc)">' +
                            '<i class="fa fa-times"></i>' +
                        '</button>' : '') +
                    '</div>' +
                '</div>' +
                // Chat Column
                '<div class="sam-chat-column">' +
                    // Messages Container
                    '<div class="sam-messages-container" id="sam-messages-' + instanceId + '">' +
                        this.renderMessages() +
                    '</div>' +
                    // Input Area
                    '<div class="sam-input-area">' +
                        '<div class="input-wrapper">' +
                            '<textarea id="sam-input-' + instanceId + '" class="input-field" placeholder="Type your message..." rows="1">' + this.state.inputText + '</textarea>' +
                            '<button class="send-btn" data-action="sendMessage" data-instance="' + instanceId + '" title="Send">' +
                                '<i class="fa fa-paper-plane"></i> Send' +
                            '</button>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
            '</div>' +
        '</div>';
    },

    renderConversationTabs: function() {
        var self = this;
        var html = '';

        this.state.conversations.forEach(function(conv) {
            var isActive = conv.id === self.state.activeConversationId;
            var isEditing = self.state.editingTabId === conv.id;

            html += '<div class="conversation-tab' + (isActive ? ' active' : '') + '" data-conv-id="' + conv.id + '" data-action="switchConversation">' +
                '<span class="tab-agent-dot" style="background: ' + self.state.currentModel.color + '">' +
                    '<i class="fa fa-comment"></i>' +
                '</span>' +
                (isEditing ?
                    '<input type="text" class="tab-name-input" value="' + conv.name + '" data-action="saveTabName" data-conv-id="' + conv.id + '">' :
                    '<span class="tab-name" data-action="editTabName" data-conv-id="' + conv.id + '">' + conv.name + '</span>'
                ) +
                '<span class="tab-model-indicator">' +
                    '<i class="fa fa-bolt"></i>' +
                    '<span>' + self.state.currentModel.shortName + '</span>' +
                '</span>' +
                (self.state.conversations.length > 1 ?
                    '<span class="tab-close" data-action="closeConversation" data-conv-id="' + conv.id + '" title="Close tab">' +
                        '<i class="fa fa-times"></i>' +
                    '</span>' : ''
                ) +
            '</div>';
        });

        return html;
    },

    renderMessages: function() {
        var self = this;

        if (this.state.messages.length === 0) {
            return this.renderEmptyState();
        }

        var html = '';
        this.state.messages.forEach(function(msg) {
            html += self.renderMessage(msg);
        });

        return html;
    },

    renderEmptyState: function() {
        return '<div class="sam-empty-state">' +
            '<div class="sam-avatar"></div>' +
            '<div class="empty-state-title">Hello! I\'m SAM AI</div>' +
            '<div class="empty-state-subtitle">Your intelligent assistant for Odoo. Ask me anything about your business data, get help with tasks, or explore your system.</div>' +
        '</div>';
    },

    renderMessage: function(msg) {
        var roleLabel = msg.role === 'user' ? 'You' : 'SAM AI';
        var timestamp = msg.timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        var footerHtml = '<span class="message-timestamp">' + timestamp;
        if (msg.tokens) {
            footerHtml += ' · ' + msg.tokens + ' tokens';
        }
        if (msg.responseTime) {
            footerHtml += ' · ' + msg.responseTime + 'ms';
        }
        footerHtml += '</span>';

        return '<div class="sam-message ' + msg.role + '">' +
            '<div class="message-header">' +
                '<div class="message-role">' +
                    '<span class="role-indicator"></span>' +
                    '<span>' + roleLabel + '</span>' +
                '</div>' +
                footerHtml +
            '</div>' +
            '<div class="message-content">' + this.formatMessage(msg.content) + '</div>' +
        '</div>';
    },

    renderLoadingMessage: function() {
        return '<div class="sam-message assistant loading" id="sam-loading-message">' +
            '<div class="message-header">' +
                '<div class="message-role">' +
                    '<span class="role-indicator"></span>' +
                    '<span>SAM AI</span>' +
                '</div>' +
            '</div>' +
            '<div class="message-status">' +
                '<i class="fa fa-spinner fa-spin"></i>' +
                '<span>Thinking...</span>' +
            '</div>' +
        '</div>';
    },

    // ========================================================================
    // EVENT HANDLING
    // ========================================================================

    setupEventListeners: function() {
        var self = this;

        // Only bind main container events once
        if (!this._eventsBound) {
            this._eventsBound = true;

            // Event delegation for all actions (only bind once!)
            this.container.addEventListener('click', function(e) {
                var target = e.target.closest('[data-action]');
                if (target) {
                    var action = target.dataset.action;
                    if (self[action]) {
                        e.preventDefault();
                        e.stopPropagation();
                        self[action](target, e);
                    }
                }
            });

            // Escape to close (only bind once!)
            document.addEventListener('keydown', function(e) {
                if (e.key === 'Escape' && self.options.onClose) {
                    self.options.onClose();
                }
            });
        }

        // These need to be rebound after each render since elements are recreated
        // Input handling
        var inputs = this.container.querySelectorAll('.input-field');
        inputs.forEach(function(input) {
            // Remove old listeners by cloning
            var newInput = input.cloneNode(true);
            input.parentNode.replaceChild(newInput, input);

            newInput.addEventListener('keydown', function(e) {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    self.sendMessage();
                }
            });

            newInput.addEventListener('input', function() {
                this.style.height = 'auto';
                this.style.height = Math.min(this.scrollHeight, 200) + 'px';
                self.state.inputText = this.value;
            });
        });

        // Tab name input handling
        var tabInputs = this.container.querySelectorAll('.tab-name-input');
        tabInputs.forEach(function(input) {
            input.addEventListener('blur', function() {
                self.saveTabName(this);
            });
            input.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    self.saveTabName(this);
                }
                if (e.key === 'Escape') {
                    self.state.editingTabId = null;
                    self.render();
                }
            });
            // Auto focus and select
            input.focus();
            input.select();
        });
    },

    // ========================================================================
    // ACTIONS
    // ========================================================================

    newChat: function() {
        this.createNewConversation();
    },

    createNewConversation: function() {
        // Save current conversation
        var currentConv = this.getCurrentConversation();
        if (currentConv) {
            currentConv.messages = this.state.messages.slice();
        }

        // Create new conversation (dbId is null until first message is sent)
        var newConv = {
            id: this.state.nextConversationId++,
            dbId: null,  // Will be set when backend creates the conversation
            name: 'New Chat',
            messages: [],
            activeMode: 'general'
        };

        this.state.conversations.push(newConv);
        this.state.activeConversationId = newConv.id;
        this.state.messages = [];
        this.state.inputText = '';

        this._saveState();  // Persist state
        this.render();
    },

    switchConversation: function(target) {
        var convId = parseInt(target.dataset.convId);
        if (convId === this.state.activeConversationId) return;

        // Save current conversation
        var currentConv = this.getCurrentConversation();
        if (currentConv) {
            currentConv.messages = this.state.messages.slice();
        }

        // Load new conversation
        var newConv = this.state.conversations.find(function(c) { return c.id === convId; });
        if (newConv) {
            this.state.activeConversationId = convId;
            this.state.messages = newConv.messages || [];
            this._saveState();  // Persist state
            this.render();
        }
    },

    closeConversation: function(target, e) {
        e.stopPropagation();
        var convId = parseInt(target.dataset.convId);

        if (this.state.conversations.length <= 1) return;

        var index = this.state.conversations.findIndex(function(c) { return c.id === convId; });
        if (index > -1) {
            this.state.conversations.splice(index, 1);

            // Switch to another conversation if we closed the active one
            if (convId === this.state.activeConversationId) {
                var newActive = this.state.conversations[Math.max(0, index - 1)];
                this.state.activeConversationId = newActive.id;
                this.state.messages = newActive.messages || [];
            }

            this._saveState();  // Persist state
            this.render();
        }
    },

    editTabName: function(target, e) {
        e.stopPropagation();
        var convId = parseInt(target.dataset.convId);
        this.state.editingTabId = convId;
        this.render();
    },

    saveTabName: function(target) {
        var convId = parseInt(target.dataset.convId);
        var newName = target.value.trim() || 'New Chat';

        var conv = this.state.conversations.find(function(c) { return c.id === convId; });
        if (conv) {
            conv.name = newName;
        }

        this.state.editingTabId = null;
        this._saveState();  // Persist state
        this.render();
    },

    toggleSplitScreen: function() {
        this.state.splitScreenActive = !this.state.splitScreenActive;
        this._saveState();  // Persist state
        this.render();
    },

    showHistory: function() {
        console.log('[SAM AI] History panel - coming soon');
    },

    showSettings: function() {
        console.log('[SAM AI] Settings panel - coming soon');
    },

    closeChat: function() {
        if (this.options.onClose) {
            this.options.onClose();
        }
    },

    // ========================================================================
    // MESSAGING
    // ========================================================================

    sendMessage: function(target) {
        var self = this;
        var instanceId = target ? target.dataset.instance : 1;
        var input = this.container.querySelector('#sam-input-' + instanceId);
        var message = (input ? input.value : this.state.inputText).trim();

        if (!message || this.state.isProcessing) return;

        // Clear input
        if (input) {
            input.value = '';
            input.style.height = 'auto';
        }
        this.state.inputText = '';

        // Add user message
        var userMsg = {
            role: 'user',
            content: message,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        this.state.messages.push(userMsg);

        // Update current conversation
        var currentConv = this.getCurrentConversation();
        if (currentConv) {
            currentConv.messages = this.state.messages.slice();
            // Auto-name conversation based on first message
            if (currentConv.name === 'New Chat' && this.state.messages.length === 1) {
                currentConv.name = message.substring(0, 30) + (message.length > 30 ? '...' : '');
            }
        }

        this.state.isProcessing = true;
        this.render();

        // Show loading
        var messagesContainer = this.container.querySelector('#sam-messages-' + instanceId);
        if (messagesContainer) {
            messagesContainer.insertAdjacentHTML('beforeend', this.renderLoadingMessage());
            this.scrollToBottom(messagesContainer);
        }

        // Send to server - use dbId (backend ID) not local id
        // If dbId is null, backend will create a new conversation
        ajax.jsonRpc('/sam_ai/chat/send', 'call', {
            message: message,
            conversation_id: currentConv ? currentConv.dbId : null,
            context_data: this.state.contextData
        }).then(function(result) {
            self.state.isProcessing = false;

            // Remove loading message
            var loading = self.container.querySelector('#sam-loading-message');
            if (loading) loading.remove();

            if (result.success) {
                // Save the backend conversation ID for future messages
                if (result.conversation_id && currentConv && !currentConv.dbId) {
                    currentConv.dbId = result.conversation_id;
                    console.log('[SAM AI] Conversation created with ID:', result.conversation_id);
                }

                var assistantMsg = {
                    role: 'assistant',
                    content: result.message,
                    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                    tokens: result.total_tokens,
                    responseTime: result.response_time_ms
                };
                self.state.messages.push(assistantMsg);

                // Update conversation
                if (currentConv) {
                    currentConv.messages = self.state.messages.slice();
                }
            } else {
                self.state.messages.push({
                    role: 'assistant',
                    content: result.error || 'Sorry, something went wrong.',
                    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                });
                // Also update conversation on error
                if (currentConv) {
                    currentConv.messages = self.state.messages.slice();
                }
            }

            self._saveState();  // Persist state after receiving response
            self.render();

        }).guardedCatch(function(error) {
            self.state.isProcessing = false;
            console.error('[SAM AI] Error:', error);

            var loading = self.container.querySelector('#sam-loading-message');
            if (loading) loading.remove();

            self.state.messages.push({
                role: 'assistant',
                content: 'I encountered an error. Please try again.',
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            });

            // Update conversation with error message
            var currentConv = self.getCurrentConversation();
            if (currentConv) {
                currentConv.messages = self.state.messages.slice();
            }

            self._saveState();  // Persist state even on error
            self.render();
        });
    },

    // ========================================================================
    // HELPERS
    // ========================================================================

    getCurrentConversation: function() {
        var self = this;
        return this.state.conversations.find(function(c) {
            return c.id === self.state.activeConversationId;
        });
    },

    scrollToBottom: function(container) {
        if (container) {
            container.scrollTop = container.scrollHeight;
        }
    },

    formatMessage: function(content) {
        if (!content) return '';

        return content
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code class="language-$1">$2</code></pre>')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
            .replace(/\*([^*]+)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
    },

    _detectContext: function() {
        var self = this;
        var url = window.location.href;

        ajax.jsonRpc('/sam_ai/context/parse', 'call', { url: url }).then(function(result) {
            if (result.success && result.context) {
                self.state.contextData = result.context;
                console.log('[SAM AI] Context detected:', self.state.contextData);
            }
        }).guardedCatch(function(error) {
            console.warn('[SAM AI] Context detection failed:', error);
        });
    }
};

// ============================================================================
// SYSTRAY WIDGET
// ============================================================================

var SamAIChatWidget = Widget.extend({

    init: function (parent, options) {
        this._super.apply(this, arguments);
        this.isOpen = false;
        this.$overlay = null;
        this.chatCore = null;
        samChatInstance = this;
    },

    renderElement: function () {
        this.$el = $('<div class="o_sam_ai_systray" title="SAM AI Assistant">' +
            '<div class="sam-systray-icon">' +
            '<img src="/sam_ai_base/static/description/Sam.png" alt="SAM AI" ' +
            'onerror="this.parentElement.innerHTML=\'<i class=\\\'fa fa-robot\\\'></i>\'">' +
            '</div>' +
            '</div>');

        var self = this;
        this.$el.on('click', function(ev) {
            ev.preventDefault();
            ev.stopPropagation();
            self._openChat();
        });

        return this.$el;
    },

    start: function () {
        var self = this;
        return this._super.apply(this, arguments).then(function () {
            console.log('[SAM AI] Systray Widget initialized');
        });
    },

    _openChat: function () {
        if (this.isOpen) {
            this._closeChat();
            return;
        }

        this.isOpen = true;
        this._createOverlay();
    },

    _closeChat: function () {
        if (!this.isOpen) return;

        this.isOpen = false;

        if (this.$overlay) {
            this.$overlay.remove();
            this.$overlay = null;
        }

        this.chatCore = null;
    },

    _createOverlay: function () {
        var self = this;

        $('.sam-ai-chat-overlay').remove();

        var overlayHtml =
            '<div class="sam-ai-chat-overlay open">' +
                '<div class="sam-chat-overlay-bg"></div>' +
                '<div class="sam-chat-panel">' +
                    '<div id="sam-chat-container"></div>' +
                '</div>' +
            '</div>';

        this.$overlay = $(overlayHtml);
        $('body').append(this.$overlay);

        // Initialize chat core
        var container = this.$overlay.find('#sam-chat-container')[0];
        this.chatCore = new SamAIChatCore(container, {
            showCloseButton: true,
            hideSplitScreen: false,
            onClose: function() {
                self._closeChat();
            }
        });

        // Background click to close
        this.$overlay.find('.sam-chat-overlay-bg').on('click', function () {
            self._closeChat();
        });
    }
});

// Add to systray menu
SystrayMenu.Items.push(SamAIChatWidget);

// ============================================================================
// CLIENT ACTION FOR MENU
// ============================================================================

var AbstractAction = require('web.AbstractAction');

var SamAIChatAction = AbstractAction.extend({
    contentTemplate: null,
    hasControlPanel: false,

    init: function(parent, action) {
        this._super.apply(this, arguments);
        this.action = action;
        this.chatCore = null;
    },

    /**
     * Required method for Odoo 13 client actions
     */
    getTitle: function() {
        return _t('SAM AI Chat');
    },

    start: function() {
        var self = this;
        return this._super.apply(this, arguments).then(function() {
            self._renderChat();
        });
    },

    _renderChat: function() {
        this.$el.addClass('sam-ai-chat-fullpage');
        this.$el.html('<div id="sam-chat-fullpage-container" style="height: 100%;"></div>');

        var container = this.$el.find('#sam-chat-fullpage-container')[0];
        this.chatCore = new SamAIChatCore(container, {
            showCloseButton: false,
            hideSplitScreen: false
        });
    },

    destroy: function() {
        if (this.chatCore) {
            this.chatCore = null;
        }
        this._super.apply(this, arguments);
    }
});

core.action_registry.add('sam_ai_chat_interface', SamAIChatAction);

// Export for debugging
return {
    SamAIChatWidget: SamAIChatWidget,
    SamAIChatCore: SamAIChatCore,
    SamAIChatAction: SamAIChatAction,
    getInstance: function() { return samChatInstance; }
};

});
