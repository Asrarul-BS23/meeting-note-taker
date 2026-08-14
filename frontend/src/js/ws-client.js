class WSClient {
    constructor(instanceId, handlers = {}) {
        this._instanceId = instanceId;
        this._handlers = handlers;
        this._ws = null;
        this._pingInterval = null;
        this._reconnectDelay = 1000;
        this._maxReconnectDelay = 30000;
        this._destroyed = false;
    }

    connect() {
        if (this._destroyed) return;
        const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
        const url = `${protocol}://${location.host}/api/v1/sessions/ws/${this._instanceId}`;
        this._ws = new WebSocket(url);

        this._ws.onopen = () => {
            this._reconnectDelay = 1000;
            this._startPing();
            this._handlers.onConnect?.();
        };

        this._ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data);
                this._dispatch(msg);
            } catch (e) {
                console.warn('WS parse error', e);
            }
        };

        this._ws.onclose = () => {
            this._stopPing();
            if (!this._destroyed) {
                this._handlers.onDisconnect?.();
                setTimeout(() => this.connect(), this._reconnectDelay);
                this._reconnectDelay = Math.min(this._reconnectDelay * 2, this._maxReconnectDelay);
            }
        };

        this._ws.onerror = () => {
            this._ws.close();
        };
    }

    destroy() {
        this._destroyed = true;
        this._stopPing();
        this._ws?.close();
    }

    _dispatch(msg) {
        const handler = this._handlers[msg.type];
        if (handler) handler(msg);
        this._handlers.onAny?.(msg);
    }

    _startPing() {
        this._pingInterval = setInterval(() => {
            if (this._ws?.readyState === WebSocket.OPEN) {
                this._ws.send(JSON.stringify({ type: 'ping' }));
            }
        }, 25000);
    }

    _stopPing() {
        clearInterval(this._pingInterval);
        this._pingInterval = null;
    }
}
