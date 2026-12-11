/** Bell notification on creation (BYTP_Notify). */
trigger BYTP_CaseNotify on Case (after insert) {
    BYTP_Notify.cases(Trigger.new);
}
