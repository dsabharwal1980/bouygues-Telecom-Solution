/** Cards returned by the Assistant Bouygues Pro agent actions (custom Lightning type bytpAgentCard, Enhanced Chat).
 *  Field names avoid reserved HTML attribute names such as title. */
public with sharing class BYTP_AgentCards {
    public class Card {
        @InvocableVariable(label='Card kind') public String cardKind;
        @InvocableVariable(label='Headline') public String headline;
        @InvocableVariable(label='Caption') public String caption;
        @InvocableVariable(label='Payload JSON') public String payloadJson;
    }
    public static Card of(BYTP_PortalCards.Card c) {
        if (c == null) return null;
        Card a = new Card(); a.cardKind = c.kind; a.headline = c.title; a.caption = c.subtitle; a.payloadJson = c.dataJson;
        return a;
    }
}
