/**
 * OpenAI Chat Widget - Vanilla JavaScript
 * Handles streaming, function calls, and conversation management
 */

class ChatWidget {
    constructor(options = {}) {
        this.apiBaseUrl = options.apiBaseUrl || '/api/openai';
        this.authToken = options.authToken || localStorage.getItem('auth_token');
        this.currentConversationId = null;
        this.currentModel = 'gpt-4o-mini';
        this.streamEnabled = true;
        this.temperature = 0.7;
        this.messages = [];
        
        this.init();
    }
    
    init() {
        this.setupElements();
        this.attachEventListeners();
        this.loadConversations();
        this.loadStats();
    }
    
    setupElements() {
        // Elements
        this.messagesContainer = document.getElementById('messages-container');
        this.messageInput = document.getElementById('message-input');
        this.sendBtn = document.getElementById('send-btn');
        this.modelSelect = document.getElementById('model-select');
        this.conversationsList = document.getElementById('conversations-list');
        this.errorMessage = document.getElementById('error-message');
        this.newChatBtn = document.getElementById('new-chat-btn');
        this.streamToggle = document.getElementById('stream-toggle');
        this.tempSlider = document.getElementById('temp-slider');
        this.tempValue = document.getElementById('temp-value');
        this.charCount = document.getElementById('char-count');
        this.connectionStatus = document.getElementById('connection-status');
        this.statsTokens = document.getElementById('stats-tokens');
        this.statsCost = document.getElementById('stats-cost');
        
        // Templates
        this.userMessageTemplate = document.getElementById('user-message-template');
        this.assistantMessageTemplate = document.getElementById('assistant-message-template');
        this.typingIndicatorTemplate = document.getElementById('typing-indicator-template');
        this.functionCallTemplate = document.getElementById('function-call-template');
        this.conversationItemTemplate = document.getElementById('conversation-item-template');
    }
    
    attachEventListeners() {
        // Send message
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // New chat
        this.newChatBtn.addEventListener('click', () => this.newConversation());
        
        // Model selection
        this.modelSelect.addEventListener('change', (e) => {
            this.currentModel = e.target.value;
        });
        
        // Stream toggle
        this.streamToggle.addEventListener('change', (e) => {
            this.streamEnabled = e.target.checked;
        });
        
        // Temperature slider
        this.tempSlider.addEventListener('input', (e) => {
            this.temperature = parseFloat(e.target.value);
            this.tempValue.textContent = this.temperature;
        });
        
        // Character count
        this.messageInput.addEventListener('input', (e) => {
            const length = e.target.value.length;
            this.charCount.textContent = `${length} / 5000`;
            if (length > 5000) {
                this.charCount.classList.add('text-red-500');
            } else {
                this.charCount.classList.remove('text-red-500');
            }
        });
    }
    
    async sendMessage() {
        const content = this.messageInput.value.trim();
        if (!content) return;
        
        // Disable input
        this.messageInput.disabled = true;
        this.sendBtn.disabled = true;
        
        try {
            // Add user message to UI
            this.addUserMessage(content);
            this.messages.push({ role: 'user', content });
            
            // Clear input
            this.messageInput.value = '';
            this.charCount.textContent = '0 / 5000';
            
            // Show typing indicator
            this.showTypingIndicator();
            
            // Send request
            if (this.streamEnabled) {
                await this.streamChat(content);
            } else {
                await this.regularChat(content);
            }
            
            // Load stats
            this.loadStats();
            
        } catch (error) {
            this.showError(error.message);
        } finally {
            this.hideTypingIndicator();
            this.messageInput.disabled = false;
            this.sendBtn.disabled = false;
            this.messageInput.focus();
        }
    }
    
    async regularChat(content) {
        const response = await this.apiCall('/chat', 'POST', {
            messages: this.messages,
            model: this.currentModel,
            temperature: this.temperature,
            conversation_id: this.currentConversationId
        });
        
        if (response.error) {
            throw new Error(response.error);
        }
        
        this.addAssistantMessage(response.content);
        this.messages.push({ role: 'assistant', content: response.content });
        this.currentConversationId = response.conversation_id;
    }
    
