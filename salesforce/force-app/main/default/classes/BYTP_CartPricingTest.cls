@IsTest
private class BYTP_CartPricingTest {
    class Mock implements HttpCalloutMock {
        Integer code;
        Mock(Integer c) { code = c; }
        public HttpResponse respond(HttpRequest req) {
            System.assert(req.getEndpoint().contains('/v2/cpq/carts/'), 'calls the cart pricing endpoint');
            HttpResponse r = new HttpResponse(); r.setStatusCode(code); r.setBody('{}'); return r;
        }
    }
    @IsTest static void success() {
        Test.setMock(HttpCalloutMock.class, new Mock(200));
        BYTP_CartPricing.Input i = new BYTP_CartPricing.Input(); i.cartId = '0Q0000000000001';
        List<BYTP_CartPricing.Output> o = BYTP_CartPricing.reprice(new List<BYTP_CartPricing.Input>{ i });
        System.assertEquals(true, o[0].success);
    }
    @IsTest static void failure() {
        Test.setMock(HttpCalloutMock.class, new Mock(500));
        System.assertEquals(false, BYTP_CartPricing.repriceOne('0Q0000000000001').success);
    }
}
