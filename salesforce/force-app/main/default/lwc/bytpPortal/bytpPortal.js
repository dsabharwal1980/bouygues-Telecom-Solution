import { LightningElement, track } from 'lwc';
import LOGO from '@salesforce/resourceUrl/BYTP_Logo';
import home from '@salesforce/apex/BYTP_PortalController.home';
import getLines from '@salesforce/apex/BYTP_PortalController.lines';
import getOrders from '@salesforce/apex/BYTP_PortalController.orders';
import getChanges from '@salesforce/apex/BYTP_PortalController.changes';
import getSites from '@salesforce/apex/BYTP_PortalController.sites';
import orderLines from '@salesforce/apex/BYTP_PortalController.orderLines';
import requestAmendment from '@salesforce/apex/BYTP_PortalController.requestAmendment';
import requestChange from '@salesforce/apex/BYTP_PortalController.requestChange';
import checkRio from '@salesforce/apex/BYTP_PortalController.checkRio';
import upgradeOptions from '@salesforce/apex/BYTP_PortalController.upgradeOptions';
import requestUpgrade from '@salesforce/apex/BYTP_PortalController.requestUpgrade';
import fleetReview from '@salesforce/apex/BYTP_PortalController.fleetReview';
import actOnInsight from '@salesforce/apex/BYTP_PortalController.actOnInsight';
import reviewOrder from '@salesforce/apex/BYTP_PortalController.reviewOrder';

const TABS = [
    { id: 'overview', label: 'Overview', icon: 'utility:home' },
    { id: 'advisor', label: 'Advisor', icon: 'utility:einstein' },
    { id: 'profiles', label: 'Profiles & prices', icon: 'utility:groups' },
    { id: 'lines', label: 'Lines', icon: 'utility:phone_portrait' },
    { id: 'orders', label: 'Orders', icon: 'utility:cart' },
    { id: 'sites', label: 'Sites', icon: 'utility:location' },
    { id: 'changes', label: 'Changes', icon: 'utility:change_request' }
];
const MOBILE = ['Directeur', 'Commercial', 'Technicien', 'Bureau'];
const ICONS = { Directeur: 'utility:user', Commercial: 'utility:moneybag', Technicien: 'utility:settings', Bureau: 'utility:desktop', 'Site Pro': 'utility:company' };
const eur = (v) => (v === null || v === undefined ? '–' : new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(v));
const num = (v) => new Intl.NumberFormat('fr-FR').format(v || 0);

export default class BytpPortal extends LightningElement {
    logo = LOGO;
    tab = 'overview';
    loading = true;
    error;
    @track data = {};
    @track lines = [];
    @track orders = [];
    @track changes = [];
    @track sites = [];
    search = '';
    lineProfile = '';
    lineStatus = '';
    toast;
    // order dialog
    showOrder = false;
    orderProfile = '';
    @track subs = [];
    orderBusy = false;
    orderResult;
    // change dialog
    showChange = false;
    @track change = {};
    changeBusy = false;

    connectedCallback() {
        this.linkChat(null);   // listen for the chat ready event before it fires
        this.refresh();
        // keep lines, orders and changes current (orders placed from the chat are built in the background)
        this._timer = setInterval(() => { if (!document.hidden && !this.showOrder && !this.showChange) this.refresh(true); }, 10000);
    }
    disconnectedCallback() {
        clearInterval(this._timer);
        if (this._onChatReady) window.removeEventListener('onEmbeddedMessagingReady', this._onChatReady);
        if (this._onChatReset) ['onEmbeddedMessagingConversationClosed', 'onEmbeddedMessagingButtonClicked', 'onEmbeddedMessagingSessionStatusUpdate'].forEach((ev) => window.removeEventListener(ev, this._onChatReset));
    }

