/** Agent action: generates the customer proposal PDF and attaches it to the quote. */
public with sharing class BYTP_GenerateProposal {
    public class Input { @InvocableVariable(label='Quote ID' required=true) public String quoteId; }
    public class Output {
        @InvocableVariable public String documentId;
        @InvocableVariable public String result;
    }
    @InvocableMethod(label='BYTP Generate Proposal' description='Creates the customer proposal PDF for the quote and attaches it to the quote.')
    public static List<Output> generate(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) {
            Output o = new Output();
            PageReference pr = Page.BYTP_Proposal;
            pr.getParameters().put('id', i.quoteId);
            Blob pdf = Test.isRunningTest() ? Blob.valueOf('PDF') : pr.getContentAsPDF();
            Quote q = [SELECT Name FROM Quote WHERE Id = :i.quoteId];
            ContentVersion cv = new ContentVersion(Title = 'Proposition commerciale – ' + q.Name, PathOnClient = 'Proposal.pdf', VersionData = pdf, FirstPublishLocationId = i.quoteId);
            insert cv;
            o.documentId = [SELECT ContentDocumentId FROM ContentVersion WHERE Id = :cv.Id].ContentDocumentId;
            o.result = 'Proposal "' + cv.Title + '" attached to the quote.';
            res.add(o);
        }
        return res;
    }
}