    async streamChat(content) {
        const response = await fetch(`${this.apiBaseUrl}/chat/stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.authToken}`
            },
            body: JSON.stringify({
                messages: this.messages,
                model: this.currentModel
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let fullContent = '';
        let messageElement = null;
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n\n');
            buffer = lines.pop();
            
            for (const line of lines) {
                if (!line.trim() || !line.startsWith('data: ')) continue;
                
                try {
                    const data = JSON.parse(line.substring(6));
                    
                    if (data.type === 'start') {
                        messageElement = this.createAssistantMessage();
                    } else if (data.type === 'chunk' && messageElement) {
                        fullContent += data.content;
                        this.updateMessageContent(messageElement, fullContent);
                    } else if (data.type === 'complete') {
                        this.messages.push({ role: 'assistant', content: fullContent });
                    } else if (data.type === 'error') {
                        throw new Error(data.error);
                    }
                } catch (e) {
                    console.error('Parse error:', e);
                }
            }
        }
    }
    
    async loadConversations() {
        try {
            const data = await this.apiCall('/conversations', 'GET');
            this.conversationsList.innerHTML = '';
            
            if (data.conversations && data.conversations.length > 0) {
                data.conversations.forEach(conv => {
                    this.addConversationItem(conv);
                });
            } else {
                this.conversationsList.innerHTML = '<p class="text-sm text-gray-500 text-center">No conversations yet</p>';
            }
        } catch (error) {
            console.error('Load conversations error:', error);
        }
    }
    
    async loadStats() {
        try {
            const data = await this.apiCall('/stats', 'GET');
            this.statsTokens.textContent = `Tokens: ${data.total_tokens.toLocaleString()}`;
            this.statsCost.textContent = `Cost: $${data.total_cost.toFixed(4)}`;
        } catch (error) {
            console.error('Load stats error:', error);
        }
    }
    
    addConversationItem(conversation) {
        const template = this.conversationItemTemplate.content.cloneNode(true);
        const item = template.querySelector('.conversation-item');
        
        item.querySelector('.conversation-title').textContent = conversation.title || 'New Conversation';
        item.querySelector('.conversation-date').textContent = this.formatDate(conversation.updated_at);
        
        item.addEventListener('click', () => this.loadConversation(conversation.id));
        
        this.conversationsList.appendChild(template);
    }
    
    async loadConversation(conversationId) {
        try {
            const data = await this.apiCall(`/conversations/${conversationId}`, 'GET');
            
            this.currentConversationId = conversationId;
            this.messages = data.messages || [];
            this.currentModel = data.model;
            
            // Clear and redraw messages
            this.messagesContainer.innerHTML = '';
            this.messages.forEach(msg => {
                if (msg.role === 'user') {
                    this.addUserMessage(msg.content);
                } else if (msg.role === 'assistant') {
                    this.addAssistantMessage(msg.content);
                }
            });
        } catch (error) {
            this.showError('Failed to load conversation');
        }
    }
    
    newConversation() {
        this.currentConversationId = null;
        this.messages = [];
        this.messagesContainer.innerHTML = '<div class="flex justify-center items-center h-full text-gray-400"><div class="text-center"><svg class="w-16 h-16 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"></path></svg><p class="text-lg">Start a conversation</p></div></div>';
    }
    
    addUserMessage(content) {
        const template = this.userMessageTemplate.content.cloneNode(true);
        template.querySelector('.message-content').textContent = content;
        template.querySelector('.timestamp').textContent = this.formatTime(new Date());
        this.messagesContainer.appendChild(template);
        this.scrollToBottom();
    }
    
    createAssistantMessage() {
        const template = this.assistantMessageTemplate.content.cloneNode(true);
        const contentEl = template.querySelector('.message-content');
        template.querySelector('.timestamp').textContent = this.formatTime(new Date());
        this.messagesContainer.appendChild(template);
        this.scrollToBottom();
        return this.messagesContainer.lastElementChild.querySelector('.message-content');
    }
    
    addAssistantMessage(content) {
        const element = this.createAssistantMessage();
        element.textContent = content;
    }
    
    updateMessageContent(element, content) {
        element.textContent = content;
        this.scrollToBottom();
    }
    
    showTypingIndicator() {
        const template = this.typingIndicatorTemplate.content.cloneNode(true);
        this.messagesContainer.appendChild(template);
        this.scrollToBottom();
    }
    
    hideTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }
    
    showError(message) {
        this.errorMessage.textContent = message;
        this.errorMessage.classList.remove('hidden');
        setTimeout(() => {
            this.errorMessage.classList.add('hidden');
        }, 5000);
    }
    
    scrollToBottom() {
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }
    
    async apiCall(endpoint, method = 'GET', body = null) {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.authToken}`
            }
        };
        
        if (body) {
            options.body = JSON.stringify(body);
        }
        
        const response = await fetch(`${this.apiBaseUrl}${endpoint}`, options);
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Request failed');
        }
        
        return response.json();
    }
    
    formatTime(date) {
        return date.toLocaleTimeString('en-US', { 
            hour: 'numeric', 
            minute: '2-digit' 
        });
    }
    
    formatDate(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diff = now - date;
        const days = Math.floor(diff / (1000 * 60 * 60 * 24));
        
        if (days === 0) return 'Today';
        if (days === 1) return 'Yesterday';
        if (days < 7) return `${days} days ago`;
        
        return date.toLocaleDateString('en-US', { 
            month: 'short', 
            day: 'numeric' 
        });
    }
}

// Initialize chat widget
document.addEventListener('DOMContentLoaded', () => {
    window.chatWidget = new ChatWidget({
        apiBaseUrl: '/api/openai',
        authToken: localStorage.getItem('auth_token')
    });
});
