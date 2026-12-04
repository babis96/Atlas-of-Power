import unittest
from ekt_industrial_inventory import collect,parse_page
def page(ids,token="",total=2):
    rows="".join("<record><header><identifier>"+i+"</identifier></header><metadata><object/></metadata></record>" for i in ids)
    return ('<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords>'+rows+'<resumptionToken completeListSize="'+str(total)+'">'+token+'</resumptionToken></ListRecords></OAI-PMH>').encode()
class InventoryTests(unittest.TestCase):
    def test_pagination(self):
        pages=iter([page(["a"],"next"),page(["b"])])
        args=[]
        def fetch(q): args.append(q);return next(pages)
        d=collect(fetch,lambda:None)
        self.assertEqual(d["live_records"],2)
        self.assertEqual(args[1],{"verb":"ListRecords","resumptionToken":"next"})
        self.assertNotIn("'a'",str(d))
    def test_duplicate(self):
        with self.assertRaises(ValueError):collect(lambda q:page(["a","a"]),lambda:None)
    def test_incomplete(self):
        with self.assertRaises(ValueError):collect(lambda q:page(["a"]),lambda:None)
    def test_repeated_token(self):
        pages=iter([page(["a"],"next"),page(["b"],"next")])
        with self.assertRaises(ValueError):collect(lambda q:next(pages),lambda:None)
    def test_error(self):
        with self.assertRaises(ValueError):parse_page(b"<error/>")
    def test_dtd(self):
        with self.assertRaises(ValueError):parse_page(b"<!DOCTYPE x><x/>")
