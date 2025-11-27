# SAM AI Base - Operation Manual
## Odoo 13 AI Chat Integration Module

**Version:** 13.0.1.0.0
**Author:** Anthony Gardiner & Claude AI
**Date:** November 2025

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [How SAM AI Helps Busy Business Owners](#how-sam-ai-helps-busy-business-owners)
3. [Installation](#2-installation)
4. [Initial Configuration](#3-initial-configuration)
   - 4.1 [Setting Up an AI Provider](#31-setting-up-an-ai-provider)
   - 4.2 [Configuring AI Persona](#32-configuring-ai-persona)
   - 4.3 [Environment Insights](#33-environment-insights)
5. [Using the Chat Interface](#4-using-the-chat-interface)
6. [Managing Conversations](#5-managing-conversations)
7. [Administration & Monitoring](#6-administration--monitoring)
8. [Troubleshooting](#7-troubleshooting)
9. [Technical Reference](#8-technical-reference)

---

## 1. Introduction

### What is SAM AI Base?

SAM AI Base is a streamlined AI chat module for Odoo 13 that integrates Claude (Anthropic) and OpenAI language models directly into your Odoo ERP system. It provides:

- **AI-Powered Chat**: Conversational AI assistant accessible from anywhere in Odoo
- **Environment Awareness**: The AI understands your installed modules and menu structure
- **Customizable Persona**: Define your AI's role, behaviour, and business rules
- **Multi-Provider Support**: Switch between Claude and OpenAI models
- **Cost Tracking**: Monitor token usage and API costs

### Key Features

| Feature | Description |
|---------|-------------|
| Floating Chat Bubble | Access AI from any Odoo screen |
| Conversation History | All chats are saved and searchable |
| Context Awareness | AI knows which screen/record you're viewing |
| Environment Insights | AI understands your Odoo installation |
| Configurable Persona | Customize AI personality for your business |
| Token Tracking | Monitor API usage and costs |
| Session Persistence | Chat sessions persist across page navigation |
| Multi-Tab Conversations | Work with multiple chat tabs simultaneously |
| Split Screen Mode | Compare conversations side-by-side |
| Auto-Refresh Insights | Environment knowledge updates automatically on module changes |

### Prerequisites

- Odoo 13 Community or Enterprise
- Python 3.6+
- Active API key from Anthropic (Claude) or OpenAI
- Internet connectivity for API calls

---

## How SAM AI Helps Busy Business Owners

SAM AI is designed to be your intelligent assistant that understands your Odoo system. Here's what SAM can help you with:

### Daily Operations

| Task | How SAM Helps |
|------|---------------|
| **Quick Data Lookups** | "How many open sales orders do I have?" - SAM knows your modules and can guide you |
| **Process Questions** | "How do I create a purchase order?" - Step-by-step guidance contextual to your screen |
| **Field Explanations** | "What does this field mean?" - SAM explains Odoo terminology |
| **Navigation Help** | "Where do I find customer invoices?" - SAM knows your menu structure |

### Decision Support

| Scenario | Example Questions |
|----------|-------------------|
| **Sales Analysis** | "What should I look at to understand my best customers?" |
| **Inventory Planning** | "How can I set up reordering rules for my products?" |
| **Financial Queries** | "Explain the difference between draft and posted invoices" |
| **HR Tasks** | "What's the process for onboarding a new employee?" |

### Training & Onboarding

| Use Case | How It Helps |
|----------|--------------|
| **New Staff Training** | SAM can explain any screen or process in plain language |
| **Module Discovery** | "What can the Sales module do?" - Learn about installed features |
| **Best Practices** | Ask for recommendations on Odoo workflows |
| **Troubleshooting** | "Why can't I confirm this order?" - SAM helps diagnose issues |

### Context-Aware Assistance

SAM AI automatically knows where you are in Odoo:

- **Viewing a Sales Order?** SAM knows the order details and can answer questions about it
- **In the Inventory app?** SAM focuses its help on stock management
- **Looking at a Customer?** SAM can help with partner-related tasks

### Real-World Example Conversations

**Scenario 1: Understanding a Screen**
```
You: "What am I looking at here?"
SAM: "You're viewing the Sales Order list. This shows all your quotations
      and confirmed orders. You can filter by status, customer, or date
      using the search bar above."
```

**Scenario 2: Process Guidance**
```
You: "How do I give a customer a 10% discount?"
SAM: "To apply a 10% discount, you can:
      1. Open the sales order
      2. Click on a product line
      3. In the 'Discount %' field, enter 10
      Alternatively, create a pricelist with automatic discounts."
```

**Scenario 3: Business Analysis**
```
You: "Which reports should I check weekly?"
SAM: "Based on your installed modules, I'd recommend:
      - Sales → Reporting → Sales Analysis (revenue trends)
      - Inventory → Reporting → Stock Valuation (inventory health)
      - Invoicing → Reporting → Invoice Analysis (cash flow)"
```

### Tips for Getting the Best from SAM

1. **Be Specific**: "How do I add a product to SO001?" works better than "How do I add stuff?"
2. **Ask Follow-ups**: SAM remembers the conversation, so ask clarifying questions
3. **Use Context**: Navigate to the relevant screen before asking - SAM will know where you are
4. **Multiple Tabs**: Use separate chat tabs for different topics (Sales questions vs HR questions)

---

## 2. Installation

### Step 2.1: Deploy the Module

1. Copy the `sam_ai_base` folder to your Odoo addons directory:
   ```
   /odoo/addons/sam_ai_base/
   ```

2. Restart the Odoo server:
   ```bash
   sudo systemctl restart odoo
   ```

### Step 2.2: Install the Module

1. Log into Odoo as Administrator
2. Navigate to **Apps** menu
3. Click **Update Apps List** (in developer mode)
4. Search for "SAM AI Base"
5. Click **Install**

### Step 2.3: Verify Installation

After installation, you should see:
- A new **SAM AI** menu in the main menu bar
- A floating chat bubble in the bottom-right corner of all screens

---

## 3. Initial Configuration

### 3.1 Setting Up an AI Provider

The AI Provider configuration stores your API credentials and model settings.

#### Step 3.1.1: Access Provider Configuration

1. Navigate to: **SAM AI → Configuration → AI Providers**
2. You'll see a default provider entry (or create one with the **Create** button)

#### Step 3.1.2: Configure Provider Details

| Field | Description | Example |
|-------|-------------|---------|
| **Provider Name** | Display name for this configuration | "Claude Sonnet 4" |
| **Provider Type** | Select the AI service | Claude (Anthropic) or OpenAI |
| **API Key** | Your API key from the provider | sk-ant-api... or sk-... |
| **Primary Provider** | Check to make this the default | ✓ |

#### Step 3.1.3: Fetch Available Models

1. After entering your API key, click **Fetch Available Models**
2. Wait for the API to return available models
3. Select your preferred model from the **Selected Model** dropdown

**Recommended Models:**

| Provider | Model | Best For |
|----------|-------|----------|
| Claude | claude-sonnet-4-20250514 | Balanced performance/cost |
| Claude | claude-3-5-haiku-20241022 | Fast, economical responses |
| OpenAI | gpt-4o | High capability |
| OpenAI | gpt-4o-mini | Fast, economical |

#### Step 3.1.4: Adjust Generation Settings

| Setting | Default | Description |
|---------|---------|-------------|
| **Max Output Tokens** | 4096 | Maximum response length |
| **Temperature** | 0.7 | Creativity (0.0=precise, 1.0=creative) |

#### Step 3.1.5: Save Configuration

Click **Save** to store your provider configuration.

> **Important:** Only ONE provider can be marked as "Primary". This is the provider used for all chat interactions.

---

### 3.2 Configuring AI Persona

The AI Persona defines your AI's identity, behaviour, and business rules.

#### Step 3.2.1: Access Persona Configuration

Navigate to: **SAM AI → Configuration → AI Persona**

#### Step 3.2.2: Create or Edit a Persona

Click **Create** or select an existing persona to edit.

#### Step 3.2.3: Configure the Three Core Fields

**Tab 1: AI Team Member Role**

Define WHO your AI is. Give it a name, title, and identity.

```
Example:
You are Alex, the Operations Assistant at ABC Manufacturing.
You specialize in inventory management, production scheduling,
and supplier coordination. You've been supporting the team since 2020.
```

**Tab 2: AI Behaviour**

Define HOW your AI should communicate and interact.

```
Example:
- Be professional but approachable
- Use clear, concise language
- Always confirm understanding before providing solutions
- Be proactive in offering related suggestions
- When uncertain, ask clarifying questions
- Use industry terminology appropriately
```

**Tab 3: Rules & Guidelines**

Define DO's, DON'Ts, and business-specific knowledge.

```
Example:
DO:
- Always check stock levels before confirming large orders
- Suggest related products when discussing sales orders
- Reference company policies when relevant
- Escalate requests over $50,000 to management

DON'T:
- Never disclose internal pricing margins
- Do not make delivery commitments without checking inventory
- Avoid discussing competitor products
- Never share customer data across accounts

BUSINESS KNOWLEDGE:
- Our fiscal year runs April to March
- Standard payment terms are Net 30
- Priority customers have IDs starting with 'VIP-'
- Minimum order value is $100
```

**Tab 4: Company Context (Optional)**

Provide additional company background.

```
Example:
We are a B2B wholesale distributor of industrial equipment.
- Founded in 1995 in Sydney, Australia
- 150+ employees across 5 locations
- Main markets: Automotive, Manufacturing, Mining
- Annual revenue: $50M AUD
```

#### Step 3.2.4: Set as Default

Check **Default Persona** to use this configuration for all conversations.

#### Step 3.2.5: Save

Click **Save** to apply your persona configuration.

---

### 3.3 Environment Insights

Environment Insights gives your AI knowledge about your Odoo installation.

#### Step 3.3.1: Access Environment Insights

Navigate to: **SAM AI → Configuration → Environment Insights**

#### Step 3.3.2: Generate Insights

1. If no insights exist, click **Create**
2. Click **Refresh Insights** to gather current environment data

#### Step 3.3.3: What Gets Collected

| Data Type | Description |
|-----------|-------------|
| **Database Name** | Your Odoo database identifier |
| **Odoo Version** | Version number (13.0) |
| **Installed Modules** | All installed module names and categories |
| **Menu Structure** | Root menus and navigation hierarchy |
| **Data Models** | Available Odoo models and field counts |

#### Step 3.3.4: Review the Summary

The **Summary** tab shows a human-readable overview that gets included in the AI's system prompt.

#### Step 3.3.5: Automatic Refresh

A scheduled action automatically refreshes insights every 24 hours. You can also:
- Manually refresh anytime via the **Refresh Insights** button
- Find the scheduled action at: **Settings → Technical → Scheduled Actions → SAM AI: Refresh Environment Insights**

#### Step 3.3.6: Auto-Refresh on Module Changes

SAM AI automatically updates its environment knowledge when modules are installed, upgraded, or uninstalled:

| Event | What Happens |
|-------|--------------|
| **Module Installed** | Environment insights refresh to include new menus, models, and features |
| **Module Upgraded** | Any changes to menus or models are captured |
| **Module Uninstalled** | Removed items are cleared from SAM's knowledge |

This means SAM always knows about your latest Odoo configuration without manual intervention.

**Technical Details:**
- Hooks into `ir.module.module` install/upgrade/uninstall methods
- Uses `post_init_hook` to capture SAM AI's own menus after installation
- Refresh is non-blocking and won't interfere with module operations

---

## 4. Using the Chat Interface

### 4.1 Accessing the Chat

**Method 1: Floating Bubble**
- Click the chat bubble icon in the bottom-right corner of any Odoo screen

**Method 2: Full Interface**
- Navigate to: **SAM AI → Chat**

### 4.2 Starting a Conversation

1. Click the chat bubble or navigate to the Chat menu
2. The chat panel opens with a "New Chat" ready
3. Type your message in the input field at the bottom
4. Press **Enter** or click **Send**

### 4.3 Chat Interface Elements

```
┌─────────────────────────────────────┐
│  SAM AI                    [−] [×]  │  ← Header with minimize/close
├─────────────────────────────────────┤
│  ┌─────────────────────────────┐    │
│  │ Conversation List          │    │  ← Left sidebar (collapsible)
│  │ • New Chat                 │    │
│  │ • Previous Chat 1          │    │
│  │ • Previous Chat 2          │    │
│  └─────────────────────────────┘    │
│                                     │
│  ┌─────────────────────────────┐    │
│  │                             │    │
│  │   Chat Messages Area        │    │  ← Main chat area
│  │                             │    │
│  │   You: Hello               │    │
│  │   SAM: Hi! How can I help? │    │
│  │                             │    │
│  └─────────────────────────────┘    │
│                                     │
│  ┌─────────────────────────────┐    │
│  │ Type your message...  [Send]│    │  ← Input area
│  └─────────────────────────────┘    │
└─────────────────────────────────────┘
```

### 4.4 Context Awareness

SAM AI automatically detects where you are in Odoo:

| Context | What SAM AI Knows |
|---------|-------------------|
| **Model** | Which Odoo model you're viewing (e.g., sale.order) |
| **Record ID** | The specific record ID if viewing a form |
| **Menu** | Which menu path you navigated from |
| **View Type** | Form, list, kanban, etc. |

**Example:** If you're viewing Sales Order #SO001, SAM AI knows you're looking at `sale.order` record ID 15.

### 4.5 Conversation Management

**New Conversation:**
- Click the **+** button or "New Chat" in the sidebar

**Switch Conversations:**
- Click any conversation in the left sidebar

**Conversation Naming:**
- Conversations are auto-named based on the first message

### 4.6 Session Persistence

SAM AI remembers your chat sessions as you navigate around Odoo:

| Feature | Description |
|---------|-------------|
| **Auto-Save** | Messages are automatically saved to browser storage |
| **Survive Navigation** | Close the chat, navigate to another screen, reopen - your conversation is still there |
| **Multiple Tabs** | All open conversation tabs are restored when you reopen the chat |
| **Split Screen State** | Even split-screen mode is remembered |

**How It Works:**
- Chat state is stored in your browser's localStorage
- Each message sent/received triggers an automatic save
- When you open the chat bubble, previous state is restored
- State persists until you clear browser data

**To Start Fresh:**
- Create a new conversation tab (click **+**)
- Or clear your browser's localStorage for the Odoo domain

### 4.7 Split Screen Mode

Compare two conversations side-by-side:

1. Click the **split screen** icon (columns icon) in the header or sidebar
2. Two conversation panels appear
3. Each panel can show a different conversation
4. Click the icon again to return to single-panel mode

**Use Cases:**
- Compare AI responses for different questions
- Reference a previous conversation while starting a new one
- Train new staff by showing example conversations

---

## 5. Managing Conversations

### 5.1 Viewing Conversation History

Navigate to: **SAM AI → Conversations**

### 5.2 Conversation List View

| Column | Description |
|--------|-------------|
| **Name** | Conversation title (from first message) |
| **User** | Who created the conversation |
| **Messages** | Number of messages |
| **Status** | Active/Archived |
| **Created** | When the conversation started |
| **Last Message** | When the last message was sent |

### 5.3 Conversation Details

Click any conversation to view:

- **Header Info**: Name, user, context, status
- **Messages Tab**: Full message history with timestamps
- **Statistics**: Token usage, response times, costs

### 5.4 Archiving Conversations

1. Open the conversation
2. Click **Archive** in the action menu
3. Archived conversations are hidden from default views

### 5.5 Filtering & Searching

Use the search bar to filter by:
- User
- Date range
- Context model
- Status

---

## 6. Administration & Monitoring

### 6.1 Token Usage Monitoring

Token usage is tracked automatically for cost monitoring.

**Access:** Settings → Technical → AI Token Usage (requires developer mode)

| Field | Description |
|-------|-------------|
| **Provider** | Which AI provider was used |
| **Model** | Which model was used |
| **Input Tokens** | Tokens sent to the API |
| **Output Tokens** | Tokens received from the API |
| **Cost (USD)** | Calculated cost based on model pricing |
| **Response Time** | How long the API took to respond |

### 6.2 Cost Calculation

Costs are calculated using the pricing stored in the AI Provider Model records:

```
Cost = (Input Tokens × Input Cost per Million / 1,000,000) +
       (Output Tokens × Output Cost per Million / 1,000,000)
```

### 6.3 System Health Check

The system health can be checked programmatically:

```python
health = self.env['ai.service'].get_system_health()
# Returns: {'status': 'healthy', 'healthy': True, 'provider': 'claude', 'model': 'claude-sonnet-4-...'}
```

### 6.4 Security & Access Rights

| Group | AI Providers | Conversations | Token Usage | Persona | Insights |
|-------|-------------|---------------|-------------|---------|----------|
| **All Users** | Read | Full | Read | Read | Read |
| **System Admin** | Full | Full | Full | Full | Full |

### 6.5 Scheduled Actions

| Action | Frequency | Description |
|--------|-----------|-------------|
| Refresh Environment Insights | Every 24 hours | Updates installed modules, menus, models |

---

## 7. Troubleshooting

### 7.1 Common Issues

#### Issue: "No active AI provider configured with API key"

**Cause:** No provider is configured or marked as primary.

**Solution:**
1. Go to **SAM AI → Configuration → AI Providers**
2. Ensure at least one provider has:
   - A valid API key entered
   - The **Primary Provider** checkbox ticked
   - The **Active** checkbox ticked

---

#### Issue: "No model configured for provider"

**Cause:** No model is selected for the provider.

**Solution:**
1. Open the AI Provider configuration
2. Either:
   - Click **Fetch Available Models** and select one from the dropdown, OR
   - Manually enter the model name in **Model Name (Manual)** field

---

#### Issue: "Conversation not found"

**Cause:** Frontend/backend conversation ID mismatch.

**Solution:**
1. Clear browser cache
2. Refresh the page
3. Start a new conversation

---

#### Issue: Chat bubble not appearing

**Cause:** JavaScript not loaded properly.

**Solution:**
1. Clear browser cache (Ctrl+Shift+Delete)
2. Hard refresh the page (Ctrl+Shift+R)
3. Check browser console for JavaScript errors
4. Verify the module is installed: **Apps → SAM AI Base**

---

#### Issue: API Error 401 (Unauthorized)

**Cause:** Invalid API key.

**Solution:**
1. Verify your API key is correct
2. Check the key hasn't expired
3. Ensure the key has appropriate permissions

---

#### Issue: API Error 429 (Rate Limited)

**Cause:** Too many requests to the API.

**Solution:**
1. Wait a few minutes before retrying
2. Consider upgrading your API plan
3. Reduce request frequency

---

#### Issue: Slow responses

**Cause:** Large context or complex queries.

**Solution:**
1. Reduce **Max Output Tokens** setting
2. Keep conversations focused (start new chats for new topics)
3. Use a faster model (e.g., Haiku instead of Opus)

---

### 7.2 Checking Logs

Odoo logs contain SAM AI activity:

```bash
# View Odoo logs
tail -f /var/log/odoo/odoo.log | grep "SAM AI"

# Or in the log file, search for:
# - "SAM AI service error"
# - "Calling Claude API"
# - "Calling OpenAI API"
```

### 7.3 Testing API Connection

You can test the API connection programmatically:

```python
# In Odoo shell or server action
result = self.env['ai.service'].test_connection()
print(result)
# Success: {'success': True, 'message': 'Connection successful', 'tokens_used': 25}
# Failure: {'success': False, 'error': 'Error message here'}
```

---

## 8. Technical Reference

### 8.1 Module Structure

```
sam_ai_base/
├── __init__.py
├── __manifest__.py
├── hooks.py                           # Post-init & uninstall hooks
├── controllers/
│   ├── __init__.py
│   └── sam_ai_chat_controller.py      # HTTP endpoints
├── data/
│   ├── ai_service_provider_data.xml   # Default provider data
│   └── ai_environment_insight_data.xml # Scheduled actions
├── doc/
│   └── OPERATION_MANUAL.md            # This document
├── models/
│   ├── __init__.py
│   ├── ai_service_provider.py         # Provider & model config
│   ├── ai_conversation.py             # Conversation storage
│   ├── ai_message.py                  # Message storage
│   ├── ai_token_usage.py              # Usage tracking
│   ├── ai_service.py                  # Core API service
│   ├── ai_environment_insight.py      # Environment awareness
│   ├── ai_persona.py                  # Persona configuration
│   └── ir_module.py                   # Module install hooks
├── security/
│   └── ir.model.access.csv            # Access rights
├── static/
│   ├── description/
│   │   └── icon.png                   # Module icon
│   └── src/
│       ├── css/
│       │   └── sam_ai_chat.css        # Chat styling
│       └── js/
│           └── sam_ai_chat_widget.js  # Chat frontend (with localStorage)
└── views/
    ├── assets.xml                     # Asset bundles
    ├── ai_conversation_views.xml      # Conversation views
    ├── ai_service_provider_views.xml  # Provider views
    ├── ai_environment_insight_views.xml # Insight views
    ├── ai_persona_views.xml           # Persona views
    └── sam_ai_menus.xml               # Menu definitions
```

### 8.2 Database Models

| Model | Table | Description |
|-------|-------|-------------|
| `ai.service.provider` | ai_service_provider | API provider configurations |
| `ai.provider.model` | ai_provider_model | Available models per provider |
| `ai.conversation` | ai_conversation | Chat conversations |
| `ai.message` | ai_message | Individual messages |
| `ai.token.usage` | ai_token_usage | API usage tracking |
| `ai.environment.insight` | ai_environment_insight | Environment data |
| `ai.persona` | ai_persona | AI personality config |

### 8.3 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/sam_ai/chat/send` | POST | Send message, get AI response |
| `/sam_ai/chat/history` | POST | Get conversation history |
| `/sam_ai/chat/conversations` | POST | List user's conversations |
| `/sam_ai/chat/new` | POST | Create new conversation |
| `/sam_ai/chat/health` | POST | Check system health |
| `/sam_ai/context/parse` | POST | Parse Odoo URL for context |
| `/sam_ai/menu/get_modules` | POST | Get root menu items |

### 8.4 System Prompt Structure

The system prompt sent to the AI is built in layers:

```
┌─────────────────────────────────────┐
│ 1. PERSONA                          │
│    - Your Role                      │
│    - Your Behaviour                 │
│    - Rules & Guidelines             │
│    - Company Context (optional)     │
├─────────────────────────────────────┤
│ 2. ODOO INTEGRATION                 │
│    - Fixed integration context      │
├─────────────────────────────────────┤
│ 3. ENVIRONMENT KNOWLEDGE            │
│    - Database name                  │
│    - Odoo version                   │
│    - Installed modules by category  │
│    - Main application menus         │
│    - Model count                    │
└─────────────────────────────────────┘
```

### 8.5 Extending the Module

**Adding a new provider type:**

1. Add selection option in `ai_service_provider.py`:
   ```python
   provider_type = fields.Selection([
       ('claude', 'Claude (Anthropic)'),
       ('openai', 'OpenAI'),
       ('local', 'Local Model'),
       ('new_provider', 'New Provider'),  # Add here
   ], ...)
   ```

2. Add API call method in `ai_service.py`:
   ```python
   def _call_new_provider_api(self, provider, messages, system_prompt=None):
       # Implementation here
       pass
   ```

3. Update `send_message()` to handle the new type.

---

## Quick Reference Card

### Essential Navigation

| Action | Path |
|--------|------|
| Open Chat | Click floating bubble OR **SAM AI → Chat** |
| Configure Provider | **SAM AI → Configuration → AI Providers** |
| Configure Persona | **SAM AI → Configuration → AI Persona** |
| View Conversations | **SAM AI → Conversations** |
| Refresh Insights | **SAM AI → Configuration → Environment Insights → Refresh** |

### Keyboard Shortcuts (Chat)

| Key | Action |
|-----|--------|
| Enter | Send message |
| Shift+Enter | New line in message |

### Support

For issues and feature requests:
- Contact: anthony@sme.ec
- Website: https://sme.ec

---

*End of Operation Manual*
