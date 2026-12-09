/**
 * [ESM-MRO | R1.0 | Added 2026-11-18 | AC1-AC10, D1-D5]
 * ESM Mandatory Relies-On service. Single place for:
 *   validate        - missing mandatory links in a cart (working cart, enterprise quote/order)      AC2, AC3, AC4
 *   autoLink        - link when exactly one candidate exists (baseline behaviour)                    AC4
 *   cleanupOrphans  - remove Relies-On links whose source line was deleted
 *   resolveGroup    - mandatory group of assets, with Direction, depth and size limits             AC5-AC8, AC10
 *   proposeActions  - per-member proposal for Modify / Disconnect / Move / Replace / Clone          D1-D3
 *   discover        - legacy (unlinked) assets and their candidates                                 Brownfield 4c
 *   confirmAssetLinks - writes confirmed asset links (AssetRelationship + ReliesOnItemId)
 *   relinkSubOrders - carries links into sub-orders (same order / cross order)                     section 5
 *   submitGuard / cancelGuard - sub-order sequencing guards                                        section 5
 * Callable so that Integration Procedures can use it as a Remote Action.
 * Change log:
 *   R1.0 2026-11-18  Initial version.
 */
global with sharing class ESM_MRO_Service implements Callable {

    public class MroException extends Exception {}

    public static final String REL = 'ReliesOn';
    static final Set<String> INACTIVE_PROV = new Set<String>{ 'Deleted', 'Disconnected', 'Inactive', 'Cancelled', 'Canceled' };

    // ------------------------------------------------------------------ model
    public class Rule {
        public Id id; public String key; public String name;
        public Id depProd; public String depName; public Id undProd; public String undName;
        public String direction; public String stage; public Boolean cross;
        public Boolean down() { return direction == 'Parent→Child' || direction == 'Bi-directional'; }
        public Boolean up()   { return direction == 'Child→Parent' || direction == 'Bi-directional'; }
    }
    public class Line {
        public Id id; public Id productId; public String productName; public String assetRef;
        public String action; public Id memberId; public Id serviceAccountId; public Boolean parentScope = false;
    }
    public class Link { public Id id; public Id srcLineId; public Id relLineId; public String relAssetRef; public String key; public String srcAssetRef; }
    public class Cart {
        public Id id; public Boolean isOrder; public Id accountId; public String recordType; public Id parentId;
        public List<Line> lines = new List<Line>(); public List<Link> links = new List<Link>();
    }

    @TestVisible private static List<Rule> ruleCache;

    public static List<Rule> rules() {
        if (ruleCache == null) {
            ruleCache = new List<Rule>();
            for (vlocity_cmt__ProductRelationship__c pr : [
                SELECT Id, Name, vlocity_cmt__GlobalKey__c, vlocity_cmt__Product2Id__c, vlocity_cmt__Product2Id__r.Name,
                       vlocity_cmt__RelatedProductId__c, vlocity_cmt__RelatedProductId__r.Name,
                       ESM_MRO_Direction__c, ESM_MRO_EnforcementStage__c, ESM_MRO_AllowCrossRecipient__c
                FROM vlocity_cmt__ProductRelationship__c
                WHERE vlocity_cmt__RelationshipType__c = :REL AND ESM_MRO_IsMandatory__c = 'Yes'
            ]) {
                Rule r = new Rule();
                r.id = pr.Id; r.key = pr.vlocity_cmt__GlobalKey__c; r.name = pr.Name;
                r.depProd = pr.vlocity_cmt__Product2Id__c; r.depName = pr.vlocity_cmt__Product2Id__r.Name;
                r.undProd = pr.vlocity_cmt__RelatedProductId__c; r.undName = pr.vlocity_cmt__RelatedProductId__r.Name;
                r.direction = pr.ESM_MRO_Direction__c; r.stage = pr.ESM_MRO_EnforcementStage__c;
                r.cross = pr.ESM_MRO_AllowCrossRecipient__c == true;
                ruleCache.add(r);
            }
        }
        return ruleCache;
    }

    static Map<Id, List<Rule>> rulesByDep() {
        Map<Id, List<Rule>> m = new Map<Id, List<Rule>>();
        for (Rule r : rules()) { if (!m.containsKey(r.depProd)) m.put(r.depProd, new List<Rule>()); m.get(r.depProd).add(r); }
        return m;
    }
    static Map<Id, List<Rule>> rulesByUnd() {
        Map<Id, List<Rule>> m = new Map<Id, List<Rule>>();
        for (Rule r : rules()) { if (!m.containsKey(r.undProd)) m.put(r.undProd, new List<Rule>()); m.get(r.undProd).add(r); }
        return m;
    }
    static Rule ruleFor(Id dep, Id und) {
        for (Rule r : rules()) if (r.depProd == dep && r.undProd == und) return r;
        return null;
    }

    // ------------------------------------------------------------------ cart loading
    public static Boolean isOrderId(Id cartId) { return cartId.getSObjectType() == Order.SObjectType; }

    public static Cart loadCart(Id cartId) {
        Cart c = new Cart();
        c.id = cartId; c.isOrder = isOrderId(cartId);
        if (c.isOrder) {
            Order o = [SELECT Id, AccountId, RecordType.DeveloperName, vlocity_cmt__ParentOrderId__c FROM Order WHERE Id = :cartId];
            c.accountId = o.AccountId; c.recordType = o.RecordType.DeveloperName;
            c.parentId = isWorkingCart(c.recordType) ? o.vlocity_cmt__ParentOrderId__c : null;
        } else {
            Quote q = [SELECT Id, AccountId, RecordType.DeveloperName, vlocity_cmt__ParentQuoteId__c FROM Quote WHERE Id = :cartId];
            c.accountId = q.AccountId; c.recordType = q.RecordType.DeveloperName;
            c.parentId = isWorkingCart(c.recordType) ? q.vlocity_cmt__ParentQuoteId__c : null;
        }
        Set<Id> scope = new Set<Id>{ cartId };
        if (c.parentId != null) scope.add(c.parentId);
        Set<String> refsInCart = new Set<String>();
        if (c.isOrder) {
            for (OrderItem oi : [SELECT Id, OrderId, Product2Id, Product2.Name, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__Action__c,
                                        vlocity_cmt__OrderMemberId__c, vlocity_cmt__ServiceAccountId__c
                                 FROM OrderItem WHERE OrderId IN :scope]) {
                Line l = new Line();
                l.id = oi.Id; l.productId = oi.Product2Id; l.productName = oi.Product2.Name; l.assetRef = oi.vlocity_cmt__AssetReferenceId__c;
                l.action = oi.vlocity_cmt__Action__c; l.memberId = oi.vlocity_cmt__OrderMemberId__c; l.serviceAccountId = oi.vlocity_cmt__ServiceAccountId__c;
                l.parentScope = oi.OrderId != cartId;
                addLine(c, l, refsInCart);
            }
            for (vlocity_cmt__OrderItemRelationship__c r : [SELECT Id, vlocity_cmt__OrderItemId__c, vlocity_cmt__OrderItemId__r.vlocity_cmt__AssetReferenceId__c,
                                        vlocity_cmt__RelatedOrderItemId__c, vlocity_cmt__RelatedAssetReferenceId__c, vlocity_cmt__ProductRelationshipIdentifier__c
                                 FROM vlocity_cmt__OrderItemRelationship__c WHERE vlocity_cmt__OrderId__c IN :scope AND vlocity_cmt__RelationshipType__c = :REL
                                 AND vlocity_cmt__Action__c != 'Delete']) {
                Link k = new Link(); k.id = r.Id; k.srcLineId = r.vlocity_cmt__OrderItemId__c; k.relLineId = r.vlocity_cmt__RelatedOrderItemId__c;
                k.relAssetRef = r.vlocity_cmt__RelatedAssetReferenceId__c; k.key = r.vlocity_cmt__ProductRelationshipIdentifier__c;
                k.srcAssetRef = r.vlocity_cmt__OrderItemId__r.vlocity_cmt__AssetReferenceId__c;
                c.links.add(k);
            }
        } else {
            for (QuoteLineItem qi : [SELECT Id, QuoteId, Product2Id, Product2.Name, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__Action__c,
                                            vlocity_cmt__QuoteMemberId__c, vlocity_cmt__ServiceAccountId__c
                                     FROM QuoteLineItem WHERE QuoteId IN :scope]) {
                Line l = new Line();
                l.id = qi.Id; l.productId = qi.Product2Id; l.productName = qi.Product2.Name; l.assetRef = qi.vlocity_cmt__AssetReferenceId__c;
                l.action = qi.vlocity_cmt__Action__c; l.memberId = qi.vlocity_cmt__QuoteMemberId__c; l.serviceAccountId = qi.vlocity_cmt__ServiceAccountId__c;
                l.parentScope = qi.QuoteId != cartId;
                addLine(c, l, refsInCart);
            }
            for (vlocity_cmt__QuoteLineItemRelationship__c r : [SELECT Id, vlocity_cmt__QuoteLineItemId__c, vlocity_cmt__QuoteLineItemId__r.vlocity_cmt__AssetReferenceId__c,
                                        vlocity_cmt__RelatedQuoteLineItemId__c, vlocity_cmt__RelatedAssetReferenceId__c, vlocity_cmt__ProductRelationshipIdentifier__c
                                 FROM vlocity_cmt__QuoteLineItemRelationship__c WHERE vlocity_cmt__QuoteId__c IN :scope AND vlocity_cmt__RelationshipType__c = :REL
                                 AND vlocity_cmt__Action__c != 'Delete']) {
                Link k = new Link(); k.id = r.Id; k.srcLineId = r.vlocity_cmt__QuoteLineItemId__c; k.relLineId = r.vlocity_cmt__RelatedQuoteLineItemId__c;
                k.relAssetRef = r.vlocity_cmt__RelatedAssetReferenceId__c; k.key = r.vlocity_cmt__ProductRelationshipIdentifier__c;
                k.srcAssetRef = r.vlocity_cmt__QuoteLineItemId__r.vlocity_cmt__AssetReferenceId__c;
                c.links.add(k);
            }
        }
        return c;
    }

    static void addLine(Cart c, Line l, Set<String> refsInCart) {
        // a working-cart line and its enterprise-quote copy share the AssetReferenceId: keep the working-cart version
        if (l.assetRef != null && refsInCart.contains(l.assetRef)) {
            if (l.parentScope) return;
            for (Integer i = 0; i < c.lines.size(); i++) if (c.lines[i].assetRef == l.assetRef && c.lines[i].parentScope) { c.lines.remove(i); break; }
        }
        if (l.assetRef != null) refsInCart.add(l.assetRef);
        c.lines.add(l);
    }

    static Boolean isWorkingCart(String rt) { return rt == 'WorkingCart' || rt == 'GroupCart'; }
    static Boolean isDisconnect(String a) { return a == 'Disconnect'; }

    // ------------------------------------------------------------------ validation
    /**
     * stage: 'EarlyCart' (working cart; only pairs where both items are in scope),
     *        'FinalSummary' (enterprise quote/order summary; adds assets),
     *        'Submit' (server-side backstop; every mandatory rule).
     */
    public static List<Map<String, Object>> validate(Id cartId, String stage) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        if (!ESM_MRO_Settings.enabled() || rules().isEmpty()) return out;
        Cart c = loadCart(cartId);
        Map<Id, List<Rule>> byDep = rulesByDep();
        Set<Id> undProds = new Set<Id>();
        for (Rule r : rules()) undProds.add(r.undProd);
        Set<String> refsInCart = new Set<String>();
        for (Line l : c.lines) if (l.assetRef != null) refsInCart.add(l.assetRef);
        List<Asset> assets = stage == 'EarlyCart' ? new List<Asset>() : activeAssets(c.accountId, undProds, refsInCart);
        Map<Id, Line> lineById = new Map<Id, Line>();
        for (Line l : c.lines) lineById.put(l.id, l);

        for (Line dep : c.lines) {
            if (dep.parentScope || isDisconnect(dep.action) || !byDep.containsKey(dep.productId)) continue;
            for (Rule r : byDep.get(dep.productId)) {
                if (!stageApplies(r, stage)) continue;
                if (isLinked(dep, r, c, lineById)) continue;
                // D2 (R1.0.1): the underlying it is linked to is being disconnected while this dependent stays -> block, never cascade upward
                Line goneTarget = disconnectedTarget(dep, c, lineById);
                if (goneTarget != null) {
                    out.add(new Map<String, Object>{
                        'code' => 'MRO-005', 'severity' => 'ERROR', 'lineId' => dep.id, 'assetRef' => dep.assetRef,
                        'message' => String.format(Label.ESM_MRO_Msg005, new List<Object>{ goneTarget.productName, dep.productName }),
                        'ruleId' => r.id, 'ruleKey' => r.key, 'ruleName' => r.name, 'dependent' => dep.productName, 'underlying' => r.undName,
                        'stage' => r.stage, 'candidates' => new List<Object>(), 'multiple' => false, 'action' => dep.action });
                    continue;
                }
                List<Map<String, Object>> cands = new List<Map<String, Object>>();
                Boolean allExisting = true;
                for (Line u : c.lines) {
                    if (u.productId != r.undProd || isDisconnect(u.action) || !sameRecipient(dep.memberId, dep.serviceAccountId, u.memberId, u.serviceAccountId, r)) continue;
                    if (u.action != 'Existing') allExisting = false;
                    cands.add(new Map<String, Object>{ 'type' => 'line', 'id' => u.id, 'assetRef' => u.assetRef, 'name' => u.productName });
                }
                if (stage == 'EarlyCart' && cands.isEmpty()) continue;
                Integer lineCands = cands.size();
                for (Asset a : assets) {
                    if (a.Product2Id != r.undProd || !sameRecipient(dep.memberId, dep.serviceAccountId, null, a.vlocity_cmt__ServiceAccountId__c, r)) continue;
                    cands.add(new Map<String, Object>{ 'type' => 'asset', 'id' => a.Id, 'assetRef' => a.vlocity_cmt__AssetReferenceId__c, 'name' => a.Name });
                }
                String code = lineCands > 0 ? 'MRO-001' : (cands.isEmpty() ? 'MRO-003' : 'MRO-002');
                Boolean grandfathered = ESM_MRO_Settings.grandfatherExisting() && dep.action == 'Existing' && allExisting;
                String sev = grandfathered ? 'WARNING' : 'ERROR';
                String msg;
                if (code == 'MRO-001')      msg = String.format(Label.ESM_MRO_Msg001, new List<Object>{ dep.productName, r.undName });
                else if (code == 'MRO-002') msg = String.format(Label.ESM_MRO_Msg002, new List<Object>{ dep.productName, r.undName });
                else                        msg = String.format(Label.ESM_MRO_Msg003, new List<Object>{ dep.productName, r.undName });
                if (cands.size() > 1) msg += ' ' + String.format(Label.ESM_MRO_MsgMultiple, new List<Object>{ cands.size() });
                if (grandfathered) msg += ' ' + Label.ESM_MRO_MsgLegacy;
                out.add(new Map<String, Object>{
                    'code' => code, 'severity' => sev, 'message' => msg, 'lineId' => dep.id, 'assetRef' => dep.assetRef,
                    'ruleId' => r.id, 'ruleKey' => r.key, 'ruleName' => r.name, 'dependent' => dep.productName,
                    'underlying' => r.undName, 'stage' => r.stage, 'candidates' => cands, 'multiple' => cands.size() > 1,
                    'action' => dep.action
                });
            }
        }
        // [BYTP | 2026-12-04] Bouygues Telecom Pro catalog checks (BYTP_ products only); never breaks the cart
        try { out.addAll(BYTP_CatalogRules.validate(cartId)); } catch (Exception e) { System.debug(LoggingLevel.ERROR, 'BYTP rules error: ' + e.getMessage()); }
        return out;
    }

    static Boolean stageApplies(Rule r, String stage) {
        if (stage == 'EarlyCart') return r.stage == 'Early Cart' || r.stage == 'Both';
        return true; // Final Summary and Submit re-check every mandatory rule (backstop)
    }

    static Boolean isLinked(Line dep, Rule r, Cart c, Map<Id, Line> lineById) {
        for (Link k : c.links) {
            Boolean src = k.srcLineId == dep.id || (dep.assetRef != null && k.srcAssetRef == dep.assetRef);
            if (!src) continue;
            if (k.key != null && k.key != r.key) {
                // a link created for another rule only counts if it points at the right product
                Line t = k.relLineId == null ? null : lineById.get(k.relLineId);
                if (t == null || t.productId != r.undProd) continue;
            }
            Line target = k.relLineId == null ? null : lineById.get(k.relLineId);
            if (target != null && isDisconnect(target.action)) continue; // link to something being disconnected is not valid
            return true;
        }
        return false;
    }

    /** Returns the linked underlying line when it is being disconnected (D2 guard), otherwise null. */
    static Line disconnectedTarget(Line dep, Cart c, Map<Id, Line> lineById) {
        for (Link k : c.links) {
            Boolean src = k.srcLineId == dep.id || (dep.assetRef != null && k.srcAssetRef == dep.assetRef);
            if (!src) continue;
            Line t = k.relLineId == null ? null : lineById.get(k.relLineId);
            if (t == null && k.relAssetRef != null) for (Line l : c.lines) if (l.assetRef == k.relAssetRef) { t = l; break; }
            if (t != null && isDisconnect(t.action)) return t;
        }
        return null;
    }

    static Boolean sameRecipient(Id m1, Id sa1, Id m2, Id sa2, Rule r) {
        if (r.cross) return true;
        if (m1 != null && m2 != null) return m1 == m2;
        if (sa1 != null && sa2 != null) return sa1 == sa2;
        return true;
    }

    public static List<Asset> activeAssets(Id accountId, Set<Id> products, Set<String> excludeRefs) {
        List<Asset> res = new List<Asset>();
        if (accountId == null || products.isEmpty()) return res;
        for (Asset a : [SELECT Id, Name, Product2Id, Product2.Name, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ServiceAccountId__c,
                               vlocity_cmt__ServiceAccountId__r.Name, Status, vlocity_cmt__ProvisioningStatus__c, vlocity_cmt__ReliesOnItemId__c, AccountId, InstallDate
                        FROM Asset
                        WHERE Product2Id IN :products
                          AND (AccountId = :accountId OR Account.ParentId = :accountId OR vlocity_cmt__ServiceAccountId__r.ParentId = :accountId)
                        ORDER BY InstallDate ASC NULLS LAST LIMIT 2000]) {
            if (a.Status == 'Obsolete' || INACTIVE_PROV.contains(a.vlocity_cmt__ProvisioningStatus__c)) continue;
            if (excludeRefs != null && a.vlocity_cmt__AssetReferenceId__c != null && excludeRefs.contains(a.vlocity_cmt__AssetReferenceId__c)) continue;
            res.add(a);
        }
        return res;
    }

    // ------------------------------------------------------------------ linking
    /** Auto-link new dependents that have exactly one candidate (baseline: auto-link when only one match exists). */
    public static Integer autoLink(Id cartId) {
        if (!ESM_MRO_Settings.enabled()) return 0;
        Integer n = 0;
        List<SObject> toInsert = new List<SObject>();
        Cart c = loadCart(cartId);
        Map<Id, Line> lineById = new Map<Id, Line>();
        for (Line l : c.lines) lineById.put(l.id, l);
        for (Map<String, Object> m : validate(cartId, 'Submit')) {
            List<Object> cands = (List<Object>) m.get('candidates');
            if (cands.size() != 1 || m.get('action') == 'Existing') continue; // legacy pairs need seller confirmation
            Map<String, Object> cand = (Map<String, Object>) cands[0];
            toInsert.add(buildLink(c.isOrder, cartId, (Id) m.get('lineId'), cand, (String) m.get('ruleKey'), 'AutoLink'));
            n++;
        }
        if (!toInsert.isEmpty()) insert toInsert;
        return n;
    }

    public static SObject buildLink(Boolean isOrder, Id cartId, Id srcLineId, Map<String, Object> cand, String ruleKey, String source) {
        Boolean isLine = cand.get('type') == 'line';
        Id relId = isLine ? (Id) cand.get('id') : null;
        String relRef = (String) cand.get('assetRef');
        if (isOrder) {
            return new vlocity_cmt__OrderItemRelationship__c(
                vlocity_cmt__OrderId__c = cartId, vlocity_cmt__OrderItemId__c = srcLineId, vlocity_cmt__RelatedOrderItemId__c = relId,
                vlocity_cmt__RelatedAssetReferenceId__c = relRef, vlocity_cmt__ProductRelationshipIdentifier__c = ruleKey,
                vlocity_cmt__RelationshipType__c = REL, vlocity_cmt__Action__c = 'Add', ESM_MRO_LinkSource__c = source, ESM_MRO_ManagedByFeature__c = true);
        }
        return new vlocity_cmt__QuoteLineItemRelationship__c(
            vlocity_cmt__QuoteId__c = cartId, vlocity_cmt__QuoteLineItemId__c = srcLineId, vlocity_cmt__RelatedQuoteLineItemId__c = relId,
            vlocity_cmt__RelatedAssetReferenceId__c = relRef, vlocity_cmt__ProductRelationshipIdentifier__c = ruleKey,
            vlocity_cmt__RelationshipType__c = REL, vlocity_cmt__Action__c = 'Add', ESM_MRO_LinkSource__c = source, ESM_MRO_ManagedByFeature__c = true);
    }

    /** Creates a link chosen by the seller (banner "Link now"). */
    public static Id createLink(Id cartId, Id srcLineId, Map<String, Object> cand, String ruleKey) {
        SObject s = buildLink(isOrderId(cartId), cartId, srcLineId, cand, ruleKey, 'Manual');
        insert s;
        return s.Id;
    }

    /** Removes Relies-On links whose source line no longer exists (found 1,146 orphans on one demo quote). */
    public static Integer cleanupOrphans(Id cartId) {
        if (isOrderId(cartId)) {
            List<vlocity_cmt__OrderItemRelationship__c> o = [SELECT Id FROM vlocity_cmt__OrderItemRelationship__c
                WHERE vlocity_cmt__OrderId__c = :cartId AND vlocity_cmt__RelationshipType__c = :REL AND vlocity_cmt__OrderItemId__c = null LIMIT 9000];
            delete o; return o.size();
        }
        List<vlocity_cmt__QuoteLineItemRelationship__c> q = [SELECT Id FROM vlocity_cmt__QuoteLineItemRelationship__c
            WHERE vlocity_cmt__QuoteId__c = :cartId AND vlocity_cmt__RelationshipType__c = :REL AND vlocity_cmt__QuoteLineItemId__c = null LIMIT 9000];
        delete q; return q.size();
    }

    // ------------------------------------------------------------------ groups (assets)
    public class Node { public Asset a; public Integer depth; public String role; public String via; }

    /** Builds the asset graph of an account: dependent asset -> underlying asset (mandatory rules only). */
    public class Graph {
        public Map<Id, Asset> assets = new Map<Id, Asset>();
        public Map<Id, Set<Id>> upEdges = new Map<Id, Set<Id>>();   // dep -> underlyings
        public Map<Id, Set<Id>> downEdges = new Map<Id, Set<Id>>(); // und -> dependents
        public Map<String, Rule> edgeRule = new Map<String, Rule>();
    }

    public static Graph loadGraph(Id accountId) {
        Graph g = new Graph();
        Set<Id> prods = new Set<Id>();
        for (Rule r : rules()) { prods.add(r.depProd); prods.add(r.undProd); }
        for (Asset a : activeAssets(accountId, prods, null)) g.assets.put(a.Id, a);
        Map<String, Id> byRef = new Map<String, Id>();
        for (Asset a : g.assets.values()) if (a.vlocity_cmt__AssetReferenceId__c != null) byRef.put(a.vlocity_cmt__AssetReferenceId__c, a.Id);
        for (Asset a : g.assets.values()) {
            if (a.vlocity_cmt__ReliesOnItemId__c != null && byRef.containsKey(a.vlocity_cmt__ReliesOnItemId__c)) addEdge(g, a.Id, byRef.get(a.vlocity_cmt__ReliesOnItemId__c));
        }
        for (AssetRelationship ar : [SELECT AssetId, RelatedAssetId FROM AssetRelationship
                                     WHERE RelationshipType = :REL AND AssetId IN :g.assets.keySet()]) {
            if (g.assets.containsKey(ar.RelatedAssetId)) addEdge(g, ar.AssetId, ar.RelatedAssetId);
        }
        return g;
    }

    static void addEdge(Graph g, Id dep, Id und) {
        Rule r = ruleFor(g.assets.get(dep).Product2Id, g.assets.get(und).Product2Id);
        if (r == null) return; // only mandatory rules form groups
        if (!g.upEdges.containsKey(dep)) g.upEdges.put(dep, new Set<Id>());
        if (!g.downEdges.containsKey(und)) g.downEdges.put(und, new Set<Id>());
        g.upEdges.get(dep).add(und); g.downEdges.get(und).add(dep);
        g.edgeRule.put(dep + ':' + und, r);
    }

    /** Breadth-first walk honouring Direction. Throws MRO-DEPTH / MRO-SIZE past the limits (nothing is executed). */
    public static List<Node> resolveGroup(Graph g, Set<Id> seeds, Boolean followUp, Boolean followDown) {
        Integer maxDepth = ESM_MRO_Settings.maxDepth(), maxSize = ESM_MRO_Settings.maxGroupSize();
        Map<Id, Node> seen = new Map<Id, Node>();
        List<Id> queue = new List<Id>();
        for (Id s : seeds) if (g.assets.containsKey(s)) { Node n = new Node(); n.a = g.assets.get(s); n.depth = 0; n.role = 'seed'; seen.put(s, n); queue.add(s); }
        Integer i = 0;
        while (i < queue.size()) {
            Id cur = queue[i++];
            Node cn = seen.get(cur);
            List<Object[]> next = new List<Object[]>();
            if (followUp && g.upEdges.containsKey(cur)) for (Id u : g.upEdges.get(cur)) { Rule r = g.edgeRule.get(cur + ':' + u); if (r.up()) next.add(new Object[]{ u, 'underlying', r }); }
            if (followDown && g.downEdges.containsKey(cur)) for (Id d : g.downEdges.get(cur)) { Rule r = g.edgeRule.get(d + ':' + cur); if (r.down()) next.add(new Object[]{ d, 'dependent', r }); }
            for (Object[] nx : next) {
                Id nid = (Id) nx[0];
                if (seen.containsKey(nid)) continue; // cycle-safe
                if (cn.depth + 1 > maxDepth) throw new MroException(String.format(Label.ESM_MRO_MsgDepth, new List<Object>{ maxDepth, g.assets.get(nid).Name }));
                Node n = new Node(); n.a = g.assets.get(nid); n.depth = cn.depth + 1; n.role = (String) nx[1]; n.via = ((Rule) nx[2]).name;
                seen.put(nid, n); queue.add(nid);
                if (seen.size() > maxSize) throw new MroException(String.format(Label.ESM_MRO_MsgSize, new List<Object>{ maxSize }));
            }
        }
        return seen.values();
    }

    /**
     * D1-D3 proposal. operation: Modify | Disconnect | Move | Replace | Clone.
     * targetProductId is used for Replace (plan migration).
     */
    public static Map<String, Object> proposeActions(String operation, List<Id> seedAssetIds, Id targetProductId) {
        Map<String, Object> res = new Map<String, Object>{ 'operation' => operation, 'blocked' => false, 'messages' => new List<String>() };
        List<Map<String, Object>> members = new List<Map<String, Object>>();
        res.put('members', members);
        if (seedAssetIds == null || seedAssetIds.isEmpty()) return res;
        Id accountId = [SELECT AccountId FROM Asset WHERE Id = :seedAssetIds[0]].AccountId;
        Graph g = loadGraph(accountId);
        Set<Id> seeds = new Set<Id>(seedAssetIds);
        Boolean up = operation == 'Modify' || operation == 'Clone';
        Boolean down = true;
        List<Node> nodes;
        try {
            // D2: disconnect never cascades upward; Move/Replace only affect dependents
            nodes = resolveGroup(g, seeds, up && operation != 'Disconnect', down);
        } catch (MroException e) {
            res.put('blocked', true); ((List<String>) res.get('messages')).add(e.getMessage()); return res;
        }
        Id seedSite = g.assets.containsKey(seedAssetIds[0]) ? g.assets.get(seedAssetIds[0]).vlocity_cmt__ServiceAccountId__c : null;
        Map<Id, List<Rule>> byDep = rulesByDep();
        for (Node n : nodes) {
            Boolean otherSite = seedSite != null && n.a.vlocity_cmt__ServiceAccountId__c != null && n.a.vlocity_cmt__ServiceAccountId__c != seedSite;
            String act;
            if (n.role == 'seed') act = operation == 'Modify' ? 'Change' : operation;
            else if (operation == 'Modify') act = (otherSite && !ESM_MRO_Settings.pullCrossRecipient()) ? 'Reference only (other site)' : 'Bring in unchanged (Existing)';
            else if (operation == 'Disconnect') act = 'Disconnect (cascade from underlying)';
            else if (operation == 'Move') act = otherSite ? 'Stay and re-link to moved asset' : 'Move with underlying';
            else if (operation == 'Clone') act = 'Clone and link to clone';
            else if (operation == 'Replace') {
                if (targetProductId != null && ruleFor(n.a.Product2Id, targetProductId) != null) act = 'Re-link to new plan (still valid)';
                else {
                    Id repl = autoReplaceTarget(n.a.Product2Id);
                    if (repl != null) act = 'Replace with mapped offer';
                    else { act = 'BLOCKED: no valid target offer'; res.put('blocked', true);
                           ((List<String>) res.get('messages')).add('\'' + n.a.Name + '\' is not valid on the new plan and has no replacement offer. Migration is blocked.'); }
                }
            } else act = operation;
            members.add(new Map<String, Object>{ 'assetId' => n.a.Id, 'name' => n.a.Name, 'product' => n.a.Product2.Name, 'site' => n.a.vlocity_cmt__ServiceAccountId__r?.Name,
                'role' => n.role, 'depth' => n.depth, 'via' => n.via, 'proposedAction' => act, 'assetRef' => n.a.vlocity_cmt__AssetReferenceId__c });
        }
        return res;
    }

    static Id autoReplaceTarget(Id productId) {
        List<vlocity_cmt__ProductRelationship__c> r = [SELECT vlocity_cmt__RelatedProductId__c FROM vlocity_cmt__ProductRelationship__c
            WHERE vlocity_cmt__Product2Id__c = :productId AND vlocity_cmt__RelationshipType__c = 'Auto-Replace' LIMIT 1];
        return r.isEmpty() ? null : r[0].vlocity_cmt__RelatedProductId__c;
    }

    // ------------------------------------------------------------------ brownfield discovery (section 4c)
    public static List<Map<String, Object>> discover(List<Id> assetIds) {
        List<Map<String, Object>> out = new List<Map<String, Object>>();
        if (assetIds == null || assetIds.isEmpty()) return out;
        List<Asset> picked = [SELECT Id, Name, AccountId, Product2Id, Product2.Name, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ServiceAccountId__c,
                                     vlocity_cmt__ServiceAccountId__r.Name, vlocity_cmt__ReliesOnItemId__c
                              FROM Asset WHERE Id IN :assetIds];
        if (picked.isEmpty()) return out;
        Graph g = loadGraph(picked[0].AccountId);
        Map<Id, List<Rule>> byDep = rulesByDep(), byUnd = rulesByUnd();
        for (Asset a : picked) {
            // as dependent: no underlying linked yet
            if (byDep.containsKey(a.Product2Id) && !g.upEdges.containsKey(a.Id)) {
                for (Rule r : byDep.get(a.Product2Id)) out.add(discoveryRow(a, r, 'dependent', candidatesFor(g, r.undProd, a, r, false)));
            }
            // as underlying: dependents on the account that are not linked to anything
            if (byUnd.containsKey(a.Product2Id)) {
                for (Rule r : byUnd.get(a.Product2Id)) {
                    for (Asset d : g.assets.values()) {
                        if (d.Product2Id != r.depProd || g.upEdges.containsKey(d.Id)) continue;
                        if (!r.cross && d.vlocity_cmt__ServiceAccountId__c != null && a.vlocity_cmt__ServiceAccountId__c != null && d.vlocity_cmt__ServiceAccountId__c != a.vlocity_cmt__ServiceAccountId__c) continue;
                        out.add(discoveryRow(d, r, 'dependent-of-selected', new List<Map<String, Object>>{ cand(a, d) }));
                    }
                }
            }
        }
        return out;
    }

    static List<Map<String, Object>> candidatesFor(Graph g, Id prod, Asset dep, Rule r, Boolean dummy) {
        List<Map<String, Object>> c = new List<Map<String, Object>>();
        List<Map<String, Object>> other = new List<Map<String, Object>>();
        for (Asset u : g.assets.values()) {
            if (u.Product2Id != prod) continue;
            Boolean same = dep.vlocity_cmt__ServiceAccountId__c == null || u.vlocity_cmt__ServiceAccountId__c == dep.vlocity_cmt__ServiceAccountId__c;
            if (!same && !r.cross) continue;
            (same ? c : other).add(cand(u, dep));
        }
        c.addAll(other); // same site first
        return c;
    }

    static Map<String, Object> cand(Asset u, Asset dep) {
        Boolean same = dep.vlocity_cmt__ServiceAccountId__c == null || u.vlocity_cmt__ServiceAccountId__c == dep.vlocity_cmt__ServiceAccountId__c;
        return new Map<String, Object>{ 'assetId' => u.Id, 'name' => u.Name, 'site' => u.vlocity_cmt__ServiceAccountId__r?.Name,
            'assetRef' => u.vlocity_cmt__AssetReferenceId__c, 'sameSite' => same, 'defaultOption' => same ? 'BringAndLink' : 'LinkOnly' };
    }

    static Map<String, Object> discoveryRow(Asset a, Rule r, String role, List<Map<String, Object>> cands) {
        return new Map<String, Object>{ 'assetId' => a.Id, 'name' => a.Name, 'product' => a.Product2.Name, 'site' => a.vlocity_cmt__ServiceAccountId__r?.Name,
            'role' => role, 'ruleName' => r.name, 'ruleKey' => r.key, 'requires' => r.undName, 'candidates' => cands,
            'preselected' => cands.size() == 1 ? cands[0].get('assetId') : null,
            'status' => cands.isEmpty() ? 'NoMatch' : (cands.size() == 1 ? 'SingleMatch' : 'MultipleMatches') };
    }

    /** Writes the seller-confirmed links at source (asset level): ReliesOnItemId + AssetRelationship (self-healing). */
    public static Integer confirmAssetLinks(List<Map<String, Object>> pairs, String source) {
        Map<Id, Id> depToUnd = new Map<Id, Id>();
        Map<Id, String> keyByDep = new Map<Id, String>();
        for (Map<String, Object> p : pairs) { depToUnd.put((Id) p.get('dependentAssetId'), (Id) p.get('underlyingAssetId')); keyByDep.put((Id) p.get('dependentAssetId'), (String) p.get('ruleKey')); }
        if (depToUnd.isEmpty()) return 0;
        Set<Id> all = new Set<Id>(depToUnd.keySet()); all.addAll(depToUnd.values());
        Map<Id, Asset> am = new Map<Id, Asset>([SELECT Id, vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ReliesOnItemId__c FROM Asset WHERE Id IN :all]);
        Set<String> existing = new Set<String>();
        for (AssetRelationship ar : [SELECT AssetId, RelatedAssetId FROM AssetRelationship WHERE RelationshipType = :REL AND AssetId IN :depToUnd.keySet()]) existing.add(ar.AssetId + ':' + ar.RelatedAssetId);
        List<AssetRelationship> rels = new List<AssetRelationship>();
        List<Asset> upd = new List<Asset>();
        for (Id d : depToUnd.keySet()) {
            Id u = depToUnd.get(d);
            if (!existing.contains(d + ':' + u)) rels.add(new AssetRelationship(AssetId = d, RelatedAssetId = u, RelationshipType = REL,
                vlocity_cmt__ProductRelationshipIdentifier__c = keyByDep.get(d), ESM_MRO_LinkSource__c = source, ESM_MRO_ManagedByFeature__c = true));
            Asset da = am.get(d);
            if (da != null && da.vlocity_cmt__ReliesOnItemId__c == null) upd.add(new Asset(Id = d, vlocity_cmt__ReliesOnItemId__c = am.get(u).vlocity_cmt__AssetReferenceId__c, ESM_MRO_ManagedByFeature__c = true));
        }
        ESM_MRO_AssetLinker.bypass = true;
        insert rels; update upd;
        ESM_MRO_AssetLinker.bypass = false;
        return rels.size();
    }

    // ------------------------------------------------------------------ sub-orders (section 5)
    /** Carries the mandatory links of an enterprise/master order (and its quote) into its sub-orders. */
    public static Map<String, Object> relinkSubOrders(Id parentOrderId) {
        Map<String, Object> res = new Map<String, Object>{ 'created' => 0, 'crossOrder' => new List<Object>(), 'issues' => new List<Object>() };
        if (!ESM_MRO_Settings.enabled()) return res;
        List<Order> subs = [SELECT Id, Name, QuoteId FROM Order WHERE vlocity_cmt__ParentOrderId__c = :parentOrderId];
        if (subs.isEmpty()) return res;
        Set<Id> subIds = new Map<Id, Order>(subs).keySet();
        Set<Id> quoteIds = new Set<Id>();
        for (Order o : subs) if (o.QuoteId != null) quoteIds.add(o.QuoteId);
        Order parent = [SELECT QuoteId FROM Order WHERE Id = :parentOrderId];
        if (parent.QuoteId != null) quoteIds.add(parent.QuoteId);

        // source links keyed by dependent asset reference
        Map<String, List<String[]>> src = new Map<String, List<String[]>>(); // depRef -> [undRef, key]
        for (vlocity_cmt__QuoteLineItemRelationship__c r : [SELECT vlocity_cmt__QuoteLineItemId__r.vlocity_cmt__AssetReferenceId__c, vlocity_cmt__RelatedAssetReferenceId__c,
                vlocity_cmt__RelatedQuoteLineItemId__r.vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ProductRelationshipIdentifier__c
                FROM vlocity_cmt__QuoteLineItemRelationship__c WHERE vlocity_cmt__QuoteId__c IN :quoteIds AND vlocity_cmt__RelationshipType__c = :REL AND vlocity_cmt__Action__c != 'Delete']) {
            String d = r.vlocity_cmt__QuoteLineItemId__r?.vlocity_cmt__AssetReferenceId__c;
            String u = r.vlocity_cmt__RelatedQuoteLineItemId__r?.vlocity_cmt__AssetReferenceId__c != null ? r.vlocity_cmt__RelatedQuoteLineItemId__r.vlocity_cmt__AssetReferenceId__c : r.vlocity_cmt__RelatedAssetReferenceId__c;
            putSrc(src, d, u, r.vlocity_cmt__ProductRelationshipIdentifier__c);
        }
        Set<Id> orderScope = new Set<Id>(subIds); orderScope.add(parentOrderId);
        for (vlocity_cmt__OrderItemRelationship__c r : [SELECT vlocity_cmt__OrderItemId__r.vlocity_cmt__AssetReferenceId__c, vlocity_cmt__RelatedAssetReferenceId__c,
                vlocity_cmt__RelatedOrderItemId__r.vlocity_cmt__AssetReferenceId__c, vlocity_cmt__ProductRelationshipIdentifier__c
                FROM vlocity_cmt__OrderItemRelationship__c WHERE vlocity_cmt__OrderId__c IN :orderScope AND vlocity_cmt__RelationshipType__c = :REL AND vlocity_cmt__Action__c != 'Delete']) {
            String d = r.vlocity_cmt__OrderItemId__r?.vlocity_cmt__AssetReferenceId__c;
            String u = r.vlocity_cmt__RelatedOrderItemId__r?.vlocity_cmt__AssetReferenceId__c != null ? r.vlocity_cmt__RelatedOrderItemId__r.vlocity_cmt__AssetReferenceId__c : r.vlocity_cmt__RelatedAssetReferenceId__c;
            putSrc(src, d, u, r.vlocity_cmt__ProductRelationshipIdentifier__c);
        }
        Map<String, OrderItem> oiByRef = new Map<String, OrderItem>();
        for (OrderItem oi : [SELECT Id, OrderId, Order.Name, Product2Id, Product2.Name, vlocity_cmt__AssetReferenceId__c FROM OrderItem WHERE OrderId IN :subIds AND vlocity_cmt__AssetReferenceId__c != null])
            oiByRef.put(oi.vlocity_cmt__AssetReferenceId__c, oi);
        Set<String> have = new Set<String>();
        for (vlocity_cmt__OrderItemRelationship__c r : [SELECT vlocity_cmt__OrderItemId__c, vlocity_cmt__RelatedAssetReferenceId__c FROM vlocity_cmt__OrderItemRelationship__c
                WHERE vlocity_cmt__OrderId__c IN :subIds AND vlocity_cmt__RelationshipType__c = :REL]) have.add(r.vlocity_cmt__OrderItemId__c + ':' + r.vlocity_cmt__RelatedAssetReferenceId__c);
        Map<String, Rule> ruleByKey = new Map<String, Rule>();
        for (Rule r : rules()) ruleByKey.put(r.key, r);

        List<vlocity_cmt__OrderItemRelationship__c> ins = new List<vlocity_cmt__OrderItemRelationship__c>();
        List<OrderItem> stamp = new List<OrderItem>();
        for (String depRef : src.keySet()) {
            OrderItem d = oiByRef.get(depRef);
            if (d == null) continue; // dependent not in these sub-orders
            for (String[] uk : src.get(depRef)) {
                Rule r = ruleByKey.get(uk[1]);
                if (r == null) continue; // not a mandatory rule: standard behaviour
                OrderItem u = oiByRef.get(uk[0]);
                if (have.contains(d.Id + ':' + uk[0])) continue;
                Boolean sameOrder = u != null && u.OrderId == d.OrderId;
                if (u != null && !sameOrder) {
                    if (!r.cross) ((List<Object>) res.get('issues')).add(new Map<String, Object>{ 'code' => 'MRO-SUB-002',
                        'message' => '\'' + d.Product2.Name + '\' (' + d.Order.Name + ') and \'' + u.Product2.Name + '\' (' + u.Order.Name + ') were split into different sub-orders but the rule does not allow cross-recipient links. Submit is blocked until they are fulfilled together.' });
                    ((List<Object>) res.get('crossOrder')).add(new Map<String, Object>{ 'dependentOrderId' => d.OrderId, 'underlyingOrderId' => u.OrderId, 'dependent' => d.Product2.Name, 'underlying' => u.Product2.Name });
                }
                ins.add(new vlocity_cmt__OrderItemRelationship__c(vlocity_cmt__OrderId__c = d.OrderId, vlocity_cmt__OrderItemId__c = d.Id,
                    vlocity_cmt__RelatedOrderItemId__c = sameOrder ? u.Id : null, vlocity_cmt__RelatedAssetReferenceId__c = uk[0],
                    vlocity_cmt__ProductRelationshipIdentifier__c = uk[1], vlocity_cmt__RelationshipType__c = REL, vlocity_cmt__Action__c = 'Add',
                    ESM_MRO_LinkSource__c = 'Manual', ESM_MRO_ManagedByFeature__c = true));
                stamp.add(new OrderItem(Id = d.Id, ESM_MRO_GroupKey__c = uk[0], ESM_MRO_ManagedByFeature__c = true));
                if (u != null) stamp.add(new OrderItem(Id = u.Id, ESM_MRO_GroupKey__c = uk[0], ESM_MRO_ManagedByFeature__c = true));
            }
        }
        insert ins;
        Map<Id, OrderItem> stampMap = new Map<Id, OrderItem>();
        for (OrderItem s : stamp) stampMap.put(s.Id, s);
        update stampMap.values();
        res.put('created', ins.size());
        return res;
    }

    static void putSrc(Map<String, List<String[]>> src, String d, String u, String key) {
        if (d == null || u == null) return;
        if (!src.containsKey(d)) src.put(d, new List<String[]>());
        for (String[] x : src.get(d)) if (x[0] == u) return;
        src.get(d).add(new String[]{ u, key });
    }

    /** A dependent sub-order cannot be submitted before (or without) the sub-order holding its underlying. */
    public static List<String> submitGuard(Set<Id> subOrderIdsBeingSubmitted) {
        List<String> errs = new List<String>();
        if (!ESM_MRO_Settings.enabled()) return errs;
        Map<String, Rule> ruleByKey = new Map<String, Rule>();
        for (Rule r : rules()) ruleByKey.put(r.key, r);
        Set<String> undRefs = new Set<String>();
        List<vlocity_cmt__OrderItemRelationship__c> links = [SELECT vlocity_cmt__OrderId__c, vlocity_cmt__OrderId__r.Name, vlocity_cmt__OrderItemId__r.Product2.Name,
                vlocity_cmt__RelatedOrderItemId__c, vlocity_cmt__RelatedAssetReferenceId__c, vlocity_cmt__ProductRelationshipIdentifier__c
                FROM vlocity_cmt__OrderItemRelationship__c WHERE vlocity_cmt__OrderId__c IN :subOrderIdsBeingSubmitted AND vlocity_cmt__RelationshipType__c = :REL AND vlocity_cmt__RelatedOrderItemId__c = null];
        for (vlocity_cmt__OrderItemRelationship__c l : links) if (ruleByKey.containsKey(l.vlocity_cmt__ProductRelationshipIdentifier__c)) undRefs.add(l.vlocity_cmt__RelatedAssetReferenceId__c);
        if (undRefs.isEmpty()) return errs;
        Map<String, OrderItem> pending = new Map<String, OrderItem>();
        for (OrderItem oi : [SELECT OrderId, Order.Name, Order.Status, Product2.Name, vlocity_cmt__AssetReferenceId__c FROM OrderItem
                             WHERE vlocity_cmt__AssetReferenceId__c IN :undRefs AND Order.RecordType.DeveloperName = 'SubOrder' AND Order.Status = 'Draft'])
            pending.put(oi.vlocity_cmt__AssetReferenceId__c, oi);
        for (vlocity_cmt__OrderItemRelationship__c l : links) {
            OrderItem u = pending.get(l.vlocity_cmt__RelatedAssetReferenceId__c);
            if (u != null && !subOrderIdsBeingSubmitted.contains(u.OrderId))
                errs.add('MRO-SUB-003: \'' + l.vlocity_cmt__OrderItemId__r.Product2.Name + '\' in ' + l.vlocity_cmt__OrderId__r.Name + ' relies on \'' + u.Product2.Name + '\' in ' + u.Order.Name + ', which has not been submitted. Submit both together or submit ' + u.Order.Name + ' first.');
        }
        return errs;
    }

    /** Cancelling the sub-order holding an underlying is blocked while dependent sub-orders stay active. */
    public static List<String> cancelGuard(Set<Id> subOrderIdsBeingCancelled) {
        List<String> errs = new List<String>();
        if (!ESM_MRO_Settings.enabled()) return errs;
        Map<String, OrderItem> unds = new Map<String, OrderItem>();
        for (OrderItem oi : [SELECT OrderId, Order.Name, Product2.Name, vlocity_cmt__AssetReferenceId__c FROM OrderItem WHERE OrderId IN :subOrderIdsBeingCancelled AND vlocity_cmt__AssetReferenceId__c != null])
            unds.put(oi.vlocity_cmt__AssetReferenceId__c, oi);
        if (unds.isEmpty()) return errs;
        Set<String> keys = new Set<String>();
        for (Rule r : rules()) keys.add(r.key);
        for (vlocity_cmt__OrderItemRelationship__c l : [SELECT vlocity_cmt__OrderId__c, vlocity_cmt__OrderId__r.Name, vlocity_cmt__OrderId__r.Status, vlocity_cmt__OrderItemId__r.Product2.Name, vlocity_cmt__RelatedAssetReferenceId__c
                FROM vlocity_cmt__OrderItemRelationship__c WHERE vlocity_cmt__RelatedAssetReferenceId__c IN :unds.keySet() AND vlocity_cmt__RelationshipType__c = :REL
                AND vlocity_cmt__ProductRelationshipIdentifier__c IN :keys AND vlocity_cmt__OrderId__c NOT IN :subOrderIdsBeingCancelled
                AND vlocity_cmt__OrderId__r.RecordType.DeveloperName = 'SubOrder']) {
            if (l.vlocity_cmt__OrderId__r.Status == 'Cancelled') continue;
            OrderItem u = unds.get(l.vlocity_cmt__RelatedAssetReferenceId__c);
            errs.add('MRO-SUB-004: ' + u.Order.Name + ' cannot be cancelled: \'' + l.vlocity_cmt__OrderItemId__r.Product2.Name + '\' in ' + l.vlocity_cmt__OrderId__r.Name + ' mandatorily relies on \'' + u.Product2.Name + '\'. Cancel both together.');
        }
        return errs;
    }

    // ------------------------------------------------------------------ Callable (Integration Procedure Remote Action)
    public Object call(String action, Map<String, Object> args) {
        Map<String, Object> input = args != null && args.get('input') instanceof Map<String, Object> ? (Map<String, Object>) args.get('input') : (args == null ? new Map<String, Object>() : args);
        Map<String, Object> output = args != null && args.get('output') instanceof Map<String, Object> ? (Map<String, Object>) args.get('output') : new Map<String, Object>();
        Object result;
        try {
            if (action == 'validate')            result = validate((Id) input.get('cartId'), String.isBlank((String) input.get('stage')) ? 'FinalSummary' : (String) input.get('stage'));
            else if (action == 'autoLink')       result = autoLink((Id) input.get('cartId'));
            else if (action == 'cleanupOrphans') result = cleanupOrphans((Id) input.get('cartId'));
            else if (action == 'proposeActions') result = proposeActions((String) input.get('operation'), toIds(input.get('assetIds')), (Id) input.get('targetProductId'));
            else if (action == 'discover')       result = discover(toIds(input.get('assetIds')));
            else if (action == 'relinkSubOrders') result = relinkSubOrders((Id) input.get('parentOrderId'));
            else if (action == 'submitGuard')    result = submitGuard(new Set<Id>(toIds(input.get('orderIds'))));
            else if (action == 'cancelGuard')    result = cancelGuard(new Set<Id>(toIds(input.get('orderIds'))));
            else throw new MroException('Unknown action ' + action);
            output.put('result', result);
            output.put('success', true);
        } catch (Exception e) {
            output.put('success', false);
            output.put('error', e.getMessage());
        }
        return output;
    }

    public static List<Id> toIds(Object o) {
        List<Id> ids = new List<Id>();
        if (o == null) return ids;
        if (o instanceof String) { for (String s : ((String) o).split(',')) if (String.isNotBlank(s)) ids.add((Id) s.trim()); return ids; }
        for (Object x : (List<Object>) o) ids.add((Id) String.valueOf(x));
        return ids;
    }
}