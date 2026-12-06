import unittest
from unittest.mock import patch
from browser_agent import normalize, start

class AgentResultsTest(unittest.TestCase):
    def row(self, **changes):
        return dict(title="2002 BMW 330Ci Coupe",url="https://carsandbids.com/auctions/abcd/2002-bmw-330ci",
                    mileage_text="82k miles",price_text="Sold for $9,500",price_type="sold",
                    transmission_text="5-speed manual",exterior_color_text="Pearl Blue",**changes)

    def test_observations_keep_provenance(self):
        row=normalize({"listings":[self.row()]},"Cars & Bids",("2002","BMW","330Ci"))[0]
        self.assertEqual((row["miles"],row["gearbox"],row["price"]),("~ 82,000","MT",9500))
        self.assertEqual(row["exterior_color"],"Pearl Blue")
        self.assertEqual(row["verification"],"agent-observed")
        self.assertEqual(row["evidence"]["price_text"],"Sold for $9,500")

    def test_wrong_origin_model_and_duplicate_rejected(self):
        good=self.row()
        wrong_model=dict(good,title="2002 BMW 330i")
        wrong_url=dict(good,url="https://evil.example/auctions/a/2002-bmw-330ci")
        self.assertEqual(len(normalize({"listings":[good,good,wrong_model,wrong_url]},
                                      "Cars & Bids",("2002","BMW","330Ci"))),1)

    def test_monthly_payment_and_unsupported_price_stay_unknown(self):
        for text in ("Sold for $200/month payment","$9,500"):
            row=dict(self.row(),price_text=text)
            self.assertIsNone(normalize({"listings":[row]},"Cars & Bids",("2002","BMW","330Ci"))[0]["price"])

    def test_missing_configuration_does_not_launch(self):
        with patch("browser_agent.configuration",return_value={"ready":False,"note":"Set model."}):
            with self.assertRaisesRegex(ValueError,"Set model"):
                start("bmw","Cars & Bids",("2002","BMW","330Ci"),"url","db")
if __name__=="__main__":
    unittest.main()
