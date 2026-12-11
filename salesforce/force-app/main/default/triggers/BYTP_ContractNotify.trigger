/** Bell notification on creation (BYTP_Notify). */
trigger BYTP_ContractNotify on Contract (after insert) {
    BYTP_Notify.contracts(Trigger.new);
}