    /** Tell the Assistant who is logged in: hidden pre-chat parameter read by the chat routing flow.
     *  Salesforce requires setHiddenPrechatFields to be called only after the onEmbeddedMessagingReady event. */
    linkChat(contactId) {
        if (contactId) this._chatContact = contactId;
        if (!this._chatListening) {
            this._chatListening = true;
            this._onChatReady = () => { this._chatReady = true; this.applyChatContact(); };
            // a new conversation (chat button, or "New Conversation" after one ends) must carry the contact again
            this._onChatReset = () => { this._chatLinked = null; this.applyChatContact(); };
            window.addEventListener('onEmbeddedMessagingReady', this._onChatReady);
            ['onEmbeddedMessagingConversationClosed', 'onEmbeddedMessagingButtonClicked', 'onEmbeddedMessagingSessionStatusUpdate']
                .forEach((ev) => window.addEventListener(ev, this._onChatReset));
        }
        this.applyChatContact();
    }
    applyChatContact() {
        if (!this._chatReady || !this._chatContact || this._chatLinked === this._chatContact) return;
        try {
            window.embeddedservice_bootstrap.prechatAPI.setHiddenPrechatFields({ BYTP_Contact_Id: this._chatContact });
            this._chatLinked = this._chatContact;
        } catch (e) { /* chat not available */ }
    }

    async refresh(quiet) {
        if (!quiet) this.loading = true;
        try {
            this.data = await home();
            this.linkChat(this.data.contactId);
            const [l, o, c, s] = await Promise.all([getLines({ search: null, profileName: null, max: 300 }), getOrders(), getChanges({ max: 50 }), getSites()]);
            this.lines = l; this.orders = o; this.changes = c; this.sites = s;
            this.error = undefined;
        } catch (e) { this.error = this.msg(e); }
        this.loading = false;
    }
    msg(e) { return (e && e.body && e.body.message) || (e && e.message) || 'Something went wrong'; }

    // ---------- header / nav ----------
    get tabs() { return TABS.map((t) => ({ ...t, cls: 'nav-item' + (t.id === this.tab ? ' active' : '') })); }
    selectTab(e) { this.tab = e.currentTarget.dataset.id; if (this.tab === 'advisor') this.loadAdvisor(); else this.refresh(true); }
    get hasInProgress() { return this.advisor && this.advisor.inProgress && this.advisor.inProgress.length > 0; }
    get isAdvisor() { return this.tab === 'advisor'; }
    // fleet advisor
    advisor; advisorBusy = false; actKey;
    async loadAdvisor() {
        this.advisorBusy = true;
        try { this.advisor = await fleetReview(); } catch (err) { this.flash(this.msg(err), 'err'); }
        this.advisorBusy = false;
    }
    get advisorCards() {
        return ((this.advisor && this.advisor.insights) || []).map((x, i) => {
            const v = Number(x.monthlyImpact || 0);
            return { ...x, n: i + 1, impact: (v < 0 ? '−' : '+') + eur(Math.abs(v)) + ' / month', impactCls: 'imp ' + (v < 0 ? 'save' : 'cost'), impactLabel: v < 0 ? 'saving' : 'extra cost',
                removed: x.removedCharges ? eur(x.removedCharges) + ' / month of out-of-bundle charges removed' : '', sampleText: (x.sample || []).join(' · '), busy: this.actKey === x.key,
                done: x.doneMessage, kindIcon: { move: 'utility:change_owner', upgrade: 'utility:arrowup', roaming: 'utility:world', release: 'utility:pause', downsize: 'utility:contract_alt' }[x.kind] || 'utility:einstein' };
        });
    }
    get advisorOutOfBundle() { return this.advisor ? eur(this.advisor.outOfBundle) : ''; }
    get advisorSaving() { return this.advisor ? eur(this.advisor.potentialSaving) : ''; }
    async actInsight(e) {
        const key = e.currentTarget.dataset.key;
        this.actKey = key;
        try {
            const r = await actOnInsight({ key });
            this.flash(r.message, r.ok ? 'ok' : 'err');
            if (r.ok) { this.flash(r.message, 'ok'); this.refresh(true); this.loadAdvisor(); }
        } catch (err) { this.flash(this.msg(err), 'err'); }
        this.actKey = undefined;
    }
    get isOverview() { return this.tab === 'overview'; }
    get isProfiles() { return this.tab === 'profiles'; }
    get isLines() { return this.tab === 'lines'; }
    get isOrders() { return this.tab === 'orders'; }
    get isSites() { return this.tab === 'sites'; }
    get isChanges() { return this.tab === 'changes'; }
    get firstName() { return (this.data.userName || 'Sophie').split(' ')[0]; }
    get initials() { return (this.data.userName || 'S D').split(' ').map((p) => p[0]).join('').slice(0, 2); }
    onSearch(e) {
        this.search = e.target.value;
        if (this.search && (this.tab === 'overview' || this.tab === 'profiles' || this.tab === 'sites')) this.tab = 'lines';
    }

