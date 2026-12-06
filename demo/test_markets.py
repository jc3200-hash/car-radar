import unittest
from markets import collect, read_detail

class MarketsTest(unittest.TestCase):
    def test_car_identity_and_price(self):
        doc='<script type="application/ld+json">{"@type":"Car","name":"2021 BMW 330i","offers":{"price":26990,"priceCurrency":"USD"},"color":"Mineral White Metallic"}</script>'
        row=read_detail(doc,'https://www.carvana.com/vehicle/1','Carvana',('2021','BMW','330i'),'stamp')
        self.assertEqual(row['price'],26990)
        self.assertEqual(row['exterior_color'],'Mineral White Metallic')
        self.assertIsNone(read_detail(doc,'url','Carvana',('2021','BMW','330Ci'),'stamp'))
        self.assertIsNone(read_detail(doc,'url','Cars & Bids',('2021','BMW','330i'),'stamp')['price'])

    def test_discovery_deduplicates_and_restricts_origin(self):
        index='<a href="/vehicle/1"></a><a href="/vehicle/1?ref=a"></a><a href="https://other.example/vehicle/2"></a>'
        urls=[]
        def fetch(url):
            urls.append(url)
            return index if len(urls)==1 else '<h1>2021 BMW 330i</h1>'
        rows,_=collect('Carvana',('2021','BMW','330i'),fetch,'stamp')
        self.assertEqual(len(rows),1)
        self.assertEqual(len(urls),2)

    def test_empty_dynamic_shell_is_not_zero_inventory(self):
        with self.assertRaises(ValueError):
            collect('Cars & Bids',('2002','BMW','330Ci'),lambda _: '<html></html>','stamp')

if __name__=='__main__':
    unittest.main()
