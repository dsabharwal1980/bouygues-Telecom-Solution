import { LightningElement, track, api } from 'lwc';
import ask from '@salesforce/apex/BYTP_AssistantController.ask';

const START = ['What are our profiles and prices?', 'Order 2 Commercial lines for Emma Petit and Hugo Martin', 'I need 20 more Technicien lines', 'Does Karim Benali have a line?', 'Show my orders'];

export default class BytpAssistant extends LightningElement {
    @api firstName;
    open = false;
    busy = false;
    text = '';
    state = '';
    @track messages = [];
    @track suggestions = START;
    seq = 0;

    toggle() {
        this.open = !this.open;
        if (this.open && !this.messages.length) this.push('bot', (this.firstName ? "Bonjour " + this.firstName + "!" : "Bonjour!") + " I'm the Assistant Bouygues Pro. I can show your profiles and prices, order new lines, check a subscriber or a RIO code, follow your orders and request changes.");
    }
    get panelCls() { return 'panel' + (this.open ? ' open' : ''); }
    get hasSuggestions() { return !this.busy && this.suggestions && this.suggestions.length > 0; }
    get chips() { return (this.suggestions || []).map((s, i) => ({ key: 'c' + i, label: s })); }
    push(role, text, card) {
        this.seq += 1;
        this.messages = [...this.messages, { key: 'm' + this.seq, text, card, isBot: role === 'bot', cls: 'msg ' + role }];
        // eslint-disable-next-line @lwc/lwc/no-async-operation
        setTimeout(() => { const b = this.template.querySelector('.body'); if (b) b.scrollTop = b.scrollHeight; }, 50);
    }
    onInput(e) { this.text = e.target.value; }
    onKey(e) { if (e.key === 'Enter') this.send(); }
    chip(e) { this.text = e.currentTarget.dataset.label; this.send(); }
    async send() {
        const msg = (this.text || '').trim();
        if (!msg || this.busy) return;
        this.push('user', msg);
        this.text = '';
        const input = this.template.querySelector('input');
        if (input) input.value = '';
        this.busy = true;
        this.suggestions = [];
        try {
            const r = await ask({ message: msg, stateJson: this.state });
            this.state = r.stateJson;
            this.push('bot', r.text, r.card && r.card.kind ? r.card : null);
            this.suggestions = r.suggestions && r.suggestions.length ? r.suggestions : [];
            if (r.card && ['order', 'amendSent', 'change'].includes(r.card.kind)) this.dispatchEvent(new CustomEvent('changed', { bubbles: true, composed: true }));
        } catch (e) {
            this.push('bot', 'Sorry, something went wrong: ' + ((e && e.body && e.body.message) || 'please try again.'));
        }
        this.busy = false;
    }
}