    // ---------- KPIs ----------
    get kpis() {
        const d = this.data;
        return [
            { label: 'Active mobile lines', value: num(d.activeLines), sub: 'across 4 profiles', icon: 'utility:phone_portrait' },
            { label: 'Monthly spend', value: eur(d.monthly), sub: 'contracted prices, excl. VAT', icon: 'utility:currency' },
            { label: 'Lines available', value: num(d.linesLeft), sub: 'left in your contract', icon: 'utility:add' },
            { label: 'Framework contract', value: d.contractNumber || '–', sub: d.contractEnd ? 'until ' + new Date(d.contractEnd).toLocaleDateString('fr-FR') : '', icon: 'utility:contract' }
        ];
    }

    // ---------- profiles ----------
    get profiles() {
        return (this.data.profiles || []).map((p) => {
            const mobile = MOBILE.includes(p.name);
            const used = mobile ? Number(p.active) + Number(p.open) : Number(p.contracted);
            const pct = p.contracted ? Math.min(100, Math.round((used / p.contracted) * 100)) : 0;
            const full = mobile && Number(p.left) === 0;
            return {
                ...p, mobile, full, icon: ICONS[p.name] || 'utility:groups',
                priceLabel: eur(p.price) + (mobile ? ' / line / month' : ' / month'),
                usage: mobile ? `${num(p.active)} active · ${num(p.open)} on order · ${num(p.left)} left of ${num(p.contracted)}` : `${num(p.contracted)} site(s) connected`,
                barStyle: `width:${pct}%`, barCls: 'bar-fill' + (full ? ' full' : pct > 90 ? ' warn' : ''),
                benefitList: (p.benefits || '').split(/:\s|,\s/).slice(1).map((b, i) => ({ key: p.name + i, text: b })),
                discountLabel: p.discount > 0 ? `Contract price: ${p.discount} % below list` : null,
                badge: full ? 'Profile full' : mobile ? `${num(p.left)} available` : 'Fixed',
                badgeCls: 'badge ' + (full ? 'badge-red' : mobile ? 'badge-green' : 'badge-grey'),
                cta: full ? 'Request more lines' : 'Order lines'
            };
        });
    }
    get mobileProfiles() { return this.profiles.filter((p) => p.mobile); }
    get profileOptions() { return MOBILE.map((m) => ({ label: m, value: m })); }
    get lineProfileOptions() { return [{ label: 'All profiles', value: '' }, ...this.profileOptions]; }
    get statusOptions() { return [{ label: 'All statuses', value: '' }, { label: 'Active', value: 'Active' }, { label: 'Suspended', value: 'Suspended' }, { label: 'Disconnected', value: 'Disconnected' }]; }

