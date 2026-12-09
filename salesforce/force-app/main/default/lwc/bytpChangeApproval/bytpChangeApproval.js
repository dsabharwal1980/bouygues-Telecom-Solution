import { LightningElement, api } from 'lwc';
import { ShowToastEvent } from 'lightning/platformShowToastEvent';
import { getRecordNotifyChange } from 'lightning/uiRecordApi';
import review from '@salesforce/apex/BYTP_ChangeApproval.review';
import approve from '@salesforce/apex/BYTP_ChangeApproval.approve';
import reject from '@salesforce/apex/BYTP_ChangeApproval.reject';

/** Bouygues back office: review a customer change request and approve or reject it. */
export default class BytpChangeApproval extends LightningElement {
    @api recordId;
    r; busy = false; comment = '';
    connectedCallback() { this.load(); }
    async load() {
        this.busy = true;
        try { this.r = await review({ caseId: this.recordId }); } catch (e) { this.toast('Error', this.msg(e), 'error'); }
        this.busy = false;
    }
    get show() { return this.r && this.r.isChange; }
    get title() { return this.r ? `${this.r.changeType}${this.r.newProfile ? ' → ' + this.r.newProfile : ''} · ${this.r.lines.length} line(s)` : ''; }
    get checks() { return (this.r ? this.r.checks : []).map((c, i) => ({ ...c, key: 'c' + i, icon: c.ok ? 'utility:success' : 'utility:warning', variant: c.ok ? 'success' : 'warning' })); }
    get rows() { return (this.r ? this.r.lines : []).slice(0, 25).map((l, i) => ({ ...l, key: 'l' + i })); }
    get more() { return this.r && this.r.lines.length > 25 ? `+ ${this.r.lines.length - 25} more line(s)` : ''; }
    get pending() { return this.r && this.r.decision === 'Pending'; }
    get decisionCls() { return 'decision ' + (this.r ? this.r.decision.toLowerCase() : ''); }
    get cannotDecide() { return this.busy || !(this.r && this.r.canDecide); }
    onComment(e) { this.comment = e.target.value; }
    async doApprove() { await this.decide(approve, { caseId: this.recordId, comment: this.comment }, 'Approved: the ESM change order is being created.'); }
    async doReject() {
        if (!this.comment) { this.toast('Reason needed', 'Enter a reason for the customer before rejecting.', 'warning'); return; }
        await this.decide(reject, { caseId: this.recordId, reason: this.comment }, 'Rejected: the customer sees the reason in the portal.');
    }
    async decide(fn, args, okMsg) {
        this.busy = true;
        try { this.r = await fn(args); this.toast('Done', okMsg, 'success'); getRecordNotifyChange([{ recordId: this.recordId }]); }
        catch (e) { this.toast('Not possible', this.msg(e), 'error'); }
        this.busy = false;
    }
    toast(title, message, variant) { this.dispatchEvent(new ShowToastEvent({ title, message, variant })); }
    msg(e) { return (e && e.body && e.body.message) || (e && e.message) || 'Something went wrong'; }
}
