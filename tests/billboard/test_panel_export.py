import io
import sqlite3
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from server.billboard import db,domain
from scripts.export_billboard_to_panel import export


class SharedPanelExportTest(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.path=Path(self.folder.name)/'legacy.sqlite3'
        db.migrate(self.path)
        with db.transaction(self.path) as connection:domain.seed(connection)

    def tearDown(self):self.folder.cleanup()

    def test_preserves_permanent_codes_metadata_and_real_totals(self):
        with db.transaction(self.path) as connection:
            connection.execute("UPDATE ads SET location='Tepebaşı',cost_cents=129950 WHERE code='BB01'")
            connection.execute("INSERT INTO openings VALUES(1,'2027-01-01T00',7)")
            connection.execute("INSERT INTO conversions VALUES(1,'2027-01-01',3,2,1,1)")
            connection.execute("INSERT INTO request_guards(bucket,token,expires) VALUES('secret','not-for-export',9999999999)")
        data=export(self.path)
        self.assertEqual(11,len(data['ads']))
        ad=data['ads'][0]
        self.assertEqual('BB01',ad['fields']['code'])
        self.assertEqual('Tepebaşı',ad['fields']['location'])
        self.assertEqual(1299.5,ad['fields']['cost'])
        self.assertEqual('2027-01-01T00:00:00+03:00',ad['openings'][0]['hour'])
        self.assertEqual(7,ad['openings'][0]['count'])
        self.assertEqual(1,ad['conversions'][0]['registrations'])
        self.assertNotIn('not-for-export',str(data))
        self.assertNotIn('password',str(data).lower())
        with db.transaction(self.path) as connection:
            self.assertEqual(7,connection.execute('SELECT sum(count) FROM openings').fetchone()[0])

    def test_source_and_campaign_ids_remain_stable_when_counts_change(self):
        first=export(self.path)
        with db.transaction(self.path) as connection:connection.execute("INSERT INTO openings VALUES(1,'2027-01-01T00',2)")
        second=export(self.path)
        self.assertEqual(first['sourceId'],second['sourceId'])
        self.assertEqual(first['campaigns'][0]['id'],second['campaigns'][0]['id'])
        self.assertEqual(2,second['ads'][0]['openings'][0]['count'])

    def test_images_are_reencoded_for_the_existing_panel(self):
        folder=Path(self.folder.name)/'uploads';folder.mkdir()
        Image.new('RGB',(80,40),'white').save(folder/'image.webp','WEBP')
        with db.transaction(self.path) as connection:connection.execute("UPDATE ads SET image='image.webp' WHERE code='BB01'")
        import base64
        data=export(self.path)
        with Image.open(io.BytesIO(base64.b64decode(data['ads'][0]['imageBase64']))) as image:self.assertEqual('JPEG',image.format)

    def test_missing_or_outside_image_stops_instead_of_losing_data(self):
        with db.transaction(self.path) as connection:connection.execute("UPDATE ads SET image='../secret' WHERE code='BB01'")
        with self.assertRaises(ValueError):export(self.path)


if __name__=='__main__':unittest.main()