    // ---------- lines ----------
    get filteredLines() {
        const s = (this.search || '').toLowerCase();
        return this.lines.filter((l) => (!this.lineProfile || l.profile === this.lineProfile) && (!this.lineStatus || l.status === this.lineStatus)
            && (!s || [l.subscriber, l.msisdn, l.offer, l.phone, l.profile].some((v) => v && String(v).toLowerCase().includes(s))))
            .slice(0, 150)
            .map((l) => ({ ...l, monthlyLabel: eur(l.monthly), statusCls: 'pill ' + (l.status === 'Active' ? 'pill-green' : l.status === 'Suspended' ? 'pill-amber' : 'pill-grey'), msisdnLabel: l.msisdn ? l.msisdn.replace(/(\d{2})(?=\d)/g, '$1 ') : '–' }));
    }
    get linesCount() { return this.filteredLines.length; }
    onLineProfile(e) { this.lineProfile = e.detail.value; }
    onLineStatus(e) { this.lineStatus = e.detail.value; }
    get lineActions() { return [{ label: 'Suspend', value: 'Suspend' }, { label: 'Reactivate', value: 'Reactivate' }, { label: 'Change profile', value: 'Change profile' }, { label: 'Replace device', value: 'Replace device' }, { label: 'Disconnect', value: 'Disconnect' }]; }
    onLineAction(e) {
        const line = this.lines.find((l) => l.assetId === e.currentTarget.dataset.id);
        this.change = { assetId: line.assetId, subscriber: line.subscriber, profile: line.profile, changeType: e.detail.value, newProfile: '', details: '' };
        this.showChange = true;
    }
    profileChange(e) {
        const p = e.currentTarget.dataset.profile;
        this.change = { assetId: null, subscriber: 'All ' + p + ' lines', profile: p, changeType: 'Change profile', newProfile: '', details: '' };
        this.showChange = true;
    }
    get changeTypeOptions() { return this.lineActions; }
    get isProfileChange() { return this.change.changeType === 'Change profile'; }
    onChangeField(e) { this.change = { ...this.change, [e.target.dataset.f]: e.detail ? e.detail.value : e.target.value }; }
    closeChange() { this.showChange = false; }
    async submitChange() {
        this.changeBusy = true;
        try {
            const r = await requestChange({ assetId: this.change.assetId, profileName: this.change.assetId ? null : this.change.profile, changeType: this.change.changeType, newProfile: this.change.newProfile, details: this.change.details });
            this.flash(r.message, r.ok ? 'ok' : 'err');
            this.showChange = false;
            this.changes = await getChanges({ max: 50 });
        } catch (e) { this.flash(this.msg(e), 'err'); }
        this.changeBusy = false;
    }

    // ---------- orders / changes / sites ----------
    get orderRows() {
        return this.orders.map((o) => ({ ...o, statusCls: 'pill ' + (o.status === 'Completed' ? 'pill-green' : o.status.startsWith('In progress') ? 'pill-blue' : 'pill-amber'), progress: o.subOrders ? Math.round((o.activated / o.subOrders) * 100) : 10 }))
            .filter((o) => !this.search || [o.orderNumber, o.name, o.profile].some((v) => v && v.toLowerCase().includes(this.search.toLowerCase())));
    }
    get recentOrders() { return this.orderRows.slice(0, 4); }
    get hasOrders() { return this.orderRows.length > 0; }
    get changeRows() { return this.changes.map((c) => ({ ...c, statusCls: 'pill ' + (['Closed', 'Accepted', 'Done', 'Approved'].includes(c.status) ? 'pill-green' : c.status === 'Rejected' ? 'pill-grey' : c.priority === 'Amendment' ? 'pill-blue' : 'pill-amber') })); }
    get recentChanges() { return this.changeRows.slice(0, 4); }
    get hasChanges() { return this.changeRows.length > 0; }
    get siteRows() { return this.sites.map((s, i) => ({ ...s, key: 'site' + i, monthlyLabel: eur(s.monthly), hasServices: (s.services || []).length > 0, serviceList: (s.services || []).map((x, j) => ({ key: i + '-' + j, text: x })) })); }

