import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
import live_data as live

class LiveTests(unittest.TestCase):
    def kwatt(self, connected=True, old=False):
        stamp=(datetime.now(timezone.utc)-timedelta(hours=1 if old else 0)).isoformat()
        return {'results':[{'id':1,'name':'Station','latitude':41.3,'longitude':69.2,'charge_points':[
            {'connected':connected,'status':True,'last_heartbeat':stamp,'connectors':[
                {'id':7,'status':'Available','type_connection_name':'CCS2','power_name':'120 kW',
                 'price':{'price_connector':'2 350','price_type':'Sum/kWh'},
                 'charging_info':{'private':'must not export'},'booking_info':{'private':'must not export'}}]}]}]}

    def test_offline_and_old_heartbeat_are_not_available(self):
        for connected,old,expected in [(True,False,'available'),(False,False,'unavailable'),(True,True,'unknown')]:
            r=live.normalize('kwatt',self.kwatt(connected,old),live.timestamp())[0]
            self.assertEqual(r['connectors'][0]['status'],expected)
            self.assertEqual(r['connectors'][0]['price'],2350)
            self.assertNotIn('private',json.dumps(r))

    def test_energo_does_not_invent_connector_status_or_currency(self):
        d={'content':[{'id':'a','label':'Energo','latitude':41,'longitude':69,'isActive':True,
             'brief':{'minPrice':2000,'maxPower':120,'connectorsAvailable':2,'connectorsTotal':4,'connectors':[{'tp':'CCS_2'}]}}]}
        r=live.normalize('energo',d,live.timestamp())[0]
        self.assertEqual(r['available_count'],2)
        self.assertEqual(r['connectors'][0]['status'],'unknown')
        self.assertIsNone(r['price_unit'])

    def test_null_pulse_status_stays_unknown(self):
        r=live.normalize('pulseev',{'data':[{'id':'x','name':'Point 120 kW','latitude':41,'longitude':69,'status':None,'price':1800}]},live.timestamp())[0]
        self.assertIsNone(r['raw_status'])
        self.assertIsNone(r['power_kw'])

    def test_failed_refresh_does_not_rejuvenate_cache_and_is_throttled(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'snapshots').mkdir()
            before={'sources':{'kwatt':{'attempted_at':'2020-01-01T00:00:00+00:00','success':True,'records':[{'fetched_at':'2020-01-01T00:00:00+00:00'}]}}}
            (root/'snapshots/live_status.json').write_text(json.dumps(before))
            with patch.object(live,'ROOT',root),patch.object(live,'URLS',{'kwatt':'https://example.test'}),patch.object(live,'fetch_json',side_effect=ValueError('fail')) as fetch:
                a=live.refresh();b=live.refresh()
                self.assertFalse(a['sources']['kwatt']['success'])
                self.assertEqual(a['sources']['kwatt']['records'],before['sources']['kwatt']['records'])
                self.assertEqual(fetch.call_count,1)

if __name__=='__main__':unittest.main()
