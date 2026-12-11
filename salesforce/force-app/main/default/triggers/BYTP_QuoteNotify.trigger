/** Bell notification on creation (BYTP_Notify). */
trigger BYTP_QuoteNotify on Quote (after insert) {
    BYTP_Notify.quotes(Trigger.new);
}