    // ---------- order dialog ----------
    openOrder(e) {
        this.orderReview = undefined; this.reviewAccepted = false;
        const p = e && e.currentTarget && e.currentTarget.dataset ? e.currentTarget.dataset.profile : null;
        const prof = this.profiles.find((x) => x.name === p);
        if (prof && prof.full) { this.orderProfile = p; this.subs = [this.blank(0)]; this.orderResult = { needAmendment: true, message: `Profile ${p} is full (${num(prof.contracted)} of ${num(prof.contracted)} lines used). Request an amendment for extra lines at your contracted price.`, extra: 20 }; this.showOrder = true; return; }
        this.orderProfile = p || 'Commercial';
        this.subs = [this.blank(0)];
        this.orderResult = undefined;
        this.showOrder = true;
    }
    blank(i) { return { key: 'r' + Date.now() + i, firstName: '', lastName: '', title: '', msisdn: '', rio: '', rioMsg: '', rioCls: '' }; }
    closeOrder() { this.showOrder = false; if (this.orderResult && this.orderResult.ok) this.refresh(); }
    onOrderProfile(e) { this.orderProfile = e.detail.value; this.orderResult = undefined; }
    addSub() { this.subs = [...this.subs, this.blank(this.subs.length)]; }
    removeSub(e) { const k = e.currentTarget.dataset.key; this.subs = this.subs.filter((s) => s.key !== k); if (!this.subs.length) this.subs = [this.blank(0)]; }
    onSub(e) { const k = e.target.dataset.key, f = e.target.dataset.f; const reset = f === 'msisdn' || f === 'rio'; this.subs = this.subs.map((s) => (s.key === k ? { ...s, [f]: e.target.value, ...(reset ? { rioMsg: '', rioCls: '' } : {}) } : s)); }
    async checkRio(e) {
        const k = e.currentTarget.dataset.key, s = this.subs.find((x) => x.key === k);
        const num = (s.msisdn || '').trim(), rio = (s.rio || '').trim();
        if (!num && !rio) { this.subs = this.subs.map((x) => (x.key === k ? { ...x, rioMsg: 'No number to port: a new Bouygues number will be assigned.', rioCls: 'rio ok' } : x)); return; }
        if (!num || !rio) { this.subs = this.subs.map((x) => (x.key === k ? { ...x, rioMsg: 'To keep an existing number, enter both the mobile number and its RIO (or leave both empty for a new number).', rioCls: 'rio err' } : x)); return; }
        const r = await checkRio({ msisdn: num, rio: rio });
        this.subs = this.subs.map((x) => (x.key === k ? { ...x, rioMsg: r.message, rioCls: r.ok ? 'rio ok' : 'rio err' } : x));
    }
    get selectedProfile() { return this.profiles.find((p) => p.name === this.orderProfile) || {}; }
    get orderTotal() { const n = this.subs.filter((s) => s.lastName).length; return n ? `${n} line(s) × ${eur(this.selectedProfile.price)} = ${eur(n * this.selectedProfile.price)} / month` : ''; }
    get orderDone() { return this.orderResult && this.orderResult.ok; }
    get needAmendment() { return this.orderResult && this.orderResult.needAmendment; }
    get amendmentExtra() { return this.orderResult ? this.orderResult.extra || Math.max(1, this.subs.filter((s) => s.lastName).length - (this.orderResult.left || 0)) : 0; }
    onExtra(e) { this.orderResult = { ...this.orderResult, extra: parseInt(e.target.value, 10) || 1 }; }
    orderReview; reviewAccepted = false;
    get reviewWarnings() { return this.orderReview ? this.orderReview.warnings.map((w, i) => ({ ...w, key: 'rw' + i })) : []; }
    get suggestedProfile() { const s = this.reviewWarnings.filter((w) => w.suggestedProfile).map((w) => w.suggestedProfile); return s.length && s.length === this.reviewWarnings.length && s.every((x) => x === s[0]) ? s[0] : null; }
    placeAnyway() { this.reviewAccepted = true; this.submitOrder(); }
    useSuggested() { this.orderProfile = this.suggestedProfile; this.orderReview = undefined; this.flash('Profile changed to ' + this.orderProfile + '. Check the price and place the order.', 'ok'); }
    async submitOrder() {
        const subs = this.subs.filter((s) => s.firstName && s.lastName).map((s) => ({ firstName: s.firstName, lastName: s.lastName, title: s.title, msisdn: s.msisdn, rio: s.rio,
            email: (s.firstName + '.' + s.lastName).toLowerCase().normalize('NFD').replace(/[^a-z.]/g, '') + '@groupe-horizon.fr' }));
        if (!subs.length) { this.flash('Add at least one subscriber with first and last name.', 'err'); return; }
        this.orderBusy = true;
        try {
            if (!this.reviewAccepted) {
                const rv = await reviewOrder({ profileName: this.orderProfile, subscribersJson: JSON.stringify(subs) });
                if (!rv.ok) { this.orderReview = rv; this.orderBusy = false; return; }
            }
            this.orderReview = undefined; this.reviewAccepted = false;
            const r = await orderLines({ profileName: this.orderProfile, subscribersJson: JSON.stringify(subs) });
            this.orderResult = { ...r, extra: r.needAmendment ? subs.length - (r.left || 0) : 0 };
            if (r.ok) this.flash(r.message, 'ok');
        } catch (e) { this.flash(this.msg(e), 'err'); }
        this.orderBusy = false;
    }
    async submitAmendment() {
        this.orderBusy = true;
        try {
            const r = await requestAmendment({ profileName: this.orderProfile, extraLines: this.amendmentExtra });
            this.orderResult = { ok: false, amendmentSent: true, message: r.message };
            this.flash(r.message, r.ok ? 'ok' : 'err');
            this.changes = await getChanges({ max: 50 });
        } catch (e) { this.flash(this.msg(e), 'err'); }
        this.orderBusy = false;
    }
    get amendmentSent() { return this.orderResult && this.orderResult.amendmentSent; }

