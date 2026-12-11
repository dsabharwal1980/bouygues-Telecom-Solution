from j import *
OPP = 'Groupe Altea – Mobile & Fixed Fleet 2027'
notes = ("Groupe Altea, logistics group, 110 employees to equip, 36-month framework contract. 10 directors who travel to the US and Asia; "
         "50 sales people on the road, heavy data, Samsung; 30 field technicians on warehouses, moderate data; 20 office staff on Wi-Fi. "
         "Three sites to connect: Lille, Nantes and Toulouse (VPN, guaranteed fibre internet, IP telephony). Budget about 3,500 euros per month. Decision by 31 January 2027.")
NOTES = notes.replace("'", "\\'")
v, e = apex(f"""
BYTP_CreateOpportunity.Input i = new BYTP_CreateOpportunity.Input();
i.account = 'Groupe Altea'; i.opportunityName = '{OPP}'; i.needs = '{NOTES}';
i.closeDate = '2027-01-31'; i.amount = 126000;
BYTP_CreateOpportunity.Output o = BYTP_CreateOpportunity.create(new List<BYTP_CreateOpportunity.Input>{{ i }})[0];
System.debug('OUT_oppId=' + o.opportunityId); System.debug('OUT_result=' + o.result);
Opportunity r = [SELECT Name, StageName, CloseDate, Amount FROM Opportunity WHERE Id = :o.opportunityId];
System.debug('OUT_record=' + r.Name + ' | ' + r.StageName + ' | ' + r.CloseDate + ' | ' + r.Amount);
""", 'Act 1.1 – create opportunity from meeting notes')
if v.get('oppId'): S['opp'] = v['oppId']; save()
v, e = apex("""
BYTP_RecommendProfiles.Input i = new BYTP_RecommendProfiles.Input();
i.executives = 10; i.salesStaff = 50; i.fieldStaff = 30; i.officeStaff = 20; i.travelOutsideEurope = 10; i.heavyDataUsers = 50;
i.sites = 'Lille, Nantes, Toulouse'; i.monthlyBudget = 3500; i.termMonths = 36;
BYTP_RecommendProfiles.Output o = BYTP_RecommendProfiles.run(new List<BYTP_RecommendProfiles.Input>{ i })[0];
System.debug('OUT_result=' + o.result.replace('\\n', ' / '));
System.debug('OUT_discountNeeded=' + o.discountNeeded + ' | approvalLikely=' + o.approvalLikely);
""", 'Act 1.2 – recommend profiles')
