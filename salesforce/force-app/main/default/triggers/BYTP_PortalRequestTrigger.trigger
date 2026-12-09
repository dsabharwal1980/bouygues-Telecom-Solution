/** Processes portal / assistant requests as the licensed ESM user (see PlatformEventSubscriberConfig). */
trigger BYTP_PortalRequestTrigger on BYTP_Portal_Request__e (after insert) {
    BYTP_Portal.processEvents(Trigger.new);
}
