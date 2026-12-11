from j import *
Q = S['quote']
apex(f"""
BYTP_CheckQuote.Input i = new BYTP_CheckQuote.Input(); i.quoteId = '{Q}';
BYTP_CheckQuote.Output o = BYTP_CheckQuote.check(new List<BYTP_CheckQuote.Input>{{ i }})[0];
System.debug('OUT_ok=' + o.ok); System.debug('OUT_issues=' + o.issues);
""", 'Act 1.4 – check the quote against the Bouygues rules')
apex(f"""
BYTP_DealKpis.Input k = new BYTP_DealKpis.Input(); k.quoteId = '{Q}';
BYTP_DealKpis.Output ko = BYTP_DealKpis.run(new List<BYTP_DealKpis.Input>{{ k }})[0];
System.debug('OUT_kpisBefore=' + ko.summary.replace('\\n',' / ').left(400) + ' | approvalRequired=' + ko.approvalRequired);
BYTP_ApplyProfileDiscount.Input i = new BYTP_ApplyProfileDiscount.Input(); i.quoteId = '{Q}'; i.profileName = 'Technicien'; i.discountPercent = 12;
BYTP_ApplyProfileDiscount.Output o = BYTP_ApplyProfileDiscount.apply(new List<BYTP_ApplyProfileDiscount.Input>{{ i }})[0];
System.debug('OUT_discount=' + o.result.replace('\\n',' / ').left(500));
""", 'Act 1.5a – KPIs, then 12 % adjustment on Technicien')
apex(f"""
BYTP_CartPricing.Input p = new BYTP_CartPricing.Input(); p.cartId = '{Q}'; BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{{ p }});
BYTP_DealKpis.Input k = new BYTP_DealKpis.Input(); k.quoteId = '{Q}';
BYTP_DealKpis.Output ko = BYTP_DealKpis.run(new List<BYTP_DealKpis.Input>{{ k }})[0];
System.debug('OUT_kpisAfter=' + ko.summary.replace('\\n',' / ').left(500)); System.debug('OUT_approvalRequired=' + ko.approvalRequired);
Quote q = [SELECT BYTP_Approval_Status__c, BYTP_Deal_Margin__c, BYTP_Max_Profile_Discount__c, vlocity_cmt__RecurringTotal__c FROM Quote WHERE Id = '{Q}'];
System.debug('OUT_quoteFields=approval ' + q.BYTP_Approval_Status__c + ' | margin ' + q.BYTP_Deal_Margin__c + ' | max adj ' + q.BYTP_Max_Profile_Discount__c + ' | monthly ' + q.vlocity_cmt__RecurringTotal__c);
""", 'Act 1.5b – reprice and KPIs after the adjustment')
apex(f"""
BYTP_SubmitDealApproval.Input i = new BYTP_SubmitDealApproval.Input(); i.quoteId = '{Q}'; i.justification = 'Altea has a competing offer on field technicians.';
System.debug('OUT_result=' + BYTP_SubmitDealApproval.submit(new List<BYTP_SubmitDealApproval.Input>{{ i }})[0].result);
Quote q = [SELECT Status FROM Quote WHERE Id = '{Q}']; System.debug('OUT_quoteStatus=' + q.Status);
""", 'Act 1.6 – submit for deal desk approval')
apex(f"""
BYTP_DealDeskAdvisor.Input i = new BYTP_DealDeskAdvisor.Input(); i.quoteId = '{Q}';
BYTP_DealDeskAdvisor.Output o = BYTP_DealDeskAdvisor.run(new List<BYTP_DealDeskAdvisor.Input>{{ i }})[0];
System.debug('OUT_review=' + o.result.replace('\\n',' / ').left(700)); System.debug('OUT_recommendation=' + o.recommendation);
""", 'Act 1.7 – deal desk review (Claire)')
apex(f"""
BYTP_DealDecision.Input i = new BYTP_DealDecision.Input(); i.quoteId = '{Q}'; i.decision = 'Approve'; i.comment = 'Approved – technician competitor price confirmed';
BYTP_DealDecision.Output o = BYTP_DealDecision.run(new List<BYTP_DealDecision.Input>{{ i }})[0];
System.debug('OUT_result=' + o.success + ' | ' + o.result + ' | quote status ' + o.quoteStatus);
ProcessInstance pi = [SELECT Status, (SELECT StepStatus, Comments FROM StepsAndWorkitems ORDER BY CreatedDate DESC LIMIT 1) FROM ProcessInstance WHERE TargetObjectId = '{Q}' ORDER BY CreatedDate DESC LIMIT 1];
System.debug('OUT_approvalRequest=' + pi.Status + ' | ' + pi.StepsAndWorkitems[0].StepStatus + ' | ' + pi.StepsAndWorkitems[0].Comments);
""", 'Act 1.8 – approve with comment (records the real Approval Request)')
apex(f"""
BYTP_GenerateProposal.Input i = new BYTP_GenerateProposal.Input(); i.quoteId = '{Q}';
BYTP_GenerateProposal.Output o = BYTP_GenerateProposal.generate(new List<BYTP_GenerateProposal.Input>{{ i }})[0];
System.debug('OUT_result=' + o.result + ' | doc ' + o.documentId);
""", 'Act 1.9 – generate the customer proposal')
