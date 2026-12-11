from j import *
v,_ = apex("""
Contact c = [SELECT Id, AccountId FROM Contact WHERE Name = 'Sophie Durand' LIMIT 1];
System.debug('OUT_sophie=' + c.Id); System.debug('OUT_horizon=' + c.AccountId);
System.debug('OUT_cutoff=' + Datetime.now().formatGmt('yyyy-MM-dd\\'T\\'HH:mm:ss\\'Z\\''));
""", 'Act 5.0 – Sophie Durand (Groupe Horizon)')
S['sophie'] = v['sophie']; S['horizon'] = v['horizon']; S['hz_cutoff'] = v['cutoff']; save()
apex(f"""
BYTP_FleetAdvisor.Report r = BYTP_FleetAdvisor.analyse('{S['horizon']}');
System.debug('OUT_summary=' + r.summary);
for (BYTP_FleetAdvisor.Insight i : r.insights) System.debug('OUT_insight_' + i.key + '=' + i.title + ' | ' + i.monthlyImpact);
System.debug('OUT_inProgress=' + r.inProgress.size());
""", 'Act 5.1 – Advisor tab')
apex(f"""
BYTP_PA_FleetReview.Input i = new BYTP_PA_FleetReview.Input(); i.contactId = '{S['sophie']}';
BYTP_PA_FleetReview.Output o = BYTP_PA_FleetReview.run(new List<BYTP_PA_FleetReview.Input>{{ i }})[0];
System.debug('OUT_chat=' + String.valueOf(o).left(500));
""", 'Act 5.2 – chat: "Are our profiles still right for us?"')
apex(f"""
BYTP_Portal.Subscriber s = new BYTP_Portal.Subscriber(); s.firstName = 'Hugo'; s.lastName = 'Martin';
BYTP_OrderReview.Review r = BYTP_OrderReview.review('{S['horizon']}', 'Commercial', new List<BYTP_Portal.Subscriber>{{ s }});
System.debug('OUT_review=' + JSON.serialize(r).left(700));
""", 'Act 5.4 – order check: 1 Commercial line for Hugo Martin')
apex(f"""
BYTP_PA_FleetReview.Input i = new BYTP_PA_FleetReview.Input(); i.accountId = '{S['horizon']}'; i.sellerView = true;
BYTP_PA_FleetReview.Output o = BYTP_PA_FleetReview.run(new List<BYTP_PA_FleetReview.Input>{{ i }})[0];
System.debug('OUT_accountReview=' + String.valueOf(o).left(600));
""", 'Act 5.5 – Thomas: account review for Groupe Horizon')