    // upgrade menu (content-change amendment of a profile)
    showUpgrade = false; upgradeProfile; upgradeBusy = false; upgradeChoice; upgradeResult; upgradeScope; @track upgradeOpts = [];
    async openUpgrade(e) {
        this.upgradeProfile = e.currentTarget.dataset.profile; this.upgradeChoice = undefined; this.upgradeResult = undefined; this.upgradeScope = undefined; this.upgradeOpts = []; this.showUpgrade = true; this.upgradeBusy = true;
        try { this.upgradeOpts = await upgradeOptions({ profileName: this.upgradeProfile }); } catch (err) { this.flash(err.body ? err.body.message : 'Could not load the options', 'err'); }
        this.upgradeBusy = false;
    }
    get upgradeCards() {
        return (this.upgradeOpts || []).map((o) => ({ ...o, key: o.packageName, cls: 'uopt' + (o.packageName === this.upgradeChoice ? ' sel' : ''), price: eur(o.indicativePrice) + ' / line / month', list: 'list ' + eur(o.listPrice),
            benefitText: (o.benefits || '').split(': ').slice(1).join(': ') || o.benefits }));
    }
    get noUpgradeOpts() { return !this.upgradeBusy && (!this.upgradeOpts || this.upgradeOpts.length === 0); }
    get upgradeDisabled() { return this.upgradeBusy || !this.upgradeChoice || (this.upgradeHasUsed && !this.upgradeScope) || (this.upgradeResult && this.upgradeResult.ok); }
    get upgradeP() { return (this.data.profiles || []).find((x) => x.name === this.upgradeProfile) || {}; }
    get upgradeSeats() { return num(this.upgradeP.contracted); }
    get upgradeUsed() { return num((this.upgradeP.active || 0) + (this.upgradeP.open || 0)); }
    get upgradeFree() { return num(this.upgradeP.left); }
    get upgradeCurrent() { return this.upgradeP.productName || 'current package'; }
    get upgradeHasUsed() { return ((this.upgradeP.active || 0) + (this.upgradeP.open || 0)) > 0; }
    get scopeIsNew() { return this.upgradeScope === 'NEW_LINES'; }
    get scopeIsAll() { return this.upgradeScope === 'ALL_LINES'; }
    get scopeNewCls() { return 'sopt' + (this.scopeIsNew ? ' sel' : ''); }
    get scopeAllCls() { return 'sopt' + (this.scopeIsAll ? ' sel' : ''); }
    pickScope(e) { this.upgradeScope = e.target.value; }
    pickUpgrade(e) { this.upgradeChoice = e.currentTarget.dataset.pkg; }
    async submitUpgrade() {
        this.upgradeBusy = true;
        try {
            const r = await requestUpgrade({ profileName: this.upgradeProfile, packageName: this.upgradeChoice, scope: this.upgradeScope || null });
            this.upgradeResult = r;
            if (r.ok) { this.flash(r.message, 'ok'); this.refresh(); }
        } catch (err) { this.flash(err.body ? err.body.message : 'The request failed', 'err'); }
        this.upgradeBusy = false;
    }
    closeUpgrade() { this.showUpgrade = false; }
    flash(text, kind) { this.toast = { text, cls: 'toast ' + kind }; clearTimeout(this._t); this._t = setTimeout(() => { this.toast = undefined; }, 7000); }
    closeToast() { this.toast = undefined; }
}
