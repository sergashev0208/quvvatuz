import json
from pathlib import Path
import unittest
from geo import contains, distance, operator

ROOT = Path(__file__).resolve().parent

class NationalTests(unittest.TestCase):
    def test_polygon_holes_and_multipolygon(self):
        polygon = {'type':'Polygon', 'coordinates':[
            [[0,0],[10,0],[10,10],[0,10],[0,0]],
            [[4,4],[6,4],[6,6],[4,6],[4,4]]
        ]}
        self.assertTrue(contains(polygon, 2, 2))
        self.assertFalse(contains(polygon, 5, 5))
        self.assertFalse(contains(polygon, 12, 5))
        self.assertTrue(contains({'type':'MultiPolygon','coordinates':[polygon['coordinates']]},2,2))

    def test_operator_website_identifies_generic_name(self):
        self.assertEqual(operator('Зарядная станция https://www.ndcharger.uz/'), 'nd')
        self.assertEqual(operator('K Watt'), 'kwatt')
        self.assertEqual(operator('Quwatt'), 'quwatt')
        self.assertEqual(operator('Зарядная станция'), "noma'lum")

    def test_dataset_integrity(self):
        stations = json.loads((ROOT/'snapshots/stations_national.json').read_text())
        report = json.loads((ROOT/'snapshots/coverage_report.json').read_text())
        rejected = json.loads((ROOT/'snapshots/excluded_national.json').read_text())
        country = json.loads((ROOT/'snapshots/uzbekistan_boundary.geojson').read_text())['features'][0]['geometry']
        ids = []
        for station in stations:
            self.assertTrue(contains(country, station['lon'], station['lat']))
            self.assertFalse(station['live_status_verified'])
            for observation in station['observations']:
                self.assertEqual(observation['operator'], station['operator'])
                self.assertLessEqual(distance(station, observation), 30.00001)
                ids.append(observation['observation_id'])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(set(ids).isdisjoint(r['observation_id'] for r in rejected))
        self.assertEqual(len(ids)+len(rejected), report['raw_observations'])
        self.assertEqual(len(stations), report['approximate_sites'])
        self.assertEqual(sum(report['by_region'].values()), len(stations))
        self.assertFalse(report['coverage_complete'])

if __name__ == '__main__': unittest.main()
