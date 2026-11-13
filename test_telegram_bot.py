import unittest
from telegram_bot import nearest, Bot

class FakeAPI:
    def __init__(self): self.calls=[]
    def call(self, method, payload=None): self.calls.append((method,payload)); return {}

class BotTests(unittest.TestCase):
    def test_radius_and_order(self):
        stations=[{'lat':41.30,'lon':69.20,'name':'near'}, {'lat':41.32,'lon':69.2,'name':'far'}]
        self.assertEqual([s['name'] for _,s in nearest(stations,41.3,69.2,100)], ['near'])
    def test_invalid_location(self):
        with self.assertRaises(ValueError): nearest([],float('nan'),69,1000)
    def test_callback_and_forget(self):
        api=FakeAPI();bot=Bot(api)
        bot.handle({'message':{'chat':{'id':1,'type':'private'},'text':'/start'}})
        bot.handle({'callback_query':{'id':'test','data':'radius:500','message':{'chat':{'id':1,'type':'private'}}}})
        self.assertEqual(bot.sessions[1]['radius'],500)
        bot.handle({'message':{'chat':{'id':1,'type':'private'},'text':'/forget'}})
        self.assertNotIn(1,bot.sessions)
    def test_no_localhost_webapp(self):
        self.assertEqual(Bot(FakeAPI(),'http://localhost:8765').public_url,'')

if __name__=='__main__':unittest.main()
