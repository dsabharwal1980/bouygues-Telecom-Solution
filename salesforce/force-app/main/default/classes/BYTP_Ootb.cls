/** Bouygues demo: calls standard ESM (vlocity_cmt) invocable actions from Apex. */
public with sharing class BYTP_Ootb {
    public class OotbException extends Exception {}
    @TestVisible static Map<String, Map<String, Object>> mocks;   // tests: action name -> outputs

    public static Map<String, Object> call(String action, Map<String, Object> params) {
        if (Test.isRunningTest() && mocks != null && mocks.containsKey(action)) return mocks.get(action);
        Invocable.Action a = Invocable.Action.createCustomAction('apex', 'vlocity_cmt', action);
        for (String k : params.keySet()) { Object v = params.get(k); a.setInvocationParameter(k, v instanceof Id ? (Object) String.valueOf(v) : v); }
        Invocable.Action.Result r = a.invoke()[0];
        if (!r.isSuccess()) throw new OotbException(action + ' failed: ' + r.getErrors());
        Map<String, Object> out = r.getOutputParameters();
        return out;
    }
}
