import { LightningElement, api } from 'lwc';

const eur = (v) => (v === null || v === undefined || v === '' ? '' : new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(v));
const num = (v) => new Intl.NumberFormat('fr-FR').format(Number(v) || 0);
const parse = (s) => { try { return s ? JSON.parse(s) : null; } catch (e) { return null; } };
const ICON = { Directeur: '★', Commercial: '€', Technicien: '⚙', Bureau: '▢', 'Site Pro': '⌂' };

/** Renders the Assistant Bouygues Pro rich cards (BYTP_PortalCards.Card): profiles, order, amendment, change, lines, check, orders. */
export default class BytpProfilesCardRenderer extends LightningElement {
    @api value;
    get v() { const x = this.value || {}; return { kind: x.cardKind || x.kind, title: x.headline || x.title, subtitle: x.caption || x.subtitle, dataJson: x.payloadJson || x.dataJson }; }
    get data() { return parse(this.v.dataJson); }
    get kind() { return this.v.kind; }
    get cardTitle() { return this.v.title; }
    get cardSubtitle() { return this.v.subtitle; }
    get isProfiles() { return this.kind === 'profiles'; }
    get isUpgrades() { return this.kind === 'upgrades'; }
    get upgrades() {
        return (this.data || []).map((u) => ({ key: u.packageName, name: 'Package ' + u.packageName, product: u.productName,
            benefits: (u.benefits || '').split(': ').slice(1).join(': ') || u.benefits, price: eur(u.indicativePrice) + '/line/mo', list: 'list ' + eur(u.listPrice) }));
    }
    get isInsights() { return this.kind === 'insights'; }
    get insights() {
        const d = this.data || {};
        return (d.insights || []).slice(0, 5).map((x, i) => {
            const v = Number(x.monthlyImpact || 0);
            return { key: x.key || String(i), n: i + 1, title: x.title, text: x.recommendation, impact: (v < 0 ? '−' : '+') + eur(Math.abs(v)) + '/mo', impactCls: 'imp ' + (v < 0 ? 'save' : 'cost') };
        });
    }
    get isReview() { return this.kind === 'review'; }
    get reviewItems() { return ((this.data || {}).warnings || []).map((w, i) => ({ key: 'w' + i, who: w.subscriber, text: w.message })); }
    get isLines() { return this.kind === 'lines'; }
    get isOrders() { return this.kind === 'orders'; }
    get isStatus() { return ['order', 'amend', 'amendSent', 'change', 'check'].includes(this.kind); }
    get headCls() { return 'head ' + (this.kind === 'amend' ? 'warn' : this.kind === 'check' && this.data && !this.data.ok ? 'warn' : ''); }
    get profiles() {
        return (this.data || []).map((p) => {
            const mobile = ['Directeur', 'Commercial', 'Technicien', 'Bureau'].includes(p.name);
            const used = mobile ? Number(p.active || 0) + Number(p.open || 0) : Number(p.contracted || 0);
            const pct = p.contracted ? Math.min(100, Math.round((used / p.contracted) * 100)) : 0;
            const full = mobile && Number(p.left) === 0;
            return { key: p.name, name: p.name, icon: ICON[p.name] || '•', price: eur(p.price) + (mobile ? '/line/mo' : '/mo'),
                benefits: (p.benefits || '').split(': ').slice(1).join(': '),
                usage: mobile ? `${num(p.active)} active · ${num(p.left)} left of ${num(p.contracted)}` : `${num(p.contracted)} site(s)`,
                barStyle: `width:${pct}%`, barCls: 'fill' + (full ? ' full' : ''), tag: full ? 'Full' : mobile ? `${num(p.left)} free` : 'Fixed', tagCls: 'tag' + (full ? ' red' : '') };
        });
    }
    get lines() {
        return (this.data || []).slice(0, 8).map((l, i) => ({ key: l.assetId || String(i), who: l.subscriber, what: `${l.profile || ''} · ${l.offer || ''}`, phone: l.phone, num: l.msisdn, st: l.status, stCls: 'st ' + (l.status === 'Active' ? 'ok' : 'off') }));
    }
    get orders() {
        return (this.data || []).slice(0, 6).map((o) => ({ key: o.id, ref: o.orderNumber, what: `${o.profile || ''} · ${o.lines} line(s)`, st: o.status, stCls: 'st ' + (o.status === 'Completed' ? 'ok' : 'run') }));
    }
    get statusIcon() { return this.kind === 'amend' ? '!' : this.kind === 'check' && this.data && !this.data.ok ? '!' : '✓'; }
    get facts() {
        const d = this.data || {};
        const f = [];
        if (d.orderNumber) f.push({ k: 'Order', v: d.orderNumber });
        if (d.price) f.push({ k: 'Contract price', v: eur(d.price) + ' / line / month' });
        if (d.left !== undefined && d.left !== null && this.kind === 'amend') f.push({ k: 'Lines left', v: num(d.left) });
        if (d.requested) f.push({ k: 'Lines requested', v: num(d.requested) });
        if (d.extra) f.push({ k: 'Extra lines by amendment', v: num(d.extra) });
        if (d.quoteNumber) f.push({ k: 'Amendment quote', v: d.quoteNumber });
        if (d.caseNumber) f.push({ k: 'Request', v: d.caseNumber });
        if (d.linesAffected) f.push({ k: 'Lines', v: num(d.linesAffected) });
        return f.map((x, i) => ({ ...x, key: 'f' + i }));
    }
    get hasFacts() { return this.facts.length > 0; }
}
