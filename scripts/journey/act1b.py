from j import *
OPP = 'Groupe Altea – Mobile & Fixed Fleet 2027'
v, e = apex(f"""
BYTP_StartProfileQuote.Input i = new BYTP_StartProfileQuote.Input(); i.opportunityId = '{S['opp']}'; i.quoteName = '{OPP}';
BYTP_StartProfileQuote.Output o = BYTP_StartProfileQuote.start(new List<BYTP_StartProfileQuote.Input>{{ i }})[0];
System.debug('OUT_quoteId=' + o.quoteId); System.debug('OUT_result=' + o.result);
""", 'Act 1.3a – start the profile quote')
if v.get('quoteId'): S['quote'] = v['quoteId']; save()
for tpl, prof, slots, site in [('Profil Directeur','Directeur',10,None),('Profil Commercial','Commercial',50,None),
                               ('Profil Technicien','Technicien',30,None),('Profil Bureau','Bureau',20,None),
                               ('Profil Site Pro',None,None,'Lille'),('Profil Site Pro',None,None,'Nantes'),('Profil Site Pro',None,None,'Toulouse')]:
    pf = f"i.profileName = '{prof}'; i.slots = {slots};" if prof else f"i.siteName = '{site}';"
    apex(f"""
BYTP_PlaceProfileTemplate.Input i = new BYTP_PlaceProfileTemplate.Input(); i.quoteId = '{S['quote']}'; i.templateName = '{tpl}'; {pf}
BYTP_PlaceProfileTemplate.Output o = BYTP_PlaceProfileTemplate.place(new List<BYTP_PlaceProfileTemplate.Input>{{ i }})[0];
System.debug('OUT_result=' + o.result);
""", f'Act 1.3b – place {tpl} {prof or site}')
apex(f"""
BYTP_LinkSiteAccess.Input i = new BYTP_LinkSiteAccess.Input(); i.quoteId = '{S['quote']}';
System.debug('OUT_result=' + BYTP_LinkSiteAccess.link(new List<BYTP_LinkSiteAccess.Input>{{ i }})[0].result);
""", 'Act 1.3c – link fixed offers to the site Accès')
apex(f"""
BYTP_CartPricing.Input i = new BYTP_CartPricing.Input(); i.cartId = '{S['quote']}';
BYTP_CartPricing.Output o = BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{{ i }})[0];
System.debug('OUT_result=' + o.success + ' ' + o.message);
Quote q = [SELECT Name, vlocity_cmt__RecurringTotal__c, vlocity_cmt__OneTimeTotal__c, (SELECT Id FROM QuoteLineItems) FROM Quote WHERE Id = '{S['quote']}'];
System.debug('OUT_quote=' + q.Name + ' | lines ' + q.QuoteLineItems.size() + ' | monthly ' + q.vlocity_cmt__RecurringTotal__c + ' | one-time ' + q.vlocity_cmt__OneTimeTotal__c);
""", 'Act 1.3d – reprice')
