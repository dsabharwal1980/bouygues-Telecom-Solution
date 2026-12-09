/** Seller agent action: after the customer signs an amendment quote, adds its lines to the framework contract. */
public with sharing class BYTP_ApplyAmendment {
    public class Input { @InvocableVariable(label='Quote ID' required=true) public String quoteId; }
    public class Output { @InvocableVariable public String result; }
    @InvocableMethod(label='BYTP Apply Amendment' description='Adds the signed amendment lines to the framework contract of the customer.')
    public static List<Output> run(List<Input> inputs) {
        List<Output> res = new List<Output>();
        for (Input i : inputs) { Output o = new Output(); o.result = BYTP_Portal.applyAmendment(i.quoteId); res.add(o); }
        return res;
    }
}
