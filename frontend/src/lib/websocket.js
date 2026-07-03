const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws';

export class StudioSocket {
  constructor(discussionId, onMessage) {
    this.url = `${WS_BASE}/discussions/${discussionId}`;
    this.onMessage = onMessage;
    this.ws = null;
    this.reconnectTimer = null;
  }

  connect(token) {
    const url = token ? `${this.url}?token=${token}` : this.url;
    this.ws = new WebSocket(url);
    this.ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        this.onMessage(data);
      } catch {}
    };
    this.ws.onclose = () => {
      this.reconnectTimer = setTimeout(() => this.connect(token), 3000);
    };
    this.ws.onerror = () => this.ws.close();
  }

  send(type, data = {}) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, ...data }));
    }
  }

  handRaise(seatId) { this.send('HAND_RAISE', { seat_id: seatId }); }
  handLower(seatId) { this.send('HAND_LOWER', { seat_id: seatId }); }
  inviteToSpeak(seatId) { this.send('INVITE_TO_SPEAK', { seat_id: seatId }); }
  endSpeech(seatId) { this.send('END_SPEECH', { seat_id: seatId }); }
  setTimer(remaining) { this.send('SET_TIMER', { remaining }); }
  startDiscussion() { this.send('START_DISCUSSION'); }
  endDiscussion(reason) { this.send('END_DISCUSSION', { reason }); }

  disconnect() {
    clearTimeout(this.reconnectTimer);
    if (this.ws) { this.ws.onclose = null; this.ws.close(); }
  }
}
