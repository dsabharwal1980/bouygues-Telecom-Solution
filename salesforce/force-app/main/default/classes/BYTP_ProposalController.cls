/** Bouygues demo: data for the customer proposal PDF (profiles, lines, prices; no internal margins). */
public with sharing class BYTP_ProposalController {
    public class Row {
        public String name { get; set; }
        public String lines { get; set; }
        public String perLine { get; set; }
        public String discount { get; set; }
        public String monthly { get; set; }
        public String oneTime { get; set; }
        public String term { get; set; }
    }
    public String quoteName { get; set; }
    public String accountName { get; set; }
    public String today { get; set; }
    public List<Row> rows { get; set; }
    public String totalLines { get; set; }
    public String totalMonthly { get; set; }
    public String totalOneTime { get; set; }

    static String eur(Decimal d) { return '€' + (d == null ? 0 : d.setScale(2)).format(); }

    public BYTP_ProposalController() {
        Id qid = ApexPages.currentPage().getParameters().get('id');
        Quote q = [SELECT Name, Account.Name FROM Quote WHERE Id = :qid];
        quoteName = q.Name; accountName = q.Account.Name; today = Date.today().format();
        rows = new List<Row>();
        Decimal l = 0, m = 0, o = 0;
        for (BYTP_Deal.Profile p : BYTP_Deal.profiles(qid)) {
            Row r = new Row();
            r.name = p.name;
            r.lines = p.name == 'Site Pro' ? 'per site' : String.valueOf(p.lines.intValue());
            r.perLine = p.lines > 0 ? eur(p.monthly / p.lines) : '–';
            r.discount = p.discount > 0 ? p.discount.setScale(1) + ' %' : '–';
            r.monthly = eur(p.monthly); r.oneTime = eur(p.oneTime);
            r.term = p.termMonths > 0 ? p.termMonths + ' months' : '–';
            rows.add(r);
            l += p.lines; m += p.monthly; o += p.oneTime;
        }
        totalLines = String.valueOf(l.intValue()); totalMonthly = eur(m); totalOneTime = eur(o);
    }
}
